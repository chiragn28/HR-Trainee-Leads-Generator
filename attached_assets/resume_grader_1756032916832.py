import os
import shutil
from openai import OpenAI
from PyPDF2 import PdfReader
from docx import Document

# ==== CONFIG ====
client = OpenAI(api_key="")  # Or just `client = OpenAI()` if using env var OPENAI_API_KEY
resumes_folder = 'resumes'
output_folder = 'top_20_percent'
score_threshold = 80
# ===============

os.makedirs(output_folder, exist_ok=True)

def extract_text_from_pdf(file_path):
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

def extract_text_from_docx(file_path):
    text = ''
    try:
        doc = Document(file_path)
        for para in doc.paragraphs:
            text += para.text + '\n'
    except Exception as e:
        print(f"Failed to extract DOCX text from {file_path}: {e}")
    return text

def extract_text(file_path):
    if file_path.lower().endswith('.pdf'):
        return extract_text_from_pdf(file_path)
    elif file_path.lower().endswith('.docx'):
        return extract_text_from_docx(file_path)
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

def grade_resume_with_openai(text):
    prompt = (
        "You are an expert resume ATS screening system. "
        "Provide a score from 0 to 100 for the following resume text, "
        "considering keyword usage, formatting simplicity, and ATS compatibility. "
        "Return only the numeric score. It should be based on candidate who are in the UAE currently employed with a minimum of 5 years of experience and the highest qualification is BBA\n\n"
        f"Resume Text:\n{text}\n\nScore:"
    )

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an ATS resume scoring system."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=10,
            temperature=0
        )

        output = response.choices[0].message.content.strip()
        score = int(''.join(filter(str.isdigit, output)))
        return score
    except Exception as e:
        print(f"OpenAI API error: {e}")
        return None

def main():
    for filename in os.listdir(resumes_folder):
        if filename.lower().endswith(('.pdf', '.docx', '.txt')):
            filepath = os.path.join(resumes_folder, filename)
            print(f"Processing resume: {filename}")
            text = extract_text(filepath)
            if not text.strip():
                print(f"No text extracted from {filename}, skipping.")
                continue

            score = grade_resume_with_openai(text)
            if score is not None:
                print(f"Score for {filename}: {score}")
                if score > score_threshold:
                    shutil.copy(filepath, os.path.join(output_folder, filename))
                    print(f"Copied {filename} to {output_folder} (score: {score})")
            else:
                print(f"Failed to get score for {filename}")

    print("Grading complete.")

if __name__ == '__main__':
    main()
