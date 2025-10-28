import base64
import pdfplumber
from io import BytesIO
from .base_parser import BaseParser

class PdfParser(BaseParser):
    
    @classmethod
    def get_content(cls, file_bytes: bytes) -> str:
        text = ""
        with pdfplumber.open(BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text
                else:
                    text += "[Image - could not extract text from this page]"
        text = text.replace('\x00', '')
        return text
