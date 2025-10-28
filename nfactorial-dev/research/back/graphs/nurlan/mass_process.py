from typing import List

from sqlalchemy import create_engine, event, text
from core.config import config
from graphs.base import AgentGraph
import json

from pydantic import BaseModel, Field
from llms import GPT_4o
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage


class Column(BaseModel):
    column_name: str = Field(..., title="Column name", description="Name of the column")
    column_type: str = Field(..., title="Column type", description="Type of the column")


class Table(BaseModel):
    table_name: str = Field(..., title="Table name", description="Name of the table")
    columns: List[Column] = Field(..., title="Columns", description="List of columns")


class MassFileProcess(AgentGraph):

    graph_version = "mass_file_process"

    def get_engine(self):
        engine = create_engine(config.BA_AI_DB_URL)

        schema_name = f"schema_{self.agent.id}".replace("-", "_")

        @event.listens_for(engine, "connect")
        def set_search_path(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute(f"SET search_path TO {schema_name}")
            cursor.close()

        return engine

    def create_table(self, table: Table):
        engine = self.get_engine()
        columns_sql = []
        for column in table.columns:
            columns_sql.append(f"{column.column_name} {column.column_type}")

        sql = f"CREATE TABLE {table.table_name} ({', '.join(columns_sql)})"
        with engine.connect() as conn:
            conn.execute(text(sql))
            conn.commit()

    def run(self):
        files = self.agent.files

        tables_txt = ""

        tables = []

        for file in files:
            file_tables = json.loads(file.content)
            tables_txt += f"File {file.file_name}, {len(file_tables)} tables\n"
            for table_name, table in file_tables.items():
                current_table_txt = ""
                current_table_txt += f"Table {table_name}, {len(table)} rows\n"
                current_table_txt += f"Columns: {'| '.join(table[0].keys())}\n"
                for idx in range(min(3, len(table))):
                    current_table_txt += f"Example row: {'| '.join(str(v) for v in table[idx].values())}\n"

                tables_txt += current_table_txt

                tables.append(
                    {
                        "data": table,
                        "info": current_table_txt,
                    }
                )

        prompt = f"""
You have a data with the following tables:
{tables_txt}

We are going to create a proper database schema for this data.

For each table, please provide the following information:
- Table name, description of table
- Column names, types and descriptions 
- Example row

Table name and column names should be:
1. Only latin lowercase letters and underscores.
2. Snake case.
3. Start with a letter.

Columns types should be one of the following:
1. TEXT - for text data.
2. INTEGER - for integer data.
3. DATE - for date data.
4. FLOAT - for float data.

For example, for the following table:

certificate - table with information about certificates
- Columns:
    - name (TEXT) - name of the certificate
    - authority (TEXT) - authority that issued the certificate
    - company_name (TEXT) - name of the company that issued the certificate
    - start_date (DATE) - date when the certificate was issued
    - end_date (DATE) - date when the certificate expires
- Sample data of how a row might look:
    - name: Neural Network from Scratch in TensorFlow, 
    - authority: Rhyme.com (Acquired by Coursera),
    - company_name: Coursera
    - start_date: 2020-05-01,
    - end_date: 2020-05-01, 
"""

        llm = GPT_4o()
        history = []

        history.append(SystemMessage(prompt))

        ai_msg = llm.invoke(history)
        history.append(ai_msg)

        for table in tables:
            data = table["data"]
            info = table["info"]

            history = history[:2]
            history.append(
                f"Please provide the schema for the following table:\n{info}"
            )
            iterations = 5

            for _ in range(iterations):

                ai_msg = llm.with_structured_output(Table).invoke(history)
                history.append(AIMessage(ai_msg.model_dump_json()))

                table: Table = ai_msg
                table_name = table.table_name

                try:
                    # check for valid table name
                    if not table_name.islower():
                        raise ValueError(f"Table name {table_name} must be lowercase")
                    if not table_name[0].isalpha():
                        raise ValueError(
                            f"Table name {table_name} must start with a letter"
                        )
                    if not all(c.isalnum() or c == "_" for c in table_name):
                        raise ValueError(
                            f"Table name {table_name} must contain only letters and underscores"
                        )
                    if "_" * 2 in table_name:
                        raise ValueError(
                            f"Table name {table_name} cannot contain consecutive underscores"
                        )

                    for column in table.columns:
                        column_name = column.column_name
                        column_type = column.column_type

                        # check for valid column name
                        if not column_name.islower():
                            raise ValueError(
                                f"Column name {column_name} must be lowercase"
                            )
                        if not column_name[0].isalpha():
                            raise ValueError(
                                f"Column name {column_name} must start with a letter"
                            )
                        if not all(c.isalnum() or c == "_" for c in column_name):
                            raise ValueError(
                                f"Column name {column_name} must contain only letters and underscores"
                            )
                        if "_" * 2 in column_name:
                            raise ValueError(
                                f"Column name {column_name} cannot contain consecutive underscores"
                            )

                        # check for valid column type
                        valid_types = {"TEXT", "INTEGER", "DATE", "FLOAT"}
                        if column_type not in valid_types:
                            raise ValueError(
                                f"Column type {column_type} must be one of {valid_types}"
                            )
                except ValueError as e:
                    history.append(HumanMessage(str(e)))
                    continue
                break
            else:
                raise Exception(f"Failed to get valid schema for table {table_name}")

            self.create_table(table)

            original_columns = data[0].keys()
            table_columns = [column.column_name for column in table.columns]

            class Column(BaseModel):
                original_name: str = Field(
                    ...,
                    title="Original column name",
                    description="Original column name",
                )
                table_name: str = Field(
                    ..., title="Table name", description="Table name"
                )

            class Mapping(BaseModel):
                columns: List[Column] = Field(
                    ..., title="Columns", description="List of columns"
                )

            llm = GPT_4o()
            history = history[:2]
            history.append(
                HumanMessage(
                    f"""
Please map the columns from the original data to the columns in the table {table_name}.
Original columns: {', '.join(original_columns)}
Table columns: {', '.join(table_columns)}
Example row: {'\n'.join(f"{str(k)}: {str(v)}" for k, v in data[0].items())}
                """
                )
            )
            
            mapping: Mapping = llm.with_structured_output(Mapping).invoke(history)

            with self.get_engine().begin() as conn:
                for row in data:
                    try:
                        values = {}
                        for column_mapping in mapping.columns:
                            # Create a dictionary mapping the table column names to the row values.
                            values[column_mapping.table_name] = row[column_mapping.original_name]

                        # Build the INSERT statement using named placeholders.
                        columns_str = ', '.join(values.keys())
                        # Each placeholder is created using the column name prefixed with a colon.
                        placeholders_str = ', '.join([f":{col}" for col in values.keys()])
                        
                        # use for dates https://dateparser.readthedocs.io/en/latest/
                        
                        sql = f"INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders_str})"

                        # Use engine.begin() to automatically handle transactions.
                        conn.execute(text(sql), values)
                    except Exception as e:
                        self.log(f"Failed to insert row into table {row}: {e}")

        return "Success"
