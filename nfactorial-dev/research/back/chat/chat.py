import tiktoken
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from dotenv import load_dotenv
import json
from pydantic import BaseModel, Field
from typing import List

load_dotenv()

def split_chat_by_messages(filename):
    messages = []
    current_message = []
    
    with open(filename, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('['):
                if current_message:
                    messages.append('\n'.join(current_message))
                    current_message = []
                current_message.append(line)
            elif line:
                current_message.append(line)
                
    if current_message:
        messages.append('\n'.join(current_message))
        
    return messages


encoding = tiktoken.get_encoding("cl100k_base")
def get_number_of_tokens(text):
    return len(encoding.encode(text))

lines = split_chat_by_messages("chat.txt")
# for line in lines:
#     print(get_number_of_tokens(line))


# Group messages into chunks up to 60K tokens
def group_messages_by_tokens(messages, max_tokens=10000):
    groups = []
    current_group = []
    current_tokens = 0
    
    for message in messages:
        message_tokens = get_number_of_tokens(message)
        
        if current_tokens + message_tokens > max_tokens:
            # Start new group if adding message would exceed token limit
            if current_group:
                groups.append('\n'.join(current_group))
            current_group = [message]
            current_tokens = message_tokens
        else:
            # Add message to current group
            current_group.append(message)
            current_tokens += message_tokens
            
    # Add final group
    if current_group:
        groups.append('\n'.join(current_group))
        
    return groups


model = AzureChatOpenAI(
    azure_deployment="gpt-4o",
    api_version="2024-08-01-preview",
)

class Request(BaseModel):
    name: str = Field(..., description="Name of the specialist as specified in the chat")
    date: str = Field(..., description="Date of the medical service in this format: dd.mm.yyyy")
    time: str = Field(..., description="Time of the medical service in this format: hh.mm")
    type: str = Field(..., description="Type of service")
    cost: str = Field(..., description="Cost of service")
    fee: str = Field(..., description="Fee of the specialist")

class Response(BaseModel):
    requests: List[Request] = Field(..., description="Python code for retrieving information from JSON as represented as string")

model = model.with_structured_output(Response)

with open("medical_requests.jsonl", "w", encoding="utf-8") as f:
        f.write("\n")

with open("medical_requests.csv", "w", encoding="utf-8") as f:
    f.write("name;date;time;type;cost;fee\n")

# Group the messages and print token counts for each group
groups = group_messages_by_tokens(lines)
for i, group in enumerate(groups):
    print(f"Group {i+1} tokens: {get_number_of_tokens(group)}")
    response: Response = model.invoke([
        HumanMessage("""
You are given a WhatsApp group chat primarily used for managing and coordinating medical service requests, such as injections, IV drips, or other home medical procedures.

Participants in the group include medical professionals who respond to service requests by indicating their availability and estimated time to fulfill a task. The messages also include instructions for accepting requests and often specify client details like the type of service, address, time, and payment.
"""), 
        HumanMessage(f"Here is the chat: {group}"),
        HumanMessage("Task: give me a json list for each medical service request which includes name of the specialist as specified in the chat, date and time of medical service, type of service, cost of service and fee of the specialist.")
    ])
    
    for med_request in response.requests:
        med_request_json = json.dumps(med_request.model_dump(), ensure_ascii=False).strip()
        with open("medical_requests.jsonl", "a", encoding="utf-8") as f:
            f.write(med_request_json + "\n")

        with open("medical_requests.csv", "a", encoding="utf-8") as f:
            f.write(f"{med_request.name};{med_request.date};{med_request.time};{med_request.type};{med_request.cost};{med_request.fee}\n")

        print(med_request.name, med_request.date, med_request.time, med_request.type, med_request.cost, med_request.fee)


