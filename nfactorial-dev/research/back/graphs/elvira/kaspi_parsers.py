import re
from datetime import datetime
import json
from typing import Type, List
from tabulate import tabulate
import tabula
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
import fitz
import base64
from graphs.common.file_processing.parsers.pdf_as_image_parser import PdfAsImageParser
from models import Message, File
from graphs.base import Node
from pydantic import BaseModel, Field
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from core.config import config
from llms import GPT_4o, GPT_o1
from langchain_community.chat_models import ChatDeepInfra
import pandas as pd
import io

USE_GPT = True

class ParseDetailedTransactions(Node):
    node_name = "ParseDetailedTransactions"

    def run(self, file: File):
        if file.file_name.endswith('xlsx'):
            file_bytes = io.BytesIO(file.file_bytes)
            df = pd.read_excel(file_bytes, sheet_name="Sheet1", header=18)

            if df.columns[0].startswith("Unnamed"):
                df = df.drop(columns=df.columns[0])

            transactions = df.to_dict(orient="records")
            return transactions
        elif file.file_name.endswith('pdf'):
            return []

class ParseAccountDetails(Node):
    node_name = "ParseAccountDetails"

    def get_model(self):
        # llm = GPT_o1()
        llm = GPT_4o(
            temperature=0.2,
        )
        return llm

    def format_date(self, date_value):
        """
        Convert the date format to YYYY-MM-DD.
        """
        if isinstance(date_value, str):
            try:
                return datetime.strptime(date_value, "%d.%m.%Y %H:%M:%S").strftime("%Y-%m-%d")
            except ValueError:
                return datetime.strptime(date_value, "%d.%m.%Y").strftime("%Y-%m-%d")
        return None

    def run(self, file: File):
        if file.file_name.endswith('pdf'):
            dfs = tabula.read_pdf(io.BytesIO(file.file_bytes), pages="all", multiple_tables=True)

            # Ensure we have extracted tables
            if not dfs or len(dfs) == 0:
                raise ValueError("No tables were found in the provided PDF.")

            llm = self.get_model()

            class Transaction(BaseModel):
                counterparty: str
                debit_amount: float
                credit_amount: float
                description_of_transaction: str
                date_of_transaction: str

            class TransactionList(BaseModel):
                transactions: List[Transaction]

            response_transactions = []
            llm = llm.with_structured_output(TransactionList)
            for i, df in enumerate(dfs):
                table_str = f"\nTable {i + 1}:\n" + tabulate(df, headers='keys', tablefmt='grid') + "\n"
                messages = [
                    SystemMessage(content="""
    You are an agent that will be given different tables of transactions.
    Your task is to extract all transactions in this precise JSON format:
        {
            "counterparty": "ТОО Kaspi Pay БИН/ИИН 1234567899",
            "counterparty_iic": "KZ99999S999999999999",
            "debit_amount": 100.0,
            "credit_amount": 0.0,
            "description_of_transaction": "Description",
            "date_of_transaction": "2023-01-31"
        }
    
    Instructions:
    1. **Date Format**: Ensure the date field is always in the format YYYY-MM-DD. If the input contains alternative formats, normalize them to YYYY-MM-DD.
    2. **IIC(Individual Identification Code):
        It is Individual Identification Code of the client,usually it will be given as 'ИИК бенеф'(индивидуальный идентификационный код) field.
    3. **Counterparty**:
        - Instead of separate sender and receiver fields, use a single `counterparty` field.
        - If the transaction is a debit (outgoing transaction), the `counterparty` should be the receiver.
        - If the transaction is a credit (incoming transaction), the `counterparty` should be the sender.
        - If no counterparty is available, use `None` as a placeholder.
    4. **Empty Fields**: If any fields (e.g., description, sender, or receiver) are missing or empty, replace them with the value `None`.
    5. **Headers Adaptation**:
        - Table headers may vary in naming conventions or languages. For example:
            - 'Date' might appear as 'Дата'.
            - 'Amount' might appear as 'Сумма'.
        - Adapt accordingly to ensure correct extraction of fields.
    6. **Consistency**:
        - Ensure uniform formatting and structure for all outputs.
        - Handle edge cases where rows may have missing or incomplete data.
    
    Your output must only include valid structured transaction data in the specified format.
    
    If you encounter an unparseable table or invalid data, exclude it from the output rather than making assumptions.
                """
                                  ),
                    HumanMessage(content=f"Here is the table:\n{table_str}"),
                ]
                # Ensure model outputs a structured response
                response: TransactionList = llm.invoke(messages)
                response_transactions.extend(response.transactions)
            transactions_list = [transaction.model_dump() for transaction in response_transactions]
            return transactions_list
        elif file.file_name.endswith('xlsx'):
            file_bytes = io.BytesIO(file.file_bytes)
            df = pd.read_excel(file_bytes, header=11)

            if "№\nдокумента" in df.columns:
                df = df.dropna(subset=["№\nдокумента"])

            transactions = []
            for _, row in df.iterrows():
                formatted_date = self.format_date(row.get("Дата операции", None))

                if formatted_date is None:
                    continue  # Skip this record if the date is None

                transactions.append({
                    "counterparty": row.get("Наименование бенефициара / отправителя денег", None),
                    "counterparty_iic": row.get("ИИК бенефициара / отправителя денег", None),
                    "debit_amount": row.get("Дебет", 0.0) if pd.notna(row.get("Дебет")) else 0.0,
                    "credit_amount": row.get("Кредит", 0.0) if pd.notna(row.get("Кредит")) else 0.0,
                    "description_of_transaction": row.get("Назначение платежа", None),
                    "date_of_transaction": formatted_date
                })

            # self.log(transactions)
            return transactions



class ParseCardDetails(Node):
    node_name = "ParseCardDetails"

    def get_model(self):
        # llm = GPT_o1()
        llm = GPT_4o(
            temperature=0.2,
        )
        return llm

    def process_image(self, image_bytes):
        model = self.get_model()

        raw_bytes = image_bytes.getvalue()

        # Encode the raw bytes in Base64
        base64_image = base64.b64encode(raw_bytes).decode("utf-8")
        message = HumanMessage(
            content=[
                {"type": "text",
                 "text": """
        You are a highly capable document parser specialized in extracting text from images. 
        Your task is to extract and summarize information in the image and format it into this precise JSON schema:
            {
                "type_of_operation": "Покупка",
                "amount_of_transaction": -100.0,
                "description_of_transaction": "Description",
                "date_of_transaction": "2023-01-31"
            }
        
        NOTES:
            IN the beginning you will be given small table with 'Краткое содержание операций по карте:' do not parse this table.
            It is not transaction that we need
        
        Instructions:
        1. **Type of Operation**: 
            - Specify what kind of the transaction is , in the fields 'Операция'.
        2. **Amount of Transaction**:
            - Extract numerical values representing the transaction amount in tenge. Sometimes it can be give in multiple currencies like: "-15826,62 ₸(- 29,99 $) and you need to retrieve only -15826.62'.".
            You need to retrieve only ₸(Tenge) values.
            Value can be negative.
        3. **Description**:
            - Summarize or include key descriptive text for the transaction.
        4. **Date Format**:
            - Always use the format YYYY-MM-DD.
        5. **Empty Fields**: 
            - If any fields are missing or empty, replace them with the value `None`.
        
        If an image does not contain transactional text, do not infer or assume any information.
        """
        },
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{base64_image}"},
                },
            ],
        )
        class Transaction(BaseModel):
            type_of_operation: str
            amount_of_transaction: float
            description_of_transaction: str
            date_of_transaction: str

        class TransactionList(BaseModel):
            transactions: List[Transaction]

        response: TransactionList = model.with_structured_output(TransactionList).invoke([message])
        return response.model_dump()["transactions"]

    def run(self, file: File):
        if file.file_name.endswith('pdf'):
            pdf_file_bytes = io.BytesIO(file.file_bytes)
            doc = fitz.open(stream=pdf_file_bytes, filetype="pdf")
            transactions = []

            for page_number in range(len(doc)):
                page = doc[page_number]
                pix = page.get_pixmap()

                # Convert the page to image bytes
                image_bytes = io.BytesIO(pix.tobytes("png"))

                # Process the image bytes
                current_transactions = self.process_image(image_bytes)
                transactions.extend(current_transactions)

            return transactions
        elif file.file_name.endswith('xlsx'):
            file_bytes = io.BytesIO(file.file_bytes)
            start_row = 21  # Change if transactions start on a different row

            # Read the file starting from the appropriate row
            df = pd.read_excel(file_bytes, header=start_row)
            df = df.dropna(how='all', axis=1).dropna(how='all', axis=0)

            df.columns = [f"Column_{i}" for i in range(len(df.columns))]

            amount_pattern = r"[+-]?\s?\d{1,3}(?:\s?\d{3})*(?:,\d{2})?\s₸"

            if "Column_2" in df.columns:
                df["Column_1"] = df["Column_2"].apply(
                    lambda x: re.search(amount_pattern, x).group(0) if pd.notna(x) and re.search(amount_pattern,
                                                                                                 x) else None
                )

            df["Column_2"] = df["Column_3"]  # Move the correct operation text
            if "Column_5" in df.columns:
                df["Column_3"] = df["Column_5"]
            df.rename(
                columns={"Column_0": "Date", "Column_1": "Amount", "Column_2": "Operation", "Column_3": "Details"},
                inplace=True)
            df = df[["Date", "Amount", "Operation", "Details"]]

            def clean_amount(amount):
                if pd.isna(amount):
                    return None
                amount = re.sub(r"[^\d,-]", "", amount)
                amount = amount.replace(",", ".")
                return float(amount)

            df["Amount"] = df["Amount"].apply(clean_amount)

            transactions_list = df.apply(lambda row: {
                "type_of_operation": row["Operation"],
                "amount_of_transaction": row["Amount"],
                "description_of_transaction": row["Details"],
                "date_of_transaction": row["Date"]
            }, axis=1).tolist()

            transactions_list = [
                transaction for transaction in transactions_list
                if all(
                    pd.notna(value) and value not in [None, 'nan', 'NaN', ''] and not isinstance(value,
                                                                                                 float) or not pd.isna(
                        value)
                    for value in transaction.values()
                )
            ]
            return transactions_list



