from django.db import models
from django.utils import timezone
import uuid

class Candidate(models.Model):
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

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    candidate_id = models.CharField(max_length=100, blank=True, null=True)
    name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=50, blank=True, null=True)
    location = models.CharField(max_length=200, blank=True, null=True)
    nationality = models.CharField(max_length=100, blank=True, null=True)
    gender = models.CharField(max_length=20, blank=True, null=True)
    age = models.IntegerField(blank=True, null=True)
    linkedin = models.URLField(blank=True, null=True)
    profession = models.CharField(max_length=200, blank=True, null=True)
    designation = models.CharField(max_length=200, blank=True, null=True)
    
    # Resume processing fields
    resume_url = models.URLField(blank=True, null=True)
    resume_file = models.FileField(upload_to='resumes/', blank=True, null=True)
    resume_score = models.IntegerField(blank=True, null=True)
    resume_processed = models.BooleanField(default=False)
    
    # Experience and education
    total_experience_years = models.FloatField(blank=True, null=True)
    total_companies_worked = models.IntegerField(blank=True, null=True)
    highest_education = models.CharField(max_length=200, blank=True, null=True)
    
    # Lists stored as JSON text
    industries_worked_in = models.TextField(blank=True, null=True)  # JSON array
    companies_worked_in = models.TextField(blank=True, null=True)   # JSON array
    skills = models.TextField(blank=True, null=True)               # JSON array
    languages = models.TextField(blank=True, null=True)            # JSON array
    
    # Meta information
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='csv_upload')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    # BetterTeam specific fields
    betterteam_record_url = models.URLField(blank=True, null=True)
    application_date = models.DateField(blank=True, null=True)
    source_campaign = models.CharField(max_length=100, blank=True, null=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.name} ({self.email})"
    
    def get_score_badge_class(self):
        """Return Bootstrap badge class based on score"""
        if not self.resume_score:
            return 'badge-secondary'
        elif self.resume_score >= 90:
            return 'badge-success'
        elif self.resume_score >= 80:
            return 'badge-warning'
        else:
            return 'badge-danger'

class ProcessingJob(models.Model):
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

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job_type = models.CharField(max_length=30, choices=JOB_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    progress = models.IntegerField(default=0)  # 0-100
    total_items = models.IntegerField(default=0)
    processed_items = models.IntegerField(default=0)
    error_message = models.TextField(blank=True, null=True)
    result_data = models.TextField(blank=True, null=True)  # JSON data
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.get_job_type_display()} - {self.get_status_display()}"

class UploadedFile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    file = models.FileField(upload_to='uploads/')
    filename = models.CharField(max_length=255)
    file_type = models.CharField(max_length=10)  # csv, pdf, docx
    uploaded_at = models.DateTimeField(default=timezone.now)
    processed = models.BooleanField(default=False)
    candidates_imported = models.IntegerField(default=0)
    
    def __str__(self):
        return self.filename
