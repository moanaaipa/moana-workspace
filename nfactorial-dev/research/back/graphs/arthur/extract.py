from copy import deepcopy
import json

from langchain_openai import AzureChatOpenAI
from graphs.base import Node, WorkspaceGraph
from models import File, FileType
from models.workspace import TABLE_COLUMN_MIN_WIDTH, TABLE_COLUMN_MAX_WIDTH, TABLE_COLUMN_WIDTH_ROW_MULTIPLIER, TABLE_COLUMN_WIDTH_OFFSET
from sqlalchemy import select, func

from models.agent import Agent

from graphs.common.file_processing.parsing import FileParsing

from redis.lock import Lock

from tasks.agent_tasks import mass_process_file_task
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, AIMessageChunk
from sqlalchemy.orm.attributes import flag_modified
from tasks.agent_tasks import table_parse_file_task

from dateutil.relativedelta import relativedelta


class DataExtractorNode(Node):

    node_name = "Extracting data from files"

    def run(self, agent: Agent):
        self.log("Extracting data from files")

        current_schema = deepcopy(agent.actual_criteria)
        required_schema = deepcopy(agent.criteria)

        unchanged_fields = []
        for field in current_schema:
            if field in required_schema:
                unchanged_fields.append(field)

        fields_to_remove = current_schema
        fields_to_add = required_schema

        for field in unchanged_fields:
            fields_to_remove.remove(field)
            fields_to_add.remove(field)

        files = (
            self.db.execute(select(File).filter_by(agent_id=agent.id)).scalars().all()
        )

        def build_chain(files):
            from celery import group

            return group(
                [
                    table_parse_file_task.s(
                        self.workspace.id, file.id, fields_to_remove, fields_to_add
                    )
                    for file in files
                ]
            )

        number_of_workers = 2

        eta = (len(files) * 2) // number_of_workers  # Estimated time in seconds
        intervals = ["days", "hours", "minutes", "seconds"]
        eta_ai = relativedelta(seconds=eta)
        eta_ai_str = " ".join(
            "{} {}".format(getattr(eta_ai, k), k)
            for k in intervals
            if getattr(eta_ai, k)
        )
        eta_human = relativedelta(seconds=eta * 60)
        eta_human_str = " ".join(
            "{} {}".format(getattr(eta_human, k), k)
            for k in intervals
            if getattr(eta_human, k)
        )

        if eta > 30:
            self.reply(
                f"Your request will be ready in approximately {eta_ai_str}. A human would take {eta_human_str} of focused work without any breaks."
            )

        answers = []

        chunk_size = len(files) // number_of_workers
        chunk_size = max(chunk_size, 1)
        query_chunks = [
            files[i : i + chunk_size] for i in range(0, len(files), chunk_size)
        ]

        results = []
        for query_chunk in query_chunks:
            chain = build_chain(query_chunk)
            if chain:
                results.append(chain.apply_async())

        for result in results:
            answers += result.get(disable_sync_subtasks=False)

        agent.actual_criteria = agent.criteria
        # TODO fix this code
        flag_modified(agent, "actual_criteria")
        self.db.commit()


class DataExtractorGraph(WorkspaceGraph):
    
    node_name = "Extracting data from files"
    
    def run(self):
        self.run_node(DataExtractorNode, self.agent)


class FileDataExtractorGraph(WorkspaceGraph):

    node_name = "Extracting data from file"

    def get_model(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o-mini",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model
    
    def stream_data(self, messages):
        llm = AzureChatOpenAI(
            azure_deployment="gpt-4o-mini",
            api_version="2023-08-01-preview",
            temperature=0.2,
            streaming=True,
        )

        response = AIMessageChunk("")
        previous_dict = {}
        current_dict = {}
        streamed_keys = set()
        for chunk in llm.stream(messages):
            response += chunk

            if "```json" not in response.content:
                continue

            text = response.content.split("```json")[1].strip()

            current_dict = {}
            while len(text) > 0:
                try:
                    current_dict = json.loads(text + "}")
                    break
                except:
                    text = text[:-1]
                    pass
            
            if current_dict and len(previous_dict) < len(current_dict):
                keys_to_stream = set(previous_dict.keys()) - streamed_keys
                for key in keys_to_stream:
                    streamed_keys.add(key)
                    yield key, current_dict[key]

            previous_dict = current_dict

            if "```" in text:
                break

        keys_to_stream = set(previous_dict.keys()) - streamed_keys
        for key in keys_to_stream:
            streamed_keys.add(key)
            yield key, current_dict[key]

    def extract_data(self, data: str, fields: list[dict]):
        if len(fields) == 0:
            return {}

        llm = self.get_model()

        messages = [
                SystemMessage(
                    """
You are tasked with parsing a text file (such as a resume, CV, or any document) and extracting specific information based on the provided fields schema. T
he extracted data should be accurate, match the specified data types, and be formatted as per the examples.
Please return only the JSON response, wrapped in a markdown code block using triple backticks with the label "json". Do not include any additional text.
"""
                ),
                HumanMessage(
                    """
Content: 
<content>
John Doe is a Senior Software Engineer with 5 years of professional experience. 
He holds a Bachelor of Science in Computer Science from XYZ University. 
John is proficient in Java, Python, SQL, and C++. One of his notable projects includes developing an e-commerce website using Java and the Spring Framework. 
He is an Oracle Certified Java Programmer and is fluent in English and Spanish. John is currently available to start a new position immediately.
</content>
Data Fields:
<fields>
[
  {
    "name": "name",
    "description": "Candidate's full name. All fields can be null.",
    "type": "string",
    "example": "Alen Smith"
  },
  {
    "name": "skills",
    "description": "Indicates the candidate's skills in enumerated array string. All fields can be null.",
    "type": "string",
    "example": false
  },
  {
    "name": "open_to_work",
    "description": "Indicates if the candidate is open to work (true/false). All fields can be null.",
    "type": "boolean",
    "example": true
  },
    {
    "name": "working_experience_years",
    "description": "Indicates the candidate's years of working experience. All fields can be null.",
    "type": "number",
    "example": 5
  }
]
</fields>
"""
                ),
                AIMessage(
                    """
```json
{
    "name": "John Doe",
    "skills": "Java, Python, SQL, C++",
    "open_to_work": true,
    "working_experience_years": 5
}
```
"""
                ),
                HumanMessage(
                    f"""
Content:
<content>
{data}
</content>
Data Fields:
<fields>
{json.dumps(fields, indent=4)}
</fields>
"""
                ),
        ]
        
        should_stream = False
        if should_stream:
            for key, value in self.stream_data(messages):
                yield key, value
        else:
            llm_response = llm.invoke(messages).content
            if "```json" not in llm_response:
                raise ValueError("LLM response does not contain a JSON code block.")
            json_block = llm_response.split("```json")[1].split("```")[0].strip()
            try:
                columns = json.loads(json_block)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON returned by LLM: {json_block}") from e

            for key, value in columns.items():
                yield key, value

    def update_file(
        self, file: File, fields_to_remove: list[dict], fields_to_add: list[dict]
    ):
        current_fields: dict = file.jsonb
        if not current_fields:
            current_fields = {}

        for field in fields_to_remove:
            current_fields.pop(field["name"], None)

        for field in fields_to_remove:
            self.notifier.notify(
                self.workspace.id,
                json.dumps(
                    {
                        "action": "delete",
                        "item": "cell",
                        "object": {
                            "file_id": file.id,
                            "field": field["name"],
                        }
                    }
                ),
            )

        new_fields = {}
        for field, value in self.extract_data(file.content, fields_to_add):
            new_fields[field] = value
            value_width = len(str(value)) * TABLE_COLUMN_WIDTH_ROW_MULTIPLIER + TABLE_COLUMN_WIDTH_OFFSET
            value_width = min(max(value_width, TABLE_COLUMN_MIN_WIDTH), TABLE_COLUMN_MAX_WIDTH)

            self.notifier.notify(
                self.workspace.id,
                json.dumps(
                    {
                        "action": "update",
                        "item": "cell",
                        "object": {
                            "file_id": file.id,
                            "field": field,
                            "value": value,
                            "width": value_width,
                        }
                    }
                ),
            )

        current_fields.update(new_fields)

        current_fields["_metadata"] = {
            "id": file.id,
            "name": file.file_name,
        }

        # fill in missing fields
        for field in fields_to_add:
            if field["name"] not in current_fields:
                current_fields[field["name"]] = None

        file.jsonb = current_fields
        # TODO fix this code
        flag_modified(file, "jsonb")

        self.log(f"Extracted data: {json.dumps(file.jsonb, indent=4)}")

        self.db.commit()

    def run(
        self, file_id: str, fields_to_remove: list[dict], fields_to_add: list[dict]
    ):
        file = self.db.execute(select(File).filter_by(id=file_id)).scalar()
        self.update_file(file, fields_to_remove, fields_to_add)
