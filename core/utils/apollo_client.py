import os
import requests
import time

class ApolloClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.apollo.io/v1"
        self.headers = {
            'Cache-Control': 'no-cache',
            'Content-Type': 'application/json',
            'X-Api-Key': self.api_key
        }
    
    def search_people(self, query_params):
        """Search for people using Apollo API"""
        url = f"{self.base_url}/mixed_people/search"
        
        # Default search parameters for UAE candidates
        default_params = {
            "page": 1,
            "per_page": 25,
            "person_locations": ["United Arab Emirates"],
            "person_seniorities": ["senior", "manager", "director"],
            "organization_num_employees_ranges": ["1,10", "11,20", "21,50", "51,100", "101,200", "201,500", "501,1000", "1001,5000", "5001,10000", "10000+"]
        }
        
        # Merge with custom parameters
        params = {**default_params, **query_params}
        
        try:
            response = requests.post(url, json=params, headers=self.headers)
            response.raise_for_status()
            
            data = response.json()
            return data.get('people', [])
            
        except requests.exceptions.RequestException as e:
            print(f"Apollo API request failed: {e}")
            return []
        except Exception as e:
            print(f"Apollo API error: {e}")
            return []
    
    def get_person_details(self, person_id):
        """Get detailed information about a specific person"""
        url = f"{self.base_url}/people/{person_id}"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            return response.json().get('person', {})
            
        except requests.exceptions.RequestException as e:
            print(f"Failed to get person details: {e}")
            return {}
    
    def search_candidates_by_criteria(self, job_title=None, company_size=None, industry=None):
        """Search for candidates based on job criteria"""
        query_params = {}
        
        if job_title:
            query_params["person_titles"] = [job_title]
        
        if company_size:
            query_params["organization_num_employees_ranges"] = [company_size]
        
        if industry:
            query_params["organization_industry_tag_ids"] = [industry]
        
        candidates = []
        page = 1
        
        while len(candidates) < 100:  # Limit to 100 candidates
            query_params["page"] = page
            
            people = self.search_people(query_params)
            if not people:
                break
            
            for person in people:
                candidate_data = self._extract_candidate_data(person)
                if candidate_data:
                    candidates.append(candidate_data)
            
            page += 1
            time.sleep(1)  # Rate limiting
        
        return candidates
    
    def _extract_candidate_data(self, person_data):
        """Extract candidate information from Apollo person data"""
        try:
            candidate = {
                'name': f"{person_data.get('first_name', '')} {person_data.get('last_name', '')}".strip(),
                'email': person_data.get('email'),
                'linkedin': person_data.get('linkedin_url'),
                'profession': person_data.get('title'),
                'location': self._extract_location(person_data),
                'phone': self._extract_phone(person_data),
                'source': 'apollo'
            }
            
            # Extract company information
            organization = person_data.get('organization', {})
            if organization:
                candidate['current_company'] = organization.get('name')
                candidate['company_industry'] = organization.get('industry')
                candidate['company_size'] = organization.get('estimated_num_employees')
            
            # Only return if we have essential information
            if candidate['name'] and (candidate['email'] or candidate['linkedin']):
                return candidate
            
        except Exception as e:
            print(f"Error extracting candidate data: {e}")
        
        return None
    
    def _extract_location(self, person_data):
        """Extract location information"""
        location_parts = []
        
        if person_data.get('city'):
            location_parts.append(person_data['city'])
        
        if person_data.get('state'):
            location_parts.append(person_data['state'])
        
        if person_data.get('country'):
            location_parts.append(person_data['country'])
        
        return ", ".join(location_parts) if location_parts else None
    
    def _extract_phone(self, person_data):
        """Extract phone information"""
        phone_numbers = person_data.get('phone_numbers', [])
        if phone_numbers and isinstance(phone_numbers, list):
            return phone_numbers[0].get('raw_number')
        
        return None
