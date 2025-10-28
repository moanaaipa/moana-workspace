import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Telegram Bot
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

    # Gemini AI
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

config = Config()
