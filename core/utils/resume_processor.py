import os
import requests
from urllib.parse import urlparse, unquote
from PyPDF2 import PdfReader
from docx import Document
from django.conf import settings
from django.core.files.base import ContentFile

class ResumeProcessor:
    def __init__(self):
        self.resumes_folder = os.path.join(settings.MEDIA_ROOT, 'resumes')
        os.makedirs(self.resumes_folder, exist_ok=True)
    
    def download_resume(self, url, candidate_name):
        """Download resume from URL and save to media folder"""
        try:
            print(f"Downloading resume from {url}...")
            response = requests.get(url, timeout=20)
            response.raise_for_status()
            
            # Generate filename
            parsed_url = urlparse(url)
            original_filename = os.path.basename(parsed_url.path)
            if not original_filename:
                original_filename = "resume.pdf"
            
            # Clean candidate name for filename
            clean_name = "".join(c for c in candidate_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
            clean_name = clean_name.replace(' ', '_')
            
            filename = f"{clean_name}_{original_filename}"
            file_path = os.path.join(self.resumes_folder, filename)
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(response.content)
            
            print(f"Saved resume to {file_path}")
            return f"resumes/{filename}"
            
        except Exception as e:
            print(f"Failed to download resume from {url}: {e}")
            return None
    
    def extract_text_from_pdf(self, file_path):
        """Extract text from PDF file"""
        text = ''
        try:
            reader = PdfReader(file_path)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + '\n'
        except Exception as e:
            print(f"Failed to extract PDF text from {file_path}: {e}")
        return text

    def extract_text_from_docx(self, file_path):
        """Extract text from DOCX file"""
        text = ''
        try:
            doc = Document(file_path)
            for para in doc.paragraphs:
                text += para.text + '\n'
        except Exception as e:
            print(f"Failed to extract DOCX text from {file_path}: {e}")
        return text

    def extract_text(self, file_path):
        """Extract text from various file formats"""
        if file_path.lower().endswith('.pdf'):
            return self.extract_text_from_pdf(file_path)
        elif file_path.lower().endswith('.docx'):
            return self.extract_text_from_docx(file_path)
        elif file_path.lower().endswith('.txt'):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except Exception as e:
                print(f"Failed to read text file {file_path}: {e}")
                return ''
        else:
            print(f"Unsupported file format: {file_path}")
            return ''
