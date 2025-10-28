from typing import Any
import clickhouse_connect
from .base import BaseClient


class ClickHouseClient(BaseClient):

    def __init__(self, configs) -> None:
        self.configs = configs
        self._client = None  # Lazy initialization

    def get_client(self):
        if self._client is None:
            self._client = clickhouse_connect.get_client(
                host=self.configs["creds"]["host"],
                port=self.configs["creds"]["port"],
                username=self.configs["creds"]["username"],
                password=self.configs["creds"]["password"],
                secure=self.configs["creds"].get("secure", False),
                database=self.configs["creds"]["database"],
                http_proxy=self.configs["creds"].get("http_proxy"),
                https_proxy=self.configs["creds"].get("https_proxy"),
            )
        return self._client

    def query(self, query) -> Any:
        client = self.get_client()
        result = client.query(query)
        return list(result.result_set)
    
    
    def get_info(self):
        tables = self.query("SHOW TABLES")

        tables_info = ""
        for row in tables:
            # Assuming each row is a tuple with the table name as its first element.
            table_name = row[0] if isinstance(row, (tuple, list)) else row
            tables_info += f"Table_name: {table_name}\n"

            columns = self.query(f"DESCRIBE TABLE {table_name}")
            column_names = []
            for col in columns:
                # DESCRIBE TABLE returns rows where first element is column name and second is type.
                col_name = col[0]
                col_type = col[1]
                column_names.append(col_name)
                tables_info += f"  {col_name} = {col_type}\n"

            sample = self.query(f"SELECT * FROM {table_name} LIMIT 1")
            count_result = self.query(f"SELECT COUNT(*) as count FROM {table_name}")
            row_count = (
                count_result[0][0]
                if count_result and len(count_result[0]) > 0
                else "N/A"
            )
            tables_info += f"Total rows: {row_count}\n"
            if sample:
                tables_info += "Sample row:\n"
                sample_row = sample[0]
                # Zip the column names with sample row values.
                for col_name, value in zip(column_names, sample_row):
                    str_value = str(value)
                    if len(str_value) > 300:
                        str_value = str_value[:297] + "..."
                    tables_info += f"  {col_name}: {str_value}\n"\

            tables_info += "\n"

        return tables_info
