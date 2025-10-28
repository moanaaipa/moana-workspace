# DealMemo Bot - Setup Guide

## Структура проекта ✅

```
dealmemo/
├── main.py                 # Точка входа
├── src/
│   ├── bot/               # Telegram бот
│   ├── core/              # Gemini + config
│   ├── base/              # Graph/Node классы
│   ├── parsers/           # PDF/PPTX парсеры  
│   ├── analysis/          # Вся логика анализа
│   └── utils/
├── .env                   # Токены
├── pyproject.toml         # Poetry зависимости
├── Dockerfile
└── docker-compose.yml
```

## Установка

### 1. Poetry
```bash
poetry install
```

### 2. Docker  
```bash
docker-compose up -d
```

## Конфигурация

Создайте `.env`:
```env
TELEGRAM_BOT_TOKEN=your_token
GEMINI_API_KEY=AIzaSyADedVR8B2Zaj2NHR7Ye08y926F8byJxVA
PPLX_API_KEY=your_key
```

## Запуск

### Poetry:
```bash
poetry run python main.py
```

### Docker:
```bash
docker-compose up -d
docker-compose logs -f
```

## Что сделано

✅ Удален nfactorial-dev (извлечены нужные модули)
✅ Gemini API вместо OpenAI  
✅ Чистая структура src/
✅ Все импорты исправлены
✅ Docker готов к запуску
✅ Poetry конфигурация
