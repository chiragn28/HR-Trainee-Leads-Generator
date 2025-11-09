import json
import time
from django.utils import timezone
from django.conf import settings
from .models import ProcessingJob, Candidate
from .utils.betterteam_scraper import BetterTeamScraper
from .utils.apollo_client import ApolloClient
from .utils.resume_processor import ResumeProcessor
from .utils.openai_client import OpenAIClient

def run_processing_job(job_id):
    """Main function to run processing jobs"""
    try:
        job = ProcessingJob.objects.get(id=job_id)
        job.status = 'running'
        job.save()
        
        if job.job_type == 'scrape_betterteam':
            scrape_betterteam_task(job)
        elif job.job_type == 'apollo_extract':
            apollo_extract_task(job)
        elif job.job_type == 'download_resumes':
            download_resumes_task(job)
        elif job.job_type == 'grade_resumes':
            grade_resumes_task(job)
        elif job.job_type == 'extract_fields':
            extract_fields_task(job)
        elif job.job_type == 'run_all':
            run_all_tasks(job)
        
        job.status = 'completed'
        job.progress = 100
        job.completed_at = timezone.now()
        job.save()
        
    except Exception as e:
        job.status = 'failed'
        job.error_message = str(e)
        job.save()

def scrape_betterteam_task(job):
    """Scrape candidates from BetterTeam"""
    scraper = BetterTeamScraper(
        email=settings.BETTERTEAM_EMAIL,
        password=settings.BETTERTEAM_PASSWORD
    )
    
    try:
        candidates_data = scraper.scrape_candidates()
        candidates_created = 0
        
        job.total_items = len(candidates_data)
        job.save()
        
        for i, candidate_data in enumerate(candidates_data):
            # Check if candidate already exists
            email = candidate_data.get('email', '').strip()
            if not email or Candidate.objects.filter(email=email).exists():
                continue
            
            # Create candidate
            candidate = Candidate(
                name=candidate_data.get('name', ''),
                email=email,
                phone=candidate_data.get('phone', ''),
                resume_url=candidate_data.get('resume_url', ''),
                betterteam_record_url=candidate_data.get('record_url', ''),
                source='betterteam'
            )
            candidate.save()
            candidates_created += 1
            
            # Update progress
            job.processed_items = i + 1
            job.progress = int((job.processed_items / job.total_items) * 100)
            job.save()
        
        job.result_data = json.dumps({
            'candidates_created': candidates_created,
            'total_processed': len(candidates_data)
        })
        job.save()
        
    finally:
        scraper.cleanup()

def apollo_extract_task(job):
    """Extract data using Apollo API"""
    apollo = ApolloClient(api_key=settings.APOLLO_API_KEY)
    
    # This would implement Apollo API integration
    # For now, we'll mark as completed
    job.result_data = json.dumps({
        'message': 'Apollo API integration would be implemented here'
    })

def download_resumes_task(job):
    """Download resumes from URLs"""
    processor = ResumeProcessor()
    
    candidates = Candidate.objects.filter(
        resume_url__isnull=False,
        resume_file__isnull=True
    ).exclude(resume_url='')
    
    job.total_items = candidates.count()
    job.save()
    
    downloaded = 0
    for i, candidate in enumerate(candidates):
        try:
            file_path = processor.download_resume(candidate.resume_url, candidate.name)
            if file_path:
                candidate.resume_file = file_path
                candidate.save()
                downloaded += 1
        except Exception as e:
            print(f"Failed to download resume for {candidate.name}: {e}")
        
        job.processed_items = i + 1
        job.progress = int((job.processed_items / job.total_items) * 100)
        job.save()
    
    job.result_data = json.dumps({
        'downloaded': downloaded,
        'total_processed': candidates.count()
    })

def grade_resumes_task(job):
    """Grade resumes using OpenAI"""
    openai_client = OpenAIClient(api_key=settings.OPENAI_API_KEY)
    processor = ResumeProcessor()
    
    candidates = Candidate.objects.filter(
        resume_score__isnull=True,
        resume_file__isnull=False
    )
    
    job.total_items = candidates.count()
    job.save()
    
    graded = 0
    for i, candidate in enumerate(candidates):
        try:
            text = processor.extract_text(candidate.resume_file.path)
            if text.strip():
                score = openai_client.grade_resume(text)
                if score is not None:
                    candidate.resume_score = score
                    # Update status based on score
                    if score >= 80:
                        candidate.status = 'qualified'
                    candidate.save()
                    graded += 1
        except Exception as e:
            print(f"Failed to grade resume for {candidate.name}: {e}")
        
        job.processed_items = i + 1
        job.progress = int((job.processed_items / job.total_items) * 100)
        job.save()
    
    job.result_data = json.dumps({
        'graded': graded,
        'total_processed': candidates.count()
    })

def extract_fields_task(job):
    """Extract structured data from resumes"""
    openai_client = OpenAIClient(api_key=settings.OPENAI_API_KEY)
    processor = ResumeProcessor()
    
    candidates = Candidate.objects.filter(
        resume_processed=False,
        resume_file__isnull=False
    )
    
    job.total_items = candidates.count()
    job.save()
    
    processed = 0
    for i, candidate in enumerate(candidates):
        try:
            text = processor.extract_text(candidate.resume_file.path)
            if text.strip():
                data = openai_client.extract_resume_info(text)
                if data:
                    # Update candidate with extracted data
                    update_candidate_from_extracted_data(candidate, data)
                    candidate.resume_processed = True
                    candidate.save()
                    processed += 1
        except Exception as e:
            print(f"Failed to extract fields for {candidate.name}: {e}")
        
        job.processed_items = i + 1
        job.progress = int((job.processed_items / job.total_items) * 100)
        job.save()
    
    job.result_data = json.dumps({
        'processed': processed,
        'total_processed': candidates.count()
    })

def update_candidate_from_extracted_data(candidate, data):
    """Update candidate with extracted resume data"""
    # Update fields if they are not already set or if extracted data is more complete
    if data.get('gender') and not candidate.gender:
        candidate.gender = data['gender']
    
    if data.get('age') and not candidate.age:
        candidate.age = data['age']
    
    if data.get('location') and not candidate.location:
        candidate.location = data['location']
    
    if data.get('nationality') and not candidate.nationality:
        candidate.nationality = data['nationality']
    
    if data.get('phone number') and not candidate.phone:
        candidate.phone = data['phone number']
    
    if data.get('linkedin') and not candidate.linkedin:
        candidate.linkedin = data['linkedin']
    
    if data.get('profession') and not candidate.profession:
        candidate.profession = data['profession']
    
    if data.get('designation') and not candidate.designation:
        candidate.designation = data['designation']
    
    if data.get('total_experience_years'):
        candidate.total_experience_years = data['total_experience_years']
    
    if data.get('total number of companies worked in'):
        candidate.total_companies_worked = data['total number of companies worked in']
    
    if data.get('highest_education'):
        candidate.highest_education = data['highest_education']
    
    # Store arrays as JSON
    if data.get('industries_worked_in'):
        candidate.industries_worked_in = json.dumps(data['industries_worked_in'])
    
    if data.get('companies_worked_in'):
        candidate.companies_worked_in = json.dumps(data['companies_worked_in'])
    
    if data.get('skills'):
        candidate.skills = json.dumps(data['skills'])
    
    if data.get('languages'):
        candidate.languages = json.dumps(data['languages'])

def run_all_tasks(job):
    """Run all processing tasks in sequence"""
    job.total_items = 5  # 5 sub-tasks
    job.save()
    
    tasks = [
        ('Scraping BetterTeam', scrape_betterteam_task),
        ('Apollo API Extract', apollo_extract_task),
        ('Downloading Resumes', download_resumes_task),
        ('Grading Resumes', grade_resumes_task),
        ('Extracting Fields', extract_fields_task),
    ]
    
    results = {}
    
    for i, (task_name, task_func) in enumerate(tasks):
        try:
            # Create sub-job for tracking
            sub_job = ProcessingJob.objects.create(
                job_type=job.job_type,
                status='running'
            )
            
            task_func(sub_job)
            results[task_name] = 'completed'
            
        except Exception as e:
            results[task_name] = f'failed: {str(e)}'
        
        job.processed_items = i + 1
        job.progress = int((job.processed_items / job.total_items) * 100)
        job.save()
        
        # Add delay between tasks
        time.sleep(2)
    
    job.result_data = json.dumps(results)
