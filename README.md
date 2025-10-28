# DealMemo Bot 🤖

AI-бот для анализа питч-деков стартапов в Telegram. Использует Google Gemini AI для полного анализа и генерации инвестиционных меморандумов.

## Быстрый старт 🚀

### Poetry (рекомендуется)

```bash
# 1. Установите Poetry
curl -sSL https://install.python-poetry.org | python3 -

# 2. Настройте токены
cp .env.example .env
# Отредактируйте .env - добавьте TELEGRAM_BOT_TOKEN

# 3. Установите зависимости
poetry install

# 4. Запустите
poetry run python main.py
```

### Docker

```bash
# 1. Настройте токены
cp .env.example .env
# Отредактируйте .env

# 2. Запустите
docker-compose up -d

# 3. Логи
docker-compose logs -f
```

### Локально (pip)

```bash
# 1. Установите зависимости
pip install -r requirements.txt

# 2. Настройте .env
cp .env.example .env

# 3. Запустите
python main.py
```

## Что можно загружать 📤

### ✅ Поддерживаемые форматы:

- **PDF файлы (.pdf)** - презентации, питч-деки
- **PowerPoint (.pptx)** - презентации

### ⚠️ Ограничения:

- Максимальный размер файла: **20 MB**
- Файл должен быть отправлен как документ (не как фото)

### ❌ НЕ поддерживается:

- Ссылки на файлы
- Изображения (PNG, JPG)
- Word документы (.docx)
- Google Slides ссылки
- Текстовые сообщения

## Что делает бот 🔍

### 1. Парсинг контента
- PDF конвертируется в изображения (каждая страница)
- Изображения анализируются через Gemini Vision API
- Извлекается весь текст и визуальный контент

### 2. Базовый анализ компании
- Название компании
- Описание проблемы и решения
- Бизнес-модель
- Текущий тракшн (метрики)
- Проверка: это маркетплейс или нет?

### 3. Анализ рынка (Gemini Web Search)
- **TAM** (Total Addressable Market)
- **SAM** (Serviceable Available Market)
- **SOM** (Serviceable Obtainable Market)
- Источники данных с ссылками

### 4. Конкурентный анализ (Gemini Web Search)
- Топ-5 похожих компаний
- Информация о каждом конкуренте
- Сколько инвестиций привлекли
- Последние новости о каждом

### 5. Анализ команды
- Анализ основателей из питч-дека
- LinkedIn профили (если есть RapidAPI ключ)
- Оценка опыта команды

### 6. YC Analysis
- Оценка по 10 критериям Y Combinator
- Общий балл от 0 до 100
- Детальные комментарии по каждому критерию

### 7. VC Decision Tree
- Дерево решений для венчурных инвесторов
- Рекомендация: инвестировать или нет
- Reasoning (обоснование)

### 8. Bill Gurley Analysis
- Только для маркетплейсов
- Оценка по 10 критериям Билла Гёрли
- Специализированный анализ для двусторонних платформ

### 9. YC Q&A
- Ответы на типичные вопросы Y Combinator
- Структурированная информация о продукте

### 10. PDF отчет
- Генерируется через LaTeX (pdflatex)
- Профессиональное форматирование
- Все разделы анализа в одном документе

## Команды бота 💬

- `/start` - Приветствие и описание возможностей
- `/help` - Полная справка по использованию
- **Отправь PDF/PPTX файл** - Начать анализ

## Время обработки ⏱️

**3-5 минут** в зависимости от:
- Размера файла
- Количества страниц
- Сложности контента
- Скорости Gemini API

## Структура проекта 📁

```
dealmemo/
├── main.py                          # Точка входа
├── src/
│   ├── bot/
│   │   └── main.py                 # Telegram bot handlers
│   ├── core/
│   │   ├── config.py               # Конфигурация
│   │   ├── gemini_adapter.py       # OpenAI → Gemini адаптер
│   │   ├── patch_for_gemini.py     # Патчинг langchain_openai
│   │   └── posthog_log.py          # Логирование (mock)
│   ├── analysis/
│   │   ├── process.py              # ProcessDeckFileBytes
│   │   ├── review.py               # ReviewDeckNode
│   │   ├── websearch.py            # WebSearchNode (Gemini)
│   │   ├── yc_analysis.py          # YC критерии
│   │   ├── desicion_tree.py        # VC Decision Tree
│   │   ├── bill_g_analysis.py      # Bill Gurley анализ
│   │   ├── team.py                 # Анализ команды
│   │   ├── yc_applicant_qa.py      # YC Q&A
│   │   ├── to_pdf.py               # PDF генерация
│   │   └── models.py               # Pydantic модели
│   ├── parsers/
│   │   ├── pdf_parser.py           # PDF текст
│   │   ├── pptx_parser.py          # PPTX текст
│   │   ├── pdf_as_image_parser.py  # PDF → изображения
│   │   └── base_parser.py          # Базовый класс
│   └── base/
│       ├── node.py                 # Базовый Node
│       ├── graph.py                # Базовый Graph
│       └── state.py                # Базовый State
├── .env                            # Переменные окружения
├── .env.example                    # Пример конфигурации
├── pyproject.toml                  # Poetry конфигурация
├── requirements.txt                # Pip зависимости
├── Dockerfile                      # Docker образ
└── docker-compose.yml              # Docker Compose
```

## API Keys 🔑

### Обязательные:
- `TELEGRAM_BOT_TOKEN` - Создай через [@BotFather](https://t.me/botfather)
- `GEMINI_API_KEY` - Уже есть в .env.example

### Опционально:
- `RAPIDAPI_KEY` - Для LinkedIn парсинга ([RapidAPI](https://rapidapi.com/))

## Технологии 🛠️

### Backend:
- **Python 3.11+**
- **Poetry** - Управление зависимостями
- **python-telegram-bot 21.0** - Telegram API

### AI:
- **Google Gemini 1.5 Pro** - Основная модель для всех задач
- **Gemini Vision** - Анализ изображений из PDF
- **Gemini Web Search** - Исследование рынка и конкурентов
- **LangChain 0.3.9** - Оркестрация AI

### Парсинг:
- **PyMuPDF (fitz)** - PDF → изображения
- **pdfplumber** - Извлечение текста из PDF
- **python-pptx** - Парсинг PowerPoint

### PDF генерация:
- **LaTeX (pdflatex)** - Генерация отчетов
- **Jinja2** - Шаблонизация LaTeX

### Другое:
- **Pydantic 2.8.2** - Валидация данных
- **Docker** - Контейнеризация

## Особенности 🌟

### Чистый Gemini
Весь проект использует **только Google Gemini AI**:
- ❌ Нет OpenAI (патчится через `gemini_adapter.py`)
- ❌ Нет Perplexity (заменен на Gemini Web Search)
- ❌ Нет Tavily
- ✅ Только Gemini для всех AI операций

### Stateless архитектура
- ❌ Нет базы данных
- ❌ Нет Redis
- ❌ Нет сохранения истории
- ✅ Каждый анализ независим

### Граф обработки
Использует Node/Graph архитектуру для пайплайна:
```
ProcessDeckFileBytes
  ↓
PdfAsImageParser (Gemini Vision)
  ↓
ReviewDeckNode (базовый анализ)
  ├→ WebSearchNode (конкуренты + новости)
  ├→ YCAnalyzingNode (YC оценка)
  ├→ DecisionTreeNode (VC decision)
  ├→ BillGAnalysisNode (для маркетплейсов)
  ├→ ReviewTeamNode (команда)
  └→ YCQnANode (Q&A)
  ↓
ReviewToPDFNode (LaTeX → PDF)
```

## Что НЕ работает ⚠️

Эти функции были удалены для упрощения:
- ❌ Database persistence
- ❌ Email уведомления
- ❌ PostHog аналитика (заменено на mock)
- ❌ Workspace/Agent система
- ❌ SSH туннели
- ❌ Загрузка по ссылке (код есть, но не подключен)

## Troubleshooting 🔧

### Ошибка: ModuleNotFoundError
```bash
poetry install
```

### Ошибка: TELEGRAM_BOT_TOKEN not found
Создай `.env` файл и добавь токен от @BotFather

### Ошибка: pdflatex not found
```bash
# macOS
brew install --cask mactex

# Ubuntu/Debian
apt-get install texlive-full

# Docker
# Уже включено в Dockerfile
```

### Бот не отвечает
1. Проверь что бот запущен: `poetry run python main.py`
2. Проверь логи на ошибки
3. Проверь что GEMINI_API_KEY валиден
4. Проверь что файл < 20 MB

## License

MIT
