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


experience = {
    "0": 0,
    "1-5": 0,
    "6-10": 0,
    "11-15": 0,
    "16-20": 0,
    "21-25": 0,
    "26-30": 0,
    "31-35": 0,
    "36-40": 0,
    "41-45": 0,
}


def compare_dates(date1, date2):
    if date1["year"] < date2["year"]:
        return -1
    elif date1["year"] > date2["year"]:
        return 1
    else:
        if date1["month"] < date2["month"]:
            return -1
        elif date1["month"] > date2["month"]:
            return 1
        else:
            if date1["day"] < date2["day"]:
                return -1
            elif date1["day"] > date2["day"]:
                return 1
            else:
                return 0

for idx, profile in enumerate(profiles):
    if 'position' not in profile:
        continue

    min_start = None
    max_end = None
    for position in profile['position']:
        start = position["start"]
        end = position["end"]
        if start["year"] == 0:
            continue
        if end["year"] == 0:
            end = { "year": 2024, "month": 12, "day": 18 }

        if min_start is None or compare_dates(min_start, start) == 1:
            min_start = start

        if max_end is None or compare_dates(max_end, end) == -1:
            max_end = end

    if min_start is None or max_end is None:
        continue

    years = max_end["year"] - min_start["year"]

    if years > 0 and max_end["month"] < min_start["month"]:
        years -= 1

    if years < 1:
        experience["0"] += 1
        continue
    
    while years % 5 != 0:
        years += 1

    if years > 100:
        print(profile)
        break
    experience_key = f"{years-4}-{years}"
    experience[experience_key] += 1

for name, cnt in experience.items():
    print(f"{name}: {cnt}")


