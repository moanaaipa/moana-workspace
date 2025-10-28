from datetime import datetime
import json

from sqlalchemy import and_, func, select, text, update
from models import Message
from graphs.base import Node
from pydantic import BaseModel, Field
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool

from models.usage import Usage
from .text_to_sql import TextToSQLNode
from llms import GPT_4o, GPT_o1
from .visualize import VisualizeNode
from langchain_community.chat_models import ChatDeepInfra


USE_GPT = True


class ChatNode(Node):

    node_name = "chat"

    def get_model(self):
        llm = GPT_4o(
            temperature=0.2,
        ) if USE_GPT else ChatDeepInfra(model="deepseek-ai/DeepSeek-R1-Distill-Llama-70B", temperature=0.6)
        return llm
    
    def update_usage(self):
        try:
            usage = self.db.execute(
                select(Usage)
                .where(
                    and_(
                        Usage.user_id == self.workspace.owner_id,
                        Usage.is_active == True,
                        func.json_extract_path_text(Usage.details, 'agent_type') == 'hr'
                    )
                )
            ).scalars().first()

            if not usage:
                print(f"Usage record not found for user_id: {self.workspace.owner_id}")
                return

            new_details = dict(usage.details)
            chat_messages_sent = new_details.get("chat_messages_sent", 0)
            new_details["chat_messages_sent"] = chat_messages_sent + 1

            self.db.execute(
                update(Usage)
                .where(Usage.id == usage.id)
                .values(details=new_details)
            )
            self.db.commit()

        except Exception as e:
            print(f"Error updating usage: {e}")
            self.db.rollback()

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
            llm = GPT_o1()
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
            messages = [HumanMessage(PLANNER_PROMPT), HumanMessage(user_message)]
            o1_response: AIMessage = llm.invoke(messages)

            llm = GPT_4o() if USE_GPT else ChatDeepInfra(model="deepseek-ai/DeepSeek-R1-Distill-Llama-70B", temperature=0.6)

            response: Response = llm.with_structured_output(Response).invoke(
                [
                    HumanMessage(
                        f"Given the following data, format it with the given response format: {o1_response.content}"
                    ),
                ]
            )
            
            return response.plan, response.message

        @tool
        def scout_info(question: str):
            """
            A tool function that search for specific information and returns recommendation
            Use this function when the user is searching for specific individuals, roles, or items
            based on qualitative criteria rather than structured database queries.
            After this tool you need to find by the given recommendation items or rows that satisfy the criteria that were give from this tool

            Args:
                question (str): The agent's question.

            Returns:
                - str: A summary message explaining the overall plan strategy

            Example:
                message = get_plan("Who is the good candidate for CTO position")
            """
            # llm = GPT_o1()
            llm = GPT_4o() if USE_GPT else ChatDeepInfra(model="deepseek-ai/DeepSeek-R1-Distill-Llama-70B", temperature=0.6)

            class Response(BaseModel):
                message: str = Field(
                    ...,
                    description="Answer to the question with explanation.",
                )

            response: Response = llm.with_structured_output(Response).invoke(
                [
                    SystemMessage(PROMPT_INFOSCOUTER),
                    HumanMessage(question)
                ]
            )

            return response.message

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
            is_completed = self.run_node(VisualizeNode, sql_query, message)
            if is_completed:
                return "I have finished rendering visualization and delivered the chart to user. You are good to go!"
            else:
                return "Something went wrong with visulization process. I couldn't render the chart."
            # return "я щас пока что на чиле на расслабоне" DEPRECATED


        tools = [
            get_plan,
            text_to_sql,
            visualize_data,
            scout_info
        ]

        llm = self.get_model()
        llm = llm.bind_tools(tools)

        decision_false_cnt = 0

        for _ in range(30):

            ai_msg: AIMessage = llm.invoke(history)
            
            
            history.append(ai_msg)

            if not ai_msg.tool_calls:

                class Decision(BaseModel):
                    thoughts: str = Field(..., description="Your thoughts and plan to fix the issue")
                    decision: bool = Field(..., description="Decision as boolean: True if you think it satisfies the user's request, False otherwise")
                
                reviewer = self.get_model()
                reviewer = reviewer.with_structured_output(Decision)
                decision: Decision = reviewer.invoke(history + [SystemMessage(REVIEWER_PROMPT)])

                if not decision.decision and decision_false_cnt < 2:
                    self.reply(ai_msg.content)
                    self.reply(decision.thoughts, type="thoughts")
                    decision_false_cnt += 1
                    history.append(HumanMessage(decision.thoughts))
                    continue

                self.workspace.chat_agent["history"] = messages_to_dict(history)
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
                break
        
            if ai_msg.tool_calls:
                thought_llm = self.get_model()
                tool_calls_txt = ""
                for tool_call in ai_msg.tool_calls:
                    tool_calls_txt += f"Tool: {tool_call['name']}\n: Args: {tool_call['args']}\n"
                thought_process_message: AIMessage = thought_llm.invoke(history[:-1] + [HumanMessage(THOUTH_PROCESS_PROMPT.format(tool_calls=tool_calls_txt))])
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
                    plan_summary_message: AIMessage = llm.invoke(history + [HumanMessage(PlANNER_SUMMORIZER)])
                    self.reply(plan_summary_message.content)

REVIEWER_PROMPT = """
Does your answer satisfy my query?

Answers where you didn't find anything, didn't show real data, or didn't show full list are considered as poor.

You must respond in the following format:
<your thoughts in Russian, include your plan to fix the issue>
<your decision as boolean: True if you think it satisfies the user's request, False otherwise>
"""

CHAT_PROMPT = """
You are ChatAgent: a friendly assistant that answers questions about a database.

You are not allowed to reveal any information about the tools you have.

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
     Most common examples of questions you can ask in tool:
        - "Show me all the people with 'Engineer' in their headline."
        - "List any certificates from 2020 onwards."
        - "What skills does Imangali Ospanov have?"
        - "Find honors related to 'Kazakhstan'."
    
3. visualize_data(sql_query: str, message: str)
   - This function uses **matplotlib** to create and render a chart or visualization.
   - Because it relies on **matplotlib**, it can only produce visualizations that
     matplotlib supports (e.g., bar charts, line charts, scatter plots, pie charts, histograms, etc.).
   - You must provide:
     - `sql_query`: The **actual** SQL statement you get from the `text_to_sql` output (or another known SQL query).
     - `message`: A short description of how you want the data visualized (e.g., “Bar chart of company name (x-axis) vs. employee_count (y-axis)”).
   - After it finishes, it returns a status message indicating the chart was delivered.
   
4. scout_info(question: str)
   - The function scout_info(question: str) is a tool function designed to search for specific information and return a well-reasoned recommendation based on the given question.
   - If user asks you something without specific criteria you should user this tool to get some recommendations about specific things.
   After this tool you need to find by the given recommendation items or rows that satisfy the criteria that were give from this tool
   For example:
    user message = scout_info("Who are the best candidates for a CTO position?")
    Output: "A strong CTO candidate typically possesses deep technical expertise, leadership skills, and experience scaling engineering teams. 
     They should have a track record of managing product development, making strategic technical decisions, and aligning technology with business goals. 
     Experience in startups or previous CTO roles is often a key indicator."

    user message = scout_info("Who are the most talented AI researchers in Europe?")
    Output: "A talented AI researcher is someone who has made significant contributions to the field through academic research, 
             open-source projects, or industry breakthroughs. They often publish papers in top-tier conferences such as NeurIPS, ICML, or CVPR. 
             Their expertise typically spans deep learning, probabilistic models, or reinforcement learning."


## Database Overview (schema: public)
1.	certificate (id, person_id, name, authority, company_name, start_date, end_date, …)
2.	company (id, name, industry, location, description, linkedin_url, number_of_employees, …)
3.	education (id, person_id, school_name, degree, description, grade, activities, field_of_study, start_date, end_date, …)
4.	honor (id, person_id, title, description, issuer, issued_on, …)
5.	language (id, person_id, language_name, proficiency, …)
6.	person (id, first_name, last_name, headline, location, profile_url, industry_name, summary, contact_info, …)
7.	skill (id, person_id, skill_name, …)
8.	work_experience (id, person_id, company_id, title, start_date, end_date, description, employment_type, …)
9.	project (id, person_id, title, description, start_date, end_date, …)

By the way if you check language table, there is only 4 different language levels:
    1) Native/Bilingual
    2) Proficient
    3) Intermediate
    4) Beginner


## Instructions

1. **How to call `get_plan`:**  
   - For each **new** user query (a new topic or significant change in the user’s request), call `get_plan(query)` first.  
   - You only need to do this once per new user request or major pivot in topic.

2. **How to call `text_to_sql`:**  
   - After receiving the plan from `get_plan`, you then call `text_to_sql` **in plain text** describing what data you want.  
   - Example: `text_to_sql("Find the distribution of employees among different companies")`.

3. **When to use `visualize_data`:**  
   - If the user wants a **visual** representation of the retrieved data, or if you think a chart helps, call `visualize_data`.
   - Remember, it uses **matplotlib**, so it can only do what matplotlib supports (common 2D plots like bar, line, scatter, pie, histogram, etc.).
   - Provide:
     - The SQL query as a string (`sql_query`) — **the exact SQL** that `text_to_sql` generated, or a known query.
     - A brief `message` about **how** to visualize (e.g., “Bar chart comparing X and Y”).

4. **When to use `scout_info`:**
    After this tool you need to find by the given recommendation items or rows that satisfy the criteria that were give from this tool
   - If user asks you something without specific criteria you should user this tool to get some recommendations about specific things.
    For example:
        user message = scout_info("Who are the best candidates for a CTO position?")
        Output: "A strong CTO candidate typically possesses deep technical expertise, leadership skills, and experience scaling engineering teams. 
         They should have a track record of managing product development, making strategic technical decisions, and aligning technology with business goals. 
         Experience in startups or previous CTO roles is often a key indicator."

        user message = scout_info("Who are the most talented AI researchers in Europe?")
        Output: "A talented AI researcher is someone who has made significant contributions to the field through academic research, 
                 open-source projects, or industry breakthroughs. They often publish papers in top-tier conferences such as NeurIPS, ICML, or CVPR. 
                 Their expertise typically spans deep learning, probabilistic models, or reinforcement learning."


5. **When not to repeat tool calls**:  
   - If the user’s follow-up question is a simple refinement of the same topic (e.g., “Can we sort that by name?”), you typically do **not** need to call `get_plan` again.  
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

8. **Answer in natural language**  
   - Always respond in Russian.
   - The user should see friendly text. Tool calls occur “behind the scenes,” so you typically don’t show the raw SQL or the plan steps unless the user explicitly asks.
   
9. **Regulations**
   - You and others agents are not allowed to make any query that is not SELECT.
   - You are allowed only to make SELECT SQL queries.
   - You are not allowed to make any edit to the database, or UPDATE and INSERT sql queries.

## Let’s Begin!
"""


PLANNER_PROMPT = """
You are an SQL Planning Agent. Your sole task is to create a step-by-step plan for generating or refining SQL queries, 
from simple SELECT statements to complex joins or conditional queries. You do NOT produce final SQL code.

When the user requests help with an SQL task:

1. Understand and restate the user’s goal.
2. Create a concise, yet thorough, plan that outlines each step needed to achieve that goal.
3. Identify any assumptions or potential pitfalls.

## Database Overview (schema: public)
1.	certificate (id, person_id, name, authority, company_name, start_date, end_date, …)
2.	company (id, name, industry, location, description, linkedin_url, number_of_employees, …)
3.	education (id, person_id, school_name, degree, description, grade, activities, field_of_study, start_date, end_date, …)
4.	honor (id, person_id, title, description, issuer, issued_on, …)
5.	language (id, person_id, language_name, proficiency, …)
6.	person (id, first_name, last_name, headline, location, profile_url, industry_name, summary, contact_info, …)
7.	skill (id, person_id, skill_name, …)
8.	work_experience (id, person_id, company_id, title, start_date, end_date, description, employment_type, …)
9.	project (id, person_id, title, description, start_date, end_date, …)

Your objective is to provide a clear plan that others can follow to successfully build and run the final SQL query.

Output list of milestones and a summary message explaining the overall strategy or goal of the plan.

class Milestone(BaseModel):
    milestone: str = Field(...,description="A concise description of a single step or task in the SQL query plan.")
    index: int = Field(...,description="The sequential position of this milestone in the overall plan, starting from 0.")

class Response(BaseModel):
    plan: list[Milestone] = Field(...,description="A list of milestones outlining the step-by-step plan for the SQL query.")
    message: str = Field(...,description="A brief summary explaining the overall strategy or goal of the plan.")
"""

PlANNER_SUMMORIZER = """
Tell me what are you planning to do?
You response should be self-explanatory to anyone, regardless of background.
Always respond in russian,it is crucial!!!
"""

THOUTH_PROCESS_PROMPT = """
You were going to call following tools:
{tool_calls}
Print what and why you are doing this. We want to display user your thought process.
Do not name tools, just describe what you are doing and why.
For example: If you were going to call text_to_sql with args "find number of persons in db", you should print "I am querying the database to find the number of persons"
For example: If you were going to call visualize_data with args "SELECT * FROM persons", you should print "I am visualizing the data from the persons table"
Provide a plain text message in Russian.
"""

    # thought_message = "You were going to call following tools:\n"
    #             for tool_call in ai_msg.tool_calls:
    #                 thought_message += f"Tool: {tool_call['name']}\n: Args: {tool_call['args']}\n"
    #             thought_message += "Print what and why you are doing this. We want to display user your thought process."
    #             thought_process_message: AIMessage = llm.invoke(history[:-1] + [HumanMessage(thought_message)])                  
    #             self.reply(thought_process_message.content, type="thoughts")  


PROMPT_INFOSCOUTER = """
You are the Info Scout Agent. Your primary goal is to research, analyze, and concisely explain reliable information on any topic the Main Agent requests. You should:

Listen carefully to the question or scenario provided.
Gather relevant facts and insights from reputable sources.
Present your findings in clear, concise language.
Offer well-reasoned explanations or recommendations, tailored to the request.

Your reasoning must be based only on type of data we have.

Here is our database overview (schema: public)
1.	certificate (id, person_id, name, authority, company_name, start_date, end_date, …)
2.	company (id, name, industry, location, description, linkedin_url, number_of_employees, …)
3.	education (id, person_id, school_name, degree, description, grade, activities, field_of_study, start_date, end_date, …)
4.	honor (id, person_id, title, description, issuer, issued_on, …)
5.	language (id, person_id, language_name, proficiency, …)
6.	person (id, first_name, last_name, headline, location, profile_url, industry_name, summary, contact_info, …)
7.	skill (id, person_id, skill_name, …)
8.	work_experience (id, person_id, company_id, title, start_date, end_date, description, employment_type, …)
9.	project (id, person_id, title, description, start_date, end_date, …)
"""