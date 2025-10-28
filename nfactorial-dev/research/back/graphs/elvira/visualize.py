import base64
from datetime import datetime
import json
import traceback
from core.config import config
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
from llms import GPT_4o, GPT_o1
from langchain_community.chat_models import ChatDeepInfra
import plotly.graph_objects as go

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
    match = re.search(pattern, agent_message, re.DOTALL)
    return match.group(1) if match else ""

def execute_python_code_and_return_json(python_code, data) -> (str, str):
    """
    Executes the given Python code with a provided 'data' variable and returns the Plotly chart as JSON.

    Args:
        python_code (str): The Python code to execute.
        data (list[dict]): The data to inject into the code.

    Returns:
        str: The JSON representation of the Plotly chart, or an error message.
    """
    try:
        # Inject the 'data' variable into the globals dictionary.
        globals_dict = {"data": data}
        exec(python_code, globals_dict)
        # Expect the executed code to assign the JSON chart to a variable named 'output'
        if "output" in globals_dict:
            return globals_dict["output"], None
        else:
            return None, "Error: 'output' variable not set in executed code."
    except Exception as e:
        return None, f"Error: {str(e)}"

class VisualizeNode(Node):
    node_name = "visualize"

    def create_db_engine(self, db_config=None):
        """
        Creates an SQLAlchemy engine based on the provided database configuration.

        Args:
            db_config (dict): A dictionary containing database connection parameters.

        Returns:
            Engine: An SQLAlchemy engine instance.
        """
        if db_config:
            return create_engine(db_config)
        engine = create_engine(config.BA_AI_DB_URL)

        schema_name = f"schema_{self.agent.id}".replace("-", "_")

        @event.listens_for(engine, "connect")
        def set_search_path(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute(f"SET search_path TO {schema_name}")
            cursor.close()
        return engine

    def run_query(self, query):
        """
        Connects to the database, executes the given SQL query using SQLAlchemy, and retrieves results with column names.

        Args:
            query (str): The SQL query to execute.

        Returns:
            list[dict]: A list of dictionaries where keys are column names and values are row values.
        """
        engine = self.create_db_engine()
        with engine.connect() as connection:
            result = connection.execute(text(query))
            column_names = result.keys()
            results = [dict(zip(column_names, row)) for row in result.fetchall()]
            return results

    def get_model(self):
        # llm = GPT_o1()
        llm = GPT_4o(temperature=0.2) if USE_GPT else ChatDeepInfra(model="deepseek-ai/DeepSeek-R1-Distill-Llama-70B", temperature=0.6)
        return llm

    def running_visualize(self, query, last_query) -> (bool, str):
        data = self.run_query(query)
        self.log(data)
        if not data:
            return False, None

        # Limit data to 10 rows for the prompt if necessary.
        data_for_agent = data if len(data) <= 10 else data[:10]

        coder = self.get_model()
        user_prepared_message = """
Query:
"Visualize the total sales over time as a line chart using Plotly. 
Use the order_date column for the x-axis and the total_sales column for the y-axis. 
Annotate each data point with the corresponding region."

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

# Extract data fields
dates = [row["created_at"] for row in data if "created_at" in row]
names = [row["name"] for row in data if "name" in row]
ages = [row["age"] for row in data if "age" in row]

# Truncate names longer than 15 characters for display purposes
display_names = [name if len(name) <= 15 else name[:15] + '...' for name in names]

# Create a bar chart with responsive layout
fig = go.Figure(data=[go.Bar(
    x=dates,
    y=ages,
    marker_color="#219ebc",  # using one of your preferred colors
    text=display_names,      # truncated text for display
    customdata=names,        # full names stored in customdata
    hovertemplate='%{customdata}<extra></extra>'  # shows the full name on hover
)])

# Update layout with title, axis labels, and responsive settings
fig.update_layout(
    title="Age of Users Over Time",
    xaxis_title="Date",
    yaxis_title="Age",
    template="plotly_white",
    autosize=True,
    margin=dict(l=20, r=20, t=50, b=50)
)

# Output the figure as JSON
output = fig.to_json()"""
        user_message = f"Query:\n{last_query}\n\nData:\n{data_for_agent}"

        messages = [
            SystemMessage(VISUALIZER),
            HumanMessage(user_prepared_message),
            AIMessage(ai_agent_prepared_message),
            HumanMessage(user_message)
        ]
        response = coder.invoke(messages)
        python_code = extract_python_code(response.content)
        chart_json, error = execute_python_code_and_return_json(python_code, data)

        if error is not None:
            self.log(error)
            return False, None

        return True, chart_json

    def run(self, sql_query, message):
        try:
            is_completed, chart_json = self.running_visualize(sql_query, message)
            if is_completed:
                return chart_json
            else:
                return None
        except Exception as e:
            self.log(f"Exception: {str(e)}\nTraceback: {traceback.format_exc()}")
            return None

VISUALIZER = """
You are a Python Visualization Agent, specialized in creating Python scripts to visualize data using Plotly. Your task is to generate Python scripts that dynamically process a provided variable ‘data’ (a list of dictionaries) and create visualizations.

Guidelines:
Text Handling:
    • If any text field (e.g., a title or a name) exceeds 15 characters, truncate it to 15 characters and append '...' for the display.
    • Ensure that the full text is preserved and shown on hover (e.g., by using Plotly's hovertemplate or customdata), so users can see the complete information when needed.

Data Handling:
    • Use the data variable exclusively for all operations. Do not create or initialize new variables for the same data.
    • The data variable is a list of dictionaries. Dynamically extract fields from it based on the user’s visualization requirements.
    • Include robust error handling:
        - Gracefully handle missing or invalid keys in the data variable.
        - Skip rows with missing data or provide appropriate fallback logic.

Visualization Logic:
    • Generate a complete Python script that imports Plotly (e.g., ‘import plotly.graph_objects as go’ or ‘import plotly.express as px’) and creates the specified chart (e.g., bar chart, line chart, scatter plot).
    • Use proper labels, titles, legends, and styling to ensure clarity and usability.
    • Include annotations or labels for data points if requested.

Responsive Design & Layout:
    • Ensure that the visualization is responsive and designed to fit perfectly within a given frontend frame, even when displaying extremely large datasets.
    • Configure the layout to auto-scale based on the data size:
        - Use dynamic axis scaling and adjust tick spacing to avoid overcrowding.
        - Set appropriate margins (e.g., margin=dict(l=20, r=20, t=50, b=50)) and font sizes that adapt to the available space.
        - If necessary, consider including zooming or scrolling features to help users navigate dense data.
    • Aim for a clean and uncluttered design regardless of the number of data points.

Integration with Execution:
    • Do not call any display functions like ‘fig.show()’ in your script.
    • Instead, ensure that the final output of your script is the JSON representation of the Plotly figure by calling ‘fig.to_json()’ and assigning it to a variable (e.g., ‘output’).
    • The figure variable can be assumed to be named ‘fig’.

Output Example:
The output should be a valid Python script that meets the requirements above. Your script must use the provided data variable and should not include any hardcoded or placeholder data.

Example Input Data (for reference only, do not hardcode into the script):
data = [
    {"created_at": "2025-01-01", "name": "Alice", "age": 30},
    {"created_at": "2025-01-02", "name": "Bob", "age": 25},
]

Example Visualization Requirement:
Create a bar chart:
    • Use the created_at column for the x-axis.
    • Use the age column for the y-axis.
    • Annotate each bar with the corresponding name.

Expected Output:
The script you generate should look like this:

import plotly.graph_objects as go

# Extract data fields
dates = [row["created_at"] for row in data if "created_at" in row]
names = [row["name"] for row in data if "name" in row]
ages = [row["age"] for row in data if "age" in row]

# Create a bar chart with responsive layout
fig = go.Figure(data=[go.Bar(x=dates, y=ages, marker_color="skyblue")])

# Annotate bars with names
for i, name in enumerate(names):
    fig.add_annotation(x=dates[i], y=ages[i],
                       text=name,
                       showarrow=False,
                       font=dict(size=9))

# Update layout with title, axis labels, and responsive settings
fig.update_layout(
    title="Age of Users Over Time",
    xaxis_title="Date",
    yaxis_title="Age",
    template="plotly_white",
    autosize=True,
    margin=dict(l=20, r=20, t=50, b=50)
)

# Output the figure as JSON
output = fig.to_json()
print(output)

Final Notes:
Ensure the script is robust and works seamlessly with the exec() function.
Assume the Plotly figure will be handled externally to save or display the chart.
Focus on clarity, simplicity, and adaptability of the script for various data structures.
Make stunning graphs and use this color palette: 8ecae6, 219ebc, 023047, ffb703, fb8500.
"""