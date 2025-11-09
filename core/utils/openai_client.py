import os
import re
import json
import phonenumbers
from openai import OpenAI

class OpenAIClient:
    def __init__(self, api_key=None):
        self.client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        
        # Country region mapping for phone number normalization
        self.country_region_map = {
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
    
    def normalize_phone_numbers(self, phone_data, location=None):
        """Normalize phone numbers to E.164 format"""
        if not phone_data:
            return None

        if isinstance(phone_data, list):
            phone_list = phone_data
        else:
            phone_list = re.split(r"[,\|/;]", str(phone_data))

        region = None
        if location and isinstance(location, str):
            loc_clean = location.strip()
            region = self.country_region_map.get(loc_clean)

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
    
    def grade_resume(self, text):
        """Grade resume text using OpenAI"""
        prompt = (
            "You are an expert resume ATS screening system. "
            "Provide a score from 0 to 100 for the following resume text, "
            "considering keyword usage, formatting simplicity, and ATS compatibility. "
            "Return only the numeric score. It should be based on candidate who are in the UAE currently employed with a minimum of 5 years of experience and the highest qualification is BBA\n\n"
            f"Resume Text:\n{text}\n\nScore:"
        )

        try:
            # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
            # do not change this unless explicitly requested by the user
            response = self.client.chat.completions.create(
                model="gpt-4o",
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
    
    def extract_resume_info(self, text):
        """Extract structured resume data from text"""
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
            # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
            # do not change this unless explicitly requested by the user
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a precise JSON resume information extractor."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0,
                response_format={"type": "json_object"}
            )

            content = response.choices[0].message.content.strip()

            # Extract JSON from model output
            try:
                data = json.loads(content)
                # Normalize phone number if present
                location = data.get("location")
                phone_raw = data.get("phone number")
                data["phone number"] = self.normalize_phone_numbers(phone_raw, location)
                return data
            except json.JSONDecodeError as e:
                print(f"JSON decoding failed: {e}")
                print("Raw content received:", content)
                return {}

        except Exception as e:
            print(f"OpenAI API error: {e}")
            return {}
