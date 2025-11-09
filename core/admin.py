from django.contrib import admin
from django.utils.html import format_html
from .models import Candidate, ProcessingJob, UploadedFile
import json

@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'status', 'source', 'resume_score', 'location', 'created_at']
    list_filter = ['status', 'source', 'gender', 'nationality', 'created_at']
    search_fields = ['name', 'email', 'profession', 'location', 'designation']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('name', 'email', 'phone', 'gender', 'age', 'location', 'nationality', 'linkedin')
        }),
        ('Professional Information', {
            'fields': ('profession', 'designation', 'total_experience_years', 'total_companies_worked', 'highest_education')
        }),
        ('Resume Processing', {
            'fields': ('resume_url', 'resume_file', 'resume_score', 'resume_processed')
        }),
        ('Data Fields', {
            'fields': ('industries_worked_in_display', 'companies_worked_in_display', 'skills_display', 'languages_display'),
            'classes': ('collapse',)
        }),
        ('Meta Information', {
            'fields': ('status', 'source', 'candidate_id', 'betterteam_record_url', 'application_date', 'source_campaign')
        }),
        ('System Information', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def industries_worked_in_display(self, obj):
        if obj.industries_worked_in:
            try:
                industries = json.loads(obj.industries_worked_in)
                return ', '.join(industries)
            except:
                return obj.industries_worked_in
        return '-'
    industries_worked_in_display.short_description = 'Industries Worked In'
    
    def companies_worked_in_display(self, obj):
        if obj.companies_worked_in:
            try:
                companies = json.loads(obj.companies_worked_in)
                return ', '.join(companies)
            except:
                return obj.companies_worked_in
        return '-'
    companies_worked_in_display.short_description = 'Companies Worked In'
    
    def skills_display(self, obj):
        if obj.skills:
            try:
                skills = json.loads(obj.skills)
                return ', '.join(skills[:10])  # Show first 10 skills
            except:
                return obj.skills
        return '-'
    skills_display.short_description = 'Skills'
    
    def languages_display(self, obj):
        if obj.languages:
            try:
                languages = json.loads(obj.languages)
                return ', '.join(languages)
            except:
                return obj.languages
        return '-'
    languages_display.short_description = 'Languages'
    
    def resume_score(self, obj):
        if obj.resume_score:
            if obj.resume_score >= 90:
                color = 'green'
            elif obj.resume_score >= 80:
                color = 'orange'
            else:
                color = 'red'
            return format_html(
                '<span style="color: {}; font-weight: bold;">{}</span>',
                color, obj.resume_score
            )
        return '-'
    resume_score.short_description = 'Resume Score'

@admin.register(ProcessingJob)
class ProcessingJobAdmin(admin.ModelAdmin):
    list_display = ['job_type', 'status', 'progress', 'items_processed', 'created_at', 'duration']
    list_filter = ['job_type', 'status', 'created_at']
    search_fields = ['job_type', 'error_message']
    readonly_fields = ['id', 'created_at', 'updated_at', 'completed_at']
    
    fieldsets = (
        ('Job Information', {
            'fields': ('job_type', 'status', 'progress')
        }),
        ('Progress Tracking', {
            'fields': ('total_items', 'processed_items')
        }),
        ('Results', {
            'fields': ('result_data_display', 'error_message'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('id', 'created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        })
    )
    
    def items_processed(self, obj):
        if obj.total_items > 0:
            return f"{obj.processed_items}/{obj.total_items}"
        return '-'
    items_processed.short_description = 'Items Processed'
    
    def duration(self, obj):
        if obj.completed_at and obj.created_at:
            duration = obj.completed_at - obj.created_at
            return str(duration).split('.')[0]  # Remove microseconds
        elif obj.status == 'running':
            return 'Running...'
        return '-'
    duration.short_description = 'Duration'
    
    def result_data_display(self, obj):
        if obj.result_data:
            try:
                data = json.loads(obj.result_data)
                return json.dumps(data, indent=2)
            except:
                return obj.result_data
        return '-'
    result_data_display.short_description = 'Result Data'

@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ['filename', 'file_type', 'processed', 'candidates_imported', 'uploaded_at']
    list_filter = ['file_type', 'processed', 'uploaded_at']
    search_fields = ['filename']
    readonly_fields = ['id', 'uploaded_at']
    
    fieldsets = (
        ('File Information', {
            'fields': ('file', 'filename', 'file_type')
        }),
        ('Processing Status', {
            'fields': ('processed', 'candidates_imported')
        }),
        ('System Information', {
            'fields': ('id', 'uploaded_at'),
            'classes': ('collapse',)
        })
    )

# Customize admin site header and title
admin.site.site_header = "Recruitment Dashboard Admin"
admin.site.site_title = "Recruitment Admin"
admin.site.index_title = "Welcome to Recruitment Dashboard Administration"
