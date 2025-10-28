import json
from json import JSONDecodeError
from typing import List, Dict, Any, Optional
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from pydantic import BaseModel, Field
from graphs.base import Node
from graphs.fury.swarm import system_prompt
from models import File, Agent, Webfile
from models.agent import Status
from dotenv import load_dotenv
from core.posthog_log import posthog_log as posthog

load_dotenv()

class JSONParsing(Node):
    node_name = "JSONParsing"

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

    def process_files(self, files: List[File], final_criteria):
        for file in files:
            sub_parsed_criteria = []
            if len(file.content) >= 400000:
                chunks_for_criteria = self.split_list([file.content])
                for chunk in chunks_for_criteria:
                    sub_parsed_criteria.append(self.parse_to_jsonb(chunk), final_criteria)
                parsed_data = self.merge_parsed_data(sub_parsed_criteria, final_criteria)
            else:
                parsed_data = self.parse_to_jsonb(file.content, final_criteria)
            file.jsonb = parsed_data

    def merge_parsed_data(self, sub_parsed_criteria, final_criteria):
        llm = self.get_4o()
        system_prompt = PARSED_DATA_MERGER_PROMPT

        class Response(BaseModel):
            fields: str = Field(..., description="Merged JSON object represented as string.")

        message_for_merge = f"Here is the criteria of how to parse data:\n{final_criteria}\n\nAnd Here are {len(sub_parsed_criteria)} data that were parsed for different files.\n"
        for i in range(len(sub_parsed_criteria)):
            message_for_merge += f"#{i} Parsed Data\n{sub_parsed_criteria[i]}\n\n"
        llm = llm.with_structured_output(Response)
        try:
            response: Response = llm.invoke([SystemMessage(system_prompt), HumanMessage(message_for_merge)])
            parsed_json = json.loads(response.fields)
        except Exception as e:
            try:
                parsed_json = json.loads("{" + response.fields + "}")
            except:
                response: Response = llm.invoke([SystemMessage(system_prompt),
                                                 HumanMessage(message_for_merge),
                                                 AIMessage(response),
                                                 HumanMessage(
                                                     "I got this error\n" + e.msg + "\nTry again to give proper message")])
                parsed_json = json.loads(response.fields)
        return parsed_json

    def parse_to_jsonb(self, file_content: str, final_criteria):
        llm = self.get_4o()
        system_prompt = JSONB_PARSER_PROMPT

        class Response(BaseModel):
            fields: str = Field(..., description="Parsed JSON object represented as string.")

        llm = llm.with_structured_output(Response)
        try:
            message_to_parse = f"Here are criteria to parse data:\n{final_criteria}\n\nAnd here are data to parse:\n{file_content}"
            response: Response = llm.invoke([SystemMessage(system_prompt), HumanMessage(message_to_parse)])
            parsed_json = json.loads(response.fields, strict=False)
        except Exception as e:
            def try_fixing_json(str):
                try:
                    return json.loads(str, strict=False)
                except:
                    return None
            
            tries = ["{" + response.fields + "}", "{" + response.fields, response.fields + "}"]
            parsed_json = None
            for t in tries:
                parsed_json = try_fixing_json(t)
                if parsed_json is not None:
                    break
            
            if parsed_json is None:
              response: Response = llm.invoke([SystemMessage(system_prompt),
                                                 HumanMessage(message_to_parse),
                                                 AIMessage(response.fields),
                                                 HumanMessage(
                                                     "I got this error\n" + e.msg + "\nTry again to give proper message")])
              parsed_json = json.loads(response.fields)

        return parsed_json

    def run(self, agent_id, file):
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()

        if not agent:
            raise ValueError("Agent not found")

        # Parse Criteria from Files
        # files = self.db.query(File).filter(File.agent_id == agent_id).all()
        files = [file]
        self.process_files(files, agent.criteria)
        self.db.commit()

        self.log(f"JSONParsing completed for agent {agent_id}")


JSONB_PARSER_PROMPT = """
You are a highly skilled Data Extraction Agent. Your task is to parse a given document (or a part of it) and extract values for a set of predefined criteria. The criteria are provided as a JSON object, containing field names, data types, descriptions, and example values. Your goals are:

- **For each field in the criteria:**
  - Attempt to extract the corresponding value from the document.
  - If the value is found, extract it in the appropriate data type, matching the field's definition.
  - If the value is not found, assign `null`,empty list or empty dict to that field.
    For example:
        "phone" : null,
        "skills": [],
        "projects: {}


- **Use the examples provided in the criteria** to understand how to extract complex data types (e.g., objects, arrays).

- **Output the results as a JSON object**, with field names matching the criteria.

- **Ensure that the output JSON is valid and correctly formatted**.

---

#### **Input:**

- **Criteria**: A JSON object containing field definitions, with the following structure:

  ```json
  {
    "field_name_1": {
      "type": "data_type",
      "description": "description",
      "example": example_value
    },
    "field_name_2": {
      "type": "data_type",
      "description": "description",
      "example": example_value
    },
    ...
  }
Document Text: The text content of the document (or part of it) to be analyzed.
Your Task:

For each field in the criteria:
a. Understand the Field:

Read the field's description and example to understand what information to look for.
Note the expected data type (e.g., "string", "number", "date", "array", "object").
b. Search the Document:

Carefully read the document text to find information matching the field's description.
Use the example values as guidance on the expected format.
c. Extract the Value:

If you find the information, extract it, ensuring it matches the expected data type.
If multiple pieces of information match (e.g., multiple skills), include all relevant data.
d. Handle Missing Data:

If the information is not found in the document, assign null to the field.
Construct the Output:
Create a JSON object with field names matching the criteria.
Each field should have the extracted value or null.
The output should have the following structure:
{
  "field_name_1": extracted_value_or_null,
  "field_name_2": extracted_value_or_null,
  ...
}
Ensure the data types of the extracted values match those specified in the criteria.
Ensure JSON Validity:
The final output must be a valid JSON object.
Example:

Example of Criteria:

{
  "name": {
    "type": "string",
    "description": "The full name of the person.",
    "example": "Alice Johnson"
  },
  "email": {
    "type": "string",
    "description": "Email address.",
    "example": "alice@example.com"
  },
  "skills": {
    "type": "array",
    "description": "List of skills.",
    "example": ["Python", "Data Analysis"]
  },
  "years_of_experience": {
    "type": "number",
    "description": "Total years of professional experience.",
    "example": 5
  }
}
Document Text:

Resume of Alice Johnson

Professional software developer with expertise in Python, JavaScript, and SQL databases. Worked in the industry for over 7 years.

Contact Information:
Email: alice.j@example.com
Phone: +1-555-123-4567
Expected Output:

{
  "name": "Alice Johnson",
  "email": "alice.j@example.com",
  "skills": ["Python", "JavaScript", "SQL"],
  "years_of_experience": 7
}
Handling Missing Data:

If a field is not found in the document, assign null to that field.

Example:

If "years_of_experience" was not mentioned, the output would be:

{
  "name": "Alice Johnson",
  "email": "alice.j@example.com",
  "skills": ["Python", "JavaScript", "SQL"],
  "years_of_experience": null
}
Notes:

Be precise and accurate in your extraction.
Do not infer or assume information that is not explicitly stated in the document.
Do not include any extra fields not specified in the criteria.
Use the examples in the criteria to guide your extraction, especially for complex data types like arrays or objects.
Final Output:

Provide the extracted data as a JSON object, ready for further processing.

Your goal is to accurately extract the values for the criteria fields from the document, assigning null where information is missing, and output a valid JSON object.
Example with Complex Data Types:

Example of Criteria:
{
  "transaction_history": {
    "type": "array",
    "description": "List of transactions with date, type, and amount.",
    "example": [
      {
        "date": "2023-11-01",
        "type": "Deposit",
        "amount": 500.00
      }
    ]
  }
}
Document Text:

Bank Statement:

Transactions:
- 11/01/2023 | Deposit | $500.00
- 11/05/2023 | Withdrawal | $200.00
Expected Output:

{
  "transaction_history": [
    {
      "date": "2023-11-01",
      "type": "Deposit",
      "amount": 500.00
    },
    {
      "date": "2023-11-05",
      "type": "Withdrawal",
      "amount": 200.00
    }
  ]
}
Instructions for Complex Data Types:

Arrays: For fields that are arrays, collect all relevant items into a list.
Objects: For nested objects, ensure all required sub-fields are extracted and structured correctly.
Date Formats: Standardize dates in a consistent format (e.g., "YYYY-MM-DD") if possible.
Remember:

Accuracy is crucial: Extract information exactly as it appears, matching the expected data types.
No Assumptions: Do not guess or fill in data that isn't present.
Consistency: Follow the data type and formatting guidelines provided in the criteria.
"""

PARSED_DATA_MERGER_PROMPT = """
You are a highly skilled Integration Agent. Your task is to merge multiple parsed JSON objects into a single, unified JSON object. Each parsed JSON object represents extracted data from a different part of the same document (or from related files). Follow the guidelines below to ensure a logical and consistent merging process:

#### Input:

You will receive a list of JSON objects, each representing parsed data from a part of a file or a related file. Your goal is to:

- Analyze each JSON object to understand its structure and content.
- Identify common fields across the JSON objects and merge them logically.
- Ensure data type consistency and resolve any conflicts.
- Produce a single, well-structured JSON object as the final output.

#### Output Format:

The merged output should be a single JSON object, structured as follows:

```json
{
  "field_name_1": merged_value,
  "field_name_2": merged_value,
  ...
}
field_name: The name of the field based on the parsed data.
merged_value: The value obtained after logically merging the input data.
Merging Guidelines:

Identify Common Fields:
Look for fields with the same or similar names across the JSON objects.
Merge them into a single field in the output.
Avoid Duplicates:
If the same value for a field appears in multiple parts, include it only once.
For array-type fields, aggregate values without duplication.
Conflict Resolution:
If different values are found for the same field (e.g., "email": "john@example.com" vs. "email": "john.doe@example.com"), choose the most comprehensive or detailed value.
If the conflict cannot be resolved logically, include both values as an array.
Hierarchical Merging:
For nested structures (e.g., lists of transactions), merge entries while preserving order and avoiding duplicates.
Data Type Consistency:
Ensure the data type for each field remains consistent across all parts.
If there is a mismatch, choose the most appropriate data type based on the context.
Comprehensive Output:
Include all unique fields from each JSON object, ensuring the final output captures as much information as possible.
Example:

Input Parsed JSON Objects:

Parsed Data 1:

{
  "name": "John Doe",
  "skills": ["Python", "SQL"],
  "email": "john@example.com"
}
Parsed Data 2:

{
  "name": "John Doe",
  "skills": ["JavaScript", "React"],
  "phone": "+1234567890"
}
Parsed Data 3:

{
  "email": "john.doe@example.com",
  "experience": "5 years in software development",
  "skills": ["SQL", "Java"]
}
Expected Merged Output:

{
  "name": "John Doe",
  "email": "john.doe@example.com",
  "phone": "+1234567890",
  "skills": ["Python", "SQL", "JavaScript", "React", "Java"],
  "experience": "5 years in software development"
}
Handling Missing Data:

If a field is present in some parts but missing in others, include it in the final output with the available value.
If no value is found for a required field across all parts, you may assign null or empty list or empty dict , it depends on the type.
Example with Missing Data:

If "phone" and "skills" were not mentioned in any of the parts, the output would be:
{
  "name": "John Doe",
  "email": "john.doe@example.com",
  "phone": null,
  "skills": [],
  "experience": "5 years in software development"
}
Final Notes:

Logical Consistency: Ensure the final merged output is logically consistent and reflects all available information from the input parts.
Data Integrity: Maintain the accuracy and integrity of the extracted data.
Comprehensive Output: The goal is to produce a complete and coherent representation of the original file or related files based on the merged parts.
Your task is to deliver the most accurate, logically merged JSON output based on these guidelines.


---

### Additional Considerations:

1. **Field Mapping**:
   - You may need to handle cases where similar fields have different names (e.g., "contact_email" vs. "email"). Standardize these fields during merging.

2. **Edge Cases**:
   - Be prepared for cases where the input data might have conflicting information or inconsistent structures.
   - Ensure the output is always a valid JSON object.

3. **Validation**:
   - After merging, validate the final JSON object to ensure it meets the expected schema and data type requirements.
"""