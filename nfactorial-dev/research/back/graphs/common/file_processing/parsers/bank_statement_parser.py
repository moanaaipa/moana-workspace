import base64
from io import BytesIO
import fitz
import requests
from langchain_core.messages import HumanMessage
from langchain_openai import AzureChatOpenAI

from core.config import config
from graphs.common.file_processing.parsers.base_parser import BaseParser
from pydantic import BaseModel, Field
from typing import List, Callable

class BankStatement(BaseModel):
    card_number: str = Field(..., description="Last 4 digits of a card number")
    starting_balance: float = Field(..., description="Amount of money available in KZT before any transaction")

class Transaction(BaseModel):
    description: str = Field(..., description="Transaction description. Extract this info only from one column. If the information spans multiple columns, choose the last column among them.")
    amount: float = Field(..., description="Transaction amount in KZT. Positive for income. Negative for expense.")
    date: str = Field(..., description="Date in this format: %d.%m.%y. For example: 25.12.24.")

class Transactions(BaseModel):
    transactions: List[Transaction] = Field(..., description="List of transactions")

class BankStatementParser(BaseParser):

    @classmethod
    def process_first_page(cls, image_bytes) -> BankStatement:
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.0,
            max_retries=2,
        )
        model = model.with_structured_output(BankStatement)

        raw_bytes = image_bytes.getvalue()

        base64_image = base64.b64encode(raw_bytes).decode("utf-8")
        message = HumanMessage(
            content=[
                {"type": "text",
                 "text": """
You are a highly capable bank statement parser specialized in extracting data from bank statement images.
Your task is to extract information about the account.
...
"""},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{base64_image}"},
                },
            ],
        )
        return model.invoke([message])
    
    @classmethod
    def process_image(cls, image_bytes) -> Transactions:
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.0,
            max_retries=2,
        )
        model = model.with_structured_output(Transactions)

        raw_bytes = image_bytes.getvalue()

        base64_image = base64.b64encode(raw_bytes).decode("utf-8")
        message = HumanMessage(
            content=[
                {"type": "text",
                 "text": """
You are a highly capable bank statement parser specialized in extracting data from bank statement images. 
Your task is to extract all transactions.

Here is how you should extract a transaction:
- description: Transaction description. Extract this info only from one column. If the information spans multiple columns, choose the last column among them.
- amount: Transaction amount in KZT. Positive for income. Negative for expense.
- date: Date in this format: %d.%m.%y. For example: 25.12.24.

Do not include transactions where amount is zero or date is not specified.
First, count how many rows are there. Then, start parsing each row one by one.

Here is the image:
"""},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{base64_image}"},
                },
            ],
        )
        return model.invoke([message])

    @classmethod
    def pdf_parser(cls, pdf_file_bytes: bytes, on_process: Callable[[int, int], None]) -> tuple[BankStatement, List[Transaction]]:
        """
        Convert all pages of a PDF (from file bytes) into images and send each image as bytes to a processing function.

        Args:
            pdf_file_bytes (BytesIO): File bytes of the PDF.

        Returns:
            str: A string of results from the processing function.
        """
        doc = fitz.open(stream=pdf_file_bytes, filetype="pdf")
        
        all_transactions = []

        for page_number in range(len(doc)):
            on_process(page_number + 1, len(doc))

            page = doc[page_number]
            pix = page.get_pixmap(dpi=400)

            # Convert the page to image bytes
            image_bytes = BytesIO(pix.tobytes("png"))
            try_cnt = 5

            if page_number == 0:
                bank_statement = None
                for try_idx in range(try_cnt):
                    try:
                        bank_statement = cls.process_first_page(image_bytes)
                        break
                    except Exception as e:
                        print("Retrying...")
                        if try_idx == try_cnt - 1:
                            raise e


            # Process the image bytes
            transactions = None
            for try_idx in range(try_cnt):
                try:
                    transactions = cls.process_image(image_bytes)
                    break
                except Exception as e:
                    print("Retrying...")
                    if try_idx == try_cnt - 1:
                            raise e
            all_transactions += transactions.transactions

        return bank_statement, all_transactions

    @classmethod
    def get_content(cls, pdf_file_bytes: BytesIO, on_process: Callable[[int, int], None]) -> tuple[BankStatement, List[Transaction]]:
        return cls.pdf_parser(pdf_file_bytes, on_process)

    @classmethod
    def count_pages(cls, pdf_file_bytes: bytes) -> int:
        doc = fitz.open(stream=pdf_file_bytes, filetype="pdf")
        return len(doc)    

    @classmethod
    def get_pages_count(cls, pdf_file_bytes: BytesIO) -> tuple[BankStatement, List[Transaction]]:
        return cls.count_pages(pdf_file_bytes)