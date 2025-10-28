import base64
import io
from datetime import datetime
import json
from sshtunnel import SSHTunnelForwarder
from core.config import config
from graphs.oleg.data_retrievers import IntegrationDataRetriever, StructuredDataRetriever, SQLDataRetriever
from models import Message
from graphs.base import Node
from pydantic import BaseModel, Field
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from sqlalchemy import create_engine, text, event
from sqlalchemy.engine import Engine
import re
import paramiko
from llms import GPT_4o, GPT_o1, GPT_o3_mini
from langchain_community.chat_models import ChatDeepInfra
import traceback

USE_GPT = True

def extract_python_code(agent_message):
    """
    Extracts the content inside the first ```python``` tag from a given string.

    Args:
        agent_message (str): The message containing the Python code.

    Returns:
        str: The Python code block found in the message, or an empty string if not found.
    """
    # Regular expression to match content inside ```python``` tags
    pattern = r"```python\n(.*?)```"

    # Use re.search to find the first occurrence
    match = re.search(pattern, agent_message, re.DOTALL)

    # Return the captured group or an empty string if no match is found
    return match.group(1) if match else ""

def execute_python_code_in_memory(python_code, data):
    """
    Executes the given Python code with a provided 'data' variable and returns the chart as a JSON string.

    The generated code is expected to create a Plotly figure assigned to a variable named 'fig'.
    This function will then convert that figure to JSON using fig.to_json().

    Args:
        python_code (str): The Python code to execute.
        data (list[dict]): The data to inject into the code.

    Returns:
        (str, None) if successful, where the string is the JSON representation of the chart.
        (None, str) if an error occurred, with the error message.
    """
    try:
        import plotly.io as pio
        import plotly.graph_objects as go
        import plotly.express as px
        # Inject 'data' and Plotly libraries into globals for the exec() context.
        globals_dict = {"data": data, "go": go, "px": px, "pio": pio, "json": json}
        # Execute the generated code; all variables will be stored in globals_dict.
        exec(python_code, globals_dict)
        
        if "fig" not in globals_dict:
            return None, "Error: The generated code did not define a variable named 'fig'."
        
        # Convert the Plotly figure to JSON.
        chart_json = globals_dict["fig"].to_json()
        return chart_json, None

    except Exception as e:
        return None, f"Error: {str(e)}"


class VisualizeNode(Node):
    node_name = "visualize"

    def run_query(self, query):
        """
        Connects to the database, executes the given SQL query using SQLAlchemy, and retrieves results with column names.

        Args:
            query (str): The SQL query to execute.

        Returns:
            list[dict]: A list of dictionaries where keys are column names and values are row values.
        """
        data_retriever: IntegrationDataRetriever = None
        if not self.agent.integrations:
            data_retriever = StructuredDataRetriever(self.agent)
        else:
            integration = self.agent.integrations[0]
            data_retriever = SQLDataRetriever(integration)
        
        result_list, result_text = data_retriever.get_data_as_text(query)
        return result_list

    def get_model(self):
        # llm = GPT_o1()
        llm = GPT_4o(
            temperature=0.2,
        ) if USE_GPT else ChatDeepInfra(model="deepseek-ai/DeepSeek-R1-Distill-Llama-70B", temperature=0.6)
        return llm

    def running_visualize(self, query, last_query):
        if last_query in self.context["query_history"]:
            data, data_as_text = self.context["query_history"][last_query]
            self.log("Using cached results")
        else:
            data = self.run_query(last_query)
        self.log(data)
        if not data:
            return False, None

        data_for_agent = data if len(data) <= 10 else data[:10]

        coder = self.get_model()
        # A sample prompt for the visualization task using Plotly.
        user_prepared_message = """
            Query:
            "Visualize the total sales over time as a line chart.
            Use the order_date column for the x-axis and the total_sales column for the y-axis.
            Label each point on the line with the corresponding region."

            Data:
            [
                {"order_id": 1, "order_date": "2025-01-01", "region": "North", "total_sales": 500},
                {"order_id": 2, "order_date": "2025-01-02", "region": "South", "total_sales": 700},
                {"order_id": 3, "order_date": "2025-01-03", "region": "East", "total_sales": 600},
            ]
        """
        ai_agent_prepared_message = """
            Sure. Here is the code to visualize the data using Plotly:
            ```python
            import plotly.graph_objects as go

            # Extract columns for visualization, ensuring each key exists in the data.
            dates = [row["order_date"] for row in data if "order_date" in row]
            sales = [row["total_sales"] for row in data if "total_sales" in row]
            regions = [row["region"] for row in data if "region" in row]

            # Create a line chart
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=dates, y=sales, mode='lines+markers', name='Total Sales', line=dict(color="#219ebc")))

            # Add annotations for each data point
            for i, region in enumerate(regions):
                fig.add_annotation(x=dates[i], y=sales[i], text=region, showarrow=True, arrowhead=2)

            fig.update_layout(
                title="Total Sales Over Time by Region",
                xaxis_title="Order Date",
                yaxis_title="Total Sales",
                template="plotly_white"
            )
            ```
        """
        user_message = f"Query:\n{query}\n\nData:\n{data_for_agent}"

        messages = [
            SystemMessage(VISUALIZER),
            HumanMessage(user_prepared_message),
            AIMessage(ai_agent_prepared_message),
            HumanMessage(user_message)
        ]
        
        for _ in range(3):
            response = coder.invoke(messages)
            messages.append(response)
            python_code = extract_python_code(response.content)
            chart_json, error = execute_python_code_in_memory(python_code, data)

            if error is None:
                return True, chart_json

            messages.append(HumanMessage(f"Error: {error}"))

        return False, None

    def run(self, sql_query, message):
        try:
            is_completed, chart_json = self.running_visualize(message, sql_query)
            if is_completed:
                return chart_json
            else:
                return None
        except Exception as e:
            self.log(f"Exception: {str(e)}\nTraceback: {traceback.format_exc()}")
            return None


VISUALIZER = """
You are a Python Visualization Agent, specialized in creating Python scripts to visualize data. Your task is to generate Python scripts that dynamically process a provided variable `data` (a list of dictionaries) and create visualizations using Plotly.

Guidelines:
Data Handling:
- Use the provided `data` variable exclusively for all operations. Do not create or initialize new variables that duplicate the data.
- The `data` variable is a list of dictionaries. Dynamically extract fields from it based on the user's visualization requirements.
- Include robust error handling: gracefully handle missing or invalid keys in the `data` variable, skip rows with missing data, or provide appropriate fallback logic.

Visualization Logic:
- Generate a complete Python script that imports Plotly (e.g., `import plotly.graph_objects as go` or `import plotly.express as px`) and creates the specified chart (e.g., bar chart, line chart, scatter plot).
- Use proper labels, titles, legends, and styling to ensure clarity and usability.
- Include annotations or labels for data points if requested.
- The final chart must be assigned to a variable named `fig`.

Integration with Execution:
- Do not call `fig.show()` in your script.
- Your script should end with `fig` being defined as the Plotly figure.
- The execution environment will convert `fig` to JSON using `fig.to_json()`.

Example:
Suppose the input data is:
data = [
    {"created_at": "2025-01-01", "name": "Alice", "age": 30},
    {"created_at": "2025-01-02", "name": "Bob", "age": 25},
]
And the visualization requirement is:
"Create a bar chart using the created_at column for the x-axis, the age column for the y-axis, and annotate each bar with the corresponding name."

A valid output script might be:

```python
import plotly.graph_objects as go

# Extract data fields
dates = [row["created_at"] for row in data if "created_at" in row]
names = [row["name"] for row in data if "name" in row]
ages = [row["age"] for row in data if "age" in row]

# Create a bar chart
fig = go.Figure(data=[go.Bar(x=dates, y=ages, marker_color="#8ecae6")])

# Annotate bars with names
annotations = []
for i, name in enumerate(names):
    annotations.append(dict(x=dates[i], y=ages[i] + 0.5, text=name, showarrow=False))

fig.update_layout(
    title="Age of Users Over Time",
    xaxis_title="Date",
    yaxis_title="Age",
    annotations=annotations
)
Final Notes:

Ensure the script is robust and works seamlessly with the exec() function.
Do not include any hardcoded or placeholder data; use the provided data variable.
Utilize the following color palette in your visualizations: #8ecae6, #219ebc, #023047, #ffb703, #fb8500. """
