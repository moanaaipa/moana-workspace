from io import BytesIO
import json
from models.file import File
from .base_parser import BaseParser
import pandas as pd

class ExcelTablesParser(BaseParser):
    
    @classmethod
    def get_content(cls, file_bytes: bytes) -> str:
        """
        Extracts all tables from all sheets in the Excel file represented by file_bytes.
        Each sheet is converted to a list of dictionaries (one per row), and the result
        is returned as a JSON-formatted string.
        """
        # Create an in-memory binary stream from the bytes
        excel_io = BytesIO(file_bytes)
        
        # Load the Excel file
        xls = pd.ExcelFile(excel_io)
        all_tables = {}

        # Iterate over all sheet names
        for sheet_name in xls.sheet_names:
            try:
                # Read the sheet into a DataFrame
                df = pd.read_excel(xls, sheet_name=sheet_name)
                # Convert the DataFrame to a list of dictionaries (records)
                all_tables[sheet_name] = df.to_dict(orient='records')
            except Exception as e:
                # In case of an error reading a sheet, record the error message
                all_tables[sheet_name] = f"Error reading sheet: {str(e)}"

        return json.dumps(
            all_tables,
            indent=4,
            default=lambda o: o.isoformat() if hasattr(o, 'isoformat') else str(o),
            ensure_ascii=False
        )
        
    def run(self, file: File):
        content = self.get_content(file.file_bytes)
        file.content = content
        self.db.commit()
