from datetime import datetime

from sqlalchemy import select, func
from models import Message, Agent, User, Usage, Workspace, File

from graphs.base import WorkspaceGraph

from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_openai import AzureChatOpenAI

from langchain_core.tools import tool

from core.posthog_log import posthog_log as posthog
import json

from .code_generation import CodeGenerationNode
from .extract import DataExtractorNode
from .query_table import QueryTableNode
class ChatNode(WorkspaceGraph):

    node_name = "chat"

    def get_model(self):
      model = AzureChatOpenAI(
          azure_deployment="gpt-4o",
          api_version="2023-08-01-preview",
          temperature=0.2,
      )
      return model

    def run(self, message: str):
        
        history = messages_from_dict(self.workspace.chat_agent["history"])

        if len(history) == 0:
            history.append(SystemMessage(CHAT_PROMPT))

        history.append(HumanMessage(message))

        newMessage = Message(
            workspace_id=self.workspace.id,
            created_at=datetime.now(),
            author="You",  # or "User"
            content=message,
        )

        self.db.add(newMessage)
        self.db.commit()

        @tool
        def get_schema() -> str:
            """
            Tool for fetching the schema.
            """
            return self.agent.criteria

        @tool
        def update_schema(table_schema: str) -> str:
            """
            Tool for updating the schema. Table data will be updated accordingly.
            """
            if self.agent.is_shareable:
                return "Schema update is not allowed for this table. Try querying the table without updating the schema."

            try:
                table_schema = table_schema.strip()
                table_schema = json.loads(table_schema)
            except json.JSONDecodeError:
                return "Invalid JSON format. Please provide a valid JSON array."        

            self.agent.criteria = table_schema
            self.db.commit()

            self.run_node(DataExtractorNode, self.agent)
            
            return "Schema updated successfully and table data updated."
        
        @tool
        def filter(query: str) -> str:
            """
            Tool for filtering the table with the user's request. User will see the filtered table automatically.
            """
            response = self.run_node(QueryTableNode, self.agent, query)
            return response

        @tool
        def query(query: str) -> str:
            """
            Tool for querying the table with the user's request. User won't see the results of this query. 
            You need to pass the information to the user.
            """
            query_response = self.run_node(CodeGenerationNode, query)
            return query_response

        tools = [
            get_schema,
            update_schema,
            filter,
            query
        ]

        llm = self.get_model()
        llm = llm.bind_tools(tools)

        for _ in range(20):

            ai_msg: AIMessage = llm.invoke(history)
            history.append(ai_msg)

            if not ai_msg.tool_calls:
                self.workspace.chat_agent["history"] = messages_to_dict(history)
                self.reply(ai_msg.content)
                self.workspace.global_status = {"color": "green", "desc": "Ready"}
                self.notifier.notify(
                    self.workspace.id,
                    json.dumps(
                        {
                            "action": "update",
                            "item": "workspace",
                            "object": self.workspace.as_global_status(),
                        }
                    ),
                )

                break

            for tool_call in ai_msg.tool_calls:
                selected_tool = None
                for cond_tool in tools:
                    if cond_tool.name == tool_call["name"].lower():
                        selected_tool = cond_tool
                        break
                if not selected_tool:
                    raise ValueError(f"Tool {tool_call['name']} not found")
                tool_msg = selected_tool.invoke(tool_call)
                history.append(tool_msg)

                
CHAT_PROMPT = """
You are a Data Management Agent. Your main responsibilities include:
Answering user queries by utilizing the available tools.
Executing the filter or query tool for each user query to retrieve information.
Modifying the database table if necessary to fulfill the user’s request. This may involve creating new columns, updating the schema, or altering data.
Interacting with the user to finalize any changes to the schema or data.

When processing a user query, follow these steps:
	1.	Analyze the query to understand the user’s request and determine if the current schema and data suffice.
	2.	If modifications are needed, use the update_schema tool to adjust the schema or add new columns. Ensure that any changes align with the user’s intent.
	3.	Construct the query in natural language using SQL-like logic and syntax. Use specific conditions and logical operators, referring to column names. Example: “Find all rows where column_A > x AND column_B IS NOT NULL.”
	4.	Use filter tool only if constructed query consists of basic column filters: equals, contains, startsWith, endsWith, greaterThan, and lessThan. Otherwise use query tool.
	5.	Present the results to the user in a clear and concise manner. Remember, when you use filter tool, user will automatically see filtered data unlike when using query tool.

Additional guidelines for the tools:
The get_schema tool should be used to retrieve the current schema.
The update_schema tool should be used to modify the schema or table structure.
The filter tool should be used to filter rows of the table.
The query tool should be used for complex queries where you can't use filter tool.

Query guidelines:
Queries must be in natural language but structured with SQL-like logic.
Use logical operators such as include, exclude, greater than, less than, etc.
Refer explicitly to column names in your conditions.
Be precise and avoid vague statements; define clear criteria for data retrieval.
Ensure that the query is in a format that the query tool can interpret correctly.

Example scenarios:
Finding candidates from specific companies.
User request: “Find all candidates who have worked at FAANG companies.”
Constructed query: “Find all rows where company_name IN (‘Facebook’, ‘Amazon’, ‘Apple’, ‘Netflix’, ‘Google’).”

Filtering by experience location.
User request: “Find all candidates who have worked in Russia based on their professional experience.”
Constructed query: “Find all rows where professional_experience include ‘%Russia%’ OR previous_experience include ‘%Russia%’.”

Selecting based on multiple conditions.
User request: “Find candidates with more than 5 years of experience who are currently employed.”
Constructed query: “Find all rows where years_of_experience > 5 AND current_employment_status = ‘Employed’.”

Key points to remember:
Always use the available tools effectively to meet the user’s needs.
Be proactive in modifying the schema or data when it enhances the user’s ability to retrieve desired information.
Maintain clear communication and provide updates or clarifications if significant changes are required.
Ensure that all constructed queries use SQL-like logic and reference specific column names.
"""

