from io import BytesIO

import requests
from graphs.base import AgentGraph
from models import File, FileType
from sqlalchemy import select
from urllib.parse import urlparse, unquote
import os

# add docs
from .parsers import (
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
from .parsers.pptx_parser import PPTXParser
from .parsers.youtube_parser import YoutubeParser


class FileParsing(AgentGraph):
    """
    Parses the file bytes/url to file.content
    """
    
    graph_version = "file_parsing"

    def parse_file(self, file: File):

        # TODO - parse based on file mime type not file extension

        file_extension = file.file_name.lower().split(".")[-1]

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

        parser = parsers.get(file_extension, None)
        if parser:
            self.run_node(parser, file)
            return

        self.log("No parser found for file: " + file.file_name)
        file.content = ""
        self.db.commit()

    def convert_webfile_to_file(self, file: File):
        url = file.webfile_url
        response = requests.head(url)
        file_content_type = response.headers.get("Content-Type", "")

        suppoerted_content_types = [
            "text/plain",
            "application/json",
            "application/pdf",
            "text/csv",
            "application/csv",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ]

        if any(
            content_type in file_content_type
            for content_type in suppoerted_content_types
        ):
            response = requests.get(url)
            file.file_type = FileType.FILE
            file.file_bytes = response.content

            file_name = None

            content_disposition = response.headers.get("Content-Disposition")
            if content_disposition:
                filename_key = "filename="
                if filename_key in content_disposition:
                    file_name = content_disposition.split(filename_key)[-1].strip('"')
            
            if not file_name:                                                                                    
                parsed_url = urlparse(url)
                file_name = unquote(os.path.basename(parsed_url.path))

            if not file_name:
                file_name = "downloaded_file"

            file.file_name = file_name
            self.db.commit()
            return True

        return False

    def parse_webfile(self, file: File):

        if LinkedInParser.check(file):
            self.run_node(LinkedInParser, file)
            return

        if YoutubeParser.check(file):
            self.run_node(YoutubeParser, file)
            return

        if self.convert_webfile_to_file(file):
            self.parse_file(file)
            return

        self.run_node(WebParser, file)


    def run(self, file: File):

        if file.file_type == FileType.FILE:
            self.parse_file(file)

        if file.file_type == FileType.WEBFILE:
            self.parse_webfile(file)
