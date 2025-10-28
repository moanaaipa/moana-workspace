from io import BytesIO
import json
from .base_parser import BaseParser
import pandas as pd

class ExcelParser(BaseParser):
    
    @classmethod
    def get_content(cls, file_bytes: bytes) -> str:
        file_stream = BytesIO(file_bytes)
        df_dict = pd.read_excel(file_stream, sheet_name=None)
        json_content = {
            sheet_name: df.to_dict(orient='records')
            for sheet_name, df in df_dict.items()
        }
        return json.dumps(
            json_content, 
            indent=4, 
            default=lambda o: o.isoformat() if hasattr(o, 'isoformat') else str(o)
        )
        

