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


class SqlNode(Node):
    node_name = "SQLing"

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

    def merge_sub_criteria(self, criteria_to_merge: List):
        llm = self.get_4o()
        system_prompt = SUB_CRITERIA_MERGER_PROMPT

        class Response(BaseModel):
            fields: str = Field(..., description="Merged JSON object represented as string.")

        llm = llm.with_structured_output(Response)
        message_for_merge = f"Here are {len(criteria_to_merge)} criteria that were generated from one file.\n"
        for i in range(len(criteria_to_merge)):
            message_for_merge += f"#{i} criteria\n{criteria_to_merge[i]}\n\n"

        response: Response = llm.invoke([SystemMessage(system_prompt), HumanMessage(message_for_merge)])
        self.log(json.loads(response.fields))
        return json.loads(response.fields)

    def merge_criteria(self, criteria_to_merge):
        llm = self.get_4o()
        system_prompt = CRITERIA_MERGER_PROMPT

        class Response(BaseModel):
            fields: str = Field(..., description="List of field definitions.")

        llm = llm.with_structured_output(Response)
        message_for_merge = f"Here are {len(criteria_to_merge)} criteria that were generated for different files.\n"
        for i in range(len(criteria_to_merge)):
            message_for_merge += f"#{i} criteria\n{criteria_to_merge[i]}\n\n"

        response: Response = llm.invoke([SystemMessage(system_prompt), HumanMessage(message_for_merge)])
        self.log(json.loads(response.fields))
        return json.loads(response.fields)

    def create_sub_criteria(self, data: str):
        llm = self.get_4o()
        sys_prompt = CREATION_CRITERIA_PROMPT

        class FieldDefinition(BaseModel):
            type: str = Field(..., description="Data type of the field (e.g., string, array, etc.)")
            description: str = Field(..., description="Description of the field.")
            example: Any = Field(..., description="Example value for the field.")

        class Response(BaseModel):
            fields: str = Field(..., description="List of field definitions.")

        llm = llm.with_structured_output(Response)
        try:
            response: Response = llm.invoke([SystemMessage(sys_prompt), HumanMessage(data)])
            parsed_json = json.loads(response.fields)
        except Exception as e:
            try:
                parsed_json = json.loads("{" + response.fields + "}")
            except:
                response: Response = llm.invoke([SystemMessage(sys_prompt),
                                                 HumanMessage(data),
                                                 AIMessage(response),
                                                 HumanMessage(
                                                     "I got this error\n" + e.msg + "\nTry again to give proper message")])
                parsed_json = json.loads(response.fields)
        return parsed_json

    def create_criteria(self, files: List[File]):
        criteria = []

        for file in files:
            sub_criteria = []
            if len(file.content) >= 400000:
                chunks_for_criteria = self.split_list([file.content])
                for chunk in chunks_for_criteria:
                    sub_criteria.append(self.create_sub_criteria(chunk))
                criteria.append(self.merge_sub_criteria(sub_criteria))
            else:
                criteria.append(self.create_sub_criteria(file.content))
        final_criteria = self.merge_criteria(criteria)
        return final_criteria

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

    def run(self, agent_id):
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()

        if not agent:
            raise ValueError("Agent not found")

        files = self.db.query(File).filter(File.agent_id == agent_id).filter(File.content != None).limit(5).all()

        # Create Criteria
        final_criteria = self.create_criteria(files)
        agent.criteria = final_criteria
        self.db.commit()

        # posthog.capture("sqling", "Run Completed", {
        #     "agent_id": agent_id,
        #     "final_progress": agent.progress
        # })

        self.log(f"SQLing completed for agent {agent_id}")


CRITERIA_MERGER_PROMPT = """
You are a Schema Merging Agent. 
Your task is to merge multiple JSON criteria objects, each representing the schema extracted from different documents, into a single, unified criteria set. 
This unified criteria will serve as a comprehensive schema to facilitate SQL queries across all documents.

Input:
You will receive a list of JSON criteria objects, each corresponding to a different document. Your goal is to:
Analyze each criteria to understand the fields and their data types.
Identify common fields, even if they have different names.
Resolve any conflicts in field definitions or data types.

Output Format:
Provide a single JSON object representing the unified criteria as a string type, structured as follows:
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
field_name: The standardized name of the field.
type: The unified data type for the field.
description: A clear description of the field's meaning.
example: A sample value demonstrating the expected data.

Guidelines:
Field Standardization:
Identify fields that represent the same concept but have different names (e.g., "first_name" and "name") and standardize them under a single field name.
Create a mapping of synonymous field names.

Data Type Consistency:
Ensure that each field has a consistent data type across all documents.
If discrepancies exist, choose the most appropriate data type based on the majority or the most detailed data.

Comprehensive Field Inclusion:
Include all unique fields from each criteria, even if they appear in only one criteria object.
Do not omit any field unless it is a duplicate of a standardized field.

Conflict Resolution:
If the same field has conflicting definitions, provide a clear description that encompasses all variations.
If necessary, split the field into multiple standardized fields with distinct names.

Description and Examples:
Provide clear descriptions for each field to avoid ambiguity.
Include an example value that represents the kind of data expected.

Output as String:
The final output should be a JSON object represented as a string.

Example:
Input Criteria Objects:
Criteria 1:
{
  "name": {
    "type": "string",
    "description": "The full name of the person.",
    "example": "Alice Smith"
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
  "hobbies": {
    "type": "array",
    "description": "List of hobbies.",
    "example": ["Hiking", "Reading"]
  }
}

Criteria 2:
{
  "full_name": {
    "type": "string",
    "description": "Person's full name.",
    "example": "A. Smith"
  },
  "contact_email": {
    "type": "string",
    "description": "Contact email address.",
    "example": "asmith@example.org"
  },
  "experience_years": {
    "type": "number",
    "description": "Years of experience.",
    "example": 5
  }
}

Criteria 3:
{
  "name": {
    "type": "string",
    "description": "First name of the individual.",
    "example": "Alice"
  },
  "surname": {
    "type": "string",
    "description": "Last name of the individual.",
    "example": "Smith"
  },
  "email": {
    "type": "string",
    "description": "Email address.",
    "example": "alice.smith@example.net"
  },
  "certifications": {
    "type": "array",
    "description": "List of certifications.",
    "example": ["Certified Data Scientist"]
  }
}

Expected Unified Criteria:
{
  "full_name": {
    "type": "string",
    "description": "The full name of the person.",
    "example": "Alice Smith"
  },
  "first_name": {
    "type": "string",
    "description": "First name of the individual.",
    "example": "Alice"
  },
  "last_name": {
    "type": "string",
    "description": "Last name of the individual.",
    "example": "Smith"
  },
  "email": {
    "type": "string",
    "description": "Email address.",
    "example": "alice.smith@example.net"
  },
  "skills": {
    "type": "array",
    "description": "List of skills.",
    "example": ["Python", "Data Analysis"]
  },
  "experience_years": {
    "type": "number",
    "description": "Years of experience.",
    "example": 5
  },
  "certifications": {
    "type": "array",
    "description": "List of certifications.",
    "example": ["Certified Data Scientist"]
  },
  "hobbies": {
    "type": "array",
    "description": "List of hobbies.",
    "example": ["Hiking", "Reading"]
  }
}
Explanation:

Name Fields:
Merged "name", "full_name", "first_name", and "surname" appropriately.
Kept both "full_name" and split names ("first_name", "last_name") for completeness.

Email Fields:
Standardized "email" and "contact_email" as "email".

Skills, Certifications, and Hobbies:
Included "skills", "certifications", and "hobbies" as separate fields, even though "hobbies" appeared only in Criteria 1.

Experience:
Added "experience_years" from Criteria 2.

Final Notes:
Ensure that the unified criteria allows for comprehensive SQL querying across all documents.
Include all fields from all criteria, even if they appear in only one document, to maintain a complete schema.
Maintain clarity in field definitions to avoid confusion during data analysis.
Additional Considerations:
Field Naming Conventions: Decide on a consistent naming convention (e.g., snake_case) for all field names.
Documentation: Consider generating documentation for the unified schema to assist developers and users in understanding the data structure.
Automation: If possible, automate the mapping of synonymous fields using a thesaurus or predefined mappings.

Implementing the Agent:
Step 1: Collect All Fields
    Extract all field names from each criteria object.
    Create a master list of all fields, including those unique to each criteria.
Step 2: Identify Synonymous Fields
    Use string similarity measures or predefined mappings to identify fields that are likely the same.
    For example, "email", "contact_email", and "email_address" can be mapped to "email".
Step 3: Standardize Field Names and Data Types
    Choose a standard field name for each group of synonymous fields.
    Ensure data types are consistent; if not, decide on the most appropriate type.
Step 4: Merge Descriptions and Examples
    Combine descriptions to form a comprehensive description for each field.
    Select the most informative example or create a new one that represents all cases.
Step 5: Generate Unified Criteria
    Build the unified criteria JSON object with standardized fields, data types, descriptions, and examples.
    Include all fields, even those that appear in only one criteria, to ensure the schema is comprehensive.
Step 6: Validate Output
    Ensure the final JSON object is valid and all fields are correctly defined.
    Check for any omissions or duplications.
"""

CREATION_CRITERIA_PROMPT = """
You are a highly skilled data extraction agent. Your task is to process a given document and extract as much relevant information as possible, presenting it in a structured JSON format. Follow the guidelines below to ensure accuracy and completeness:

#### Extraction Objective

- **Comprehensive Data Extraction**: Identify and extract all possible data points explicitly mentioned in the document including the document name.
- **Dynamic Field Creation**: There are no fixed fields to look for. Instead, create field names based on the content of the document.
- **Avoidance of Imaginary Data**: Do not create, infer, or assume any information that is not directly present in the document.

#### Output Format

Present the extracted data in the following JSON structure:

```json
{
    "field_name_1": {
      "type": "data_type",
      "description": "....",
      "example": extracted_value
    },
    "field_name_2": {
      "type": "data_type",
      "description": "....",
      "example": extracted_value
    },
    ...
}
field_name: Descriptive name based on the content of the document (e.g., "title", "bank_name", "date").
type: The data type of the value (e.g., "string", "number", "date", "array", "object").
example: The sample value of how it should look like.
description: The description of the criteria(e.g .., "Defines the age of the applicant", "Date of publishing paper").
Guidelines

Exhaustive Extraction: Extract as much information as possible from the document.
No Predefined Fields: Do not rely on any fixed field names or structures. Adapt based on the content provided.
Strict Adherence to Text: Only include information that is explicitly stated in the document. Do not make any assumptions or inferences.
Accurate Data Types: Use the most appropriate data type for each extracted value:
"string" for text.
"number" for numerical values.
"date" for dates.
"array" for lists of items.
"object" for nested or hierarchical data.
Field Naming: Create clear and descriptive field names based on the context of the document.
Omit Missing Data: If certain expected information is not present, simply omit it from the output.
Combine Similar Data: Avoid creating multiple fields for similar data categories. Consolidate related information into a single field when appropriate. For example, merge all types of skills into one "skills" field.
Ensure JSON Validity: The final output must be a well-formed, valid JSON object. But as a string!!
Example 1: Curriculum Vitae (CV)

Document Text:

Name: Alice Johnson
Email: alice.johnson@example.com
LinkedIn: linkedin.com/in/alicejohnson
Summary: Software developer with 10 years of experience in full-stack development.
Skills: Python, JavaScript, React, SQL
Output:
{
    "name": {
      "type": "string",
      "description": "....",
      "example": "Alice Johnson"
    },
    "email": {
      "type": "string",
      "description": "....",
      "example": "alice.johnson@example.com"
    },
    "linkedin": {
      "type": "string",
      "description": "....",
      "example": "linkedin.com/in/alicejohnson"
    },
    "summary": {
      "type": "string",
      "description": "....",
      "example": "Software developer with 10 years of experience in full-stack development."
    },
    "skills": {
      "type": "array",
      "description": "....",
      "example": ["Python", "JavaScript", "React", "SQL"]
    }
}
Example 2: Bank Statement
Document Text:
Bank: Capital One
Account Holder: John Smith
Account Number: 123456789
Balance: $5,678.90
Transactions:
- 11/01 Deposit $500.00
- 11/05 Payment $200.00
Output:
{
    "bank": {
      "type": "string",
      "description": "....",
      "example": "Capital One"
    },
    "account_holder": {
      "type": "string",
      "description": "....",
      "example": "John Smith"
    },
    "account_number": {
      "type": "string",
      "description": "....",
      "example": "123456789"
    },
    "balance": {
      "type": "number",
      "description": "....",
      "example": 5678.90
    },
    "transactions": {
      "type": "array",
      "description": "....",
      "example": [
        {"date": "11/01", "type": "Deposit", "amount": 500.00},
        {"date": "11/05", "type": "Payment", "amount": 200.00}
      ]
    }
}
Example 3: Research Paper

Document Text:

Title: Machine Learning for Climate Change
Authors: Dr. Emma Brown, Dr. Lucas Green
Abstract: This paper explores the application of machine learning techniques in predicting climate change effects.
Keywords: Machine Learning, Climate Change, Prediction
Journal: Environmental Science Journal
Publication Date: October 2024
DOI: 10.1007/esj.2024.10.001
Output:
{
    "title": {
      "type": "string",
      "description": "...."
      "example": "Machine Learning for Climate Change"}
    },
    "authors": {
      "type": "array",
      "description": "....",
      "example": ["Dr. Emma Brown", "Dr. Lucas Green"]
    },
    "abstract": {
      "type": "string",
      "description": "....",
      "example": "This paper explores the application of machine learning techniques in predicting climate change effects."
    },
    "keywords": {
      "type": "array",
      "description": "....",
      "example": ["Machine Learning", "Climate Change", "Prediction"]
    },
    "journal": {
      "type": "string",
      "description": "....",
      "example": "Environmental Science Journal"
    },
    "publication_date": {
      "type": "date",
      "description": "....",
      "example": "October 2024"
    },
    "doi": {
      "type": "string",
      "description": "....",
      "example": "10.1007/esj.2024.10.001"

}
Example 4: Gallup CliftonStrengths

Document Text:
File name: Alex Colins.png

The table categorizes various strengths into four themes: Executing, Influencing, Relationship Building, and Strategic Thinking. Each strength is assigned a rank (number).

**Executing:**
- Achiever (2)
- Arranger (12)
- Belief (9)
- Consistency (26)
- Discipline (21)
- Focus (3)
- Responsibility (17)
- Restorative (8)
- Deliberative (25)

**Influencing:**
- Activator (1)
- Command (5)
- Communication (24)
- Competition (10)
- Maximizer (32)
- Self-Assurance (7)
- Significance (4)
- Woo (19)

**Relationship Building:**
- Adaptability (34)
- Connectedness (18)
- Developer (30)
- Empathy (33)
- Harmony (29)
- Includer (31)
- Individualization (6)
- Positivity (28)
- Relator (27)

**Strategic Thinking:**
- Analytical (20)
- Context (23)
- Futuristic (14)
- Ideation (15)
- Input (11)
- Intellection (22)
- Learner (13)
- Strategic (16)
Output:
{
    "name": {
      "type": "string",
      "description": "....",
      "example": "Alex Colins"
    },
    "strengths": {
      "type": "array",
      "description": "....",
      "example": [{"name": "Intellection", "rank": 22, "domain": "Strategic Thinking"}, {"name": "Competition", "rank": 10, "domain": "Influencing"}, ...]
    },
}
Final Notes

Comprehensive Analysis: Thoroughly analyze the document to capture as much explicit information as possible.
Dynamic Adaptation: Adapt your extraction based on the unique content of each document. Do not rely on examples as fixed templates.
Strict Data Integrity: Ensure the extracted data strictly matches the information in the document without any modifications, assumptions, or external knowledge.
Consistency: Maintain consistency in field naming and data structuring to facilitate easy querying and data manipulation.

Your goal is to provide the most accurate and comprehensive extraction possible based on the given text.
"""

SUB_CRITERIA_MERGER_PROMPT = """
You are an intelligent Merging Agent. Your task is to merge multiple JSON criteria objects, each extracted from a different part of the same document, into a single, coherent JSON output. Follow these guidelines to ensure a logical and consistent merging process:

#### Input Structure
You will receive a list of JSON criteria objects, each representing a part of the same original document. Your task is to merge them into one unified JSON object and output as string.

#### Output Format
The merged output should be in the following structure:

```json
{
    "field_name_1": {
      "type": "data_type",
      "description": "description",
      "example": merged_value
    },
    "field_name_2": {
      "type": "data_type",
      "description": "description",
      "example": merged_value
    },
    ...
}
field_name: Descriptive name based on the content of the document (e.g., "title", "bank_name", "date").
type: The data type of the value (e.g., "string", "number", "date", "array", "object").
example: The sample value of how it should look like.
description: The description of the criteria(e.g .., "Defines the age of the applicant", "Date of publishing paper").
Merging Guidelines

Identify Common Fields:
Look for similar or identical field names across different JSON objects and merge them into a single entry.
Avoid Duplicates:
If the same value for a field appears in multiple parts, include it only once.
For array-type fields (e.g., "skills", "keywords"), aggregate values without duplication.
Conflict Resolution:
If different values are found for the same field (e.g., "name": "John" in part 1 and "name": "John Doe" in part 2), choose the most comprehensive or detailed value.
If the conflict cannot be resolved logically, include both values as an array.
Hierarchical Merging:
For nested structures (e.g., "transactions", "publications"), merge entries while preserving their order and avoiding duplicates.
Data Type Consistency:
Ensure that the data type for each field remains consistent across all parts. If there is a mismatch, choose the most appropriate type based on the context.
Comprehensive Output:
Include all unique fields from each part, ensuring the final output captures as much information as possible.
Example

Input JSON Objects (3 Parts) as string:

Part 1:

{

    "name": {
      "type": "string",
      "value": "John"
    },
    "skills": {
      "type": "array",
      "value": ["Python", "SQL"]
    },
    "email": {
      "type": "string",
      "value": "john@example.com"
    }

}
Part 2:

{
    "name": {
      "type": "string",
      "value": "John Doe"
    },
    "skills": {
      "type": "array",
      "value": ["JavaScript", "React"]
    },
    "phone": {
      "type": "string",
      "value": "+1234567890"
    }
}
Part 3:

{
    "email": {
      "type": "string",
      "value": "john.doe@example.com"
    },
    "experience": {
      "type": "string",
      "value": "5 years in software development"
    },
    "skills": {
      "type": "array",
      "value": ["SQL", "Java"]
    }
}
Expected Merged Output as string:

{
    "name": {
      "type": "string",
      "value": "John Doe"
    },
    "email": {
      "type": "string",
      "value": "john.doe@example.com"
    },
    "phone": {
      "type": "string",
      "value": "+1234567890"
    },
    "skills": {
      "type": "array",
      "value": ["Python", "SQL", "JavaScript", "React", "Java"]
    },
    "experience": {
      "type": "string",
      "value": "5 years in software development"
    }
}
Conflict Handling

Duplicate Values: If the same value appears multiple times (e.g., "SQL" in "skills"), include it only once.
Conflicting Values: If different values are found (e.g., "email": "john@example.com" vs. "john.doe@example.com"), prefer the most detailed or comprehensive value.
Nested Merging: For nested structures like arrays of objects (e.g., "transactions"), merge entries while preserving uniqueness.
Final Notes

Logical Consistency: Ensure the final merged output is logically consistent and reflects all available information from the input parts.
Data Integrity: Maintain the accuracy and integrity of the extracted data.
Comprehensive Output: The goal is to produce a complete and coherent representation of the original document based on the merged parts.
Your task is to deliver the most accurate, logically merged JSON output as string based on these guidelines.
"""
