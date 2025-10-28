"""Parsers module - only expose needed parsers"""

from .pdf_parser import PdfParser
from .pptx_parser import PPTXParser
from .pdf_as_image_parser import PdfAsImageParser

__all__ = ['PdfParser', 'PPTXParser', 'PdfAsImageParser']
