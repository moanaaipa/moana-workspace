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

# companies = set()
company_id_to_name = {}
companies = {}
for idx, profile in enumerate(profiles):
    if 'position' not in profile:
        continue
    used_company_names = set()
    for position in profile['position']:
        originalCompanyName = position["companyName"].strip()

        if not originalCompanyName:
            continue

        company_name = str(position["companyId"])
        if not company_name or company_name == "0":
            company_name = originalCompanyName
        else:
            company_id_to_name[company_name] = originalCompanyName
        if company_name not in companies:
            companies[company_name] = 0

        if company_name in used_company_names:
            continue
        used_company_names.add(company_name)
        companies[company_name] += 1

new_companies = {}
for company_name, cnt in companies.items():
    name = company_name
    if name in company_id_to_name:
        name = company_id_to_name[name]
    if name not in new_companies:
        new_companies[name] = cnt
    else:
        new_companies[name] += cnt

companies = new_companies
results = []
for company_name, cnt in companies.items():
    results.append((cnt, company_name))

results = sorted(results, reverse=True)
results = results[:30]
for cnt, name in results:
    print(f"{name}: {cnt}")
