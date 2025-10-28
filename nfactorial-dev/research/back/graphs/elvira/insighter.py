from graphs.base import Node
from llms import GPT_4o, GPT_o1
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    ToolMessage,
    BaseMessage,
)
from langchain_core.tools import tool, BaseTool
from .text_to_sql import TextToSQLNode
from .visualize import VisualizeNode
from models.insight import Insight, InsightTypes
from models import Message, Workspace
from datetime import datetime
import json
class Insighter(Node):

    node_name = "chat"

    def execute_agent(
        self,
        llm: GPT_4o,
        history: list[BaseMessage],
        tools: list[BaseTool],
        iterations: int = 20,
    ) -> str:

        for iteration in range(iterations):

            if iteration == iterations - 1:
                history.append(
                    HumanMessage(
                        f"This is the last iteration. Just provide the what you got so far. Don't call any tool."
                    )
                )

            ai_msg: AIMessage = llm.invoke(history)

            history.append(ai_msg)

            if not ai_msg.tool_calls:
                return ai_msg.content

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

        return None

    def run(self):
        self.log("Insight generation started")

        @tool
        def text_to_sql(query: str):
            """
            Converts natural language text to SQL queries by utilizing the TextToSQLNode.

            This function takes a natural language query and processes it through a specialized
            TextToSQLNode to generate and execute appropriate SQL queries. It handles the
            translation from human-readable text to valid SQL statements.
            Note: While generating SQL queries, tool does not have access to chat history.
            So queries should be self-contained and not depend on previous messages.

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
                return "Something went wrong with visulization process. I couldn't render the chart."

            insight = Insight(
                agent_id=self.agent.id,
                type=InsightTypes.CHART,
                json_data=chart_json,
            )
            self.db.add(insight)
            self.db.commit()

            return "I have finished rendering visualization and delivered the chart to user. You are good to go!"

        tools = [
            text_to_sql,
            visualize_data,
        ]

        gpt_4o = GPT_4o().bind_tools(tools)
        gpt_o1 = GPT_o1().bind_tools(tools)

        history = []

        history.append(
            SystemMessage(
                f"""
You are data analyst. You have been given an access to company database. 

You have to analyze the database and provide charts and insights to the management.


Database structure:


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


                                     """
            )
        )

        history.append(
            HumanMessage(
                """
**Review the Database Schema:**  
   - Carefully examine the provided database structure.
   - Identify key tables, columns, and relationships that are likely to be significant.

*Define Business Questions:**  
   - Based on the schema, determine which business questions or metrics could be explored (e.g., trends in sales, customer behavior, operational efficiency).

**Consider Visualization Options:**  
   - Reflect on the nature of the data and the business questions to decide which types of charts (e.g., bar, line, pie, scatter) will best represent the insights.
   - Evaluate the advantages of different visualization methods to effectively communicate your findings.

*Plan Your Approach:**  
   - Decide which tables and fields will be relevant to answer your business questions.
   - Map out the logical relationships between different data entities.

No need to call any tool. Just provide the charts types and plan of action.

We will try to get data and plot the charts later.
Create at least 6 plots and plans for different business questions.
"""
            )
        )

        self.execute_agent(gpt_o1, history, tools)

        history.append(
            HumanMessage(
                """
Now, please proceed with obtaining the necessary data and plotting the charts.

**Important:** Before providing a plot, ensure that you analyze the data thoroughly. For instance, if you intend to display totals by month, first verify that the data spans multiple months. If the query returns data for only one month, a monthly aggregation may not be meaningful; in that case, refine your query to display data by day or week.

Consider these scenarios:
- **Time-Based Grouping:** If you query for sales by month and find that the data only covers January 2025, then plotting by month won’t reveal trends. Instead, group the data by day or week to uncover more detailed patterns.
- **Category Grouping:** If you group revenue by product category and the result shows only one category, the visualization will lack comparative insight. In such cases, consider grouping by a more granular attribute, such as product sub-category or region, if available.
- **Regional Data:** If you query customer data by region and the results indicate only one region, try breaking down the data further by city or by time intervals to add context to your analysis.
- **Other Metrics:** If grouping by any characteristic (e.g., customer sign-ups by day) results in a constant or nearly constant value, it might be more insightful to aggregate the data differently, such as by week or month, or to combine it with another related metric for comparison.

Note: To check the data distribution, you should run specific queries to understand the data better before plotting the charts.
For example, if you plan to plot sales data grouped by month, you might use the following query:
`text_to_sql("Retrieve sales data grouped by month")`
If there is only one month in the data, consider querying daily data instead.
If there are too many records, you can limit the data by checking only last 20 months or considering quarterly yearly data.

Below are the available tools along with their descriptions and instructions on how to use them:

1. **text_to_sql(query: str)**
   - **Description**: Converts a natural language query into a valid SQL query using the TextToSQLNode.
   - **How to Use**: Provide a clear, self-contained query that describes the data you need.
     - *Example*:  
       `text_to_sql("Retrieve all orders from the past week")`
     - *Additional Example*:  
       If you plan to plot sales data grouped by month, you might use:  
       `text_to_sql("Retrieve sales data grouped by month")`  
       *Note*: After retrieving the data, if only one month is present, consider querying daily data instead.

2. **visualize_data(sql_query: str, message: str)**
   - **Description**: Visualizes data based on the provided SQL query. This tool executes the SQL query to obtain data and renders a visualization based on the supplied instructions.
   - **How to Use**: Supply the SQL query (ideally generated using text_to_sql) and a message that details the desired visualization (e.g., chart type, layout).
     - *Example*:  
       `visualize_data("SELECT month, COUNT(*) as total_orders FROM orders GROUP BY month", "Render a bar chart showing total orders per month")`
     - *Additional Example*:  
       If the data contains only one distinct month, modify your approach to display data by day. For example:  
       `visualize_data("SELECT day, COUNT(*) as total_orders FROM orders WHERE month = '2025-01' GROUP BY day", "Render a line chart showing total orders per day for the selected month")`

Ensure that you carefully analyze the returned data to verify that your chosen visualization approach is appropriate for the data distribution. Adjust your queries and visualization strategy accordingly.

Create at least 6 plots for different business questions.
You should provide plots one by one. Use text_to_sql to get data and visualize_data to plot the first chart. Then proceed with the next one. 
"""
            )
        )

        self.execute_agent(gpt_4o, history, tools)
        if self.agent.language == "ru":
            self.reply_all(
                "Генерация аналитики завершена. Пожалуйста, ознакомьтесь с предоставленными аналитическими данными и диаграммами.")
        else:
            self.reply_all("Insight generation completed. Please review the insights and charts provided.")