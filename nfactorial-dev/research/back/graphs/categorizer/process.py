import json
import uuid
from io import BytesIO
from typing import List, Tuple
import pdfplumber
from fastapi import UploadFile
from fpdf import FPDF
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from reportlab.lib.units import inch
from rollbar import agent_log

from graphs.common.file_processing.parsers import (
    TextParser,
    PdfParser,
    ImageJpegParser,
    ImagePngParser,
    ExcelParser,
    CsvParser,
    LinkedInParser,
    WebParser,
    DocxParser,
)

import magic
import requests
from PyPDF2 import PdfReader
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from pydantic import BaseModel, Field
from sqlalchemy import select

from models import User, CategorizerFile
from models.audit_file import AuditFile
from services.email_service import send_report_email, send_audit_email
from core.config import config
from graphs.base import Graph, Node
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser, ImageJpegParser
import re

from services.email_service import send_nuggets_email

class CategorizerGraph(Graph):
    node_name = "Structure output from Dominick Toretto"

    def get_model(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def get_mini(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o-mini",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def run(self, files: dict, schema:list[dict], user_id: str):
        print("I am in CategorizerGraph, will keep you updated.")
        # print(files)
        print(schema)
        categorize_model = (self.db.execute(select(CategorizerFile).filter_by(user_id=user_id))).scalars().first()
        if categorize_model:
            categorize_model.status = "processing"
        else:
            categorize_model = CategorizerFile(
                id=str(uuid.uuid4()),
                user_id=user_id,
                status="processing",
            )
            self.db.add(categorize_model)
        self.db.commit()
        try:
            print("I am starting Node")
            final_dict = self.run_node(ParseFileNode,files, schema)
            categorize_model.content = json.dumps(final_dict)
            categorize_model.status = "finished"
            self.db.commit()
        except Exception as e:
            categorize_model.status = "error"
            self.db.commit()


class ParseFileNode(Node):
    node_name = "I am parsing files!"

    def get_model(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def merge_dicts(self, dict_list):
        merged_dict = {}
        for index, item in enumerate(dict_list, start=1):
            for key, value in item.items():
                if value != "null":
                    if key not in merged_dict:
                        merged_dict[key] = []
                    merged_dict[key].append(f"Content #{index}\n{value}")

        final_dict = {key: "\n".join(values) for key, values in merged_dict.items()}
        return final_dict

    def run(self, files:dict, schema: list[dict]):

        parsers = {
            "txt": TextParser,
            "json": TextParser,
            "pdf": PdfParser,
            "csv": CsvParser,
            "xls": ExcelParser,
            "xlsx": ExcelParser,
            "pptx": PPTXParser,
            "jpeg": ImageJpegParser,
            "jpg": ImageJpegParser,
            "png": ImagePngParser,
            "docx": DocxParser,
        }

        final_fields = []
        for file in files:
            file_extension = file["filename"].lower().split(".")[-1]
            parser = parsers.get(file_extension, None)
            if parser:
                info = parser.get_content(file["content"])
                column = self.run_node(StructurizerNode, info, schema)
                final_fields.append(column)

        merged_dict = self.merge_dicts(final_fields)
        final_dict = {}
        for key, value in merged_dict.items():
            merged_content = self.smart_merge(key, value)
            final_dict[key] = merged_content
        return final_dict

    def smart_merge(self, key, value):
        occurrences = value.split("\nOccurrence #")
        if len(occurrences) == 2:
            formatted_value = value.split("\nOccurrence #")[1]
            return formatted_value

        llm = self.get_model()

        class Response(BaseModel):
            merged_content: str = Field(...,
                                     description="Merged Information from several sources")
            reasoning: str = Field(..., description="Reasoning")

        llm = llm.with_structured_output(Response)
        message = f"Name of the field: {key}\n" + value
        messages = [
            SystemMessage(MERGER_SYSTEM_PROMPT),
            HumanMessage(message),

        ]
        response: Response =llm.invoke(messages)

        return response.merged_content


class StructurizerNode(Node):
    node_name = "I am looking for your information!"

    def get_model(self):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
            temperature=0.2,
        )
        return model

    def extract_data(self, data: str, fields: list[dict]):
        if len(fields) == 0:
            return {}

        llm = self.get_model()

        messages = [
            SystemMessage(
                """
You are tasked with parsing a text file (such as a CV, newspapers, reports, or any document) and extracting specific information based on the provided fields schema. T
he extracted data should be accurate, allowed data type is only string , and be formatted as per the examples.If it is not found it should be null written as string.
"""
            ),
            HumanMessage(
                """
Content: 
<content>
John Doe is a Senior Software Engineer with 5 years of professional experience. 
He holds a Bachelor of Science in Computer Science from XYZ University. 
John is proficient in Java, Python, SQL, and C++. One of his notable projects includes developing an e-commerce website using Java and the Spring Framework. 
He is an Oracle Certified Java Programmer and is fluent in English and Spanish. John is currently available to start a new position immediately.
</content>
Data Fields:
<fields>
[
{
"name": "name",
"description": "Candidate's full name. All fields can be null.",
},
{
"name": "skills",
"description": "Indicates the candidate's skills in enumerated array string. All fields can be null.",
},
{
"name": "open_to_work",
"description": "Indicates if the candidate is open to work (true/false). All fields can be null.",
},
{
"name": "working_experience_years",
"description": "Indicates the candidate's years of working experience. All fields can be null.",
},
{
"name": "mothers_name",
"description": "Name of the mother.All fields can be null",
}
]
</fields>
"""
            ),
            AIMessage(
                """
```json
{
"name": "John Doe",
"skills": "Java, Python, SQL, C++",
"open_to_work": "True",
"working_experience_years": "5"
"mothers_name": "null"
}
```
"""
            ),
            HumanMessage(
                f"""
Content:
<content>
{data}
</content>
Data Fields:
<fields>
{json.dumps(fields, indent=4)}
</fields>
"""
            ),
        ]
        columns = llm.invoke(messages).content
        columns = columns.split("```json")[1].split("```")[0].strip()
        columns = json.loads(columns)
        return columns

    def run(self, content: str, schema: list[dict]):
        columns = self.extract_data(content, schema)
        return columns


MERGER_SYSTEM_PROMPT = """
You are a Merger Agent responsible for combining multiple occurrences of the same field into one final value.

Field Name: You will be given the name of the field (e.g., “Name,” “Address,” “Summary,” etc.).
Occurrences: For each field, you may see several occurrences labeled as “Occurrence #1,” “Occurrence #2,” and so on. Each occurrence includes a snippet of text related to this field.

Your tasks:
	1.	Analyze Similarities/Overlaps: Identify whether these occurrences describe the same information or different aspects of the same topic.
	2.	Combine Where Logical: If two or more occurrences provide complementary or additional details, merge them into a single, well-structured final text.
	3.	Choose the Most Accurate Single Value: If the occurrences contradict each other or no meaningful combination is possible, pick the best or most logical value that corresponds to the field.
	4.	Output Requirements: Provide a single, concise string that represents the final merged value for the field.

Example Input:
Field Name: Name
Occurrence #1
John Doe
Occurrence #2
Jane Doe

Example Output:
John Doe and Jane Doe
(if the two names should both be preserved)

or

John Doe
(if it is determined that the first name is the most accurate or the second is an accidental variation)

Additional Notes:
	•	Use common sense and contextual clues to decide whether to combine values or select a single one.
	•	The final merged value should be clear, coherent, and accurate according to the field name.
	•	If there is no direct logic to combine the values (e.g., drastically conflicting data), choose the most suitable single value.
"""