#!/usr/bin/env python3
"""
DealMemo Bot - Main Entry Point
"""

import sys
from pathlib import Path

# Добавляем путь к модулям
sys.path.insert(0, str(Path(__file__).parent))

# Импортируем и запускаем бота
from src.bot.main import main

if __name__ == "__main__":
    main()
