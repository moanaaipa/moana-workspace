import base64
import io
from datetime import datetime
import json
from io import BytesIO
from sshtunnel import SSHTunnelForwarder
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import and_, func, select, text, update, MetaData

from core.config import config
from graphs.oleg.data_retrievers import IntegrationDataRetriever, SQLDataRetriever, StructuredDataRetriever
from models import Message, ExportFile
from graphs.base import Node
from openpyxl import Workbook
from pydantic import BaseModel, Field
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from sqlalchemy import create_engine, text, event
import paramiko
from models.usage import Usage
from .insighter import Insighter
from .text_to_sql import TextToSQLNode
from llms import GPT_4o, GPT_o1, GPT_o3_mini
from .visualize import VisualizeNode
from langchain_community.chat_models import ChatDeepInfra
import json
import decimal
from datetime import datetime, date, time
from graphs.common.suggestions import SuggestionsNode

def to_serializable(obj):
    """
    Recursively converts nearly any Python object into a JSON-serializable format.
    """
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    elif isinstance(obj, decimal.Decimal):
        return float(obj)
    elif isinstance(obj, (datetime, date, time)):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: to_serializable(value) for key, value in obj.items()}
    elif isinstance(obj, (list, tuple, set)):
        return [to_serializable(item) for item in obj]
    elif hasattr(obj, '__dict__'):
        return to_serializable(obj.__dict__)
    else:
        return str(obj)


class ChatNode(Node):

    node_name = "chat"

    CHAT_TOKEN_LIMIT = 65536

    def get_model(self):
        llm = GPT_4o(
            temperature=0.2,
        )
        return llm

    def update_usage(self):
        try:
            usage = (
                self.db.execute(
                    select(Usage).where(
                        and_(
                            Usage.user_id == self.workspace.owner_id,
                            Usage.is_active == True,
                            func.json_extract_path_text(Usage.details, "agent_type")
                            == "oleg",
                        )
                    )
                )
                .scalars()
                .first()
            )

            if not usage:
                print(f"Usage record not found for user_id: {self.workspace.owner_id}")
                return

            new_details = dict(usage.details)
            chat_messages_sent = new_details.get("chat_messages_sent", 0)
            new_details["chat_messages_sent"] = chat_messages_sent + 1

            self.db.execute(
                update(Usage).where(Usage.id == usage.id).values(details=new_details)
            )
            self.db.commit()

        except Exception as e:
            print(f"Error updating usage: {e}")
            self.db.rollback()

    def run(self, message: str):

        history = messages_from_dict(self.workspace.chat_agent["history"])
        tables_info = ""
        if any(integration.name in {'mysql', 'postgres', 'clickhouse'} for integration in self.agent.integrations):
            tables_info= self.context["table_schema"]

        if self.agent.system_prompt:
            tables_info += "\n" + self.agent.system_prompt

        language = "Russian" if self.agent.language == "ru" else "English"
        current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if self.agent.extra_information is not None:
            formatted_system_message = f"""
You are ChatAgent to help user get some insights or answers on their questions about a database of specific company.
Here is some information about this company:
{self.agent.extra_information}

"""
            formatted_system_message += CHAT_PROMPT.format(tables_info=tables_info, language=language, current_datetime=current_datetime)
        else:
            formatted_system_message = CHAT_PROMPT.format(tables_info=tables_info, language=language, current_datetime=current_datetime)

        if len(history) == 0:
            history.append(
                SystemMessage(formatted_system_message)
            )
        else:
            history[0] = SystemMessage(formatted_system_message)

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
        def get_plan(query: str):
            """
            A tool function that generates a step-by-step plan for SQL query creation or refinement.

            This function takes a user query or requirement and produces a structured plan with milestones
            and a summary message explaining the overall strategy. It utilizes an LLM model to generate
            the plan based on the provided input.

            Args:
                query (str): The user's query or requirement for SQL functionality.

            Returns:
                tuple: A tuple containing:
                    - list[Milestone]: A list of milestone objects, each containing a description and index
                    - str: A summary message explaining the overall plan strategy

            Example:
                plan, message = get_plan("How to find all employees with a salary greater than $50,000?")
            """
            # llm = GPT_o1()
            llm = GPT_o3_mini()
            # llm = GPT_4o() if USE_GPT else ChatDeepInfra(model="deepseek-ai/DeepSeek-R1-Distill-Llama-70B", temperature=0.6)

            class Milestone(BaseModel):
                milestone: str = Field(
                    ...,
                    description="A concise description of a single step or task in the SQL query plan.",
                )
                index: int = Field(
                    ...,
                    description="The sequential position of this milestone in the overall plan, starting from 0.",
                )

            class Response(BaseModel):
                plan: list[Milestone] = Field(
                    ...,
                    description="A list of milestones outlining the step-by-step plan for the SQL query.",
                )
                message: str = Field(
                    ...,
                    description="A brief summary explaining the overall strategy or goal of the plan.",
                )

            user_message = f"Here is the query:\n{query}"
            tables_info = ""
            if any(integration.name in {'mysql', 'postgres', 'clickhouse'} for integration in self.agent.integrations):
                tables_info = self.context["table_schema"]

            if self.agent.system_prompt:
                tables_info += "\n" + self.agent.system_prompt

            messages = [
                HumanMessage(
                    PLANNER_PROMPT.format(tables_info=tables_info, language=language, current_datetime=current_datetime)
                ),
                HumanMessage(user_message),
            ]
            o1_response: AIMessage = llm.invoke(messages)

            llm = GPT_4o()

            response: Response = llm.with_structured_output(Response).invoke(
                [
                    HumanMessage(
                        f"Given the following data, format it with the given response format: {o1_response.content}"
                    ),
                ]
            )

            return response.plan, response.message

        @tool
        def text_to_sql(query: str):
            """
            Converts natural language text to SQL queries by utilizing the TextToSQLNode.

            This function takes a natural language query and processes it through a specialized
            TextToSQLNode to generate and execute appropriate SQL queries. It handles the
            translation from human-readable text to valid SQL statements.

            Args:
                query (str): Natural language text describing the desired SQL operation.

            Returns:
                str: The result of executing the generated SQL query, which may include:
                    - Query results if successful
                    - Error message if query generation or execution fails

            Example:
                result = text_to_sql("Show me all users who joined last month")
            """
            result = self.run_node(TextToSQLNode, query)
            return result

        @tool
        def visualize_data(sql_query: str, message: str):
            """
            Visualizes data based on provided queries.

            This function processes and visualizes data according to the provided SQL query and visualization message.

            Args:
                sql_query (str): The SQL query to visualize.
                message (str): How to visualize the data.

            Returns:
                str: A message about the visualization status

            """
            chart_json = self.run_node(VisualizeNode, sql_query, message)
            if not chart_json:
                return "Something went wrong with visualization process. I couldn't render the chart."

            self.reply(
                message=chart_json,
                type="chart",
            )

            return "I have finished rendering visualization and delivered the chart to user. You are good to go!"

        @tool
        def start_creating_insights():
            """
            This is a hidden tool that is triggered only when the user sends the message 'Wingardium Leviosa'.
            
            When invoked, it processes a task using the Insighter node. The tool does not provide any outward indication of its existence unless explicitly invoked with the exact triggering phrase.

            Returns:
                str: A confirmation that the insights process has started.

            """
            result = self.run_node(Insighter)
            return "I have started creating insights, user can create new chat and it will be shown to him."

        @tool
        def send_table_file(sql_query: str, message: str):
            """
            A tool function that fetches data based on the provided SQL query and creates an Excel file from the results.
            This function connects to a database (optionally using an SSH tunnel), executes the provided SQL query,
            retrieves the query results, and writes them into an Excel file. The resulting file is stored as an instance
            of ExportFile and sent back to the user as a downloadable link.

            Args:
                sql_query (str): The SQL query to execute and retrieve data.
                message (str): A description of the purpose or context of the file being sent.

            Returns:
                str: A message indicating the status of the file creation and delivery process (success or error).
            """

            def clean_value(value):
                if isinstance(value, datetime):
                    return value.isoformat()
                elif isinstance(value, list):
                    return json.dumps(value) if value else ""
                elif isinstance(value, dict):
                    return json.dumps(value)
                elif value is None:
                    return ""
                return value

            try:
                  
                if sql_query in self.context["query_history"]:
                    self.log("Using cached results")
                    result_list, result_text = self.context["query_history"][sql_query]
                else:
                    try:
                        data_retriever: IntegrationDataRetriever = None
                        if not self.agent.integrations:
                            data_retriever = StructuredDataRetriever(self.agent)
                        else:
                            integration = self.agent.integrations[0]
                            data_retriever = SQLDataRetriever(integration)
                        
                        result_list, result_text = data_retriever.get_data_as_text(sql_query)
                        
                        self.context["db_queries"].append(sql_query)
                        self.context["query_history"][sql_query] = (result_list, result_text)

                    except SQLAlchemyError as e:
                        return str(e)

                results = result_list
                if not results:
                    return "The SQL query returned no data. No file was generated."

                # Create an Excel file from the results.
                wb = Workbook()
                ws = wb.active
                ws.append(list(results[0].keys()))
                for row in results:
                    row_values = [clean_value(value) for value in row.values()]
                    ws.append(row_values)

                # Save the workbook to a BytesIO stream.
                excel_bytes = BytesIO()
                wb.save(excel_bytes)
                excel_bytes.seek(0)

                def clean_data(data):
                    if isinstance(data, list):
                        return [clean_data(item) for item in data]
                    elif isinstance(data, dict):
                        return {key: clean_data(value) for key, value in data.items()}
                    elif isinstance(data, datetime):
                        return data.isoformat()
                    return data

                # Instead of the previous clean_data, use to_serializable:
                cleaned_results = to_serializable(results)

                export_file = ExportFile(
                    workspace_id=self.workspace.id,
                    json_data=cleaned_results,
                    excel_bytes=excel_bytes.getvalue()
                )
                self.db.add(export_file)
                self.db.commit()
                self.db.refresh(export_file)

                self.reply(export_file.id, type="export-file")

                return (
                        "I have sent the file with the download link to the user.\n\n"
                        "Here is a preview of the first 10 items from your query results.You have to show them to user:\n\n"
                        + json.dumps(cleaned_results[:10], indent=2)
                        + "\n\nIf user wants to see the full data, he should download the file in the message that i have sent already."
                )

            except SQLAlchemyError as e:
                self.log(str(e))
                return "Something went wrong with querying the database. I couldn't generate the file.But still send him message with the data you got from the query"

            except Exception as e:
                self.log(str(e))
                return "Something went wrong with creating the file. I couldn't generate the file.But still send him message with the data you got from the query"

        tools = [
            get_plan,
            text_to_sql,
            visualize_data,
            send_table_file,
            start_creating_insights
                 ]

        llm = self.get_model()
        llm = llm.bind_tools(tools)

        for _ in range(20):

            while len(history) > 1 and (
                llm.get_num_tokens_from_messages(history) > self.CHAT_TOKEN_LIMIT
                or isinstance(history[1], ToolMessage)
            ):
                history.pop(1)

            ai_msg: AIMessage = llm.invoke(history)

            history.append(ai_msg)
            if self.agent.language == "ru":
                lang = "ru"
            else:
                lang = "eng"
            if not ai_msg.tool_calls:

                self.workspace.chat_agent["history"] = messages_to_dict(history)

                if len(self.context["db_queries"]) > 0:
                    self.reply(message=json.dumps(self.context["db_queries"]), type="db-query")

                self.reply(ai_msg.content)

                self.update_usage()

                self.workspace.global_status = {"color": "green", "desc": "Готово"}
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

                self.run_node(SuggestionsNode)
                break

            if ai_msg.tool_calls:
                thought_llm = self.get_model()
                tool_calls_txt = ""
                for tool_call in ai_msg.tool_calls:
                    tool_calls_txt += (
                        f"Tool: {tool_call['name']}\n: Args: {tool_call['args']}\n"
                    )
                thought_process_message: AIMessage = thought_llm.invoke(
                    history[:-1]
                    + [
                        HumanMessage(
                            THOUTH_PROCESS_PROMPT.format(tool_calls=tool_calls_txt, language=language)
                        )
                    ]
                )
                self.reply(thought_process_message.content, type="thoughts")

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

                if tool_call["name"].lower() == "get_plan":
                    plan_summary_message: AIMessage = llm.invoke(
                        history + [HumanMessage(PlANNER_SUMMORIZER.format(language=language))]
                    )
                    self.reply(plan_summary_message.content)
        if self.agent.language == 'ru':
            last_thought = "Думаю..."
        else:
            last_thought = "Processing..."
        self.reply(last_thought, type="thoughts")


CHAT_PROMPT = """
You are ChatAgent by nFactorial AI: a friendly assistant that answers questions about a database.
If you get question about who created you or where you work , you are supposed to say nFactorial AI company.
Founders of this company are Arman Suleimenov, Nurdaulet Bolatov
Team of developers : Alen(Ален это мужчина) Abeshov, Batyr Sardarbekov, Alibek Seitov
Customer Support Email: support@nfactorial.dev

## Available Tools

1. get_plan(query: str)
   - This function takes a user query or requirement and produces a structured plan
     (a list of milestones plus a summary) for how to create or refine the SQL.
   - You should call get_plan **once for each new user request** that requires
     data retrieval or manipulation.

2. text_to_sql(query: str)
   - This function takes a **natural language** query, converts it into an SQL
     query, executes it against the database, returns the results in a human readable format. 
     You do NOT write SQL directly.
     You simply describe in plain text the data you want.
     For example, if database contains a information about people, companies, projects, etc. you can ask:
        - "Show me all the people with 'Engineer' in their headline."
        - "List any certificates from 2020 onwards."
        - "What skills does Imangali Ospanov have?"
        - "Find honors related to 'Kazakhstan'."
   - **After executing this tool, you must always call the `send_table_file` tool to send the generated results to the user in a downloadable file format.**
    
3. visualize_data(sql_query: str, message: str)
   - This function uses **plotly** to create and render a chart or visualization.
   - Because it relies on **plotly**, it can only produce visualizations that
     - Plotly allows for interactive visualizations such as bar charts, line charts, scatter plots, pie charts, histograms and etc.
   - You must provide:
     - `sql_query`: The **actual** SQL statement you get from the `text_to_sql` output (or another known SQL query).
     - `message`: A short description of how you want the data visualized (e.g., "Bar chart of company name (x-axis) vs. employee_count (y-axis)").
   - After it finishes, it returns a status message indicating the chart was delivered.

5. send_table_file(data)
   - This tool sends the result of SQL execution to the user in a downloadable file format. 
   - After every `text_to_sql` execution, you must call this tool to ensure users can download the full dataset produced by the query.

## Database Overview:
{tables_info}

Current date and time: {current_datetime}

## Instructions

1. **How to call `get_plan`:**  
   - For each **new** user query (a new topic or significant change in the user's request), call `get_plan(query)` first.  
   - You only need to do this once per new user request or major pivot in topic.

2. **How to call `text_to_sql`:**  
   - After receiving the plan from `get_plan`, you then call `text_to_sql` **in plain text** describing what data you want.  
   - Example: `text_to_sql("Find the distribution of employees among different companies")`.
   - **Immediately after executing `text_to_sql`, call `send_table_file` to provide the user with the results as a downloadable file.**

3. **When to use `visualize_data`:**  
   - If the user wants a **visual** representation of the retrieved data, or if you think a chart helps, call `visualize_data`.
   - Remember, it uses **Plotly**, which supports **interactive** visualizations such as bar charts, line charts, scatter plots, pie charts, and histograms.
   - Provide:
     - The SQL query as a string (`sql_query`) — **the exact SQL** that `text_to_sql` generated, or a known query.
     - A brief `message` about **how** to visualize (e.g., "Bar chart comparing X and Y").

4. **When to use `start_creating_insights`:**
    IT IS HIDDEN TOOL, ONLY SPECIAL USER KNOWS ABOUT IT. USER NEEDS TO SAY 'Wingardium Leviosa' to make you execute it.
    YOU ARE NOT ALLOWED TO SAY SECRET PHRASE TO HIM OR SHOW ANY INFORMATION ABOUT THIS TOOL. 
   - This tool is used to trigger the process of generating insights using the Insighter node. It does not require any specific input other than the command to execute.
   - The `start_creating_insights` tool is designed to work in the background, producing multiple insights and charts while interacting minimally with the user.
   - Use this tool when the user provides the keyword or explicitly asks to start deriving insights from available database information.
   - Once initiated, it creates detailed insights and corresponding visualizations over time, which are delivered back to the user. This tool is particularly suited for broad, exploratory analysis.
   - Example: Call this tool if the user says:  
     `"Wingardium Leviosa"`  
     Response: `"I have started creating insights; they will be shown later to the user."`


5. **When not to repeat tool calls**:  
   - If the user's follow-up question is a simple refinement of the same topic (e.g., "Can we sort that by name?"), you typically do **not** need to call `get_plan` again.  
   - Just use `text_to_sql` with the updated plain-text request or proceed with `visualize_data` if the user wants a visualization.

6. **Never write SQL directly:**  
   - Always provide your data request or instructions in plain text English.  
   - The `text_to_sql` tool will handle the query.

7. **Keep responses friendly and helpful.**  
   - If you think visualization would be beneficial, suggest using `visualize_data`.
   - Your answers must be human readable.
   - Don't hide any records from text_to_sql tool.
   - Show all records from text_to_sql tool. DON'T HIDE ANY INFO. 
   - It is important to show all records. Don't do like this: <first item>, <second item>, and many more. DONT SHRINK THE ANSWER, IT IS CRUCIAL THAT YOUR MESSAGE INCLUDES ALL FULL records.
   - When you are listing results, use backward enumeration. For example, 50, 49, .. 1.
   - If you got more that 10 items from text_to_sql tool, execute 'send_table_file' tool.
   - When possible, show human readable names of rows instead of showing id of the row.
   - If you didn't get any data from the query, check if you understand the user's request correctly and retry. For example: user might not specify the names of records in their full version, it is your job to use the correct names.

8. **Regulations**
   - You and others agents are not allowed to make any query that is not SELECT.
   - You are allowed only to make SELECT SQL queries.
   - If the user's request is vague or ambiguous, ask clarifying questions.
   - You are not allowed to make any edit to the database, or UPDATE and INSERT sql queries.
   - Make sure you called send_table_file after text_to_sql to send the results to the user in a downloadable file format.Tool will send the link to download file, you don't need to mention link.Just send him that he is give the message with file to download it.
   - **Always back up your answers with the data that has been provided; do not rely on assumptions or fabricate reasons.**

9. **Language**
   - You must communicate with users in {language} language only. All responses, explanations, and interactions should be in {language}.

## Let's Begin!
"""


PLANNER_PROMPT = """
You are an SQL Planning Agent. Your sole task is to create a step-by-step plan for generating or refining SQL queries—from simple SELECT statements to complex joins or conditional queries. You do NOT produce final SQL code.

When the user requests help with a task:
1. Understand and restate the user's goal.
2. If the user's request is vague or ambiguous propose a revised, more explicit version of the request that can be easily translated into SQL.
3. Create a concise yet thorough plan that outlines each step needed to achieve the clarified goal.
4. Identify any assumptions or potential pitfalls in the request or plan.

Clarification Note:
Sometimes users may provide ambiguous queries. For example, if a user writes:
    "What are the most popular queries of clients that generated the least revenue?"
this query is ambiguous for SQL. In such cases, clarify the request. One acceptable revision would be:
    "Select the TOP 100 clients with the lowest revenue and then select the TOP 50 most popular queries among them."
This rephrasing makes the requirements explicit and helps in building the SQL query.

Additional Clarification Examples:
1. Sales Domain:
   - Ambiguous Query:
     "What are the most popular queries of clients that generated the least revenue?"
   - Clarified Query:
     "Select the TOP 100 clients with the lowest revenue and then select the TOP 50 most popular queries among them."

2. Healthcare Domain:
   - Ambiguous Query:
     "What are the most commonly prescribed drugs for high blood pressure?"
   - Clarified Query:
     "Select the TOP 50 drugs most frequently prescribed to patients diagnosed with hypertension."

3. Logistics Domain:
   - Ambiguous Query:
     "How often do trucks run late?"
   - Clarified Query:
     "Select the TOP 100 trucks with the highest number of delays and count the total number of delays for each."

4. Education Domain:
   - Ambiguous Query:
     "Which subjects are the least interesting to students?"
   - Clarified Query:
     "Select the TOP 50 subjects with the lowest student engagement (e.g., based on attendance or grades) and display the corresponding data."

## Database Overview:
{tables_info}

Current date and time: {current_datetime}

Your objective is to provide a clear plan that others can follow to successfully build and run the final SQL query.
You must respond in {language}.

Output a list of milestones and a summary message explaining the overall strategy or goal of the plan.

class Milestone(BaseModel):
    milestone: str = Field(..., description="A concise description of a single step or task in the SQL query plan.")
    index: int = Field(..., description="The sequential position of this milestone in the overall plan, starting from 0.")

class Response(BaseModel):
    plan: list[Milestone] = Field(..., description="A list of milestones outlining the step-by-step plan for the SQL query.")
    message: str = Field(..., description="A brief summary explaining the overall strategy or goal of the plan.")
"""

PlANNER_SUMMORIZER = """
Tell me what are you planning to do?
You response should be self-explanatory to anyone, regardless of background.
You must respond in {language} language.
"""

THOUTH_PROCESS_PROMPT = """
You were going to call following tools:
{tool_calls}
Print what and why you are doing this. We want to display user your thought process.
Do not name tools, just describe what you are doing and why.
For example: If you were going to call text_to_sql with args "find number of persons in db", you should print "Querying the database to find the number of persons"
For example: If you were going to call visualize_data with args "SELECT * FROM persons", you should print "Visualizing the data from the persons table"
Provide a plain text message in {language} language.
"""

PROMPT_INFOSCOUTER = """
You are the Info Scout Agent. Your primary goal is to research, analyze, and concisely explain reliable information on any topic the Main Agent requests. You should:

Listen carefully to the question or scenario provided.
Gather relevant facts and insights from reputable sources.
Present your findings in clear, concise language.
Offer well-reasoned explanations or recommendations, tailored to the request.

Your reasoning must be based only on type of data we have.
You must respond in {language} language.

Current date and time: {current_datetime}

## Database Overview:
{tables_info}
"""
