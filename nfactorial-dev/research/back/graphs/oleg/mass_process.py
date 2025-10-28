from typing import List

from sqlalchemy import create_engine, event, text
from core.config import config
from graphs.base import AgentGraph
import json

from pydantic import BaseModel, Field
from llms import GPT_4o
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from models.file import File
import dateparser
from models.agent import Status
from .insighter import Insighter

import csv
from io import StringIO


class Column(BaseModel):
    column_name: str = Field(..., title="Column name", description="Name of the column")
    column_type: str = Field(..., title="Column type", description="Type of the column")


class Table(BaseModel):
    table_name: str = Field(..., title="Table name", description="Name of the table that AI agent created in the previous messages.")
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
            
    def bulk_load_using_copy(self, formatted_data, table_name):

        if not formatted_data:
            self.log("No data provided for insertion.")
            return

        columns = list(formatted_data[0].keys())
        csv_file = StringIO()

        writer = csv.writer(csv_file, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\')
        for row in formatted_data:
            writer.writerow([
                r'\N' if row[col] is None else (
                    # Replace carriage returns and newlines with escaped versions.
                    row[col].replace('\r', '\\r').replace('\n', '\\n') if isinstance(row[col], str) else row[col]
                )
                for col in columns
            ])

        csv_file.seek(0)
        
        # Debug: print first 5 rows of CSV data
        # csv_file.seek(0)
        # debug_reader = csv.reader(csv_file, delimiter='\t')
        # for i, row in enumerate(debug_reader):
        #     if i >= 5:
        #         break
        #     self.log(f"Row {i}: {row}")
        # csv_file.seek(0)

        raw_conn = self.get_engine().raw_connection()
        try:
            cursor = raw_conn.cursor()
            cursor.copy_from(csv_file, table_name, sep='\t', columns=columns)
            raw_conn.commit()
            self.log(f"Inserted {len(formatted_data)} rows into {table_name} using COPY command.")
        except Exception as e:
            raw_conn.rollback()
            self.log(f"Error during COPY insert: {e}")
        finally:
            cursor.close()
            raw_conn.close()

    
    def update_file_progress(self, file: File, progress: int):
        file.progress = progress
        self.db.commit()
        for workspace in self.agent.workspaces:
            self.notifier.notify(
                workspace.id,
                json.dumps(
                    {
                        "action": "update",
                        "item": "message",
                        "object": file.as_dict(),
                    }
                ),
            )
    
    def run(self):
        self.context["query_history"] = {}
        files = self.agent.files
        self.context["db_queries"] = []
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
            self.update_file_progress(file, 80)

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
                    title="Column name in the original data",
                    description="Column name in the original data",
                )
                table_name: str = Field(
                    ..., title="Column name in the table", 
                    description="Column name in the table",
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
            self.log(f"Table: {table}")
            self.log(f"Mapping: {mapping}")
            
            
            
            formatted_data = []
            cache_value = {}
            
            for row in data:
                values = {}
                for column_mapping in mapping.columns:
                    value = row[column_mapping.original_name]
                    
                    column_type = None
                    for column in table.columns:
                        if column.column_name == column_mapping.table_name:
                            column_type = column.column_type
                            break
                    
                    if column_type == "DATE":
                        if value and (len(value) == 10 or len(value) == 8): 
                            if value in cache_value:
                                value = cache_value[value]
                            else:
                                old_value = value
                                value = dateparser.parse(value, settings={'DATE_ORDER': 'DMY'})
                                value = value.isoformat()
                                cache_value[old_value] = value
                                
                    if column_type == "FLOAT":
                        try:
                            value = float(value)
                        except:
                            value = None
                    
                    if column_type == "INTEGER":    
                        try:
                            value = int(value)
                        except:
                            value = None
                    
                    if column_type == "TEXT":
                        pass            


                    # print(f"{column_mapping.table_name}: {value}")

                    values[column_mapping.table_name] = value

                formatted_data.append(values)

            self.log(f"Formatted data: {len(formatted_data)}")

            self.bulk_load_using_copy(formatted_data, table_name)

        self.log("Successfully created tables and inserted data")
        self.agent.system_prompt = history[1].content
        self.db.commit()

        for file in files:
            self.update_file_progress(file, 100)

        
        self.agent.status = Status.DONE
        self.db.commit()
        self.run_node(Insighter)

        return "Success"
