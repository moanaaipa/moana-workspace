import magic
import requests
from sqlalchemy import select

from models import User
from services.email_service import send_report_email
from core.config import config
from graphs.base import Graph, Node
from .models import CompanyAnalysis, Basics, MarketSize, RecentNews
from openai import OpenAI
from core.posthog_log import posthog_log as posthog
from graphs.common.file_processing.parsers import PdfParser, PPTXParser
from models.pitch_file import ReportFile
from .review import ReviewDeckNode
from .to_pdf import ReviewToPDFNode
from .websearch import WebSearchNode
import os
import tempfile
import subprocess

from .yc_analysis import PitchDeckEvaluation
from ..common.file_processing.parsers.pdf_as_image_parser import PdfAsImageParser


class ProcessDeckNode(Node):

    node_name = "Processing pitch deck"


    def process_file_bytes(file_name: str, file_bytes: bytes):
        """
        Process a file from its bytes. If it's a PDF, return its binary content.
        If it's another supported format, convert it to PDF and return the binary content.

        Args:
            file_name (str): The name of the file.
            file_bytes (bytes): The binary content of the file.

        Returns:
            bytes: The binary content of the processed PDF.
        """
        # Determine if the file is already a PDF
        if file_name.lower().endswith(".pdf"):
            print(f"File is already a PDF: {file_name}")
            return file_bytes

        # Create a temporary directory to work with the file
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, file_name)
            with open(input_path, "wb") as temp_file:
                temp_file.write(file_bytes)

            output_name = os.path.splitext(file_name)[0] + ".pdf"
            output_path = os.path.join(temp_dir, output_name)

            try:
                soffice_path = "/usr/bin/soffice"  # Default path for Linux
                if not os.path.exists(soffice_path):
                    raise RuntimeError("LibreOffice is not installed or `soffice` is not in the default path.")

                subprocess.run(
                    [soffice_path, "--headless", "--convert-to", "pdf", input_path, "--outdir", temp_dir],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                # Read the converted PDF bytes
                with open(output_path, "rb") as pdf_file:
                    pdf_bytes = pdf_file.read()
                print(f"Converted to PDF: {output_name}")
                return pdf_bytes
            except subprocess.CalledProcessError as e:
                print(f"Error converting {file_name}: {e.stderr.decode()}")
                raise RuntimeError(f"Failed to convert {file_name} to PDF.")
            except FileNotFoundError:
                raise RuntimeError("LibreOffice is not installed or `soffice` is not found.")

    def parse_content(self, file_bytes: bytes) -> str:
        # mime = magic.Magic(mime=True)
        # mime_type = mime.from_buffer(file_bytes)
        #
        # if isinstance(mime_type, bytes):
        #     mime_type = mime_type.decode("utf-8")
        return PdfAsImageParser.get_content(file_bytes)
        # if "pdf" in mime_type:
        #     return PdfAsImageParser.get_content(file_bytes)
        # elif "pptx" in mime_type:
        #     pdf_bytes = self.process_file_bytes(file_bytes)
        #     return PdfAsImageParser.get_content(pdf_bytes)
        # else:
        #     raise ValueError(f"Unsupported file type: {mime_type}")

    def run(self, file_bytes: bytes, file_id: str):
        try:
            content = self.parse_content(file_bytes)

            review = self.run_node(ReviewDeckNode, content)

            pdf = self.run_node(ReviewToPDFNode, review)

            # report_file = (self.db.execute(select(ReportFile).filter_by(id=file_id))).scalars().first()
            # report_file.report_bytes = pdf
            # report_file.file_type = "finished"

            # user = (self.db.execute(select(User).filter_by(id=report_file.user_id))).scalars().first()

            # self.db.commit()
            #
            # send_report_email(user.email, report_file.file_name,"Your report has been generated!")

            return pdf
        except Exception as e:
            # report_file = (self.db.execute(select(ReportFile).filter_by(id=file_id))).scalars().first()
            # report_file.file_type = "error"
            #
            # user = (self.db.execute(select(User).filter_by(id=report_file.user_id))).scalars().first()
            # send_report_email(user.email, report_file.file_name, "Something went wrong with your report, please upload pitch deck again report has been generated!")
            # self.db.commit()
            return None


class ProcessDeckFile(Graph):

    node_name = "Processing pitch deck by file"
    graph_version = "pitch"

    def run(self, file_path: str):

        self.log(f"Reading pitch deck from {file_path} in {os.getcwd()}")

        with open(file_path, "rb") as file_stream:
            self.run_node(ProcessDeckNode, file_bytes=file_stream.read(), file_id='123')

class ProcessDeckFileBytes(Graph):

    node_name = "Processing pitch deck by file"
    graph_version = "pitch"

    def run(self, file_bytes: bytes, file_id: str):

        self.log(f"Reading pitch deck from bytes")
        self.run_node(ProcessDeckNode, file_bytes=file_bytes, file_id=file_id)




class ProcessDeckLink(Graph):

    node_name = "Processing pitch deck by link"
    graph_version = "pitch"

    def run(self, file_link: str):
        response = requests.get(file_link)
        response.raise_for_status()
        self.run_node(ProcessDeckNode, file_bytes=response.content)
