from datetime import datetime, timedelta
import http
import json
import time
from graphs.base import AgentGraph
from models.file import File
from .base_parser import BaseParser
import re
from urllib.parse import quote
from core.config import config
from urllib.parse import urlparse, urlunparse

class LinkedInParser(BaseParser):

    @classmethod
    def check(cls, file: File) -> bool:
        regex = r'^https?://([a-z]{2,3}\.)?linkedin\.com/'
        url = file.webfile_url
        return re.match(regex, url)

    def normalize_linkedin_url(self, url):
        # Parse the URL
        parsed_url = urlparse(url)
        # Ensure the scheme is https and netloc is linkedin.com (without any subdomains like www)
        scheme = "https"
        netloc = "linkedin.com"
        # Remove query parameters and fragments, keep only the path
        path = parsed_url.path
        # Rebuild the normalized URL
        normalized_url = urlunparse((scheme, netloc, path, '', '', ''))
        return normalized_url

    def find_existing_content(self, url):
        cutoff = timedelta(weeks=1)
        file = self.db.query(File).filter(
                File.webfile_url == url,
                File.content != None,
                File.created_at >= datetime.now() - cutoff
            ).first() 
        if file:
            return file.content
        return None

    def run(self, file: File):
        url = file.webfile_url
        url = self.normalize_linkedin_url(url)
        
        file.webfile_url = url
        
        existing_content = self.find_existing_content(url)
        if existing_content:
            file.content = existing_content
            self.db.commit()
            return
            
        class StatusException(Exception):
            pass
    
        sleep_schedule = [61, 30]
        
        is_parsed = False
        for iteration in range(len(sleep_schedule)):
            try:
                encoded_url = quote(url)
                
                conn = http.client.HTTPSConnection("linkedin-api8.p.rapidapi.com")

                headers = {
                    'x-rapidapi-key': config.RAPID_API_KEY,
                    'x-rapidapi-host': "linkedin-api8.p.rapidapi.com"
                }

                conn.request("GET", f"/get-profile-data-by-url?url={encoded_url}", headers=headers)

                res = conn.getresponse()
                data = res.read()
                        
                if res.status != 200:
                    raise StatusException(f"Error occurred while fetching LinkedIn data: {data}")

                decoded_data = json.loads(data.decode("utf-8"))
                
                json_result = json.dumps(decoded_data, ensure_ascii=False)  
                
                print(f"Data for {url}:\n{str(json_result)[:100]}")
                file.content = json_result
                self.db.commit()
                is_parsed = True
                break
            except StatusException as e:
                print(f"Error occurred while fetching LinkedIn data: {e}")
                print(f"Retrying in {sleep_schedule[iteration]} second...")
                time.sleep(sleep_schedule[iteration])
                continue
    
        if not is_parsed:
            file.content = ""
            self.db.commit()