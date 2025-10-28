import base64
import pdfplumber
from graphs.base import AgentGraph
from models.file import File
from io import BytesIO
from .image_parser import ImageJpegParser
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
                    page_image = page.to_image(resolution=300).original
                    image_bytes = BytesIO()
                    page_image.save(image_bytes, format="JPEG")
                    try:
                        image_content = ImageJpegParser.get_content(image_bytes.getvalue())
                        text += "[Image][Description of image: " + image_content + "]"
                    except Exception as e:
                        text += "[Image]"
                        print(e)
        text = text.replace('\x00', '')
        return text
