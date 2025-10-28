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


skills = {}
for idx, profile in enumerate(profiles):
    if 'skills' not in profile:
        continue

    for skill in profile['skills']:
        name = skill["name"].strip()
        if name not in skills:
            skills[name] = 0
        skills[name] += 1
        

results = []
for name, cnt in skills.items():
    results.append((cnt, name))

results = sorted(results, reverse=True)
results = results[:30]
for cnt, name in results:
    print(f"{name}: {cnt}")


