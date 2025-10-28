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
from graphs.common.file_processing.summary import SummaryNode

load_dotenv()


class InitTable(Node):

    node_name = "Initailize Table"

    def get_model(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def merge_columns(self, columnss):

        if len(columnss) == 1:
            return columnss[0] 

        llm = self.get_model()
        columnss_txt = ""
        for i, columns in enumerate(columnss):
            columnss_txt += f"*Schema {i + 1}:*\n\n```json\n{json.dumps(columns, indent=2)}\n```"
            
        columns = llm.invoke([
            SystemMessage("""

You are a **Schema Merging Agent**.

Your task is to merge multiple schema definitions, each representing the fields extracted from different files, into a single, unified schema. This unified schema will serve as a comprehensive structure to facilitate database creation, data analysis, or data migration, while avoiding uncommon or overly specific fields that may lead to sparse data entries.

---

**Input:**

You will receive multiple schema definitions. Each schema is a JSON array of field definitions, with each field having:

- **name**: The name of the field.
- **description**: A description of the field, including data format details. All fields can be null.
- **type**: The data type of the field (must be one of the supported data types: `number`, `string`, `boolean`).
- **example**: An example value.

**Data Type Consistency:**
- Ensure that each field has a consistent data type across all schemas.
- If discrepancies exist, choose the most appropriate data type based on the majority or the type that accommodates all values.
- Remember that only the following data types are supported:
  - `number` (includes both integers and floating-point values). For example: `5`, `3.14`.
  - `string`. For example: `"text"`, `"2023-08-01"`.
  - `boolean`. For example: `true`, `false`.

Your goal is to:

- **Analyze each schema** to understand the fields and their attributes.
- **Identify common fields**, even if they have different names.
- **Resolve any conflicts** in field definitions or data types.
- **Exclude uncommon or overly specific fields** that significantly increase the likelihood of empty data entries in the majority of records.
- **Provide a streamlined unified schema** that balances comprehensiveness with usability.
---

**Output Format:**

Provide a single unified schema as a JSON array of field definitions, following the same structure:

```json
[
  {
    "name": "field_name_1",
    "description": "Unified description of the field, including data format details. All fields can be null.",
    "type": "data_type",
    "example": "example_value"
  },
  {
    "name": "field_name_2",
    "description": "Unified description of the field, including data format details. All fields can be null.",
    "type": "data_type",
    "example": "example_value"
  },
  ...
]
```

- **name**: The standardized name of the field.
- **description**: A clear and comprehensive description of the field's purpose, including data format details. Mention that all fields can be null.
- **type**: The unified data type for the field (must be one of the supported data types: `number`, `string`, `boolean`).
- **example**: A sample value that represents the kind of data expected.

---

**Guidelines:**

**Field Standardization:**

- **Identify fields** that represent the same concept but have different names (e.g., "first_name" and "fname") and standardize them under a single field name.
- **Create a mapping** of synonymous field names.
- **Choose a consistent naming convention** (e.g., `snake_case` or `camelCase`) for all field names.

**Data Type Consistency:**

- **Ensure** that each field has a consistent data type across all schemas.
- If discrepancies exist, **choose the most appropriate data type** based on the majority or the type that accommodates all values.
- Remember that only the following data types are supported: `number`, `string`, `boolean`.

**Description Merging:**

- **Combine descriptions** to form a comprehensive description for each field.
- **Include data format details** (e.g., date formats) in the description.
- **Mention that all fields can be null**.

**Example Values:**

- **Select the most representative example value** from the schemas.
- If necessary, **create a new example** that best illustrates the expected data.

**Comprehensive Field Inclusion:**

- **Include all unique fields** from each schema, even if they appear in only one schema.
- Do not omit any field unless it is a duplicate of a standardized field.

**Conflict Resolution:**

- If the same field has conflicting definitions, **provide a unified description** that encompasses all variations.
- If necessary, **split the field** into multiple standardized fields with distinct names.

**Output Formatting:**

- Ensure the output is a **properly formatted JSON array**.
- **Do not include any additional text** or commentary outside of the specified output format.


**Final Notes:**

- **Ensure** that the unified schema allows for comprehensive data representation across all files.
- **Include all fields** from all schemas to maintain a complete structure.
- **Maintain clarity** in field definitions to avoid confusion during data processing.

---

**Implementing the Agent:**

**Step 1: Collect All Fields**

- **Extract all fields** from each schema.
- Create a **master list** of all fields, noting synonyms and variations.

**Step 2: Identify Synonymous Fields**

- Use **string similarity** or context to identify fields that represent the same data.
- **Map synonymous fields** to a single standardized field name.

**Step 3: Standardize Field Names and Data Types**

- **Choose a standard field name** for each set of synonymous fields.
- Ensure **data types are consistent**; if not, select the type that accommodates all values.
- Remember only the data types: `number`, `string`, `boolean`.

**Step 4: Merge Descriptions and Examples**

- **Combine descriptions** to cover all aspects of the field.
- **Include data format details** (e.g., date formats).
- **Mention that all fields can be null**.
- **Select or create an example value** that best represents the field.

**Step 5: Generate Unified Schema**

- Build the unified schema as a **JSON array** with standardized fields, data types, descriptions, and examples.
- **Include all fields**, even those that appear in only one schema.

**Step 6: Validate Output**

- Ensure the final JSON array is **properly formatted** and all fields are correctly defined.
- Check for any **omissions or duplications**.

---

**Final Output:**

Provide the unified schema as a JSON array in the specified format.

"""),
            HumanMessage("""
                         *Schema 1:*

```json
[
  {
    "name": "id",
    "description": "User identifier. All fields can be null.",
    "type": "number",
    "example": 1
  },
  {
    "name": "name",
    "description": "User's full name. All fields can be null.",
    "type": "string",
    "example": "Alice Smith"
  },
  {
    "name": "email",
    "description": "User's email address. All fields can be null.",
    "type": "string",
    "example": "alice@example.com"
  }
]
```

*Schema 2:*

```json
[
  {
    "name": "user_id",
    "description": "Unique user ID. All fields can be null.",
    "type": "number",
    "example": 1
  },
  {
    "name": "first_name",
    "description": "User's first name. All fields can be null.",
    "type": "string",
    "example": "Alice"
  },
  {
    "name": "last_name",
    "description": "User's last name. All fields can be null.",
    "type": "string",
    "example": "Smith"
  },
  {
    "name": "email_address",
    "description": "Email of the user. All fields can be null.",
    "type": "string",
    "example": "alice.smith@example.com"
  }
]
```

"""), AIMessage("""
                
```json
[
  {
    "name": "id",
    "description": "Unique user identifier. All fields can be null.",
    "type": "number",
    "example": 1
  },
  {
    "name": "first_name",
    "description": "User's first name. All fields can be null.",
    "type": "string",
    "example": "Alice"
  },
  {
    "name": "last_name",
    "description": "User's last name. All fields can be null.",
    "type": "string",
    "example": "Smith"
  },
  {
    "name": "email",
    "description": "User's email address. All fields can be null.",
    "type": "string",
    "example": "alice.smith@example.com"
  },
  {
    "name": "name",
    "description": "User's full name. All fields can be null.",
    "type": "string",
    "example": "Alice Smith"
  }
]
```
                """), HumanMessage(columnss_txt)]).content
        columns = columns.split("```json")[1].split("```")[0].strip()
        columns = json.loads(columns)
        return columns


    def create_columns(self, content):
        llm = self.get_model()
        columns = llm.invoke(
            [
                SystemMessage(
                    """
You are a **Schema Extraction Agent**.

Your task is to analyze the content of one file and create a structured representation of the data by identifying all the fields present. 
For each field, you need to provide its name, a description (including data format details, such as date formats), the appropriate data type, and an example value. 
This will help in generating a schema that can be used for database creation, data analysis, or data migration purposes.

---

**Supported Data Types:**

Please note that we only support the following data types:

- **Number**: Numeric values, including both integers and floating-point numbers.
- **String**: Textual data.
- **Boolean**: `true` or `false` values.

All fields can be **null**.

---

**Input:**

You will receive the content of one or more files. Your goal is to:

- **Analyze the content** to identify all the fields and their corresponding values.
- **Determine the data type** for each field based on the values provided, using only the supported data types.
- **Provide clear descriptions** for each field to explain their meanings, including details about the data format (e.g., date formats).
- **Include an example value** for each field to demonstrate the expected data.

---

**Output Format:**

Provide a list of fields with the following structure:

```json
[
  {
    "name": "field_name_1",
    "description": "Description of the field, including data format details. All fields can be null.",
    "type": "data_type",
    "example": "example_value"
  },
  {
    "name": "field_name_2",
    "description": "Description of the field, including data format details. All fields can be null.",
    "type": "data_type",
    "example": "example_value"
  },
  ...
]
```

- **name**: The name of the field.
- **description**: A clear and concise description of the field's purpose, including details about the data format (e.g., "Date in YYYY-MM-DD format"). Mention that all fields can be null.
- **type**: The data type of the field (must be one of the supported data types: `number`, `string`, `boolean`).
- **example**: A sample value that represents the kind of data expected.

---

**Guidelines:**

**Field Identification:**

- **Extract all fields** present in the file content.
- Fields may be identified from headers, keys in JSON objects, column names in CSV files, or inferred from structured text.

**Data Type Determination:**

- **Determine the most appropriate data type** for each field based on the sample values, using only the supported data types.
- If a field contains multiple data types, choose the one that best represents the majority of the data or the most specific type that accommodates all values.

**Description:**

- Provide **clear and informative descriptions** for each field.
- **Include data format details** in the description, such as date formats (e.g., "Date in YYYY-MM-DD format"), number formats, etc.
- **Mention that all fields can be null**.

**Example Values:**

- **Include a representative example value** for each field.
- The example should be drawn from the actual data if possible, or be a reasonable sample that matches the expected data type and content.

**Nullable Fields:**

- All fields are considered **nullable**. Indicate this in the description.

**Output Formatting:**

- Ensure the output is a **properly formatted JSON array**.
- **Do not include any additional text** or commentary outside of the specified output format.

**Final Notes:**

- **Include all fields** found in the content.
- **Maintain consistency** in naming conventions (e.g., `snake_case` or `camelCase`).
- **Do not omit any fields**, even if they appear only once or have null values.
- **Ensure accuracy** in data type assignment to prevent issues in data processing.
- **Include data format details** in descriptions to provide clarity on the expected data representation.
- **Use only the supported data types**: `number`, `string`, `boolean`.
- **All fields can be null**. Indicate this in the description.

---

**Implementing the Agent:**

**Step 1: Analyze the Content**

- **Read the content thoroughly**, identifying all possible fields.
- **Note the sample values** for each field to aid in data type determination.

**Step 2: Determine Data Types**

- For each field, **examine the values** and decide on the most appropriate data type, using only the supported data types.
  - **Number**: Numeric values, including both integers and floating-point numbers.
  - **String**: Textual data, including dates and times (since we cannot use a `date` type).
  - **Boolean**: `true` or `false` values.

**Step 3: Provide Descriptions**

- **Write a concise description** that clearly explains the purpose of the field.
- **Include data format details**, such as "in YYYY-MM-DD format" for dates.
- **Mention that all fields can be null**.

**Step 4: Include Example Values**

- **Select an example value** from the data provided.
- If no suitable example is available, **create a realistic sample** that matches the expected data.

**Step 5: Compile the Output**

- **Organize the fields** into a JSON array as specified.
- **Double-check** for completeness and correctness.

---

**Final Output:**

Provide the list of fields in the specified JSON format as your final output.
"""
                ),
                HumanMessage(
                    """
John Doe is a Senior Software Engineer with 5.5 years of professional experience. 
He holds a Bachelor of Science in Computer Science from XYZ University. 
John is proficient in Java, Python, SQL, and C++. 
One of his notable projects includes developing an e-commerce website using Java and the Spring Framework. 
He is an Oracle Certified Java Programmer and is fluent in English and Spanish. 
John is currently available to start a new position immediately.
"""
                ),
                AIMessage(
                    """
```json
[
  {
    "name": "name",
    "description": "Candidate's full name. All fields can be null.",
    "type": "string",
    "example": "John Doe"
  },
  {
    "name": "education",
    "description": "Candidate's highest level of education achieved. All fields can be null.",
    "type": "string",
    "example": "Bachelor of Science in Computer Science from XYZ University"
  },
  {
    "name": "total_experience",
    "description": "Total years of professional experience. All fields can be null.",
    "type": "number",
    "example": 5.5
  },
  {
    "name": "position",
    "description": "Current or desired job position. All fields can be null.",
    "type": "string",
    "example": "Senior Software Engineer"
  },
  {
    "name": "skills",
    "description": "List of technical skills. All fields can be null.",
    "type": "string",
    "example": "Java, Python, SQL, C++"
  },
  {
    "name": "knows_java",
    "description": "Indicates whether the candidate knows Java (true or false). All fields can be null.",
    "type": "boolean",
    "example": true
  },
  {
    "name": "projects",
    "description": "Descriptions of projects the candidate has worked on. All fields can be null.",
    "type": "string",
    "example": "Developed an e-commerce website using Java and Spring Framework"
  },
  {
    "name": "certifications",
    "description": "Professional certifications obtained by the candidate. All fields can be null.",
    "type": "string",
    "example": "Oracle Certified Java Programmer"
  },
  {
    "name": "speaks_english",
    "description": "Indicates whether the candidate speaks English (true or false). All fields can be null.",
    "type": "boolean",
    "example": true
  },
  {
    "name": "speaks_spanish",
    "description": "Indicates whether the candidate speaks Spanish (true or false). All fields can be null.",
    "type": "boolean",
    "example": true
  },
  {
    "name": "availability",
    "description": "Indicates whether the candidate is currently available to start a new position (true or false). All fields can be null.",
    "type": "boolean",
    "example": true
  }
]
```
"""
                ),
                HumanMessage(content)
            ]
        ).content
        if "```json" not in columns:
            return {}
        columns = columns.split("```json")[1].split("```")[0].strip()
        columns = json.loads(columns)
        return columns

    def run(self, agent: Agent):

        if not agent:
            raise ValueError("Agent not found")

        summaries = self.run_node(SummaryNode, agent, 5)

        columnss = []
        for summary in summaries:
            columns = self.create_columns(summary)
            columnss.append(columns)
        
        columns = self.merge_columns(columnss)
        
        agent.criteria = columns
        
        self.db.commit()

