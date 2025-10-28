import json
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
import os
from pydantic import BaseModel, Field
from typing import List
from copy import deepcopy
from maps import uni_map, comp_map
import statistics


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

def get_comps(profile):
    if 'position' not in profile:
        return []
    result = set()
    used_comps = set()
    for position in profile['position']:
        company_name = position["companyName"].strip()  
        if not company_name:
            continue
        company_id = str(position["companyId"])
        if company_id and company_id != "0":
            company_name = comp_map[company_id]

        if company_name in used_comps:
            result.add(company_name)
        used_comps.add(company_name)
    return list(result)

profiles = get_profiles()
boomerangs = {}
for idx, profile in enumerate(profiles):
    comps = get_comps(profile)
    for comp in comps:
        if comp not in boomerangs:
            boomerangs[comp] = 0
        boomerangs[comp] += 1


results = []
for u, cnt in boomerangs.items():
    results.append((cnt, u))
results = sorted(results, reverse=True)
results = results[:30]
for cnt, name in results:
    print(f"{name}: {cnt}")
