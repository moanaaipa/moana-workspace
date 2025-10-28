#!/usr/bin/env python3
"""Скрипт для проверки доступных моделей Gemini"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("❌ GEMINI_API_KEY не найден в .env")
    exit(1)

print(f"🔑 API Key: {api_key[:10]}...")
print("\n📋 Доступные модели:\n")

genai.configure(api_key=api_key)

try:
    for model in genai.list_models():
        if 'generateContent' in model.supported_generation_methods:
            print(f"✅ {model.name}")
            print(f"   Описание: {model.display_name}")
            print(f"   Методы: {', '.join(model.supported_generation_methods)}")
            print()
except Exception as e:
    print(f"❌ Ошибка: {e}")
