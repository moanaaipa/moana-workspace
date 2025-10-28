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

def get_comps(profile):
    if 'position' not in profile:
        return []
    result = []
    for position in profile['position'][::-1]:
        company_name = position["companyName"].strip()
        if not company_name:
            continue

        company_id = str(position["companyId"])
        if not company_id or company_id == "0":
            result.append(company_name)
        else:
            result.append(comp_map[company_id])
    return result

profiles = get_profiles()
comp_comp = {}
for idx, profile in enumerate(profiles):
    comps = get_comps(profile)

    for idx1, comp1 in enumerate(comps):
        for idx2, comp2 in enumerate(comps):
            if idx1 >= idx2 or comp1 == comp2:
                continue
            comp_comp_key = f"{comp1} -> {comp2}"
            if comp_comp_key not in comp_comp:
                comp_comp[comp_comp_key] = 0
            comp_comp[comp_comp_key] += 1

results = []
for u, cnt in comp_comp.items():
    results.append((cnt, u))
results = sorted(results, reverse=True)
results = results[:30]
for cnt, name in results:
    print(f"{name}: {cnt}")
