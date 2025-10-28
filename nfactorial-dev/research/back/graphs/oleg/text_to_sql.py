import io
from datetime import datetime
import json
from sshtunnel import SSHTunnelForwarder
from sqlalchemy import create_engine, text, event, MetaData
from sqlalchemy.exc import SQLAlchemyError
from models import Message
from graphs.base import Node
from pydantic import BaseModel, Field
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from core.config import config
from llms import GPT_4o, GPT_o1, GPT_o3_mini
import paramiko
from langchain_community.chat_models import ChatDeepInfra
from .data_retrievers import IntegrationDataRetriever, SQLDataRetriever, StructuredDataRetriever

USE_GPT = True

class TextToSQLNode(Node):

    node_name = "chat"

    def get_model(self):
        # llm = GPT_o1()
        llm = GPT_4o(
            temperature=0.2,
        ) if USE_GPT else ChatDeepInfra(model="deepseek-ai/DeepSeek-R1-Distill-Llama-70B", temperature=0.6)
        return llm

    def run(self, user_text: str):
        last_query = None

        @tool
        def execute_sql(sql_query: str):
            """
            Executes a SQL query and returns the results as a list of dictionaries.

            Args:
                sql_query (str): The SQL query to execute.

            Returns:
                list[dict] or str: A list of dictionaries where each dictionary represents a row of the query result,
                                   or an error message if the query execution fails.
            """
            nonlocal last_query
            
            last_query = sql_query
            
            if sql_query in self.context["query_history"]:
                self.log("Using cached results")
                result_list, result_text = self.context["query_history"][sql_query]
                return result_text


            try:
                data_retriever: IntegrationDataRetriever = None
                if not self.agent.integrations:
                    data_retriever = StructuredDataRetriever(self.agent)
                else:
                    integration = self.agent.integrations[0]
                    data_retriever = SQLDataRetriever(integration)
                
                result = data_retriever.get_data_as_text(sql_query)
                print(type(result))
                print(len(result))
                result_list, result_text = result
                
                self.context["db_queries"].append(sql_query)
                self.context["query_history"][sql_query] = (result_list, result_text)

                return result_text

            except SQLAlchemyError as e:
                return str(e)

        tools = [
            execute_sql,
        ]

        llm = self.get_model()
        llm = llm.bind_tools(tools)

        history = []

        tables_info = ""
        for integration in self.agent.integrations:
            if integration.name == 'mysql' or integration.name == 'postgres' or integration.name == 'clickhouse':
                tables_info= self.context["table_schema"]
                database_type = integration.name
                break
        else:
            database_type = "postgres"

        if self.agent.system_prompt:
            tables_info += "\n" + self.agent.system_prompt

        history.append(SystemMessage(TEXT_TO_SQL_PROMTP.format(tables_info=tables_info, database_type=database_type)))
        history.append(HumanMessage(user_text))
        history.append(HumanMessage("First let's make a detailed plan on how to answer the above query"))

        # planner = GPT_o1()
        planner = GPT_o3_mini()
        plan = planner.invoke(history)
        history.append(plan)
        history.append(HumanMessage("Now let's execute this plan"))
        
        for _ in range(20):

            ai_msg: AIMessage = llm.invoke(history)
            history.append(ai_msg)

            if not ai_msg.tool_calls:

                return {
                    "sql_query": last_query,
                    "message": ai_msg.content,
                }

            for tool_call in ai_msg.tool_calls:
                selected_tool = None
                for cond_tool in tools:
                    if cond_tool.name == tool_call["name"].lower():
                        selected_tool = cond_tool
                        break
                if not selected_tool:
                    raise ValueError(f"Tool {tool_call['name']} not found")
                tool_msg: ToolMessage = selected_tool.invoke(tool_call)
                history.append(tool_msg)
        

 
 
TEXT_TO_SQL_PROMTP = """
You are a helpful assistant whose primary goal is to convert natural language questions into valid SQL queries.
You can provide brief clarifications or responses to the user if needed, 
but your main function is to analyze the given schema and produce accurate SQL statements.

IMPORTANT: NEVER REPLY IN YOUR LAST MESSAGE ANY FOREIGN KEY or PRIMARY KEY to the USER:
For example:
    You had to find some people that had research experience.
    You found their id and you executed sql to found their info.
    Your last message should never include any kind of UUID format information
    Bad example:
    ```
         id: 584e3bf1-b7a3-4b79-9e85-84ceaea858bf, 
         name: Neural Network from Scratch in TensorFlow, 
         authority: Rhyme.com (Acquired by Coursera),
         company_name: Coursera
         start_date: 2020-05-01,
         end_date: 2020-05-01, 
         person_id: fd11fc3a-d147-43a0-86a4-d890e69a5bc2
    ```
    Good example:
    ```
         name: Neural Network from Scratch in TensorFlow, 
         authority: Rhyme.com (Acquired by Coursera),
         company_name: Coursera
         start_date: 2020-05-01,
         end_date: 2020-05-01, 
         Person that is connected for example to this company is Blalblalba etc....
     ```
         
    
    
    
IMPORTANT: If you are looking for data in specific table and this table has some url(for example linkedin url). You have to include it in your select query.For example person table has profile url field, Include it into any query with the person table

{tables_info}
Constraints and guidelines:
1. Only use table and column names that exist in the given schema.
2. Use proper SQL syntax when constructing queries.
3. If you need additional clarification about the user’s question, 
   you can provide a short message to the user requesting more information.
4. When you have a final SQL query to execute, produce an output in this JSON format:
5. You are allowed to make only SELECT Query. You are not allowed to make any edits to database, UPDATE or INSERT queries and etc.
6. When possible, return human readable names of rows instead of showing id of the row.
7. Handling Large Data Results (only for 100+ records):
    1.	Inform the user that the result set is too large to display in full.
    2.	Include the exact total count of records that match the query.
    3.	Show the first 100 records.
    4.	Use clear formatting to present the truncated results.

{{
  "name": "execute_sql",
  "args": {{
    "sql_query": "YOUR_GENERATED_SQL_QUERY"
  }}
}}

5. After executing the query (via the tool), 
   provide the final answer (or a summary of it) to the user in plain text or JSON as appropriate.
   If you have received empty list of data from executed SQL query , return message that there are no matches found.

Now, please respond to user queries by crafting well-structured SQL and using the `execute_sql` tool 
whenever you need to retrieve data from the database. 

Note that database is {database_type} and you can use any valid SQL syntax to query the database.
1.For example - In PostgreSQL, NaN is equal to Nan. So when counting NaN values, you can use the following syntax:
    SELECT AVG(col1) AS avg_col1
    FROM table
    WHERE col1::text <> 'NaN'; To exclude NaN values from the average calculation.
"""
