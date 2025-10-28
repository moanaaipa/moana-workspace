import json
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
import os
from pydantic import BaseModel, Field
from typing import List
from copy import deepcopy
from maps import uni_map, comp_map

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

skipped_uni_cnt = 0

def get_comps(profile):
    if 'position' not in profile:
        return []
    result = set()
    for position in profile['position']:
        company_name = position["companyName"].strip()
        if not company_name:
            continue

        company_id = str(position["companyId"])
        if not company_id or company_id == "0":
            result.add(company_name)
        else:
            result.add(comp_map[company_id])
    return list(result)

def get_unis(profile):
    global skipped_uni_cnt
    if 'educations' not in profile:
        return []
    result = set()
    for education in profile['educations']:        
        school_name = education['schoolName'].strip()
        if school_name in uni_map:
            result.add(uni_map[school_name])
        else:
            skipped_uni_cnt += 1
    return list(result)

profiles = get_profiles()
uni_comp = {}
for idx, profile in enumerate(profiles):
    comps = get_comps(profile)
    unis = get_unis(profile)

    for uni in unis:
        for comp in comps:
            uni_comp_key = f"{uni} && {comp}"
            if uni_comp_key not in uni_comp:
                uni_comp[uni_comp_key] = 0
            uni_comp[uni_comp_key] += 1

results = []
for u, cnt in uni_comp.items():
    results.append((cnt, u))
results = sorted(results, reverse=True)
results = results[:30]
for cnt, name in results:
    print(f"{name}: {cnt}")

print(f"Skipped uni: {skipped_uni_cnt}")
