from sqlalchemy import MetaData, create_engine, text, event

from .base import BaseClient


class SqlAlchemyClient(BaseClient):
    """
    Expected configs:
    {
        "creds": {
            "connection_string": "postgresql://user:password@localhost/dbname",
            "schema": "schema_name" // optional
        }
    }
    """

    def __init__(self, configs):
        super().__init__(configs)

        if "creds" not in self.configs:
            raise ValueError("creds is required in configs")
        if "connection_string" not in self.configs["creds"]:
            raise ValueError("connection_string is required in creds")

    def query(self, query):
        connection_string = self.configs["creds"]["connection_string"]

        engine = create_engine(connection_string)

        schema = self.configs["creds"].get("schema")
        if engine.dialect.name == "postgresql" and schema:

            @event.listens_for(engine, "connect")
            def set_search_path(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute(f"SET search_path TO {schema}")
                cursor.close()

        with engine.connect() as connection:
            result = connection.execute(text(query))

        return list(result.mappings())

    def get_info(self):
        connection_string = self.configs["creds"]["connection_string"]
        schema = self.configs["creds"].get("schema")
        engine = create_engine(connection_string)

        # Set the search_path for PostgreSQL if a schema is provided.
        if engine.dialect.name == "postgresql" and schema:
            @event.listens_for(engine, "connect")
            def set_search_path(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute(f"SET search_path TO {schema}")
                cursor.close()

        # Reflect the metadata to retrieve table definitions.
        metadata = MetaData()
        if schema:
            metadata.reflect(bind=engine, schema=schema)
        else:
            metadata.reflect(bind=engine)

        tables_info = ""
        for table_name, table in metadata.tables.items():
            if engine.dialect.name == "postgresql":
                if "." in table_name:
                    schema_part, table_part = table_name.split('.', 1)
                    table_name = f'"{schema_part}"."{table_part}"'
                else:
                    table_name = f'"{table_name}"' # Quote table name for PostgreSQL.
            try:
                with engine.connect() as connection:
                    table_info = f"Table_name: {table_name}\n"
                    # List column definitions along with any foreign key indication.
                    for column in table.columns:
                        fk = " (foreign key)" if column.foreign_keys else ""
                        table_info += f"  {column.name} = {column.type}{fk}\n"

                    sample_query = f'SELECT * FROM {table_name} LIMIT 1'
                    sample_result = connection.execute(text(sample_query))
                    sample_row = list(sample_result.mappings())

                    count_query = f'SELECT COUNT(*) as count FROM {table_name}'
                    count_result = connection.execute(text(count_query))
                    row_count = list(count_result.mappings())[0]["count"]

                    table_info += f"Total rows: {row_count}\n"
                    if sample_row:
                        tables_info += "Sample row:\n"
                        for key, value in sample_row[0].items():
                            str_value = str(value)
                            if len(str_value) > 300:
                                str_value = str_value[:297] + "..."
                            tables_info += f"  {key}: {str_value}\n"
                    table_info += "\n"

                    tables_info += table_info
            except Exception as e:
                if "permission denied" in str(e).lower():
                    print(f"Skipping table {table_name} due to permission denied")
                    continue
                else:
                    raise e

        return tables_info


