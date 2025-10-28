import tempfile
from spire.doc import Document, FileFormat
from .base_parser import BaseParser
from .pdf_as_image_parser import PdfAsImageParser


# TODO this convertore is pay to use libary(free version have watermark), refactor 
def docx_to_pdf(docx_bytes: bytes) -> bytes:
    """
    Convert a DOCX file (provided as bytes) to a PDF (returned as bytes).

    Args:
        docx_bytes (bytes): The input DOCX file as bytes.

    Returns:
        bytes: The output PDF file as bytes.
    """
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=True) as temp_docx_file:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as temp_pdf_file:
            # Write the DOCX bytes to a temporary file
            temp_docx_file.write(docx_bytes)
            temp_docx_file.flush()

            # Create a Spire.Doc Document object and load the DOCX file
            document = Document()
            document.LoadFromFile(temp_docx_file.name)

            # Save the document to a temporary PDF file
            document.SaveToFile(temp_pdf_file.name, FileFormat.PDF)
            document.Close()

            # Read the PDF bytes from the temporary file
            temp_pdf_file.seek(0)
            pdf_bytes = temp_pdf_file.read()

    return pdf_bytes

# Example usage:


class DocxParser(BaseParser):
    
    @classmethod
    def get_content(cls, file_bytes: bytes) -> str:
        return PdfAsImageParser.get_content(
            docx_to_pdf(file_bytes)
        )