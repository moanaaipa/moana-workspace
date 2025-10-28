import json
from models.file import File
from .base_parser import BaseParser
from core.config import config
import requests
import re

class WebParser(BaseParser):

    
    def get_webfile_details(self, response: dict) -> tuple:
        """Extract webfile details from a response."""    
        title = response.get("data", {}).get("title")
        description = response.get("data", {}).get("description")
        content = response.get("data", {}).get("content", "")
        links_dict = response.get("data", {}).get("links", {})

        return title, description, content, links_dict
    
    def run(self, file: File):
        headers = {
            "Accept": "application/json",
            "X-With-Links-Summary": "true",
            "X-Return-Format": "markdown",
            "Authorization": f"Bearer {config.JINA_API_KEY}",
        }

        try:
            combined_url = f"https://r.jina.ai/{file.webfile_url}"
            response = requests.get(combined_url, headers=headers)
            response.raise_for_status()
            data = response.json()  
                      
            title, description, content, links_dict = self.get_webfile_details(data)

            if content.strip():
                file.file_name = title
                file.content = content
                self.db.commit()
            else:
                print(f"Content for URL {file.webfile_url} is empty. Skipping.")
                return []

            immediate_links = []

            for link_name, link_url in links_dict.items():
                if link_url and re.match(r"^https?://", link_url):
                    immediate_links.append(link_url)

            return immediate_links
        except requests.RequestException as e:
            self.log(f"Error fetching webfile details: {e}")
            file.content = ""
            self.db.commit()
            return []

