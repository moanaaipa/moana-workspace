from datetime import datetime

from sqlalchemy import create_engine, event, text
from core.config import config
from graphs.base import AgentGraph, Node


class MassFileProcess(Node):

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

    def create_table(self, name):
        engine = self.get_engine()
        columns_sql = []
        table_name = ""
        columns_mapping = {}
        if name == "detailed_info":
            table_name = "detailed_info"
            column_mapping = {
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
                }
        elif name == "account_details":
            table_name = "account_details"
            column_mapping = {
                "counterparty": "VARCHAR(255)",
                "counterparty_iic": "VARCHAR(255)",
                "debit_amount": "FLOAT",
                "credit_amount": "FLOAT",
                "description_of_transaction": "VARCHAR(1000)",
                "date_of_transaction": "DATE"
            }
        elif name == "card_details":
            table_name = "card_details"
            column_mapping = {
                "type_of_operation": "VARCHAR(255)",
                "amount_of_transaction": "FLOAT",
                "description_of_transaction": "VARCHAR(1000)",
                "date_of_transaction": "DATE"
            }


        columns_sql = [f"{col} {col_type}" for col, col_type in column_mapping.items()]
        sql = f"CREATE TABLE {table_name} ({', '.join(columns_sql)})"
        with engine.connect() as conn:
            conn.execute(text(sql))
            conn.commit()

    def insert_data(self, table_name, transactions_list):
        """Insert data into the specified table from the transactions list."""
        engine = self.get_engine()

        if not transactions_list:
            return

        # Extract column names from the first transaction
        if table_name == "detailed_info":
            columns = [
                "sales_address",
                "operation_date",
                "operation_time",
                "operation_amount",
                "kaspi_service_cost",
                "operation_type",
                "payment_method",
                "payment_channel",
                "operation_number",
                "purchase_details"
            ]
            column_mapping = {
                "Адрес точки продаж": "sales_address",
                "Дата операции": "operation_date",
                "Время операции": "operation_time",
                "Сумма операции": "operation_amount",
                "Стоимость услуг Kaspi": "kaspi_service_cost",
                "Тип операции": "operation_type",
                "Способ оплаты": "payment_method",
                "Канал оплаты": "payment_channel",
                "Номер операции": "operation_number",
                "Детали покупки": "purchase_details"
            }
            transactions_list = [
                {column_mapping[key]: value for key, value in transaction.items() if key in column_mapping}
                for transaction in transactions_list
            ]
            for i in transactions_list:
                i['operation_time'] = datetime.strptime(i['operation_time'], '%H:%M:%S').time()
                i['operation_date'] = datetime.strptime(i['operation_date'], '%d.%m.%Y').date()
                # i['operation_amount'] = float(str(i['operation_amount'].replace(' ', '').replace(',', '.')))
                # i['kaspi_service_cost'] = float(str(i['kaspi_service_cost'].replace(' ', '').replace(',', '.')))
        else:
            columns = transactions_list[0].keys()
            for i in transactions_list:
                try:
                    i['date_of_transaction'] = datetime.strptime(i['date_of_transaction'], '%d.%m.%Y').date()
                except:
                    i['date_of_transaction'] = datetime.strptime(i['date_of_transaction'], '%Y-%m-%d').date()
        column_names = ", ".join(columns)
        placeholders = ", ".join([f":{col}" for col in columns])

        sql = f"INSERT INTO {table_name} ({column_names}) VALUES ({placeholders})"

        with engine.connect() as conn:
            conn.execute(text(sql), transactions_list)
            conn.commit()

    def run(self, file_name, transactions_list):
        """Creates table and inserts transaction data."""
        name = file_name.split('.')[0]
        self.create_table(name)
        self.insert_data(name, transactions_list)


