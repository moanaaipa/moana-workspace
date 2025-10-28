import re

from .default_grouping import default_grouping_dictionary

class Grouping:
    def get_group_for_description(self, description: str):
        pass

class NoGrouping(Grouping):
    def get_group_for_description(self, description: str):
        return description

class DefaultGrouping(Grouping):
    def get_group_for_description(self, description: str):
        if ("yandex" in description.lower()):
            return "Яндекс"
        if (re.search("^.+\s.\.$", description) is not None):
            return "Kaspi Перевод"
        if ("банкомат" in description.lower()):
            return "Банкомат"
        if (description.lower() in ["ivc", "alseco"]):
            return "Комм. услуги"
        if (description in default_grouping_dictionary):
            return default_grouping_dictionary[description]
        return "Разное"

class CustomGrouping(Grouping):
    def __init__(self, dictionary):
        self.dictionary = dictionary

    def get_group_for_description(self, description: str):
        if (description in self.dictionary):
            return self.dictionary[description]
        return description