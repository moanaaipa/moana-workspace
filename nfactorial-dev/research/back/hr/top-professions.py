import json
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
import os
from pydantic import BaseModel, Field
from typing import List
from copy import deepcopy

load_dotenv()

def get_profiles():
    with open('all.json', 'r') as file:
        files = json.load(file)


    profiles = []
    for file in files:
        if not file['content']:
            continue
        try:
            profiles.append(json.loads(file['content']))
        except Exception as e:
            print(f"Skipping {file['webfile_url']}")
    return profiles


profiles = get_profiles()


professions = {
    "front": 0,
    "back": 0,
    "ios": 0,
    "android": 0,
    "mobile": 0,
    "full": 0,
    "data_scientist": 0,
    "data_analyst": 0,
    "data_engineer": 0,
    "software_engineer": 0,
    "software_developer": 0,
    "other": 0,
}
for idx, profile in enumerate(profiles):
    if 'position' not in profile:
        continue

    did_find_global = False
    for position in profile['position']:
        # text = position["title"] + " " + position["description"]
        text = position["title"]
        text = text.lower()
        did_find = False

        if "front" in text:
            professions["front"] += 1
            did_find = True

        if "back" in text:
            professions["back"] += 1
            did_find = True

        if "ios" in text:
            professions["ios"] += 1
            did_find = True

        if "android" in text:
            professions["android"] += 1
            did_find = True

        if "mobile" in text:
            professions["mobile"] += 1
            did_find = True

        if "full" in text:
            professions["full"] += 1
            did_find = True

        if "data" in text:
            if "scientist" in text:
                professions["data_scientist"] += 1
                did_find = True
            if "analyst" in text:
                professions["data_analyst"] += 1
                did_find = True
            if "engineer" in text:
                professions["data_engineer"] += 1
                did_find = True
        
        if "software" in text:
            if "developer" in text:
                professions["software_developer"] += 1
                did_find = True
            if "engineer" in text:
                professions["software_engineer"] += 1
                did_find = True

        if did_find:
            did_find_global = True
    
    if not did_find_global:
        professions["other"] += 1

results = []
for name, cnt in professions.items():
    results.append((cnt, name))

results = sorted(results, reverse=True)
for cnt, name in results:
    print(f"{name}: {cnt}")


