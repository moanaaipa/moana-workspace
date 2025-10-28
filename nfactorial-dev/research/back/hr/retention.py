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
    result = []
    for position in profile['position']:
        company_name = position["companyName"].strip()
        start = position["start"]
        end = position["end"]
        if not company_name:
            continue
        if start["year"] == 0:
            continue
        if end["year"] == 0:
            end = { "year": 2024, "month": 12, "day": 18 }


        company_id = str(position["companyId"])
        if company_id and company_id != "0":
            company_name = comp_map[company_id]

        years = end["year"] - start["year"]
        if years > 0 and end["month"] < start["month"]:
            years -= 1

        result.append((company_name, years))
    return result

profiles = get_profiles()
retention = {}
for idx, profile in enumerate(profiles):
    comps = get_comps(profile)
    for comp, years in comps:
        if comp not in retention:
            retention[comp] = []
        retention[comp].append(years)

def calc_stat(numbers):
    if len(numbers) < 100:
        return 0, "Skipped"
    avg = sum(numbers) / len(numbers)
    return avg, f"Avg {avg:.1f}, Median {statistics.median(numbers)}, Min {min(numbers)}, Max {max(numbers)}"

retention = dict(map(lambda item: (item[0], calc_stat(item[1])), retention.items()))

results = []
for u, val in retention.items():
    results.append((val[0], val[1], u))
results = sorted(results, reverse=True)
results = results[:30]
for avg, text, name in results:
    print(f"{name}: {text}")
