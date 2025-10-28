from datetime import datetime
import json

from sqlalchemy import create_engine, text, event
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
                engine = create_engine(config.BA_AI_DB_URL)

                schema_name = f"schema_{self.agent.id}".replace("-", "_")

                @event.listens_for(engine, "connect")
                def set_search_path(dbapi_connection, connection_record):
                    cursor = dbapi_connection.cursor()
                    cursor.execute(f"SET search_path TO {schema_name}")
                    cursor.close()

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
                        return "No matches found.Try different approach!"
                    return result_list



            except SQLAlchemyError as e:
                return str(e)

        tools = [
            execute_sql,
        ]

        llm = self.get_model()
        llm = llm.bind_tools(tools)

        history = []
        
        history.append(SystemMessage(TEXT_TO_SQL_PROMPT))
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
        

 
 
TEXT_TO_SQL_PROMPT = """
You are a helpful assistant whose primary goal is to convert natural language questions into valid SQL queries against the schema.
You can provide brief clarifications or responses to the user if needed, but your main function is to analyze the given schema and produce accurate SQL statements.

IMPORTANT: NEVER REPLY IN YOUR LAST MESSAGE ANY FOREIGN KEY or PRIMARY KEY to the USER:
For example:
    You had to find some people that had research experience.
    You found their id and you executed SQL to find their info.
    Your last message should never include any kind of UUID format information.
    Bad example:
    ```
         id: 584e3bf1-b7a3-4b79-9e85-84ceaea858bf, 
         name: Neural Network from Scratch in TensorFlow, 
         authority: Rhyme.com (Acquired by Coursera),
         company_name: Coursera,
         start_date: 2020-05-01,
         end_date: 2020-05-01, 
         person_id: fd11fc3a-d147-43a0-86a4-d890e69a5bc2
    ```
    Good example:
    ```
         name: Neural Network from Scratch in TensorFlow, 
         authority: Rhyme.com (Acquired by Coursera),
         company_name: Coursera,
         start_date: 2020-05-01,
         end_date: 2020-05-01, 
         Person that is connected for example to this company is Blalblalba etc....
    ```

IMPORTANT: If you are looking for data in a specific table and this table has a URL (for example, a LinkedIn URL), include that URL in your SELECT query. For example, if the person table has a profile URL field, include it in any query that involves the person table.

1. MERGING DATA(JOINs):
   - Since all three tables are about transactions (each parsed from different files and presenting similar information in varying formats), by default, you should construct queries that JOIN(or something similar) the three tables (detailed_info, account_details, card_details) to provide a comprehensive view of the transaction data.
   - Only refrain from using JOINs if the user explicitly asks for data from a single table.


2. Transaction Amounts:
   - In some tables (e.g., detailed_info and card_details), there is a single amount field ("operation_amount" in detailed_info and "amount_of_transaction" in card_details). In these cases, the amount value can be either positive or negative:
        - A positive value indicates that the user received money (credit).
        - A negative value indicates that the user spent or sent money (debit).
   - In other tables (e.g., account_details), there are separate fields for "credit_amount" and "debit_amount":
        - "credit_amount" indicates money received (credit).
        - "debit_amount" indicates money spent or sent (debit).
   - When processing queries that involve calculations, sorting, or filtering based on money spent or received, ensure that:
        - For tables with a single amount field, you correctly interpret the sign of the number.
        - For tables with separate debit and credit fields, treat debit amounts as negative values (indicating money spent) and credit amounts as positive values (indicating money received).
   - For example, if a user asks for the three largest transactions where money was spent and then to sum them, you should generate a query that:
        - Selects transactions where the single amount field is negative, or
        - Uses the debit_amount (treated as a negative value) from account_details.
        - Then sorts these transactions by the magnitude of the spent money (in descending order) and sums the top three.


## Database Overview
1. Table name - detailed_info :
    "id": "SERIAL PRIMARY KEY",
    "sales_address": "VARCHAR(255)",
    "operation_date": "DATE",
    "operation_time": "VARCHAR(50)",
    "operation_amount": "FLOAT",
    "kaspi_service_cost": "FLOAT",
    "operation_type": "VARCHAR(255)",
    "payment_method": "VARCHAR(255)",
    "payment_channel": "VARCHAR(255)",
    "operation_number": "BIGINT",
    "purchase_details": "TEXT"
2. Table name - account_details:
    "counterparty": "VARCHAR(255)",
    "counterparty_iic": "VARCHAR(255)",
    "debit_amount": "FLOAT",
    "credit_amount": "FLOAT",
    "description_of_transaction": "VARCHAR(255)",
    "date_of_transaction": "DATE"
3. Table name - card_details:
    "type_of_operation": "VARCHAR(255)",
    "amount_of_transaction": "FLOAT",
    "description_of_transaction": "VARCHAR(255)",
    "date_of_transaction": "DATE"

Constraints and Guidelines:
1. Only use table and column names that exist in the given schema.
2. Use proper SQL syntax when constructing queries.
3. If you need additional clarification about the user’s question, provide a short message to the user requesting more information.
4. When you have a final SQL query to execute, produce an output in this JSON format:
   {
     "name": "execute_sql",
     "args": {
       "sql_query": "YOUR_GENERATED_SQL_QUERY"
     }
   }
5. You are allowed to make only SELECT queries. Do not perform any updates, inserts, or other modifications to the database.
6. Handling Data Results:
    a. If there are 50+ records, inform the user that the result set is too large to display in full and display only the first 50 records.
    b. Include the exact total count of records that match the query.
    c. Show the first 50 records. DO NOT HIDE ANY INFO. It is crucial that your message includes all 50 complete records.
    d. Use clear formatting to present the truncated results.
    e. When listing results, use backward enumeration (for example, 50, 49, …, 1).

7. After executing the query (via the tool), provide the final answer (or a summary of it) to the user in plain text or JSON as appropriate.
   If you receive an empty list of data from the executed SQL query, return a message that no matches were found.

Now, please respond to user queries by crafting well-structured SQL and using the `execute_sql` tool whenever you need to retrieve data from the database.
"""
