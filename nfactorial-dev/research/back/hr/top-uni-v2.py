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

school_id_to_name = {}
schools = {}
for idx, profile in enumerate(profiles):
    if 'educations' not in profile:
        continue
    for education in profile['educations']:
        original_school_name = education["schoolName"].strip()

        if not original_school_name:
            continue

        school_name = str(education["schoolId"])
        if not school_name or school_name == "0":
            school_name = original_school_name
        else:
            school_id_to_name[school_name] = original_school_name
        if school_name not in schools:
            schools[school_name] = 0
        schools[school_name] += 1

new_schools = {}
for school_name, cnt in schools.items():
    name = school_name
    if name in school_id_to_name:
        name = school_id_to_name[name]
    if name not in new_schools:
        new_schools[name] = cnt
    else:
        new_schools[name] += cnt

schools = new_schools
results = []
for school_name, cnt in schools.items():
    results.append((cnt, school_name))

results = sorted(results, reverse=True)
results = results[:30]
for cnt, name in results:
    print(f"{name}: {cnt}")
