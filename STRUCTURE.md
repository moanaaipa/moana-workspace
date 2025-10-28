# Финальная структура проекта

```
dealmemo/
├── main.py                           # Точка входа
│
├── src/                              # Исходный код
│   ├── bot/                          # Telegram бот
│   │   ├── __init__.py
│   │   └── main.py                   # Логика бота
│   │
│   ├── core/                         # Ядро
│   │   ├── __init__.py
│   │   ├── config.py                 # Конфигурация
│   │   ├── gemini_adapter.py         # Gemini API адаптер
│   │   ├── patch_for_gemini.py       # Патч
│   │   └── posthog_log.py           # Логирование
│   │
│   ├── base/                         # Базовые классы
│   │   ├── __init__.py
│   │   ├── graph.py                  # Graph классы
│   │   ├── node.py                   # Node класс
│   │   └── state.py                  # State управление
│   │
│   ├── parsers/                      # Парсеры файлов
│   │   ├── __init__.py
│   │   ├── pdf_parser.py             # PDF парсер
│   │   ├── pptx_parser.py            # PPTX парсер
│   │   ├── pdf_as_image_parser.py    # PDF как изображение
│   │   └── ...                       # Другие парсеры
│   │
│   ├── analysis/                     # Модули анализа
│   │   ├── __init__.py
│   │   ├── models.py                 # Pydantic модели
│   │   ├── process.py                # Главный оркестратор
│   │   ├── review.py                 # Базовый анализ
│   │   ├── team.py                   # Анализ команды
│   │   ├── websearch.py              # Конкуренты
│   │   ├── yc_analysis.py            # YC критерии
│   │   ├── yc_applicant_qa.py        # YC вопросы
│   │   ├── desicion_tree.py          # Decision Tree
│   │   ├── bill_g_analysis.py        # Bill Gurley
│   │   └── to_pdf.py                 # PDF генерация
│   │
│   └── utils/                        # Утилиты
│       └── __init__.py
│
├── .env                              # Токены (не в git)
├── .env.example                      # Пример
├── .gitignore                        # Git исключения
├── .dockerignore                     # Docker исключения
│
├── requirements.txt                  # Зависимости
├── pyproject.toml                    # Poetry конфиг
│
├── Dockerfile                        # Docker образ
├── docker-compose.yml                # Compose конфиг
│
└── README.md                         # Документация
```

## Что удалено:
- ❌ nfactorial-dev/ (скопировали нужное)
- ❌ start.sh (не нужен)
- ❌ ARCHITECTURE.md (лишний)
- ❌ QUICKSTART.md (лишний)
- ❌ Makefile (не нужен)

## Что осталось:
- ✅ Весь функционал анализа
- ✅ Telegram бот
- ✅ Gemini API (замена OpenAI)
- ✅ PDF генерация
- ✅ Docker контейнеризация
- ✅ Чистая структура

## Запуск:

### Docker:
```bash
docker-compose up -d
```

### Локально:
```bash
python main.py
```
