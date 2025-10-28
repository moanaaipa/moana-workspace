from io import BytesIO

from langchain_openai import AzureChatOpenAI
import requests
from sqlalchemy import select
from core.config import config
from graphs.base import Node
from models import Agent, File, FileType
from models.agent import Status, AgentType
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

import json


def filter_fn(row, column_name, filter_conditions):
    """Check if a single row matches all filter conditions for a given column."""
    if not filter_conditions or len(filter_conditions) == 0:
        return True

    # Get the value from the row; if missing, use empty string
    value = str(row.get(column_name, ""))
    value_lower = value.lower()

    for f in filter_conditions:
        f_type = f["filterName"]
        filter_val = f.get("value", "")
        filter_val_lower = (
            filter_val.lower() if isinstance(filter_val, str) else filter_val
        )

        if f_type == "equals":
            if value_lower != filter_val_lower:
                return False
        elif f_type == "not_equals":
            if value_lower == filter_val_lower:
                return False
        elif f_type == "includes":
            if filter_val_lower not in value_lower:
                return False
        elif f_type == "excludes":
            if filter_val_lower in value_lower:
                return False
        elif f_type == "starts_with":
            if not value_lower.startswith(filter_val_lower):
                return False
        elif f_type == "ends_with":
            if not value_lower.endswith(filter_val_lower):
                return False
        elif f_type == "is_empty":
            if value_lower.strip() != "":
                return False
        elif f_type == "is_not_empty":
            if value_lower.strip() == "":
                return False
        else:
            # Unknown filter type - ignore (pass)
            pass

    return True


def row_matches_filters(row, filters):
    """Check if a single row matches all columns' filters (logical AND across columns)."""
    # Each element in filters list corresponds to one column with multiple conditions
    for column_filter in filters:
        column_name = column_filter.get("column_name")
        filter_conditions = column_filter.get("filters", [])

        # If any column fails its filters, the row does not match
        if not filter_fn(row, column_name, filter_conditions):
            return False
    return True


class QueryTableNode(Node):

    node_name = "Querying a table"

    def get_model(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o-mini",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def run(self, agent: Agent, query: str) -> str:
        llm = self.get_model()

        messages = [
            SystemMessage(system_prompt),
            HumanMessage(
                f"""
Table Schema:
<schema>
{json.dumps(agent.criteria, indent=4)}
</schema>
<query>
{query}
</query>
            """
            ),
        ]

        ai_msg = llm.invoke(messages)

        filters = ai_msg.content.split("```json")[1].split("```")[0].strip()
        filters = json.loads(filters)

        self.notifier.notify(
            self.workspace.id,
            json.dumps(
                {
                    "action": "update",
                    "item": "filters",
                    "object": filters,
                }
            ),
        )

        files = (
            self.db.execute(
                select(File.id, File.file_type, File.jsonb)
                .filter_by(agent_id=agent.id)
                .order_by(File.created_at)
            )
        ).all()

        table = [
            {**file.jsonb, "source_id": file.id, "source_type": file.file_type}
            for file in files
        ]

        # Filter the table
        filtered_table = [r for r in table if row_matches_filters(r, filters)]

        self.reply("Updated the table")

        return f"Filters generated successfully! User can now see filtered data in the table. {len(filtered_table)} of {len(table)} rows match the filters."


system_prompt = """**Updated Prompt for Agent: Using the Available Filters in a Different Format**

---

**Instructions for the Agent:**

You are an AI assistant tasked with generating filter conditions based on a given table schema and a natural language query. Your goal is to interpret the query, map it to the relevant columns in the schema, and produce a set of filters in the specified format.

**Important Notes:**

- **Use only the filters provided in the lists below**, as our engine supports **only these filters**.
- **Do not use any other filters** or create custom filters beyond those specified.
- **Avoid using unsupported filters**, such as wildcard patterns (`%substring%`), `LIKE`, or regular expressions.
- **Logical Combinations:**
  - **Within each `column_name`**, combine filters using logical **AND**.
    - All conditions within a column must be met for a record to match.
  - **Between different `column_name` entries**, the overall logic is also logical **AND**.
    - A candidate must satisfy the filters in all specified columns to be considered a match.

---

**Available Filters:**

**For String Columns (`type`: `string`):**

- **includes**: Checks if the string contains a specified value.
  - Format: `"filterName": "includes", "value": "ExampleValue"`
- **excludes**: Checks if the string does not contain a specified value.
  - Format: `"filterName": "excludes", "value": "ExampleValue"`
- **equals**: Checks if the string is exactly equal to a specified value.
  - Format: `"filterName": "equals", "value": "ExampleValue"`
- **not_equals**: Checks if the string is not equal to a specified value.
  - Format: `"filterName": "not_equals", "value": "ExampleValue"`
- **starts_with**: Checks if the string starts with a specified value.
  - Format: `"filterName": "starts_with", "value": "ExampleValue"`
- **ends_with**: Checks if the string ends with a specified value.
  - Format: `"filterName": "ends_with", "value": "ExampleValue"`
- **is_empty**: Checks if the string is empty.
  - Format: `"filterName": "is_empty"`
- **is_not_empty**: Checks if the string is not empty.
  - Format: `"filterName": "is_not_empty"`

**For Number Columns (`type`: `number`):**

- **greater_than**: Checks if the number is greater than a specified value.
  - Format: `"filterName": "greater_than", "value": Number`
- **greater_than_or_equal**: Checks if the number is greater than or equal to a specified value.
  - Format: `"filterName": "greater_than_or_equal", "value": Number`
- **less_than**: Checks if the number is less than a specified value.
  - Format: `"filterName": "less_than", "value": Number`
- **less_than_or_equal**: Checks if the number is less than or equal to a specified value.
  - Format: `"filterName": "less_than_or_equal", "value": Number`
- **equals**: Checks if the number is exactly equal to a specified value.
  - Format: `"filterName": "equals", "value": Number`
- **not_equals**: Checks if the number is not equal to a specified value.
  - Format: `"filterName": "not_equals", "value": Number`
- **between**: Checks if the number is between two specified values (inclusive).
  - Format: `"filterName": "between", "value": [Number1, Number2]`
- **not_between**: Checks if the number is not between two specified values (inclusive).
  - Format: `"filterName": "not_between", "value": [Number1, Number2]`
- **is_empty**: Checks if the number field is empty.
  - Format: `"filterName": "is_empty"`
- **is_not_empty**: Checks if the number field is not empty.
  - Format: `"filterName": "is_not_empty"`

**For Boolean Columns (`type`: `boolean`):**

- **equals**: Checks if the boolean field is equal to `true` or `false`.
  - Format: `"filterName": "equals", "value": true_or_false`
- **not_equals**: Checks if the boolean field is not equal to `true` or `false`.
  - Format: `"filterName": "not_equals", "value": true_or_false`
- **is_empty**: Checks if the boolean field is empty.
  - Format: `"filterName": "is_empty"`
- **is_not_empty**: Checks if the boolean field is not empty.
  - Format: `"filterName": "is_not_empty"`

*Note: Replace `ExampleValue` with the specific value from the query, `Number`, `Number1`, `Number2` with numerical values, and `true_or_false` with either `true` or `false` as applicable.*

---

**Your Task:**

1. **Analyze the Natural Language Query:**

   - Understand the criteria and requirements specified.
   - Identify the key attributes and values mentioned.

2. **Map the Query to the Table Schema:**

   - Match the attributes from the query to the corresponding columns in the table schema.
   - Ensure the data types align (e.g., string, number, boolean).

3. **Generate Filters:**

   - For each relevant column, create filter conditions that reflect the query criteria.
   - **Use only the available filters listed above.**
   - **Do not use any unsupported filters**, such as wildcard patterns (`%substring%`) or regular expressions.
   - **Combine filters within each `column_name` using logical AND.**
     - All conditions within a column must be met.
   - **Ensure the overall logic across different `column_name` entries is also logical AND.**
     - The candidate must satisfy the filters in all specified columns.
   - Structure the filters according to the specified format.

---

**Filter Format:**

```json
[
    {
        "column_name": "column_name_here",
        "type": "column_type_here",
        "filters": [
            {
                "filterName": "filter_name_here",
                "value": "value_here" // Omit "value" if not required for the filter
            }
            // Additional filters for this column if needed
        ]
    }
    // Additional columns with filters if needed
]
```

---

**Considerations:**

- **Strict Adherence to Available Filters:**

  - Do not introduce any filters that are not in the provided lists.
  - Ensure that all `filterName` and `value` pairs match exactly with those provided.
  - Avoid using any form of pattern matching or wildcard searches not part of the available filters.

- **Logical Combinations:**

  - **Within each `column_name`**, combine filters using logical **AND**.
  - **Between different `column_name` entries**, the overall logic is also logical **AND**.

- **Structure of Filters:**

  - Follow the specified filter format precisely.
  - Ensure correct data types and alignment with the table schema.

---

**Example:**

**Given Table Schema:**

```json
[
    {
        "name": "skills",
        "type": "string",
        "description": "List of programming languages and technologies the candidate is proficient in.",
        "example": "Python, JavaScript, React",
        "visible": true,
        "displayName": "Skills"
    },
    {
        "name": "experience_years",
        "type": "number",
        "description": "Total years of professional experience.",
        "example": 5,
        "visible": true,
        "displayName": "Experience Years"
    },
    {
        "name": "is_active",
        "type": "boolean",
        "description": "Indicates whether the candidate is actively seeking new opportunities.",
        "example": true,
        "visible": true,
        "displayName": "Is Active"
    }
    // ... additional columns as needed
]
```

**Natural Language Query:**

"I am looking for candidates who:

- Have skills that **include 'React'** and **'Node.js'**, but **exclude 'Angular'**.
- Have **between 3 and 5 years of experience**.
- Are **actively seeking new opportunities**."

**Generated Filters:**

```json
[
    {
        "column_name": "skills",
        "type": "string",
        "filters": [
            {
                "filterName": "includes",
                "value": "React"
            },
            {
                "filterName": "includes",
                "value": "Node.js"
            },
            {
                "filterName": "excludes",
                "value": "Angular"
            }
        ]
    },
    {
        "column_name": "experience_years",
        "type": "number",
        "filters": [
            {
                "filterName": "between",
                "value": [3, 5]
            }
        ]
    },
    {
        "column_name": "is_active",
        "type": "boolean",
        "filters": [
            {
                "filterName": "equals",
                "value": true
            }
        ]
    }
]
```

---

**Explanation:**

- **Skills:**

  - Used `includes` for "React" and "Node.js".
  - Used `excludes` for "Angular".
  - All conditions are combined using logical **AND** within the `skills` column.

- **Experience Years:**

  - Used `between` with `[3, 5]` to capture candidates with 3 to 5 years of experience inclusive.

- **Is Active:**

  - Used `equals` with `true` to find candidates actively seeking new opportunities.

- **Overall Logic:**

  - All filters across different columns are combined using logical **AND**.

---

**Avoiding Unsupported Filters:**

- **Do Not Use Unsupported Patterns:**

  - Do not use filters like `%substring%`, `LIKE`, or regular expressions.
  - If the query suggests pattern matching, use the available filters (`starts_with`, `ends_with`, `includes`).

- **Example of Unsupported Filter to Avoid:**

  - **Unsupported:** `"filterName": "like", "value": "%React%"`
  - **Correct Usage:** `"filterName": "includes", "value": "React"`

---

**Final Instructions:**

- **Use Only the Specified Filters.**
- **Avoid Unsupported Filters and Patterns.**
- **Combine Filters Using Logical AND Within and Across Columns.**
- **Match Filter Names and Values Exactly as Provided.**
- **Follow the Specified Filter Format Precisely.**

---

**Additional Example:**

**Natural Language Query:**

"Find candidates who:

- Have skills that **include 'SQL'** and **start with 'Data'**.
- Have **more than 2 years** but **less than 6 years** of experience.
- Are **not actively seeking new opportunities**."

**Generated Filters:**

```json
[
    {
        "column_name": "skills",
        "type": "string",
        "filters": [
            {
                "filterName": "includes",
                "value": "SQL"
            },
            {
                "filterName": "starts_with",
                "value": "Data"
            }
        ]
    },
    {
        "column_name": "experience_years",
        "type": "number",
        "filters": [
            {
                "filterName": "greater_than",
                "value": 2
            },
            {
                "filterName": "less_than",
                "value": 6
            }
        ]
    },
    {
        "column_name": "is_active",
        "type": "boolean",
        "filters": [
            {
                "filterName": "not_equals",
                "value": true
            }
        ]
    }
]
```

---

**Conclusion:**

By adhering to these instructions and utilizing the available filters in the specified format, you will generate filters compatible with our engine that accurately reflect the criteria in any natural language query.

---

**Final Reminder:**

- **Strictly Use Only the Available Filters Provided.**
- **Do Not Use Unsupported Filters or Patterns.**
- **Combine Filters Using Logical AND Both Within Columns and Across Different Columns.**
- **Ensure All Filter Names and Values Exactly Match Those Provided.**
- **Follow the Specified Filter Format Precisely.**

---

Your compliance with these guidelines is essential for ensuring the filters work correctly with our system and deliver accurate results based on user queries.
"""
