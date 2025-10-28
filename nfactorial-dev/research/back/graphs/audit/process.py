from io import BytesIO
from typing import List, Tuple
import pdfplumber
from fpdf import FPDF
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from reportlab.lib.units import inch


import magic
import requests
from PyPDF2 import PdfReader
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from pydantic import BaseModel
from sqlalchemy import select

from models import User
from models.audit_file import AuditFile
from services.email_service import send_report_email, send_audit_email
from core.config import config
from graphs.base import Graph, Node
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser, ImageJpegParser
import re

from services.email_service import send_nuggets_email

# class ProcessVideoNode(Node):
#     node_name = "Processing Nuggets Order"
#
#     def run(self, file_bytes: List[bytes], questions_bytes: bytes ):
#         self.run_node(TransribeVideoNode, youtube_video)
#
#         nuggets: list[Nugget] = self.run_node(CookNuggetsNode, youtube_video)
#
#         self.run_node(PackNuggetsNode, youtube_video, nuggets)
#
#         self.db.commit()


class RequestAuditGraph(Graph):
    node_name = "Request Audit from Jason Statham"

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



    def run(self, file_bytes: List[Tuple[str, bytes]], questions_bytes: bytes, final_file_id: str):
        file_contents = []
        file_names = []
        for i, (pdf_name, pdf_bytes) in enumerate(file_bytes):
            print(pdf_name)
            pdf_content = self.extract_pdf_content(pdf_bytes)
            file_contents.append(pdf_content)
            file_names.append(pdf_name)

        questions_content = self.extract_questions(questions_bytes)
        questions = self.retrieve_questions(questions_content)
        results = []
        cnt = 0
        print(len(questions))
        for question in questions:
            print(cnt)
            question_occurrences = {"question": question, "answers": []}
            for file_data, file_name in zip(file_contents, file_names):
                page_count = 0
                combined_content = ""

                for page_data in file_data:
                    page_number = page_data["page_number"]
                    page_content = page_data["content"]

                    # Add the current page content to the combined content
                    combined_content += f"Page {page_number}\n{page_content}\n"
                    page_count += 1

                    # Process when 3 pages are combined
                    if page_count == 10:
                        reference, answer = self.find_reference(combined_content, question)
                        if reference is not None:
                            question_occurrences["answers"].append({
                                "reference": f"File name: {file_name}. Reference: {reference}",
                                "answer": answer,
                            })

                        # Reset for the next group of 3 pages
                        page_count = 0
                        combined_content = ""

                # Process remaining pages if they don't form a complete group of 3
                if combined_content:
                    reference, answer = self.find_reference(combined_content, question)
                    if reference is not None:
                        question_occurrences["answers"].append({
                            "reference": f"File name: {file_name}. Reference: {reference}",
                            "answer": answer,
                        })


            results.append(question_occurrences)
            cnt += 1
        final_bytes = self.create_pdf(results)

        final_file = (self.db.execute(select(AuditFile).filter_by(id=final_file_id))).scalars().first()
        final_file.file_bytes = final_bytes
        user = (self.db.execute(select(User).filter_by(id=final_file.user_id))).scalars().first()
        self.db.commit()

        send_audit_email(user.email, final_file.file_name, "Your report has been generated!")

    def create_pdf(self, results) -> bytes:
        """
        Create a PDF document from the given results using ReportLab.

        Args:
            results (list): A list of questions with their answers and references.
            output_path (str): The path to save the generated PDF.
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72,
        )
        styles = getSampleStyleSheet()
        elements = []

        title = "Audit Results"
        elements.append(Paragraph(title, styles["Title"]))
        elements.append(Spacer(1, 0.5 * inch))

        for result in results:
            question = result["question"]
            answers = result["answers"]

            elements.append(Paragraph(f"<b>Question:</b> {question}", styles["Heading2"]))
            elements.append(Spacer(1, 0.2 * inch))

            if answers:
                for answer in answers:
                    reference = answer.get("reference", "No reference")
                    answer_text = answer.get("answer", "No answer")

                    elements.append(
                        Paragraph(f"<b>Reference:</b> {reference}", styles["BodyText"])
                    )
                    elements.append(
                        Paragraph(f"<b>Answer:</b> {answer_text}", styles["BodyText"])
                    )
                    elements.append(Spacer(1, 0.1 * inch))
            else:
                elements.append(Paragraph("No answers found.", styles["BodyText"]))
                elements.append(Spacer(1, 0.1 * inch))

            elements.append(Spacer(1, 0.3 * inch))

        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()

    def find_reference(self, content: str, question: str):
        llm = self.get_model()
        message_for_search = f"""
Here is the query:
{question}

Here is the content:
{content}        
"""
        messages = [SystemMessage(SYSTEM_PROMPT_FOR_SEARCHER),HumanMessage(message_for_search)]
        class SearcherModel(BaseModel):
            is_found: bool
            answer: str
            reference: str

        llm = llm.with_structured_output(SearcherModel)
        try:
            response: SearcherModel = llm.invoke(messages)
        except Exception as e:
            try:
                llm_backup = ChatOpenAI(
                    model="gpt-4o",
                    temperature=0.2,
                )
                response: SearcherModel = llm_backup.with_structured_output(SearcherModel).invoke(messages)
            except Exception as e:
                return None, None



        if response.is_found:
            return response.reference,response.answer
        else:
            return None, None

    def retrieve_questions(self, content: list):
        llm = self.get_model()

        # class QuestionItem(BaseModel):
        #     unique_id: str
        #     question: str

        class RetrieverModel(BaseModel):
            questions: List[str]

        llm = llm.with_structured_output(RetrieverModel)
        final_questions = []
        for item in content:
            message_with_content = f"""
    Here is the given questionnaire file:
    {item}
    """
            try:
                response = llm.invoke([SystemMessage(SYSTEM_PROMPT_FOR_RETRIEVER),HumanMessage(message_with_content)])
            except Exception as e:
                try:
                    llm_backup = ChatOpenAI(
                        model="gpt-4o",
                        temperature=0.2,
                    )
                    response: RetrieverModel = llm_backup.with_structured_output(RetrieverModel).invoke([SystemMessage(SYSTEM_PROMPT_FOR_RETRIEVER),HumanMessage(message_with_content)])
                except Exception as e:
                    continue

            current_questions = response.questions
            final_questions.extend(current_questions)
        final_questions = list(set(final_questions))
        return final_questions

    @staticmethod
    def extract_questions(pdf_bytes: bytes) -> List[str]:
        """
        Extract content from the PDF file and group pages in pairs.

        Args:
            pdf_bytes (bytes): The binary content of the PDF file.

        Returns:
            List[str]: A list where each element contains the combined content of two consecutive pages.
        """
        grouped_content = []
        current_group = []

        with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
            for page_number, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text()
                if page_text:
                    content = page_text
                else:
                    # Handle pages with images instead of text
                    page_image = page.to_image(resolution=300).original
                    image_bytes = BytesIO()
                    page_image.save(image_bytes, format="JPEG")
                    try:
                        image_content = ImageJpegParser.get_content(image_bytes.getvalue())
                        content = f"[Image][Description of image: {image_content}]"
                    except Exception as e:
                        content = "[Image]"
                        print(e)

                # Clean up null characters
                content = content.replace('\x00', '')

                # Add the current page content to the group
                current_group.append(content)

                # Group pages in pairs
                if len(current_group) == 5 or page_number == len(pdf.pages):
                    grouped_content.append("\n".join(current_group))
                    current_group = []

        return grouped_content

    @staticmethod
    def extract_pdf_content(pdf_bytes: bytes) -> str:
        content_with_metadata = []
        with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
            for page_number, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text()
                if page_text:
                    content = page_text
                else:
                    # Handle pages with images instead of text
                    page_image = page.to_image(resolution=300).original
                    image_bytes = BytesIO()
                    page_image.save(image_bytes, format="JPEG")
                    try:
                        image_content = ImageJpegParser.get_content(image_bytes.getvalue())
                        content = f"[Image][Description of image: {image_content}]"
                    except Exception as e:
                        content = "[Image]"
                        print(e)

                # Clean up null characters
                content = content.replace('\x00', '')

                # Append page content with metadata
                content_with_metadata.append({
                    "page_number": page_number,
                    "content": content
                })

        return content_with_metadata

SYSTEM_PROMPT_FOR_RETRIEVER = """
You are an advanced requirement and question extraction agent. 
Your task is to analyze a provided text and identify every segment that either:
- Asks a direct or implied question (whether or not it ends with a question mark), or
- States a requirement, instruction, or directive that appears to demand a response, explanation, or proof of compliance.

Steps to follow:
1. Identify every relevant segment of text that meets the criteria above. Such items might begin with phrases like 
   "The Operator shall…," "You must…," "Is there…?," "How to…?," or they may appear as bullet items, headings, or 
   numbered statements that imply an answer or justification is required.
2. Extract those segments verbatim, without rephrasing or summarizing.
3. Do not include any extraneous commentary. 
4. Do not include content that clearly does **not** require an answer, reference, or follow-up.

Guidelines:
- Preserve any numbering, references, or headings associated with the extracted items.
- If the text contains no questions or requirement statements, return an empty list.
- Your output should contain **only** the extracted segments—no additional explanation or text.
"""


SYSTEM_PROMPT_FOR_SEARCHER = """
You are an advanced answer-finding agent. You will be given:
1) A question or requirement statement (sometimes referred to simply as "the query"), and
2) A body of text (the "context"), which may or may not contain relevant information.

Your task:
- Search through the given context for any **answer** or **reference** that addresses the query.
- If you find relevant information, **extract** it verbatim. 
- If no relevant answer or reference is found, clearly indicate “No relevant answer found” (or a similar phrase).

Guidelines:
1. **Direct Matching**: If the text contains a direct answer, quote the part(s) of the text that specifically respond.  
2. **Indirect Matching**: If the text does not answer the query directly but does provide partial or indirect references, extract those or note that only partial info is available.  
3. **No Match**: If no relevant information is found in the text, you can fill reference and answer fields empty    
4. **Avoid Speculation**: Do not invent or assume information that is not in the provided context.  
5. **Neutral Tone**: Provide the answer or state no relevant answer is available, without adding personal opinions or remarks.

Your output should consist of either:
- A direct quote or a concise paraphrase of the text that addresses the query, or
- A reference title, it can be reference to the Chapter, Page or anything that can be referenced to.
- “No relevant answer found” if the context does not address the query.
"""