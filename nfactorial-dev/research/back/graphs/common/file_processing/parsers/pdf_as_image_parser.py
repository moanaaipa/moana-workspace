import base64
from io import BytesIO
import fitz
import requests
from langchain_core.messages import HumanMessage
from langchain_openai import AzureChatOpenAI

from core.config import config
from graphs.common.file_processing.parsers.base_parser import BaseParser

class PdfAsImageParser(BaseParser):

    @classmethod
    def process_image(cls, image_bytes):
        model = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2023-08-01-preview",
        )

        raw_bytes = image_bytes.getvalue()

        # Encode the raw bytes in Base64
        base64_image = base64.b64encode(raw_bytes).decode("utf-8")
        message = HumanMessage(
            content=[
                {"type": "text",
                 "text": """
You are a highly capable document parser specialized in extracting text from images. 
Your task is to extract and summarize information in the image. If it is an image and does not contain enough text, include all relevant information. 
Before the description of the given photo in the first line, you have to give an explanation of what it is.
...
"""},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{base64_image}"},
                },
            ],
        )
        response = model.invoke([message])
        return response.content



#         raw_bytes = image_bytes.getvalue()
#
#         # Encode the raw bytes in Base64
#         base64_image = base64.b64encode(raw_bytes).decode("utf-8")
#         headers = {
#             "Content-Type": "application/json",
#             "Authorization": f"Bearer {config.OPENAI_API_KEY}"
#         }
#         payload = {
#             "model": "gpt-4o",
#             "messages": [
#                 {
#                     "role": "system",
#                     "content": (
#                         """
# You are a highly capable document parser specialized in extracting text from images.
# Your task is to extract and summarize information in the image. If it is an image and does not contain enough text, include all relevant information.
# Before the description of the given photo in the first line, you have to give an explanation of what it is.
# ...
# """
#                     )
#                 },
#                 {
#                     "role": "user",
#                     "content": [
#                         {
#                             "type": "image_url",
#                             "image_url": {
#                                 "url": f"data:image/png;base64,{base64_image}"
#                             }
#                         }
#                     ]
#                 }
#             ],
#             "max_tokens": 1000
#         }
#
#         response = requests.post(
#             "https://api.openai.com/v1/chat/completions",
#             headers=headers,
#             json=payload
#         )
#
#         response_data = response.json()
#         if "choices" in response_data:
#             return response_data["choices"][0]["message"]["content"]
#         else:
#             raise Exception("Image processing failed or no readable text found")

    @classmethod
    def pdf_parser(cls, pdf_file_bytes: bytes):
        """
        Convert all pages of a PDF (from file bytes) into images and send each image as bytes to a processing function.

        Args:
            pdf_file_bytes (BytesIO): File bytes of the PDF.

        Returns:
            str: A string of results from the processing function.
        """
        doc = fitz.open(stream=pdf_file_bytes, filetype="pdf")
        results = "Parsed PDF Content:\n"

        for page_number in range(len(doc)):
            page = doc[page_number]
            pix = page.get_pixmap()

            # Convert the page to image bytes
            image_bytes = BytesIO(pix.tobytes("png"))

            # Process the image bytes
            result = cls.process_image(image_bytes)
            results += f"Page {page_number + 1}:\n{result}\n{'-' * 40}\n"

        return results

    @classmethod
    def get_content(cls, pdf_file_bytes: BytesIO) -> str:
        pdf_content = cls.pdf_parser(pdf_file_bytes)
        return pdf_content