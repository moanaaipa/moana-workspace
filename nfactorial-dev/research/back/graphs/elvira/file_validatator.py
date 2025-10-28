import io
import pandas as pd
from graphs.base import AgentGraph
from models import File
from sqlalchemy import select

class FileValidator(AgentGraph):
    """
    Graph for validating file 
    Should not change the file or any other data
    In case of validation error should return error message
    Otherwise should return None
    """

    graph_version = "file_validatation"

    def validate_excel_columns(self, file: File):
        file_bytes = io.BytesIO(file.file_bytes)
        if file.file_name == "card_details.xlsx":
            try:
                static_columns = [
                    "kbt{TransactionDate}",
                    "kbt{TransactionAmount}",
                    "kbt{TransactionType}",
                    "kbt{TransactionDetails}",
                    "kbt{TransactionStatus}"
                ]

                df = pd.read_excel(file_bytes)
                non_nan_values = [value for value in df.loc[20].values if pd.notna(value)]
                if not all(column in non_nan_values for column in static_columns):
                    return False, "Выписка из корп. карты некорректна"
            except Exception as e:
                self.log(f"Error validating file: {e}")
                return False, "Выписка из корп. карты некорректна"

            return True, "Корректно"

        elif file.file_name == "account_details.xlsx":
            try:
                static_columns = [
                    '№\nдокумента',
                    'Дата операции',
                    'Дебет',
                    'Кредит',
                    'Наименование бенефициара / отправителя денег',
                    'ИИК бенефициара / отправителя денег', 'БИК банка бенефициара (отправителя денег)',
                    'КНП',
                    'Назначение платежа'
                ]

                df = pd.read_excel(file_bytes)
                non_nan_values = [value for value in df.loc[10].values if pd.notna(value)]

                if not all(column in non_nan_values for column in static_columns):
                    return False, "Выписка из счета некорректна"
            except Exception as e:
                self.log(f"Error validating file: {e}")
                return False, "Выписка из счета некорректна"

            return True, "Корректно"

        elif file.file_name == "detailed_info.xlsx":
            try:
                static_columns = [
                    'Адрес точки продаж',
                    'Дата операции',
                    'Время операции',
                    'Сумма операции',
                    'Стоимость услуг Kaspi',
                    'Тип операции',
                    'Способ оплаты',
                    'Канал оплаты',
                    'Номер операции',
                    'Детали покупки'
                ]

                df = pd.read_excel(file_bytes)
                non_nan_values = [value for value in df.loc[17].values if pd.notna(value)]

                if not all(column in non_nan_values for column in static_columns):
                    return False, "Аналитика продаж некорректна"
            except Exception as e:
                self.log(f"Error validating file: {e}")
                return False, "Аналитика продаж некорректна"

            return True, "Корректно"

        else:
            return False, "Некорректный файл"

    def run(self, file_id: str):

        file = self.db.execute(select(File).filter_by(id=file_id)).scalars().one()
        
        bytes_cnt = len(file.file_bytes)
        
        self.log(f"File size: {bytes_cnt} bytes")
        mb = bytes_cnt / 1024 / 1024
        self.log(f"File size: {mb} MB")
        
        try:
            is_valid, error_message = self.validate_excel_columns(file)
            if not is_valid:
                return error_message
        except Exception as e:
            self.log(f"Error validating file: {e}")
            return "Некорректный файл"

        return None