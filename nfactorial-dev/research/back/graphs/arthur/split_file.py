import json
from graphs.base import AgentGraph
from models import File, FileType
from sqlalchemy import select, func
from graphs.common.file_processing.prompting import PromptingNode
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage

from models.agent import Agent
import uuid

from graphs.common.file_processing.parsing import FileParsing

from redis.lock import Lock

from tasks.agent_tasks import process_file_task, mass_process_file_task, table_parse_file_task
import tiktoken

class SplitFile(AgentGraph):

    graph_version = "split_file"

    def run(self, file_id: str):

        file = self.db.execute(select(File).filter_by(id=file_id)).scalars().one()

        self.run_node(FileParsing, file)

        encoding = tiktoken.get_encoding("cl100k_base")
        def get_number_of_tokens(text):
            if not text:
                return 0
            return len(encoding.encode(text))

        try:
            object = json.loads(file.content)
        except json.JSONDecodeError:
            model = AzureChatOpenAI(
                azure_deployment="gpt-4o",
                api_version="2024-08-01-preview",
                temperature=0.2,
            )

            prefix_content = file.content
            while get_number_of_tokens(prefix_content) > 60000:
                prefix_content = prefix_content[:-10000]

            instructions = model.invoke([HumanMessage(f"""
You are given a preview of unstructured data. 
I need you to understand what is in the preview and come up with a schema to split the data into a json list.
Format your answer like this:
<example>
The data contains information about people's work profiles.
Use the following schema for each object when splitting the data into a json list.
The schema contains description of each field.
<schema>
[
    {{
        "name": "name",
        "description": "Candidate's full name. All fields can be null.",
        "type": "string",
        "example": "Alen Smith"
    }},
    {{
        "name": "skills",
        "description": "Indicates the candidate's skills in enumerated array string. All fields can be null.",
        "type": "string",
        "example": false
    }},
    {{
        "name": "open_to_work",
        "description": "Indicates if the candidate is open to work (true/false). All fields can be null.",
        "type": "boolean",
        "example": true
    }},
    {{
        "name": "working_experience_years",
        "description": "Indicates the candidate's years of working experience. All fields can be null.",
        "type": "number",
        "example": 5
    }}
]
</schema>
</example>
                                                      
<data-preview>
{prefix_content}
</data-preview>
""")]).content
            
            schema = instructions.split("<schema>")[1].split("</schema>")[0].strip()
            schema = json.loads(schema)
            
            content_chunks = []
            remaining_content = file.content
            
            while remaining_content:
                chunk = remaining_content
                while get_number_of_tokens(chunk) > 10000:
                    chunk = chunk[:-1000]  # Remove 1000 chars at a time until under token limit
                
                content_chunks.append(chunk)
                remaining_content = remaining_content[len(chunk):]

            object = []

            for chunk in content_chunks:

                response = model.invoke([HumanMessage(f"""
You are given an unstructured data. 
I need you to split the data into a list of json objects.

{instructions}

<data>
{chunk}
</data>

You must wrap your answer in ```json code block. For example: 
```json
[
    {{
        "name": "John Doe",
        "skills": "Java, Python, SQL, C++",
        "open_to_work": true,
        "working_experience_years": 5
    }},
    {{
        "name": "Alice Johnson",
        "skills": "PHP, iOS",
        "open_to_work": true,
        "working_experience_years": 2
    }},
]
```
""")]).content
                

                try:
                    items = response.split("```json")[1].split("```")[0].strip()
                    items = json.loads(items)
                    object.extend(items)
                except json.JSONDecodeError:
                    continue

        the_list = None
        if isinstance(object, dict):
            for key, value in object.items():
                if isinstance(value, list):
                    the_list = value if the_list is None or len(the_list) < len(value) else the_list
        elif isinstance(object, list):
            the_list = object

        self.db.delete(file)
        
        self.agent.criteria = schema
        self.agent.actual_criteria = schema
        self.agent.parsed_files_count = self.agent.total_files_count + len(the_list)
        self.agent.total_files_count = self.agent.total_files_count + len(the_list)

        self.db.commit()

        for the_item in the_list:
            file_name = next(iter(the_item.values()))
            content = json.dumps(the_item)
            file_bytes = content.encode('utf-8')
            file_id = str(uuid.uuid4())
            the_item["_metadata"] = {
                "id": file_id,
                "name": file_name,
            }
            row = File(
                id=file_id,
                agent_id=self.agent.id,
                file_type=FileType.FILE,
                file_name=file_name,
                file_bytes=file_bytes,
                content=content,
                content_summary=content,
                jsonb=the_item,
                progress=100
            )
            self.db.add(row)
            self.db.commit()

        self.run_node(PromptingNode, self.agent.id)
