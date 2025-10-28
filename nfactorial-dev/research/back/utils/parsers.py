import base64
from collections import deque
import csv
from io import BytesIO
from typing import Dict
import uuid
import pdfplumber
import pandas as pd
import json
import requests
import re
import http.client
import json
from urllib.parse import quote
import time
from sqlalchemy import func, select, update

import requests

from core.config import config
from models import Agent, File, FileType
from models.agent import Status

MAX_PROGRESS = 70.0 # Maximum progress value for an agent

SUPPORTED_CONTENT_TYPES = ['text/plain', 'application/json', 'application/pdf', 'text/csv', 'application/csv', 'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']

def txt_parse(file_stream: BytesIO) -> str:
    """Synchronously parse a text file and return its content."""
    return file_stream.read().decode("utf-8")

def json_parse(file_stream: BytesIO) -> str:
    """Synchronously parse a JSON file and return its content."""
    return file_stream.read().decode("utf-8")

def pdf_parse(file_stream: BytesIO) -> str:
    """Synchronously parse a PDF file and return its content."""
    text = ""
    with pdfplumber.open(file_stream) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text
            else:
                pil_image = page.to_image(resolution=300).original
                base64_image = encode_image(pil_image)
                try:
                    image_content = process_image_with_openai(base64_image)
                    text += image_content
                except Exception as e:
                    text += "[Image]"
                    print(e)
    text = text.replace('\x00', '')
    return text

def parse_linkedin_data(url: str):
    
    class StatusException(Exception):
        pass
    
    sleep_schedule = [61, 30]
    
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
            return json_result
        except StatusException as e:
            print(f"Error occurred while fetching LinkedIn data: {e}")
            print(f"Retrying in {sleep_schedule[iteration]} second...")
            time.sleep(sleep_schedule[iteration])
            continue

    
def encode_image(img) -> str:
    """Encode the image in base64 format."""
    buffered = BytesIO()
    img.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode("utf-8")

def process_image_with_openai(base64_image: str) -> str:
    """Send the base64-encoded image to OpenAI API for processing."""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {config.OPENAI_API_KEY}"
    }
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a highly capable document parser specialized in extracting text from images. "
                    "Your task is to extract and summarize all text in the image. Include all relevant information "
                    "you can recognize, such as titles, labels, or captions."
                )
            },
            {
                "role": "user",
                "content": {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{base64_image}"
                    }
                }
            }
        ],
        "max_tokens": 1000
    }

    response = requests.post(
        "https://api.openai.com/v1/chat/completions", 
        headers=headers, 
        json=payload
    )
    
    response_data = response.json()
    if "choices" in response_data:
        return response_data["choices"][0]["message"]["content"]
    else:
        raise Exception("Image processing failed or no readable text found")

def convert_csv_to_json(file_stream: BytesIO) -> str:
    """Convert CSV file stream to JSON format."""
    csv_content = file_stream.read().decode('utf-8-sig')
    csv_reader = csv.DictReader(csv_content.splitlines())
    data = [row for row in csv_reader]
    
    json_content = json.dumps(data, indent=4, ensure_ascii=False)
    return json_content

def convert_excel_to_json(file_stream: BytesIO) -> str:
    """Convert Excel file stream to JSON format."""
    df_dict = pd.read_excel(file_stream, sheet_name=None)
    json_content = {
        sheet_name: df.to_dict(orient='records')
        for sheet_name, df in df_dict.items()
    }
    json_string = json.dumps(json_content, indent=4, ensure_ascii=False)
    
    return json_string

def parse_and_store_webfile(parent_webfile: File, db):
    """Parse and store webfile content and its links, updating progress dynamically."""
    headers = {
        'Accept': 'application/json',
        "X-With-Links-Summary": "true",
        "X-Return-Format": "markdown",
        'Authorization': f'Bearer {config.JINA_API_KEY}'
    }

    try:
        combined_url = f'https://r.jina.ai/{parent_webfile.webfile_url}'
        response = requests.get(combined_url, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        title, description, content, links_dict = get_webfile_details(data)
        if content.strip():
            parent_webfile.content = content
            parent_webfile.content_summary = description or title or ""
            db.commit()
        else:
            print(f"Content for URL {parent_webfile.webfile_url} is empty. Skipping.")
            return []
        
        immediate_links = []

        for link_name, link_url in links_dict.items():
            if link_url and re.match(r'^https?://', link_url):
                immediate_links.append(link_url)
        
        return immediate_links
    except requests.RequestException as e:
        print(f"Error occurred while fetching URL {parent_webfile.webfile_url}: {e}")
        return []
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON response for URL {parent_webfile.webfile_url}: {e}")
        return []
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return []

def get_webfile_details(response: dict) -> tuple:
    """Extract webfile details from a response."""    
    title = response.get("data", {}).get("title")
    description = response.get("data", {}).get("description")
    content = response.get("data", {}).get("content", "")
    links_dict = response.get("data", {}).get("links", {})

    return title, description, content, links_dict

def get_content_type(url: str) -> str:
    """Returns the content type of a URL."""
    try:
        response = requests.head(url, timeout=5)
        response.raise_for_status
        return response.headers.get('Content-Type', '')
    except requests.RequestException as e:
        print(f"Error fetching content type for {url}: {e}")
        return ''

def parse_direct_content(url: str, content_type: str) -> str:
    """Parse content directly based on content type."""
    response = requests.get(url)
    file_stream = BytesIO(response.content)

    if 'text/plain' in content_type:
        return txt_parse(file_stream)
    elif 'application/json' in content_type:
        return json_parse(file_stream)
    elif 'application/pdf' in content_type:
        return pdf_parse(file_stream)
    elif 'text/csv' in content_type or 'application/csv' in content_type:
        return convert_csv_to_json(file_stream)
    elif 'application/vnd.ms-excel' in content_type or 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' in content_type:
        return convert_excel_to_json(file_stream)
    else:
        return '[Unsupported content type]'
    
def update_agent_status(db, agent_id, status: str):
    """Update the agent's status."""
    db.execute(
        update(Agent)
        .where(Agent.id == agent_id)
        .values(status=status)
    )
    db.commit()
    print(f"Status updated for agent {agent_id}: set to '{status}'")
    
def update_progress(db, agent_id, increment):
    """Update agent's progress, ensuring it doesn't exceed 70%."""
    result = db.execute(
        update(Agent)
        .where(Agent.id == agent_id)
        .values(
            progress=func.least(
                func.coalesce(Agent.progress, 0) + increment, MAX_PROGRESS
            )
        )
    )
    db.commit()    
    # Fetch the updated progress to print it
    agent = db.scalar(select(Agent).where(Agent.id == agent_id))
    fixed_progress = round(agent.progress, 2)
    print(f"Agent progress after update: {fixed_progress}%")
    
def recalculate_progress(db, agent_id):
    """Recalculate the progress based on processed files and updated total files."""
    # Fetch the current total_files and processed files
    agent = db.query(Agent).filter_by(id=agent_id).first()
    if not agent:
        return

    # Calculate processed files
    processed_files = db.query(func.count()).filter(
        ((File.agent_id == agent_id) & (File.content.isnot(None)))
    ).scalar()

    # Recalculate progress
    if agent.total_files_count > 0:
        new_progress = (processed_files / agent.total_files_count) * MAX_PROGRESS
        db.execute(
            update(Agent)
            .where(Agent.id == agent_id)
            .values(progress=func.least(new_progress, MAX_PROGRESS))
        )
        db.commit()
        print(f"Progress recalculated for agent {agent_id}: {new_progress}%")