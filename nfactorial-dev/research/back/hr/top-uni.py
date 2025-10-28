import json
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
import os
from pydantic import BaseModel, Field
from typing import List
from copy import deepcopy

load_dotenv()

with open('all.json', 'r') as file:
    files = json.load(file)

# from unis import unis_map

# results = []
# for u, names in unis_map.items():
#     results.append((len(names), u))
# results = sorted(results, reverse=True)
# results = results[:30]
# for cnt, name in results:
#     print(f"{name}: {cnt}")

# from unis import unis

# new_unis = {}
# for u, names in unis.items():
#     new_u = u.strip()
#     if new_u not in new_unis:
#         new_unis[new_u] = []
#     for name in names:
#         new_unis[new_u].append(name.strip())
# print(new_unis)
# exit()

from unis import unis

uni_name_to_normal = {}
for u, names in unis.items():
    for name in names:
        uni_name_to_normal[name] = u

def normalize_uni(name):
    name = name.strip()
    if name in unis:
        return name
    if name in uni_name_to_normal:
        return uni_name_to_normal[name]
    return None
        

profiles = []
for file in files:
    if not file['content']:
        continue
    try:
        profiles.append(json.loads(file['content']))
    except Exception as e:
        print(f"Skipping {file['webfile_url']}")


result = {}
for idx, profile in enumerate(profiles):
    if 'educations' not in profile:
        continue
    for education in profile['educations']:        
        schoolName = education['schoolName']
        schoolName = normalize_uni(schoolName)
        if schoolName is not None:
            if schoolName not in result:
                result[schoolName] = 0
            result[schoolName] += 1


results = []
for u, cnt in result.items():
    results.append((cnt, u))
results = sorted(results, reverse=True)
results = results[:30]
for cnt, name in results:
    print(f"{name}: {cnt}")

# school_names = {
#     'Kazakh-British Technical University': []
# }
# not_found_schools = set()
# for idx, profile in enumerate(profiles):
#     if 'educations' not in profile:
#         continue
#     for education in profile['educations']:        
#         new_name = education['schoolName']

#         normalized_name = normalize_uni(new_name)
#         if normalized_name is not None:
#             if normalized_name not in school_names:
#                 school_names[normalized_name] = []
#             school_names[normalized_name].append(new_name)
#             continue

#         not_found_schools.add(new_name)


# model = AzureChatOpenAI(
#     azure_deployment="gpt-4o",
#     api_version="2023-08-01-preview",
#     temperature=0.2,
# )
# class Response(BaseModel):
#     class Name(BaseModel):
#         new: str = Field(..., description="New name")
#         existing: str = Field(..., description="Existing name or the name from your previous answers. If not found, put the new name.")
#     results: List[Name] = Field(..., description="Result of mapping for each new name")
# model = model.with_structured_output(Response)

# def find_missing_schools(missing_schools):
#     prompt = f"""
# You are given two lists of university names: existing names and new names.
# For each new name find the name from existing names or your previous answers which represents the same university name.

# If you didn't find anything in existing names and in your previous responses, return the new name.

# For example:
# input:
# <new-names>['KBTU', 'IITU', 'International Information Technologies University']</new-names>
# <existing-names>['Kazakh-British Technical University']</existing-names>
# output:
# new: KBTU
# existing: Kazakh-British Technical University
# new: IITU
# existing: IITU
# new: International Information Technologies University
# existing: IITU

# Now here is the input data:
# <new-names>{list(missing_schools)}</new-names>
# <existing-names>{list(school_names.keys())}</existing-names>
# """

#     response: Response = model.invoke([HumanMessage(prompt)])

#     for result in response.results:
#         if result.existing in school_names:
#             school_names[result.existing].append(result.new)
#         else:
#             school_names[result.existing] = [result.new]


# chunk_size = 500
# not_found_schools = list(not_found_schools)
# query_chunks = [
#     not_found_schools[i : i + chunk_size] for i in range(0, len(not_found_schools), chunk_size)
# ]

# for idx, query_chunk in enumerate(query_chunks):
#     find_missing_schools(query_chunk)
#     print(school_names)
#     print("*" * 100)
#     print(f"{idx + 1}/{len(query_chunks)}")
#     print("*" * 100)

# print(school_names)