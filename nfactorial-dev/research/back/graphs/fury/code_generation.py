import json
from json import JSONDecodeError
from typing import List, Dict, Any, Optional

import requests
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from pydantic import BaseModel, Field
from graphs.base import Node
from graphs.fury.swarm import system_prompt
from models import File, Agent
from models.agent import Status
from dotenv import load_dotenv
from core.config import config
from core.posthog_log import posthog_log as posthog

load_dotenv()


class CodeGenerationNode(Node):
    node_name = "CodeGenerating"

    def get_model(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o-mini",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def get_4o(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def split_list(self, lst):
        """
        A recursive function that replaces every element in the list with its two halves if len(element)>120000
        """
        new_list = []
        for element in lst:
            if len(element) > 120000:
                mid = len(element) // 2
                new_list.extend(self.split_list([element[:mid], element[mid:]]))
            else:
                new_list.append(element)
        return new_list

    def generate_code(self, final_criteria, user_query):
        llm = self.get_4o()
        system_prompt = PYTHON_CODER_PROMPT

        class Response(BaseModel):
            python_code: str = Field(..., description="Python code for retrieving information from JSON as represented as string")

        llm = llm.with_structured_output(Response)

        message_to_agent = f"Here are generated criteria in JSON file:\n{final_criteria}\n\nAnd here is user query:\n{user_query}"
        response: Response = llm.invoke([SystemMessage(system_prompt),HumanMessage(message_to_agent)])
        return response.python_code



    def run(self, user_query):
        agent_id = self.workspace.agent_id
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()

        if not agent:
            raise ValueError("Agent not found")

        # Create Criteria
        final_criteria = agent.criteria
        code = self.generate_code(final_criteria, user_query)

        url = config.CLOUD_FUNCTION

        def run_code():
            # Define the request body
            payload = {
                "python_code": code,
                "agent_id": agent_id
            }
            self.log(payload)
            # Make the POST request using requests
            try:
                response = requests.post(url, json=payload)

                # Check if the request was successful
                if response.status_code == 200:
                    self.log("Response is " + response.text)
                    return response.text
                else:
                    self.log(payload)
                    self.log("Something went wrong in if " + response.text)
                    self.log(f"Error: Received status code {response.status_code}")
                    self.log("Details:" + response.text)
                    return None

            except Exception as e:
                self.log("Something went wrong in exception " + e.__str__())
                return None
            

        found_something = False
        response = run_code()
        try:
            temp_result = json.loads(response)
            if len(temp_result) > 0:
                found_something = True
        except Exception as e:
            self.log(f"Parsing error: {e}")
            
        if not found_something:
            return None

        response = response.strip()
        return response

PYTHON_CODER_PROMPT = """ You are a highly skilled Python developer and data analyst. Your task is to generate Python code that answers a user's query by processing given JSON data according to specified criteria. The code will be executed in a DigitalOcean Cloud Function.

#### **Inputs:**
1. **Criteria**: A JSON object that defines the structure of the data, including field names, data types, descriptions, and example values.
2. **Data**: A list of JSON objects representing the data extracted from documents.
3. **User Query**: A natural language question asking for specific information from the data.

#### **Your Task:**
- **Understand the Data Structure**: Use the criteria to comprehend the data's schema and the meaning of each field.
- **Interpret the User Query**: Determine what information the user is requesting.
- **Generate Python Code**: Write Python code that:
  - Processes the provided JSON data (variable `json_data`).
  - Stores the final output in a variable named `result` as dict.
  - **Do not** use `print()` or `return`; all output should be assigned to `result` for consistent extraction.
  - Handles any potential errors gracefully.
  - YOU ALWAYS HAVE TO CHECK IF VARIABLE THAT YOU ARE CHECKING NONE, IF IT'S NONE THEN SKIP THIS ITEM!!!! IT IS CRUCIAL
  - Uses only standard Python libraries (e.g., `json`, `statistics`).

#### **Guidelines:**
- **Code Safety**: Ensure the code is safe to execute and does not perform any harmful operations.
- **Code Quality**: Write clean, efficient, and well-commented code.
- **Variable Usage**:
  - Assign the output to a variable named `result`.
  - Do not use `print()` statements or `return` statements.
  - **Do not use LIST COMPREHENSION**
    - For example: Don't do like this: `print([company.lower() in school_name for company in target_companies])`
    - You can do like this:
      ```
      for company in target_companies:
          if company.lower() in school_name:
              print(company)
      ```
- **Assumptions**: If necessary, state any assumptions you make about the data as comments in the code.
- **Libraries**: Use only standard Python libraries.

#### **Output Format:**
- Provide only the Python code enclosed in code blocks.
- Do not include additional explanations or text outside the code block.
- **Final results have to be always a list or dict**
  - For example: `result = {"result": [{obj...}, {obj2...}, ...]}`
  - Or `result = {"result": "No transactions were found"}`

---

### **Example**

**Criteria:**
```json
{
  "name": {
    "type": "string",
    "description": "Full name of the person.",
    "example": "Alice Johnson"
  },
  "transactions": {
    "type": "array",
    "description": "List of transaction amounts.",
    "example": [100.0, 250.5, 75.25]
  }
}
```

**Data:**
```json
[
  {
    "name": "Alice Johnson",
    "transactions": [100.0, 250.5, 75.25]
  },
  {
    "name": "Bob Smith",
    "transactions": [200.0, 150.0]
  },
  {
    "name": "Charlie Brown",
    "transactions": [50.0, 300.0, 400.0]
  }
]
```

**User Query:**
"Show me the average transaction amount across all transactions."

**Generated Python Code:**
```python
# Data provided will be always provided as 'json_data' variable
# You just have to generate code to retrieve data from 'json_data'
# Do not include any comments in code
# Make sure you check for None or empty values before performing operations

all_transactions = []
for item in json_data:
    transactions = item.get('transactions')
    if transactions:
        all_transactions.extend(transactions)
if all_transactions:
    average_transaction = sum(all_transactions) / len(all_transactions)
    result = {"result": f"Average transaction amount: {average_transaction:.2f}"}
else:
    result = {"result": "No transactions were found"}
```
"""

