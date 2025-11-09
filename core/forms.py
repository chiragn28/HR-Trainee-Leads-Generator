from django import forms
from .models import UploadedFile

class CSVUploadForm(forms.ModelForm):
    class Meta:
        model = UploadedFile
        fields = ['file']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv',
                'id': 'csv-file'
            })
        }
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            if not file.name.endswith('.csv'):
                raise forms.ValidationError('Please upload a CSV file.')
            if file.size > 10 * 1024 * 1024:  # 10MB limit
                raise forms.ValidationError('File size must be under 10MB.')
        return file

class ProcessingJobForm(forms.Form):
    JOB_CHOICES = [
        ('scrape_betterteam', 'Scrape BetterTeam Candidates'),
        ('apollo_extract', 'Extract Data from Apollo API'),
        ('download_resumes', 'Download Resumes from URLs'),
        ('grade_resumes', 'Grade Resumes using OpenAI'),
        ('extract_fields', 'Extract Structured Data from Resumes'),
        ('run_all', 'Run All Processes Automatically'),
    ]
    
    job_type = forms.ChoiceField(
        choices=JOB_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
