"""
Адаптер для Gemini API, совместимый с LangChain ChatOpenAI интерфейсом
"""

import os
import json
from typing import List, Optional, Any, Dict, Union, Type
from pydantic import BaseModel
import google.generativeai as genai
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, AIMessage


class GeminiChatModel:
    """
    Адаптер Gemini API для совместимости с LangChain ChatOpenAI
    """

    def __init__(
        self,
        model: str = "gemini-pro",
        api_key: Optional[str] = None,
        timeout: Optional[int] = None,
        max_retries: int = 0,
        temperature: float = 0.7,
        **kwargs
    ):
        """
        Инициализация Gemini модели

        Args:
            model: Название модели Gemini (по умолчанию gemini-pro)
            api_key: API ключ Gemini (если не указан, берется из .env)
            timeout: Таймаут запроса
            max_retries: Количество повторных попыток
            temperature: Температура генерации (0.0-1.0)
        """
        self.model_name = self._map_model_name(model)
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.timeout = timeout or 300  # Увеличиваем default до 5 минут
        self.max_retries = max_retries
        self.temperature = temperature
        self.structured_output_schema = None
        self.structured_output_class = None

        if not self.api_key:
            raise ValueError("GEMINI_API_KEY не найден. Установите в .env или передайте напрямую.")

        # Настройка Gemini с timeout
        import google.api_core.client_options
        client_options = google.api_core.client_options.ClientOptions(
            api_endpoint="generativelanguage.googleapis.com"
        )
        genai.configure(
            api_key=self.api_key,
            transport="rest",
            client_options=client_options
        )

        # Create model with Gemini 2.5 Flash (fast, reliable)
        try:
            self.model = genai.GenerativeModel(self.model_name)
            print(f"✅ Using Gemini model: {self.model_name}")
        except Exception as e:
            print(f"Не удалось создать модель {self.model_name}: {e}")
            print(f"Пробую gemini-2.5-flash...")
            self.model = genai.GenerativeModel('gemini-2.5-flash')
            self.model_name = 'gemini-2.5-flash'

    def _map_model_name(self, openai_model: str) -> str:
        """
        Маппинг названий моделей OpenAI -> Gemini

        Latest Gemini models (as of March 2026):
        - gemini-3.1-pro-preview: Advanced reasoning and agentic capabilities (newest)
        - gemini-3.1-flash-lite-preview: Fastest variant with frontier-class performance

        Args:
            openai_model: Название модели OpenAI (например, gpt-5, gpt-4)

        Returns:
            Название модели Gemini
        """
        mapping = {
            # Use Gemini 2.5 Flash for best speed/quality balance
            "gpt-5": "gemini-2.5-flash",
            "gpt-4": "gemini-2.5-flash",
            "gpt-4-turbo": "gemini-2.5-flash",
            "o1": "gemini-2.5-flash",
            "gpt-4o": "gemini-2.5-flash",
            "gpt-3.5-turbo": "gemini-2.5-flash",
        }
        return mapping.get(openai_model, "gemini-2.5-flash")

    def _convert_messages(self, messages: List[BaseMessage]) -> List[Dict[str, str]]:
        """
        Конвертирует LangChain сообщения в формат Gemini

        Args:
            messages: Список LangChain сообщений

        Returns:
            Список сообщений в формате Gemini
        """
        gemini_messages = []
        system_prompt = ""

        for msg in messages:
            if isinstance(msg, SystemMessage):
                system_prompt += msg.content + "\n\n"
            elif isinstance(msg, HumanMessage):
                content = msg.content
                if system_prompt:
                    content = system_prompt + content
                    system_prompt = ""
                gemini_messages.append({"role": "user", "parts": [content]})
            elif isinstance(msg, AIMessage):
                gemini_messages.append({"role": "model", "parts": [msg.content]})

        return gemini_messages

    def invoke(self, messages: List[BaseMessage]) -> AIMessage:
        """
        Отправляет запрос в Gemini и возвращает ответ

        Args:
            messages: Список сообщений

        Returns:
            AIMessage с ответом модели
        """
        gemini_messages = self._convert_messages(messages)

        # Извлекаем последнее пользовательское сообщение
        user_content = ""
        history = []

        if len(gemini_messages) > 1:
            history = gemini_messages[:-1]
            user_content = gemini_messages[-1]["parts"][0]
        elif len(gemini_messages) == 1:
            user_content = gemini_messages[0]["parts"][0]

        try:
            # Настройка генерации
            generation_config = {
                "temperature": self.temperature,
                "max_output_tokens": 8192,
            }

            # Если нужен structured output
            if self.structured_output_schema and self.structured_output_class:
                generation_config["response_mime_type"] = "application/json"

                # Создаем пример структуры на основе полей модели
                example_structure = {}
                if hasattr(self.structured_output_class, 'model_fields'):
                    # Pydantic v2
                    for field_name, field_info in self.structured_output_class.model_fields.items():
                        field_type = str(field_info.annotation)
                        if 'str' in field_type:
                            example_structure[field_name] = "your text here"
                        elif 'int' in field_type or 'float' in field_type:
                            example_structure[field_name] = 0
                        elif 'bool' in field_type:
                            example_structure[field_name] = True
                        elif 'list' in field_type or 'List' in field_type:
                            example_structure[field_name] = []
                        else:
                            example_structure[field_name] = "value"

                user_content += f"""\n\n⚠️ ВАЖНО: Ответь СТРОГО в формате JSON с этими полями:
{json.dumps(example_structure, ensure_ascii=False, indent=2)}

НЕ возвращай JSON Schema! Верни только объект с данными!"""

            # Создаем чат
            chat = self.model.start_chat(history=history if history else None)

            # Отправляем запрос с timeout
            import google.api_core.retry
            response = chat.send_message(
                user_content,
                generation_config=generation_config,
                request_options={"timeout": self.timeout}
            )

            content = response.text

            # Если ожидается structured output, парсим JSON
            if self.structured_output_schema and self.structured_output_class:
                try:
                    # Убираем markdown форматирование если есть
                    if content.startswith("```json"):
                        content = content.replace("```json", "").replace("```", "").strip()
                    elif content.startswith("```"):
                        content = content.replace("```", "").strip()

                    parsed = json.loads(content)

                    # If API returns a list, extract the first element
                    if isinstance(parsed, list) and len(parsed) > 0:
                        parsed = parsed[0]

                    # Нормализация данных перед валидацией
                    # Автоматически конвертируем строки в списки для полей List[str]
                    if hasattr(self.structured_output_class, 'model_fields'):
                        parsed = self._normalize_parsed_data(parsed, self.structured_output_class)

                    # Используем сохраненный класс для создания инстанса
                    return self.structured_output_class(**parsed)
                except json.JSONDecodeError as e:
                    print(f"Ошибка парсинга JSON: {e}")
                    print(f"Ответ модели: {content}")
                    raise
                except Exception as e:
                    print(f"Ошибка при создании экземпляра модели: {e}")
                    print(f"Parsed data: {parsed}")
                    raise
            else:
                return AIMessage(content=content)

        except Exception as e:
            print(f"Ошибка при вызове Gemini: {e}")
            raise

    def _parse_keyvalue_string(self, text: str, model_class: Type[BaseModel]) -> Optional[dict]:
        """
        Парсит строку вида "key1: value1, key2: value2, ..." в объект
        Например: "product_live: Yes, product_type: Software, ..."
        """
        try:
            result = {}
            # Разбиваем по запятым
            pairs = text.split(',')
            for pair in pairs:
                if ':' in pair:
                    key, value = pair.split(':', 1)
                    key = key.strip()
                    value = value.strip()

                    # Проверяем есть ли такое поле в модели
                    if hasattr(model_class, 'model_fields') and key in model_class.model_fields:
                        field_info = model_class.model_fields[key]
                        field_type = str(field_info.annotation)

                        # Конвертируем в правильный тип
                        if 'List[str]' in field_type or 'list[str]' in field_type:
                            # Если значение содержит несколько элементов
                            result[key] = [v.strip() for v in value.split()]
                        else:
                            result[key] = value

            return result if result else None
        except:
            return None

    def _parse_criterion_number(self, score: Union[int, float], model_class: Type[BaseModel]) -> dict:
        """
        Конвертирует число в объект CriterionEvaluation {score: int, feedback: str}
        """
        # Проверяем есть ли поля score и feedback в модели
        if not (hasattr(model_class, 'model_fields') and
                'score' in model_class.model_fields and
                'feedback' in model_class.model_fields):
            # Если это не CriterionEvaluation модель, возвращаем как есть
            return score

        return {
            'score': int(score),
            'feedback': f"Score: {int(score)}/10"
        }

    def _parse_decision_string(self, text: str, model_class: Type[BaseModel]) -> dict:
        """
        Парсит строку вида "Yes. Explanation..." или "No. Explanation..."
        в объект DecisionReasoning {decision: bool, reasoning: str}
        """
        text = text.strip()

        # Проверяем есть ли поля decision и reasoning в модели
        if not (hasattr(model_class, 'model_fields') and
                'decision' in model_class.model_fields and
                'reasoning' in model_class.model_fields):
            # Если это не DecisionReasoning модель, возвращаем как есть
            return text

        # Парсим строку
        decision = None
        reasoning = text

        # Ищем Yes/No в начале
        if text.lower().startswith('yes'):
            decision = True
            # Убираем "Yes." или "Yes," и берем остальное как reasoning
            reasoning = text[3:].lstrip('.,: ').strip()
        elif text.lower().startswith('no'):
            decision = False
            # Убираем "No." или "No," и берем остальное как reasoning
            reasoning = text[2:].lstrip('.,: ').strip()
        elif 'cannot be assessed' in text.lower() or 'unclear' in text.lower():
            decision = False
            reasoning = text
        else:
            # По умолчанию False если не понятно
            decision = False
            reasoning = text

        return {'decision': decision, 'reasoning': reasoning}

    def _apply_field_mappings(self, data):
        """
        Рекурсивно применяет маппинг полей к данным
        """
        # Маппинг альтернативных названий полей
        field_mappings = {
            'position': 'role',
            'linkedin': 'linkedin_url',
        }

        if isinstance(data, dict):
            mapped = {}
            for key, value in data.items():
                mapped_key = field_mappings.get(key, key)
                mapped[mapped_key] = self._apply_field_mappings(value)
            return mapped
        elif isinstance(data, list):
            return [self._apply_field_mappings(item) for item in data]
        else:
            return data

    def _normalize_parsed_data(self, data: dict, model_class: Type[BaseModel]) -> dict:
        """
        Нормализует parsed JSON данные для соответствия Pydantic модели
        Автоматически конвертирует str -> List[str] где нужно
        Маппит альтернативные названия полей
        """
        if not isinstance(data, dict):
            return data

        # Сначала применяем маппинг полей рекурсивно
        data = self._apply_field_mappings(data)

        normalized = {}
        for field_name, value in data.items():
            if field_name in model_class.model_fields:
                field_info = model_class.model_fields[field_name]
                field_type = str(field_info.annotation)

                # Если поле - это вложенная Pydantic модель
                if hasattr(field_info.annotation, 'model_fields'):
                    if isinstance(value, dict):
                        normalized[field_name] = self._normalize_parsed_data(value, field_info.annotation)
                    elif isinstance(value, str):
                        # Попробуем распарсить строку
                        # Сначала пробуем DecisionReasoning
                        parsed = self._parse_decision_string(value, field_info.annotation)
                        if isinstance(parsed, dict):
                            normalized[field_name] = parsed
                        else:
                            # Если не DecisionReasoning, попробуем как key-value пары
                            parsed_obj = self._parse_keyvalue_string(value, field_info.annotation)
                            normalized[field_name] = parsed_obj if parsed_obj else value
                    elif isinstance(value, (int, float)):
                        # Специальная обработка для CriterionEvaluation
                        # Конвертируем число в объект {score: X, feedback: ""}
                        normalized[field_name] = self._parse_criterion_number(value, field_info.annotation)
                    else:
                        normalized[field_name] = value

                # Если поле - это List с вложенной моделью, например List[FounderResponse]
                elif 'List[' in field_type or 'list[' in field_type:
                    # Попробуем извлечь тип элемента списка
                    import re
                    match = re.search(r'List\[([^\]]+)\]|list\[([^\]]+)\]', field_type)
                    if match:
                        inner_type_name = match.group(1) or match.group(2)
                        # Если это List[str]
                        if inner_type_name == 'str':
                            if isinstance(value, str):
                                normalized[field_name] = [value]
                            elif isinstance(value, list):
                                normalized[field_name] = value
                            else:
                                normalized[field_name] = value
                        # Если это List[SomeModel]
                        elif isinstance(value, list):
                            # Попробуем найти класс модели
                            try:
                                # Получаем origin type для List
                                import typing
                                origin = typing.get_origin(field_info.annotation)
                                args = typing.get_args(field_info.annotation)
                                if origin is list and args and hasattr(args[0], 'model_fields'):
                                    inner_model = args[0]
                                    normalized[field_name] = [
                                        self._normalize_parsed_data(item, inner_model) if isinstance(item, dict) else item
                                        for item in value
                                    ]
                                else:
                                    normalized[field_name] = value
                            except:
                                normalized[field_name] = value
                        else:
                            normalized[field_name] = value
                    else:
                        normalized[field_name] = value
                else:
                    # Простые типы - конвертируем если нужно
                    if 'str' in field_type and not isinstance(value, str):
                        normalized[field_name] = str(value)
                    else:
                        normalized[field_name] = value
            else:
                normalized[field_name] = value

        return normalized

    def with_structured_output(self, schema: Type[BaseModel]):
        """
        Настраивает модель для возврата структурированного вывода

        Args:
            schema: Pydantic модель для структурированного вывода

        Returns:
            Self для цепочки вызовов
        """
        # Сохраняем класс модели для инстанцирования позже
        self.structured_output_class = schema

        # Создаем JSON schema из Pydantic модели
        try:
            # Используем model_json_schema() для Pydantic v2
            if hasattr(schema, 'model_json_schema'):
                self.structured_output_schema = schema.model_json_schema()
            # Или schema() для Pydantic v1
            elif hasattr(schema, 'schema'):
                self.structured_output_schema = schema.schema()
            else:
                raise ValueError(f"Cannot extract JSON schema from {schema}")
        except Exception as e:
            print(f"Ошибка при создании JSON schema: {e}")
            self.structured_output_schema = None

        return self


# Функция для патчинга существующего кода
def patch_openai_to_gemini():
    """
    Заменяет все использования ChatOpenAI на GeminiChatModel
    Используется для быстрой миграции без изменения кода
    """
    import sys
    from unittest.mock import MagicMock

    # Создаем мок для langchain_openai
    mock_langchain_openai = MagicMock()
    mock_langchain_openai.ChatOpenAI = GeminiChatModel
    sys.modules['langchain_openai'] = mock_langchain_openai

    # Также патчим AzureChatOpenAI
    mock_langchain_openai.AzureChatOpenAI = GeminiChatModel

    print("✅ OpenAI успешно заменен на Gemini API")
