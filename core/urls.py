from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload_file, name='upload'),
    path('processing/', views.processing_status, name='processing'),
    path('api/start-job/', views.start_processing_job, name='start_job'),
    path('api/job-status/<uuid:job_id>/', views.job_status, name='job_status'),
    path('api/candidate/<uuid:candidate_id>/', views.candidate_detail, name='candidate_detail'),
    path('scrape-betterteam/', views.scrape_betterteam, name='scrape_betterteam'),
    path('apollo-extract/', views.apollo_extract, name='apollo_extract'),
    path('download-resumes/', views.download_resumes, name='download_resumes'),
    path('grade-resumes/', views.grade_resumes, name='grade_resumes'),
    path('extract-fields/', views.extract_fields, name='extract_fields'),
    path('run-all/', views.run_all_processes, name='run_all'),
]
