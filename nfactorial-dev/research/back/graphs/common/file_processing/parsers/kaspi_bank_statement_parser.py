from io import BytesIO
import re
from typing import List

import pdfplumber
from pydantic import BaseModel

from graphs.common.file_processing.parsers.base_parser import BaseParser

class KaspiTransaction(BaseModel):
        Date: str
        Amount: float
        Transaction_Type: str
        Description: str

class KaspiBankStatementParser(BaseParser):    

    @classmethod
    def get_content(cls, file_bytes: bytes, language: str = "ru") -> str:
        transactions = parse_transactions_from_pdf(file_bytes, language)
        
        return cls.serialize(transactions)
    
def parse_transactions_from_pdf(file_bytes: bytes, language: str = "ru") -> List[KaspiTransaction]: 
    """ Parses a Kaspi Bank PDF statement to extract transaction details.

    Each transaction line is expected to have the format:
        dd.mm.yy [sign] [amount] ₸ [transaction type] [description]
    where the amount may contain spaces as thousand separators and a comma as the decimal separator.

    Returns:
        A list of dictionaries, each with keys: "Date", "Amount", "Transaction Type", "Description".
    """
    transactions = []
    headers_found = False

    # Define language-specific header and transaction type patterns.
    header_patterns = {
        "ru": r"Дата\s+Сумма\s+Операция\s+Детали",
        "kaz": r"Күні\s+Сомасы\s+Операция\s+Толығырақ",
        "eng": r"Date\s+Amount\s+Transaction\s+Details"
    }

    trans_type_patterns = {
        "ru": r"(Покупка|Перевод|Пополнение)",
        "kaz": r"(Зат сатып алу|Аударым|Толықтыру)",
        "eng": r"(Purchases|Transfers|Replenishment)"
    }

    lang = language.lower()
    header_pattern = header_patterns.get(lang, header_patterns["ru"])
    trans_type_pattern = trans_type_patterns.get(lang, trans_type_patterns["ru"])

    # Build the regex pattern for transaction lines.
    # Pattern groups:
    # 1: Date (dd.mm.yy)
    # 2: Sign (- or +)
    # 3: Amount (digits with spaces and a comma for decimals)
    # 4: Transaction Type (language-specific)
    # 5: Description (rest of the line)
    pattern = re.compile(
        r"^(\d{2}\.\d{2}\.\d{2})\s+([-+])\s+([\d\s]+,\d{2})\s+₸\s+" + trans_type_pattern + r"\s+(.+)$",
        re.UNICODE
    )

    with pdfplumber.open(BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            lines = text.split("\n")
            for line in lines:
                line = line.strip()
                # Look for the header row (case-insensitive)
                if not headers_found and re.search(header_pattern, line, re.IGNORECASE):
                    headers_found = True
                    print(headers_found)
                    continue

                # Process lines after the header is found
                if headers_found:
                    match = pattern.match(line)
                    if match:
                        date = match.group(1)
                        sign = match.group(2)
                        amount_str = match.group(3)
                        trans_type = match.group(4)
                        description = match.group(5)
                        
                        # Remove spaces from amount and convert comma to dot
                        amount_clean = amount_str.replace(" ", "")
                        try:
                            amount = float(amount_clean.replace(",", "."))
                            if sign == "-":
                                amount = -amount
                        except Exception:
                            amount = None
                        
                        transaction = KaspiTransaction(
                            Date=date,
                            Amount=amount,
                            Description=description,
                            Transaction_Type=trans_type
                        )
                        transactions.append(transaction)                        
    return transactions