from datetime import datetime
from .grouping import Grouping


class Transaction:
    def __init__(self, date, amount, description):
        self.raw_date = date
        self.raw_amount = amount
        self.raw_description = description

    def get_date(self):
        formats = ["%d.%m.%y", "%d.%m.%Y", "%d/%m/%y", "%d/%m/%Y"]
        for fmt in formats:
            try:
                return datetime.strptime(self.raw_date, fmt)
            except ValueError:
                continue
        raise ValueError(f"Invalid date format: {self.raw_date}")

    def get_description(self, grouping: Grouping):
        return grouping.get_group_for_description(self.raw_description)

    def get_amount(self):
        return self.raw_amount

    def get_raw_description(self):
        return self.raw_description

    def serialize(self):
        return {
            "raw_date": self.raw_date,
            "raw_amount": self.raw_amount,
            "raw_description": self.raw_description,
        }

    def deserialize(data):
        return Transaction(data["raw_date"], data["raw_amount"], data["raw_description"])
