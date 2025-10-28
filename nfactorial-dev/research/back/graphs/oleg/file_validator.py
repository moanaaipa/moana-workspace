import io
import pandas as pd
from graphs.base import AgentGraph
from models import File
from sqlalchemy import select

class FileValidator(AgentGraph):
    """
    Graph for validating file.
    Should not change the file or any other data.
    In case of validation error should return error message;
    Otherwise should return None.
    
    Added validations for Excel files:
      - The file must be a valid Excel file.
      - Every sheet must be readable.
      - The first row of every sheet is used as the header and must contain valid column names (i.e. no missing values).
      - Only one contiguous table (header + data) should be present. That is, if an entirely empty row appears after the header,
        then no further non-empty rows should follow.
    """

    graph_version = "file_validation"

    def run(self, file_id: str):
        # Retrieve the file from the database
        file = self.db.execute(select(File).filter_by(id=file_id)).scalars().one()

        excel_io = io.BytesIO(file.file_bytes)
        
        try:
            # Try to open as an Excel file
            xls = pd.ExcelFile(excel_io)
        except Exception as e:
            if self.agent.language == 'ru':
                return f"Ошибка при открытии файла Excel: {str(e)}"
            return f"Error opening Excel file: {str(e)}"
        
        errors = []
        # Validate each sheet in the Excel file
        for sheet_name in xls.sheet_names:
            try:
                # Read the sheet without interpreting any row as header
                df_raw = pd.read_excel(xls, sheet_name=sheet_name, header=None, nrows=1000)
                
                # Sheet must not be empty
                if df_raw.empty:
                    if self.agent.language == 'ru':
                        raise ValueError("Лист пустой.")
                    raise ValueError("Sheet is empty.")
                
                # The first row (assumed header) must be present and complete
                header_row = df_raw.iloc[0]
                if header_row.isnull().all():
                    if self.agent.language == 'ru':
                        raise ValueError("Строка заголовка полностью пустая.")
                    raise ValueError("Header row is completely empty.")
                if header_row.isnull().any():
                    if self.agent.language == 'ru':
                        raise ValueError("Строка заголовка содержит пустые значения.")
                    raise ValueError("Header row contains missing values.")
                
                # Check for a contiguous table:
                # After the header row, if an entirely empty row is found,
                # then no further row with any data should follow.
                data_section = df_raw.iloc[1:]
                gap_found = False
                for idx, row in data_section.iterrows():
                    if row.isnull().all():
                        gap_found = True
                    else:
                        if gap_found:
                            if self.agent.language == 'ru':
                                raise ValueError("Найдены дополнительные данные вне основной таблицы. Возможно, есть пустая строка.")
                            raise ValueError("Extra data found outside the contiguous table. Might be an empty row.")
                
                # Optionally, re-read using the header row to check that the number of data columns 
                # matches the number of header entries.
                df = pd.read_excel(xls, sheet_name=sheet_name, nrows=1000)
                if len(df.columns) != len(header_row):
                    if self.agent.language == 'ru':
                        raise ValueError("Количество столбцов данных не соответствует количеству заголовков.")
                    raise ValueError("Data columns do not match header columns.")
                    
            except Exception as e:
                if self.agent.language == 'ru':
                    errors.append(f"Лист '{sheet_name}': {str(e)}")
                else:
                    errors.append(f"Sheet '{sheet_name}': {str(e)}")
        
        if errors:
            return "; ".join(errors)
        else:
            return None
