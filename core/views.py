import json
import threading
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Candidate, ProcessingJob, UploadedFile
from .forms import CSVUploadForm, ProcessingJobForm
from .tasks import run_processing_job
import pandas as pd

def dashboard(request):
    """Main dashboard view showing candidates"""
    # Get filter parameters
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    source_filter = request.GET.get('source', '')
    score_filter = request.GET.get('score', '')
    
    # Base queryset
    candidates = Candidate.objects.all()
    
    # Apply filters
    if search_query:
        candidates = candidates.filter(
            Q(name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(profession__icontains=search_query)
        )
    
    if status_filter:
        candidates = candidates.filter(status=status_filter)
    
    if source_filter:
        candidates = candidates.filter(source=source_filter)
    
    if score_filter:
        if score_filter == 'high':
            candidates = candidates.filter(resume_score__gte=90)
        elif score_filter == 'medium':
            candidates = candidates.filter(resume_score__gte=80, resume_score__lt=90)
        elif score_filter == 'low':
            candidates = candidates.filter(resume_score__lt=80)
    
    # Get statistics
    total_candidates = Candidate.objects.count()
    avg_score = Candidate.objects.exclude(resume_score__isnull=True).aggregate(
        avg_score=models.Avg('resume_score')
    )['avg_score'] or 0
    
    new_count = Candidate.objects.filter(status='new').count()
    working_count = Candidate.objects.filter(status='working').count()
    qualified_count = Candidate.objects.filter(status='qualified').count()
    
    # Pagination
    paginator = Paginator(candidates, 12)  # Show 12 candidates per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Recent jobs
    recent_jobs = ProcessingJob.objects.all()[:5]
    
    context = {
        'candidates': page_obj,
        'total_candidates': total_candidates,
        'avg_score': round(avg_score, 1),
        'new_count': new_count,
        'working_count': working_count,
        'qualified_count': qualified_count,
        'recent_jobs': recent_jobs,
        'search_query': search_query,
        'status_filter': status_filter,
        'source_filter': source_filter,
        'score_filter': score_filter,
    }
    
    return render(request, 'dashboard.html', context)

def upload_file(request):
    """Handle CSV file upload"""
    if request.method == 'POST':
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.save()
            uploaded_file.filename = uploaded_file.file.name
            uploaded_file.file_type = 'csv'
            uploaded_file.save()
            
            # Process CSV file
            try:
                process_csv_file(uploaded_file)
                messages.success(request, f'Successfully uploaded and processed {uploaded_file.filename}')
            except Exception as e:
                messages.error(request, f'Error processing file: {str(e)}')
            
            return redirect('core:dashboard')
    else:
        form = CSVUploadForm()
    
    return render(request, 'upload.html', {'form': form})

def process_csv_file(uploaded_file):
    """Process uploaded CSV file and create candidates"""
    df = pd.read_csv(uploaded_file.file.path)
    candidates_created = 0
    
    for _, row in df.iterrows():
        # Skip if candidate already exists
        email = row.get('Candidate Email', '').strip()
        if not email or Candidate.objects.filter(email=email).exists():
            continue
        
        candidate = Candidate(
            candidate_id=row.get('Candidate ID', ''),
            name=row.get('Candidate Name', ''),
            email=email,
            phone=row.get('Candidate Phone', ''),
            resume_url=row.get('Candidate Resume URL', ''),
            betterteam_record_url=row.get('Candidate Record URL', ''),
            source_campaign=row.get('Candidate Source Campaign', ''),
            source='csv_upload'
        )
        
        # Parse application date
        if row.get('Candidate Application Date'):
            try:
                candidate.application_date = pd.to_datetime(row['Candidate Application Date']).date()
            except:
                pass
        
        candidate.save()
        candidates_created += 1
    
    uploaded_file.processed = True
    uploaded_file.candidates_imported = candidates_created
    uploaded_file.save()

def processing_status(request):
    """Show processing jobs status"""
    jobs = ProcessingJob.objects.all().order_by('-created_at')
    paginator = Paginator(jobs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'jobs': page_obj,
        'form': ProcessingJobForm(),
    }
    
    return render(request, 'processing.html', context)

@csrf_exempt
@require_http_methods(["POST"])
def start_processing_job(request):
    """Start a new processing job"""
    job_type = request.POST.get('job_type')
    
    if job_type not in dict(ProcessingJob.JOB_TYPES).keys():
        return JsonResponse({'error': 'Invalid job type'}, status=400)
    
    # Create processing job
    job = ProcessingJob.objects.create(
        job_type=job_type,
        status='pending'
    )
    
    # Start job in background thread
    thread = threading.Thread(target=run_processing_job, args=(job.id,))
    thread.daemon = True
    thread.start()
    
    return JsonResponse({
        'job_id': str(job.id),
        'status': job.status
    })

def job_status(request, job_id):
    """Get processing job status"""
    job = get_object_or_404(ProcessingJob, id=job_id)
    
    return JsonResponse({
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

def candidate_detail(request, candidate_id):
    """Get candidate details"""
    candidate = get_object_or_404(Candidate, id=candidate_id)
    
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
    
    return JsonResponse(data)

# Individual processing views
def scrape_betterteam(request):
    return start_processing_job_view(request, 'scrape_betterteam')

def apollo_extract(request):
    return start_processing_job_view(request, 'apollo_extract')

def download_resumes(request):
    return start_processing_job_view(request, 'download_resumes')

def grade_resumes(request):
    return start_processing_job_view(request, 'grade_resumes')

def extract_fields(request):
    return start_processing_job_view(request, 'extract_fields')

def run_all_processes(request):
    return start_processing_job_view(request, 'run_all')

def start_processing_job_view(request, job_type):
    """Helper to start processing job and redirect"""
    job = ProcessingJob.objects.create(
        job_type=job_type,
        status='pending'
    )
    
    # Start job in background thread
    thread = threading.Thread(target=run_processing_job, args=(job.id,))
    thread.daemon = True
    thread.start()
    
    messages.info(request, f'Started {job.get_job_type_display()} job')
    return redirect('core:processing')
