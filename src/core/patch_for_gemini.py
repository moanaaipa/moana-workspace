"""
Патч для замены OpenAI на Gemini в существующем коде
"""

import sys
from src.core.gemini_adapter import GeminiChatModel


def patch_openai_to_gemini():
    """Заменяет все использования ChatOpenAI на GeminiChatModel"""

    # Патчим langchain_openai модуль
    class MockLangChainOpenAI:
        """Мок модуля langchain_openai с заменой на Gemini"""
        ChatOpenAI = GeminiChatModel
        AzureChatOpenAI = GeminiChatModel

    # Заменяем модуль
    sys.modules['langchain_openai'] = MockLangChainOpenAI()

    print("✅ Gemini API активирован")
    print("   ChatOpenAI → Gemini 2.5 Flash (fast & reliable)")
    print("   Model: gemini-2.5-flash")
