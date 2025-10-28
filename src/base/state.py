"""Simplified State class for bot usage"""

class State:
    """Simplified state management without database dependencies"""

    def __init__(self):
        self.db = None
        self.context: dict = {}