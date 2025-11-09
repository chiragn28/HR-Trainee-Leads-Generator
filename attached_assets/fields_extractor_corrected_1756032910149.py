import os
import re
import json
import pandas as pd
import phonenumbers
from openai import OpenAI
from PyPDF2 import PdfReader
from docx import Document

# ================== CONFIG ==================
api_key = os.getenv("OPENAI_API_KEY", "")
client = OpenAI(api_key=api_key)

resumes_folder = "top_20_percent"
output_file = "shortlisted_resume_data.csv"

# You can expand this map for better location detection
country_region_map = {
    "United Arab Emirates": "AE",
    "UAE": "AE",
    "India": "IN",
    "Pakistan": "PK",
    "Jordan": "JO",
    "Sri Lanka": "LK",
    "Palestine": "PS",
    "Bangladesh": "BD",
    "United States": "US",
    "United Kingdom": "GB",
}
# =============================================

def extract_text_from_pdf(file_path):
    """Extracts text from PDF file."""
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
    """Extracts text from DOCX file."""
    text = ''
    try:
        doc = Document(file_path)
        for para in doc.paragraphs:
            text += para.text + '\n'
    except Exception as e:
        print(f"Failed to extract DOCX text from {file_path}: {e}")
    return text


def extract_text(file_path):
    """Decides how to extract text based on file extension."""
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


def normalize_phone_numbers(phone_data, location=None):
    """
    Takes phone number(s) in various formats and normalizes them to E.164 format.
    location can help if no country code is given.
    """
    if not phone_data:
        return None

    if isinstance(phone_data, list):
        phone_list = phone_data
    else:
        phone_list = re.split(r"[,\|/;]", str(phone_data))

    region = None
    if location and isinstance(location, str):
        loc_clean = location.strip()
        region = country_region_map.get(loc_clean)

    cleaned_numbers = []
    for number in phone_list:
        number = number.strip()
        if not number:
            continue
        try:
            parsed = None
            if region:
                parsed = phonenumbers.parse(number, region)
            else:
                # Try parsing with no region (must have +)
                parsed = phonenumbers.parse(number, None)

            if phonenumbers.is_valid_number(parsed):
                cleaned_numbers.append(phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164))
        except Exception:
            continue

    return ", ".join(sorted(set(cleaned_numbers))) if cleaned_numbers else None


def extract_resume_info(text):
    """Uses GPT model to extract structured resume data from text."""
    prompt = f"""
    You are an expert resume parser. Extract the following fields from the resume text below.
    If any field is missing, return it as null.

    Fields:
    - name
    - gender(if not mentioned guess the gender)
    - age
    - location
    - nationality
    - phone number
    - email address
    - linkedin
    - profession
    - industries_worked_in (list)
    - companies_worked_in (list)
    - total_experience_years (calculated from years worked in different companies)
    - total number of companies worked in
    - highest_education
    - skills (list)
    - languages (list)
    - designation

    Return the result as strict JSON.

    Resume Text:
    {text}
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a precise JSON resume information extractor."},
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )

        content = response.choices[0].message.content.strip()

        # Extract JSON from model output
        match = re.search(r"\{.*\}", content, re.S)
        if match:
            try:
                data = json.loads(match.group(0))
                # Normalize phone number if present
                location = data.get("location")
                phone_raw = data.get("phone number")
                data["phone number"] = normalize_phone_numbers(phone_raw, location)
                return data
            except json.JSONDecodeError as e:
                print(f"JSON decoding failed: {e}")
                print("Raw content received:", content)
                return {}
        else:
            print("No valid JSON detected in response.")
            return {}

    except Exception as e:
        print(f"OpenAI API error: {e}")
        return {}


def main():
    data = []

    for filename in os.listdir(resumes_folder):
        if filename.lower().endswith(('.pdf', '.docx', '.txt')):
            filepath = os.path.join(resumes_folder, filename)
            print(f"Extracting info from: {filename}")

            text = extract_text(filepath)
            if not text.strip():
                print(f"No text extracted from {filename}, skipping.")
                continue

            info = extract_resume_info(text)
            info["filename"] = filename
            data.append(info)

    # Convert to DataFrame
    df = pd.DataFrame(data)

    # Save to CSV
    df.to_csv(output_file, index=False, encoding="utf-8-sig")
    print(f"✅ Extraction complete. Data saved to {output_file}")


if __name__ == '__main__':
    main()