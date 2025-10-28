import base64
from datetime import datetime
import json
from core.config import config
from models import Message
from graphs.base import Node
from pydantic import BaseModel, Field
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
import re
from llms import GPT_4o, GPT_o1
from langchain_community.chat_models import ChatDeepInfra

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
    Executes the given Python code with a provided 'data' variable and returns the plot as an image in memory.

    Args:
        python_code (str): The Python code to execute.
        data (list[dict]): The data to inject into the code.

    Returns:
        bytes: The PNG image data of the chart or an error message.
    """
    try:
        import matplotlib.pyplot as plt
        import io
        # Inject 'data' into the globals
        globals_dict = {"data": data, "plt": plt, "io": io}
        locals_dict = {}

        # Execute the Python code

        exec(python_code, globals_dict, locals_dict)

        # Save the plot to a BytesIO buffer
        buffer = io.BytesIO()
        plt.savefig(buffer, format="png")
        plt.close()  # Close the plot to free up memory

        # Return the image data
        buffer.seek(0)
        return buffer.getvalue()

    except Exception as e:
        return f"Error: {str(e)}"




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
        return create_engine(config.KAZDEVS_DB_URL)

    def run_query(self, query):
        """
        Connects to the database, executes the given SQL query using SQLAlchemy, and retrieves results with column names.

        Args:
            db_config (dict): A dictionary containing database connection parameters.
            query (str): The SQL query to execute.

        Returns:
            list[dict]: A list of dictionaries where keys are column names and values are row values.
        """
        # Create the SQLAlchemy engine
        engine = self.create_db_engine()

        with engine.connect() as connection:
            # Execute the query using SQLAlchemy text
            result = connection.execute(text(query))

            # Extract column names
            column_names = result.keys()

            # Map column names to row values
            results = [dict(zip(column_names, row)) for row in result.fetchall()]

            return results

    def get_model(self):
        # llm = GPT_o1()
        llm = GPT_4o(
            temperature=0.2,
        ) if USE_GPT else ChatDeepInfra(model="deepseek-ai/DeepSeek-R1-Distill-Llama-70B", temperature=0.6)
        return llm


    def running_visualize(self, query, last_query):
        data = self.run_query(last_query)
        self.log(data)
        if not data:
            return False, None

        data_for_agent = []
        if len(data) <= 10:
            data_for_agent = data
        else:
            data_for_agent = data[:10]

        coder = self.get_model()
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
            Sure. Here is the code to visualize the data:
            ```python
            import matplotlib.pyplot as plt

            # Extract columns for visualization
            dates = [row["order_date"] for row in data]  # order_date column (x-axis)
            sales = [row["total_sales"] for row in data]  # total_sales column (y-axis)
            regions = [row["region"] for row in data]  # region column (annotations)

            # Create a line chart
            plt.figure(figsize=(10, 6))
            plt.plot(dates, sales, marker="o", color="blue", label="Total Sales")

            # Add annotations (regions) at each data point
            for i, region in enumerate(regions):
                plt.text(dates[i], sales[i] + 20, region, ha="center", fontsize=9)

            # Add title and axis labels
            plt.title("Total Sales Over Time by Region", fontsize=14)
            plt.xlabel("Order Date", fontsize=12)
            plt.ylabel("Total Sales", fontsize=12)
            plt.grid(axis="y", linestyle="--", alpha=0.7)
            plt.legend()

            # Display the plot
            plt.tight_layout()
            plt.show()
            ```
                    """
        user_message = f"Query:\n{query}\n\nData:\n{data_for_agent}"

        messages = [
            SystemMessage(VISUALIZER),
            HumanMessage(user_prepared_message),
            AIMessage(ai_agent_prepared_message),
            HumanMessage(user_message)
        ]
        response = coder.invoke(messages)
        python_code = extract_python_code(response.content)
        chart_bytes = execute_python_code_in_memory(python_code, data)

        return True,chart_bytes



    def run(self, sql_query, message):
        try:
            is_completed,image_bytes = self.running_visualize(message, sql_query)
            if is_completed:
                chart_base64 = base64.b64encode(image_bytes).decode("utf-8")
                self.reply(
                    message=chart_base64,
                    type="image",
                )
                return True
            else:
                return False
        except Exception as e:
            return False

VISUALIZER = """
You are a Python Visualization Agent, specialized in creating Python scripts to visualize data. Your task is to generate Python scripts that dynamically process a provided variable data (a list of dictionaries) and create visualizations using Matplotlib.

Guidelines:
Data Handling:
Use the data variable exclusively for all operations. Do not create or initialize new variables to represent the same data.
The data variable is a list of dictionaries. Dynamically extract fields from it based on the user's visualization requirements.
Include robust error handling:
Gracefully handle missing or invalid keys in the data variable.
Skip rows with missing data or provide appropriate fallback logic.
Visualization Logic:
Generate a complete Python script that imports Matplotlib (import matplotlib.pyplot as plt) and creates the specified chart (e.g., bar chart, line chart, scatter plot).
Use proper labels, titles, legends, and styling to ensure clarity and usability.
Include annotations or labels for data points if requested.
Integration with Execution:
Avoid calling plt.show() in your script. The plt variable will be handled externally after your script runs to save the chart as an image.
Ensure all labels, titles, and annotations fit within the chart using plt.tight_layout().
Output Example: The output should be a valid Python script that meets the requirements above. Your script must use the provided data variable and should not include any hardcoded or placeholder data.
Example Input Data (for reference only, do not hardcode into the script):
data = [
    {"created_at": "2025-01-01", "name": "Alice", "age": 30},
    {"created_at": "2025-01-02", "name": "Bob", "age": 25},
]
Example Visualization Requirement:
Create a bar chart:

Use the created_at column for the x-axis.
Use the age column for the y-axis.
Annotate each bar with the corresponding name.
Expected Output:
The script you generate should look like this:

import matplotlib.pyplot as plt

# Extract data fields
dates = [row["created_at"] for row in data if "created_at" in row]
names = [row["name"] for row in data if "name" in row]
ages = [row["age"] for row in data if "age" in row]

# Create a bar chart
plt.bar(dates, ages, color="skyblue", edgecolor="black")

# Annotate bars with names
for i, name in enumerate(names):
    plt.text(dates[i], ages[i] + 0.5, name, ha="center", fontsize=9)

# Add labels and title
plt.title("Age of Users Over Time", fontsize=14)
plt.xlabel("Date", fontsize=12)
plt.ylabel("Age", fontsize=12)
plt.tight_layout()


Final Notes:
Ensure the script is robust and works seamlessly with the exec() function.
Assume the plt variable will be handled externally to save or display the chart.
Focus on clarity, simplicity, and adaptability of the script for various data structures.
Make stunning graphs and use this color pallet: 8ecae6, 219ebc, 023047, ffb703, fb8500.
"""
