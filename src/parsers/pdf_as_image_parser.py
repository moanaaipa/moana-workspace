import base64
from io import BytesIO
from typing import Optional
import fitz
import google.generativeai as genai
from PIL import Image

from src.core.config import config
from src.parsers.base_parser import BaseParser

class PdfAsImageParser(BaseParser):

    @classmethod
    def extract_logo_from_first_page(cls, pdf_bytes: bytes) -> Optional[str]:
        """
        Extract logo from the first page of a PDF by cropping the top 1/4.

        Args:
            pdf_bytes: Raw PDF file bytes

        Returns:
            Base64-encoded PNG string or None if extraction fails
        """
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            if len(doc) == 0:
                doc.close()
                return None

            page = doc[0]

            # Get page dimensions
            rect = page.rect

            # Crop top 1/4 of the page (typical logo location)
            crop_rect = fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + (rect.height / 4))

            # Render at 3x zoom for better quality
            mat = fitz.Matrix(3, 3)
            pix = page.get_pixmap(matrix=mat, clip=crop_rect)

            # Convert to PNG bytes
            img_bytes = pix.tobytes("png")

            doc.close()

            # Encode as base64
            return base64.b64encode(img_bytes).decode('utf-8')

        except Exception as e:
            print(f"Error extracting logo: {e}")
            return None

    @classmethod
    def process_image(cls, image_bytes):
        """
        Process an image using Gemini Vision API

        Args:
            image_bytes: BytesIO object containing PNG image data

        Returns:
            str: Extracted text and description from the image
        """
        try:
            # Get Gemini API key from environment
            gemini_api_key = config.GEMINI_API_KEY if hasattr(config, 'GEMINI_API_KEY') else None
            if not gemini_api_key:
                import os
                gemini_api_key = os.getenv('GEMINI_API_KEY')

            if not gemini_api_key:
                raise ValueError("GEMINI_API_KEY not found in config or environment")

            # Configure Gemini
            genai.configure(api_key=gemini_api_key)

            # Use Gemini 2.5 Flash for vision (fast, reliable)
            model = genai.GenerativeModel('gemini-2.5-flash')

            # Convert BytesIO to PIL Image
            image_bytes.seek(0)
            image = Image.open(image_bytes)

            # Prompt for extracting text from images
            prompt = """You are a highly capable document parser specialized in extracting text from images.

Your task is to extract and summarize all information in this image from a pitch deck presentation.

Instructions:
1. First line: Briefly describe what type of slide this is (e.g., "Title Slide", "Problem Statement", "Market Size", "Team", etc.)
2. Extract ALL visible text exactly as it appears
3. Include numbers, percentages, statistics
4. Describe any charts, graphs, or diagrams
5. Mention any logos or brand elements
6. If there are images of people, describe them briefly

Format your response clearly and preserve the structure of the information."""

            # Generate content with image (с увеличенным timeout)
            response = model.generate_content(
                [prompt, image],
                request_options={"timeout": 180}
            )

            return response.text

        except Exception as e:
            print(f"Error processing image with Gemini: {e}")
            return f"[Image processing error: {str(e)}]"

    @classmethod
    def pdf_parser(cls, pdf_file_bytes: bytes):
        """
        Convert all pages of a PDF (from file bytes) into images and send each image to Gemini for processing.

        Args:
            pdf_file_bytes (bytes): File bytes of the PDF.

        Returns:
            str: A string of results from processing all pages.
        """
        try:
            doc = fitz.open(stream=pdf_file_bytes, filetype="pdf")
            results = "Parsed PDF Content:\n\n"

            total_pages = len(doc)
            print(f"Processing {total_pages} pages with Gemini Vision...")

            for page_number in range(total_pages):
                print(f"Processing page {page_number + 1}/{total_pages}...")
                page = doc[page_number]

                # Convert page to high-resolution image
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x resolution for better quality

                # Convert the page to image bytes
                image_bytes = BytesIO(pix.tobytes("png"))

                # Process the image bytes with Gemini
                result = cls.process_image(image_bytes)
                results += f"=== Page {page_number + 1} ===\n{result}\n\n{'=' * 50}\n\n"

            doc.close()
            print(f"✅ Successfully processed {total_pages} pages")
            return results

        except Exception as e:
            print(f"Error in pdf_parser: {e}")
            raise

    @classmethod
    def get_content(cls, pdf_file_bytes: bytes) -> str:
        """
        Main entry point for parsing PDF content.

        Args:
            pdf_file_bytes (bytes): Raw PDF file bytes

        Returns:
            str: Parsed content from all pages
        """
        pdf_content = cls.pdf_parser(pdf_file_bytes)
        return pdf_content
