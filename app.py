import os
import json
import threading
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash, session
# from flask_sqlalchemy import SQLAlchemy
# from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import secure_filename
import pandas as pd
from datetime import datetime
import uuid
from db import db

# class Base(DeclarativeBase):
#     pass

# db = SQLAlchemy(model_class=Base)

# Create the Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///recruitment.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# File upload settings
app.config['UPLOAD_FOLDER'] = 'media/uploads'
app.config['RESUME_FOLDER'] = 'media/resumes' 
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

# Initialize the app with the extension
db.init_app(app)

# Import models after db initialization
from models import Candidate, ProcessingJob, UploadedFile
from utils.resume_processor import ResumeProcessor
from utils.openai_client import OpenAIClient
from utils.betterteam_scraper import BetterTeamScraper
from utils.apollo_client import ApolloClient
import tasks

# Create tables
with app.app_context():
    os.makedirs('media/uploads', exist_ok=True)
    os.makedirs('media/resumes', exist_ok=True)
    db.create_all()

@app.route('/')
def dashboard():
    """Main dashboard view"""
    # Get filter parameters
    search_query = request.args.get('search', '')
    status_filter = request.args.get('status', '')
    source_filter = request.args.get('source', '')
    score_filter = request.args.get('score', '')
    page = request.args.get('page', 1, type=int)
    
    # Build query
    query = Candidate.query
    
    # Apply filters
    if search_query:
        query = query.filter(
            db.or_(
                Candidate.name.contains(search_query),
                Candidate.email.contains(search_query),
                Candidate.profession.contains(search_query)
            )
        )
    
    if status_filter:
        query = query.filter(Candidate.status == status_filter)
    
    if source_filter:
        query = query.filter(Candidate.source == source_filter)
    
    if score_filter:
        if score_filter == 'high':
            query = query.filter(Candidate.resume_score >= 90)
        elif score_filter == 'medium':
            query = query.filter(Candidate.resume_score >= 80, Candidate.resume_score < 90)
        elif score_filter == 'low':
            query = query.filter(Candidate.resume_score < 80)
    
    # Pagination
    candidates = query.order_by(Candidate.created_at.desc()).paginate(
        page=page, per_page=12, error_out=False
    )
    
    # Statistics
    total_candidates = Candidate.query.count()
    avg_score_result = db.session.execute(
        db.select(db.func.avg(Candidate.resume_score)).where(Candidate.resume_score.is_not(None))
    ).scalar()
    avg_score = round(avg_score_result or 0, 1)
    
    new_count = Candidate.query.filter_by(status='new').count()
    working_count = Candidate.query.filter_by(status='working').count()
    qualified_count = Candidate.query.filter_by(status='qualified').count()
    
    # Recent jobs
    recent_jobs = ProcessingJob.query.order_by(ProcessingJob.created_at.desc()).limit(5).all()
    
    return render_template('dashboard.html',
                         candidates=candidates,
                         total_candidates=total_candidates,
                         avg_score=avg_score,
                         new_count=new_count,
                         working_count=working_count,
                         qualified_count=qualified_count,
                         recent_jobs=recent_jobs,
                         search_query=search_query,
                         status_filter=status_filter,
                         source_filter=source_filter,
                         score_filter=score_filter)

@app.route('/upload', methods=['GET', 'POST'])
def upload_file():
    """Handle CSV file upload"""
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'danger')
            return redirect(request.url)
        
        if file and file.filename.lower().endswith('.csv'):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Create uploaded file record
            uploaded_file = UploadedFile(
                filename=filename,
                file_type='csv'
            )
            db.session.add(uploaded_file)
            db.session.commit()
            
            # Process CSV file
            try:
                process_csv_file(filepath, uploaded_file)
                flash(f'Successfully uploaded and processed {filename}', 'success')
            except Exception as e:
                flash(f'Error processing file: {str(e)}', 'danger')
            
            return redirect(url_for('dashboard'))
        else:
            flash('Please upload a CSV file', 'danger')
    
    return render_template('upload.html')

def process_csv_file(filepath, uploaded_file):
    """Process uploaded CSV file and create candidates"""
    df = pd.read_csv(filepath)
    candidates_created = 0
    
    for _, row in df.iterrows():
        # Skip if candidate already exists
        email = str(row.get('Candidate Email', '')).strip()
        if not email or Candidate.query.filter_by(email=email).first():
            continue
        
        candidate = Candidate(
            candidate_id=str(row.get('Candidate ID', '')),
            name=str(row.get('Candidate Name', '')),
            email=email,
            phone=str(row.get('Candidate Phone', '')),
            resume_url=str(row.get('Candidate Resume URL', '')),
            betterteam_record_url=str(row.get('Candidate Record URL', '')),
            source_campaign=str(row.get('Candidate Source Campaign', '')),
            source='csv_upload'
        )
        
        # Parse application date
        if row.get('Candidate Application Date'):
            try:
                candidate.application_date = pd.to_datetime(row['Candidate Application Date']).date()
            except:
                pass
        
        db.session.add(candidate)
        candidates_created += 1
    
    uploaded_file.processed = True
    uploaded_file.candidates_imported = candidates_created
    db.session.commit()

@app.route('/processing')
def processing_status():
    """Show processing jobs status"""
    page = request.args.get('page', 1, type=int)
    jobs = ProcessingJob.query.order_by(ProcessingJob.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('processing.html', jobs=jobs)

@app.route('/api/start-job', methods=['POST'])
def start_processing_job():
    """Start a new processing job"""
    job_type = request.form.get('job_type') or request.json.get('job_type')
    
    valid_types = ['scrape_betterteam', 'apollo_extract', 'download_resumes', 
                   'grade_resumes', 'extract_fields', 'run_all']
    
    if job_type not in valid_types:
        return jsonify({'error': 'Invalid job type'}), 400
    
    # Create processing job
    job = ProcessingJob(
        job_type=job_type,
        status='pending'
    )
    db.session.add(job)
    db.session.commit()
    
    # Start job in background thread
    thread = threading.Thread(target=tasks.run_processing_job, args=(str(job.id),))
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'job_id': str(job.id),
        'status': job.status
    })

@app.route('/api/job-status/<job_id>')
def job_status(job_id):
    """Get processing job status"""
    job = ProcessingJob.query.get_or_404(job_id)
    
    return jsonify({
        'id': str(job.id),
        'job_type': job.job_type,
        'status': job.status,
        'progress': job.progress,
        'total_items': job.total_items,
        'processed_items': job.processed_items,
        'error_message': job.error_message,
        'created_at': job.created_at.isoformat(),
        'completed_at': job.completed_at.isoformat() if job.completed_at else None,
    })

@app.route('/api/candidate/<candidate_id>')
def candidate_detail(candidate_id):
    """Get candidate details"""
    candidate = Candidate.query.get_or_404(candidate_id)
    
    # Parse JSON fields
    industries = []
    companies = []
    skills = []
    languages = []
    
    try:
        if candidate.industries_worked_in:
            industries = json.loads(candidate.industries_worked_in)
    except:
        pass
    
    try:
        if candidate.companies_worked_in:
            companies = json.loads(candidate.companies_worked_in)
    except:
        pass
    
    try:
        if candidate.skills:
            skills = json.loads(candidate.skills)
    except:
        pass
    
    try:
        if candidate.languages:
            languages = json.loads(candidate.languages)
    except:
        pass
    
    data = {
        'id': str(candidate.id),
        'name': candidate.name,
        'email': candidate.email,
        'phone': candidate.phone,
        'location': candidate.location,
        'nationality': candidate.nationality,
        'gender': candidate.gender,
        'age': candidate.age,
        'linkedin': candidate.linkedin,
        'profession': candidate.profession,
        'designation': candidate.designation,
        'resume_score': candidate.resume_score,
        'total_experience_years': candidate.total_experience_years,
        'total_companies_worked': candidate.total_companies_worked,
        'highest_education': candidate.highest_education,
        'industries_worked_in': industries,
        'companies_worked_in': companies,
        'skills': skills,
        'languages': languages,
        'status': candidate.status,
        'source': candidate.source,
        'created_at': candidate.created_at.isoformat(),
    }
    
    return jsonify(data)

# Individual processing routes
@app.route('/scrape-betterteam')
def scrape_betterteam():
    return start_processing_job_view('scrape_betterteam')

@app.route('/apollo-extract')
def apollo_extract():
    return start_processing_job_view('apollo_extract')

@app.route('/download-resumes')
def download_resumes():
    return start_processing_job_view('download_resumes')

@app.route('/grade-resumes')
def grade_resumes():
    return start_processing_job_view('grade_resumes')

@app.route('/extract-fields')
def extract_fields():
    return start_processing_job_view('extract_fields')

@app.route('/run-all')
def run_all_processes():
    return start_processing_job_view('run_all')

def start_processing_job_view(job_type):
    """Helper to start processing job and redirect"""
    job = ProcessingJob(
        job_type=job_type,
        status='pending'
    )
    db.session.add(job)
    db.session.commit()
    
    # Start job in background thread
    thread = threading.Thread(target=tasks.run_processing_job, args=(str(job.id),))
    thread.daemon = True
    thread.start()
    
    flash(f'Started {job_type.replace("_", " ").title()} job', 'info')
    return redirect(url_for('processing_status'))

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)