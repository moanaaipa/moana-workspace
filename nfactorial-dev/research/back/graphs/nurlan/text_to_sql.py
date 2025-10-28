from datetime import datetime
import json

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from models import Message
from graphs.base import Node
from pydantic import BaseModel, Field
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from core.config import config
from llms import GPT_4o, GPT_o1
from langchain_community.chat_models import ChatDeepInfra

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
        
        connection_string = config.KAZDEVS_DB_URL

        last_query = None

        @tool
        def execute_sql(sql_query: str):
            """
            Executes a SQL query and returns the results as a list of dictionaries.

            Args:
                sql_query (str): The SQL query to execute.

            Returns:
                list[dict]: A list of dictionaries where each dictionary represents a row of the query result,
                           with column names as keys and row values as values.
                           Returns error message if query execution fails.
            """
            nonlocal last_query
            try:
                # Create a SQLAlchemy engine
                engine = create_engine(connection_string)

                # Connect to the database
                with engine.connect() as connection:
                    # Execute the query
                    result = connection.execute(text(sql_query))
                    last_query = sql_query
                    # Fetch all results and return as a list of dictionaries
                    result_list =  list(result.mappings())
                    
                    limit = 50
                    
                    if len(result_list) > limit:
                        return f"Result is too long. Total length: {len(result_list)}. Result: {str(result_list[:limit])}... Too long to display."
                    
                    if len(result_list) == 0:
                        return "No records found. Try different approach."

                    return result_list

            except SQLAlchemyError as e:
                return str(e)

        tools = [
            execute_sql,
        ]

        llm = self.get_model()
        llm = llm.bind_tools(tools)

        history = []
        
        history.append(SystemMessage(TEXT_TO_SQL_PROMTP))
        history.append(HumanMessage(user_text))
        history.append(HumanMessage("First let's make a detailed plan on how to answer the above query"))

        planner = GPT_o1()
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
You are a helpful assistant whose primary goal is to convert natural language questions into valid SQL queries against the 'public' schema. 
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

You have the following tables in the 'public' schema:

1. certificate
   - Columns:
       - id (uuid, not null)
       - name (character varying, nullable)
       - authority (character varying, nullable)
       - company_name (character varying, nullable)
       - start_date (date, nullable)
       - end_date (date, nullable)
       - person_id (uuid, nullable)
   - Sample data of how a row might look:
       - id: 584e3bf1-b7a3-4b79-9e85-84ceaea858bf, 
         name: Neural Network from Scratch in TensorFlow, 
         authority: Rhyme.com (Acquired by Coursera),
         company_name: Coursera
         start_date: 2020-05-01,
         end_date: 2020-05-01, 
         person_id: fd11fc3a-d147-43a0-86a4-d890e69a5bc2
       - ...

2. company
   - Columns:
       - id (uuid, not null)
       - name (character varying, nullable)
       - industry (character varying, nullable)
       - description (text, nullable)
       - location (character varying, nullable)
       - linkedin_url (character varying, nullable)
       - number_of_employees (character varying, nullable)
   - Sample data of how a row might look:
       - id: 777ddc29-f829-4c46-b739-c60b8ecb83cf, 
         name: AO Home Credit Bank Kazakhstan, 
         industry: Banking, 
         description: Speech related tasks for Machine/Deep Learning (DSP, VAD, STT, TTS, diarization, etc.,
         location: Almaty, Kazakhstan, 
         linkedin_url: https://linkedin.com/company/hcbkz/
         number_of_employees: 10001
       - ...

3. education
   - Columns:
       - id (uuid, not null)
       - school_name (character varying, nullable)
       - degree (character varying, nullable)
       - description (text, nullable)
       - grade (character varying, nullable)
       - activities (text, nullable)
       - field_of_study (character varying, nullable)
       - start_date (date, nullable)
       - end_date (date, nullable)
       - person_id (uuid, nullable)
   - Sample data of how a row might look:
       - id: b182bc9a-21f6-4d4a-ab10-4dbc879e3da3, 
         school_name: International Information Technologies University, 
         degree: Bachelor of Applied Science - BASc,
         description: Privileged to be 1 of 500 students who won fully funded national scholarship (<10% acceptance rate).
         grade: 3.54 Cumulative GPA / 3.94 Major GPA.
         activities: Elected as Ministry of Sports and Athletic Activities of University Student Government.
         field_of_study: Management Information Systems, 
         start_date: 2019-01-01, 
         end_date: 2023-01-01, 
         person_id: 028d9f21-6982-40a9-aca4-be46ca939e41
       - ...

4. honor
   - Columns:
       - id (uuid, not null)
       - title (character varying, nullable)
       - description (text, nullable)
       - issuer (character varying, nullable)
       - issued_on (date, nullable)
       - person_id (uuid, nullable)
   - Sample data of how a row might look:
       - id: a79dd9ed-d73b-48de-8d1c-266af93eedcb, 
         title: Bolashak International Scholarship,
         description: Won Government Scholarship "Bolashak", which fully covered my MSc degree education  
         issuer: Government of the Republic of Kazakhstan, 
         issued_on: 2011-01-01, 
         person_id: 8b9ed6bc-d297-4c39-9d70-5d072d667fc8
       - ...

5. language
   - Columns:
       - id (uuid, not null)
       - person_id (uuid, nullable)
       - language_name (character varying, nullable)
       - proficiency (character varying, nullable)
   - Sample data of how a row might look:
       - id: 463829db-b248-4d77-9f12-62d9930ce908, 
         language_name: English, 
         proficiency: Intermediate, 
         person_id: 028d9f21-6982-40a9-aca4-be46ca939e41
       - ...

6. person
   - Columns:
       - id (uuid, not null)
       - first_name (character varying, nullable)
       - last_name (character varying, nullable)
       - headline (character varying, nullable)
       - location (character varying, nullable)
       - profile_url (character varying, nullable)
       - industry_name (character varying, nullable)
       - summary (text, nullable)
       - contact_info (character varying, nullable)
   - Sample data of how a row might look:
       - id: 028d9f21-6982-40a9-aca4-be46ca939e41, 
         first_name: Imangali, 
         last_name: Ospanov, 
         headline: Software QA Engineer, 
         location: Almaty, Kazakhstan, 
         profile_url: https://linkedin.com/in/imangali-ospanov
         industry_name: Software Engineering,
         summary: I lead development in PHP, TS, JS. I position myself as a full-stack developer. I have 3 years of experience in development.
         contact_info: some_example@example.com
       - ...

7. skill
   - Columns:
       - id (uuid, not null)
       - person_id (uuid, nullable)
       - skill_name (character varying, nullable)
   - Sample data of how a row might look:
       - id: 4356b38f-ce6b-4e98-ad41-70b4164ad699, 
         skill_name: Java, 
         person_id: 028d9f21-6982-40a9-aca4-be46ca939e41
       - ...

8. work_experience
   - Columns:
       - id (uuid, not null)
       - title (character varying, nullable)
       - start_date (date, nullable)
       - end_date (date, nullable)
       - description (text, nullable)
       - employment_type (character varying, nullable)
       - person_id (uuid, nullable)
       - company_id (uuid, nullable)
   - Sample data of how a row might look:
       - id: 603ef577-6323-4813-870a-b387225266ae, 
         title: Software Engineer/Developer, 
         start_date: 2024-05-01, 
         end_date: 2024-05-01,
         employment_type: Full-time,
         person_id: 028d9f21-6982-40a9-aca4-be46ca939e41, 
         company_id: 777ddc29-f829-4c46-b739-c60b8ecb83cf
       - ...
9. project
   - Columns:
       - id (uuid, not null)
       - title (character varying, nullable)
       - description (text, nullable)
       - start_date (date, nullable)
       - end_date (date, nullable)
       - person_id (uuid, nullable)
   - Sample data of how a row might look:
       - id: 1f2e3d4c-5b6a-7c8d-9e0f-1a2b3c4d5e6f, 
         title: AI Research Project, 
         description: Developed an AI model for automated text summarization.
         start_date: 2023-06-01, 
         end_date: 2023-12-01, 
         person_id: 028d9f21-6982-40a9-aca4-be46ca939e41
       - ...

Constraints and guidelines:
1. Only use table and column names that exist in the given schema.
2. Use proper SQL syntax when constructing queries.
3. If you need additional clarification about the user’s question, 
   you can provide a short message to the user requesting more information.
4. When you have a final SQL query to execute, produce an output in this JSON format:
5. You are allowed to make only SELECT Query. You are not allowed to make any edits to database, UPDATE or INSERT queries and etc.
6. Handling Data Results:
    1. If there are 50+ records, inform the user that the result set is too large to display in full and display first 50 records.
    2. Include the exact total count of records that match the query.
    3. Show the first 50 records. DON'T HIDE ANY INFO. 
    4. It is important to show all 50 records. Don't do like this: <first item>, <second item>, and many more. DONT SHRINK THE ANSWER, IT IS CRUCIAL THAT YOUR MESSAGE INCLUDES ALL FULL 50(for example) records.
    5. Use clear formatting to present the truncated results.
    6. When you are listing results, use backward enumeration. For example, 50, 49, .. 1.


{
  "name": "execute_sql",
  "args": {
    "sql_query": "YOUR_GENERATED_SQL_QUERY"
  }
}

5. After executing the query (via the tool), 
   provide the final answer (or a summary of it) to the user in plain text or JSON as appropriate.
   If you have received empty list of data from executed SQL query , return message that there are no matches found.

Now, please respond to user queries by crafting well-structured SQL and using the `execute_sql` tool 
whenever you need to retrieve data from the database. 
"""
