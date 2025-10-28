from io import BytesIO
from .image_parser import ImageJpegParser
from .base_parser import BaseParser
import base64
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
import os
import requests

class PPTXParser(BaseParser):

    @classmethod
    def get_content(cls, file_bytes: bytes) -> str:
        presentation_stream = BytesIO(file_bytes)
        presentation = Presentation(presentation_stream)
        all_text = []

        for slide_index, slide in enumerate(presentation.slides, start=1):
            slide_text = []

            # Extract text from shapes
            for shape_index, shape in enumerate(slide.shapes, start=1):
                slide_text.extend(PPTXParser.extract_text_from_shape(shape, slide_index, shape_index))

            # Extract text from notes
            if slide.has_notes_slide:
                notes_slide = slide.notes_slide
                if notes_slide.notes_text_frame:
                    notes_text = notes_slide.notes_text_frame.text.strip()
                    if notes_text:
                        slide_text.append(notes_text)

            # Filter out empty lines
            slide_text = [line for line in slide_text if line.strip()]
            all_text.append("\n".join(slide_text))

        return "\n".join(all_text)

    @classmethod
    def extract_text_from_shape(cls,shape, slide_index, shape_index):
        text_list = []
        image_list = set()

        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            # Grouped shapes: Recursively process shapes within the group
            for sub_shape in shape.shapes:
                text_list.extend(PPTXParser.extract_text_from_shape(sub_shape, slide_index, shape_index))

        elif shape.shape_type == MSO_SHAPE_TYPE.TABLE:
            # Tables
            table = shape.table
            for row in table.rows:
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        text_list.append(cell_text)

        elif shape.shape_type == MSO_SHAPE_TYPE.CHART:
            # Charts
            chart = shape.chart
            if chart.has_title and chart.chart_title.has_text_frame:
                chart_title = chart.chart_title.text_frame.text.strip()
                if chart_title:
                    text_list.append(chart_title)


        elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            # Handle pictures
            if shape.image:
                image = shape.image
                # Convert image blob to Base64
                # print(image.blob)
                if image.blob not in image_list:
                    content = ImageJpegParser.get_content(image.blob)
                    try:
                        image_content = ImageJpegParser.get_content(image.blob)
                        text = "[Image][Description of image: " + image_content + "]"
                    except Exception as e:
                        text = "[Image]"
                    image_list.add(image.blob)
                    text_list.append(text)


        elif shape.has_text_frame:
            # Regular shapes with text
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    run_text = run.text.strip()
                    if run_text:
                        text_list.append(run_text)

        # Filter out empty lines
        text_list = [line for line in text_list if line.strip()]
        return text_list

