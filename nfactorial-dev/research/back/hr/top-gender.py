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


names = set()
for idx, profile in enumerate(profiles):
    if 'firstName' not in profile:
        continue
    names.add(profile['firstName'].strip())

names = list(names)

model = AzureChatOpenAI(
    azure_deployment="gpt-4o",
    api_version="2023-08-01-preview",
    temperature=0.2,
)
class Response(BaseModel):
    class Name(BaseModel):
        name: str = Field(..., description="name of the person")
        gender: str = Field(..., description="male or female")
    results: List[Name] = Field(..., description="List of names")
model = model.with_structured_output(Response)


name_map = {}
def fill_name_map(nms):
    prompt = f"""
    You are given a list of people's names. Your objective is to determine whether a name belongs to male or female person.

    For example:
    input:
    <names>['Arman', 'Aigul']</names>
    output:
    0:
        name: Arman
        gender: male
    1:
        name: Aigul
        gender: female

    Now here is the input data:
    <names>{nms}</names>
    """

    response: Response = model.invoke([HumanMessage(prompt)])
    for result in response.results:
        name_map[result.name] = result.gender

chunk_size = 1000
query_chunks = [
    names[i : i + chunk_size] for i in range(0, len(names), chunk_size)
]
for chunk in query_chunks:
    fill_name_map(chunk)

genders = {
    "male": 0,
    "female": 0,
}
skip_cnt = 0
for idx, profile in enumerate(profiles):
    if 'firstName' not in profile:
        continue
    name = profile['firstName'].strip()
    if name in name_map and name_map[name] in genders:
        genders[name_map[name]] += 1
    else:
        skip_cnt += 1

for name, cnt in genders.items():
    print(f"{name}: {cnt}")

print(f"Skipped: {skip_cnt}")
