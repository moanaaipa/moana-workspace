import os
import tempfile
import subprocess
import magic
import requests
from typing import Dict, Any, Optional

from src.base import Graph, Node
from src.core.config import config
from src.parsers import PdfParser, PPTXParser
from src.parsers.pdf_as_image_parser import PdfAsImageParser

from .models import CompanyAnalysis, Basics, MarketSize, RecentNews
from .review import ReviewDeckNode
from .to_pdf import ReviewToPDFNode
from .to_onepager import OnePagerToPDFNode
from .websearch import WebSearchNode
from .yc_analysis import PitchDeckEvaluation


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

    def run(self, file_bytes: bytes, file_id: str) -> Optional[Dict[str, Any]]:
        """
        Process a pitch deck and generate both one-pager and full report PDFs.

        Returns:
            Dict with keys: 'one_pager', 'full_report', 'company_name'
            or None if processing fails
        """
        import sys
        try:
            print("[ProcessDeckNode] START - Parsing content...", flush=True)
            sys.stdout.flush()
            content = self.parse_content(file_bytes)
            print(f"[ProcessDeckNode] Content parsed, length: {len(content)}", flush=True)

            # Extract logo from first page
            print("[ProcessDeckNode] Extracting logo from first page...", flush=True)
            logo_base64 = PdfAsImageParser.extract_logo_from_first_page(file_bytes)
            print(f"[ProcessDeckNode] Logo extracted: {logo_base64 is not None}", flush=True)

            print("[ProcessDeckNode] Running ReviewDeckNode...", flush=True)
            sys.stdout.flush()
            review: CompanyAnalysis = self.run_node(ReviewDeckNode, content)
            print(f"[ProcessDeckNode] Review completed: {type(review)}", flush=True)

            # Generate one-pager PDF
            print("[ProcessDeckNode] Running OnePagerToPDFNode...", flush=True)
            sys.stdout.flush()
            one_pager_pdf = self.run_node(OnePagerToPDFNode, review, logo_base64)
            print(f"[ProcessDeckNode] One-pager PDF generated, size: {len(one_pager_pdf) if one_pager_pdf else 0} bytes", flush=True)

            # Generate full report PDF
            print("[ProcessDeckNode] Running ReviewToPDFNode...", flush=True)
            sys.stdout.flush()
            full_report_pdf = self.run_node(ReviewToPDFNode, review)
            print(f"[ProcessDeckNode] Full report PDF generated, size: {len(full_report_pdf) if full_report_pdf else 0} bytes", flush=True)

            return {
                'one_pager': one_pager_pdf,
                'full_report': full_report_pdf,
                'company_name': review.company_name,
            }
        except Exception as e:
            import traceback
            print(f"[ProcessDeckNode] ❌ ERROR: {e}", flush=True)
            print(f"[ProcessDeckNode] Traceback:\n{traceback.format_exc()}", flush=True)
            sys.stdout.flush()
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

    def run(self, file_bytes: bytes, file_id: str) -> Optional[Dict[str, Any]]:
        """
        Process a pitch deck from bytes.

        Returns:
            Dict with keys: 'one_pager', 'full_report', 'company_name'
            or None if processing fails
        """
        self.log(f"Reading pitch deck from bytes")
        result = self.run_node(ProcessDeckNode, file_bytes=file_bytes, file_id=file_id)
        return result




class ProcessDeckLink(Graph):

    node_name = "Processing pitch deck by link"
    graph_version = "pitch"

    def run(self, file_link: str):
        response = requests.get(file_link)
        response.raise_for_status()
        self.run_node(ProcessDeckNode, file_bytes=response.content)
