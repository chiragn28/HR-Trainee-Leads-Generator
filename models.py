import uuid
from datetime import datetime
from db import db

class Candidate(db.Model):
    __tablename__ = 'candidates'
    
    STATUS_CHOICES = [
        ('new', 'New'),
        ('working', 'Working'),
        ('qualified', 'Qualified'),
        ('rejected', 'Rejected'),
    ]
    
    SOURCE_CHOICES = [
        ('betterteam', 'BetterTeam'),
        ('apollo', 'Apollo'),
        ('csv_upload', 'CSV Upload'),
    ]

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    candidate_id = db.Column(db.String(100))
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(50))
    location = db.Column(db.String(200))
    nationality = db.Column(db.String(100))
    gender = db.Column(db.String(20))
    age = db.Column(db.Integer)
    linkedin = db.Column(db.String(500))
    profession = db.Column(db.String(200))
    designation = db.Column(db.String(200))
    
    # Resume processing fields
    resume_url = db.Column(db.String(500))
    resume_file = db.Column(db.String(500))
    resume_score = db.Column(db.Integer)
    resume_processed = db.Column(db.Boolean, default=False)
    
    # Experience and education
    total_experience_years = db.Column(db.Float)
    total_companies_worked = db.Column(db.Integer)
    highest_education = db.Column(db.String(200))
    
    # Lists stored as JSON text
    industries_worked_in = db.Column(db.Text)  # JSON array
    companies_worked_in = db.Column(db.Text)   # JSON array
    skills = db.Column(db.Text)               # JSON array
    languages = db.Column(db.Text)            # JSON array
    
    # Meta information
    status = db.Column(db.String(20), default='new')
    source = db.Column(db.String(20), default='csv_upload')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # BetterTeam specific fields
    betterteam_record_url = db.Column(db.String(500))
    application_date = db.Column(db.Date)
    source_campaign = db.Column(db.String(100))
    
    def __repr__(self):
        return f'<Candidate {self.name} ({self.email})>'
    
    def get_score_badge_class(self):
        """Return Bootstrap badge class based on score"""
        if not self.resume_score:
            return 'bg-secondary'
        elif self.resume_score >= 90:
            return 'bg-success'
        elif self.resume_score >= 80:
            return 'bg-warning'
        else:
            return 'bg-danger'
    
    def get_status_display(self):
        status_map = dict(self.STATUS_CHOICES)
        return status_map.get(self.status, self.status)
    
    def get_source_display(self):
        source_map = dict(self.SOURCE_CHOICES)
        return source_map.get(self.source, self.source)

class ProcessingJob(db.Model):
    __tablename__ = 'processing_jobs'
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    JOB_TYPES = [
        ('scrape_betterteam', 'Scrape BetterTeam'),
        ('apollo_extract', 'Apollo API Extract'),
        ('download_resumes', 'Download Resumes'),
        ('grade_resumes', 'Grade Resumes'),
        ('extract_fields', 'Extract Fields'),
        ('run_all', 'Run All Processes'),
    ]

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_type = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(20), default='pending')
    progress = db.Column(db.Integer, default=0)  # 0-100
    total_items = db.Column(db.Integer, default=0)
    processed_items = db.Column(db.Integer, default=0)
    error_message = db.Column(db.Text)
    result_data = db.Column(db.Text)  # JSON data
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    
    def __repr__(self):
        return f'<ProcessingJob {self.job_type} - {self.status}>'
    
    def get_job_type_display(self):
        job_map = dict(self.JOB_TYPES)
        return job_map.get(self.job_type, self.job_type)
    
    def get_status_display(self):
        status_map = dict(self.STATUS_CHOICES)
        return status_map.get(self.status, self.status)

class UploadedFile(db.Model):
    __tablename__ = 'uploaded_files'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(10), nullable=False)  # csv, pdf, docx
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    processed = db.Column(db.Boolean, default=False)
    candidates_imported = db.Column(db.Integer, default=0)
    
    def __repr__(self):
        return f'<UploadedFile {self.filename}>'