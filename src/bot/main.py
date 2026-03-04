"""
DealMemo Telegram Bot
Анализирует питч-деки стартапов и генерирует инвестиционные меморандумы
"""

import os
import sys
import tempfile
import asyncio
from pathlib import Path
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.constants import ParseMode, ChatAction
from dotenv import load_dotenv

# ВАЖНО: Патчим OpenAI на Gemini ПЕРЕД импортом модулей
from src.core.patch_for_gemini import patch_openai_to_gemini
patch_openai_to_gemini()

from src.analysis.process import ProcessDeckFileBytes
from src.bot.whitelist import WhitelistManager

# Загружаем переменные окружения
load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN не найден в .env файле")


class DealMemoBot:
    """Главный класс телеграм-бота для анализа питч-деков"""

    def __init__(self):
        # Инициализируем whitelist manager
        self.whitelist = WhitelistManager()

        # Создаем thread pool для параллельной обработки PDF
        from concurrent.futures import ThreadPoolExecutor
        executor = ThreadPoolExecutor(max_workers=5)  # До 5 PDF одновременно

        # Включаем параллельную обработку запросов
        self.app = (
            Application.builder()
            .token(TELEGRAM_TOKEN)
            .concurrent_updates(True)  # Позволяет обрабатывать несколько апдейтов одновременно
            .build()
        )

        # Устанавливаем executor для asyncio
        import asyncio
        loop = asyncio.get_event_loop()
        loop.set_default_executor(executor)

        self._setup_handlers()
        # Регистрируем команды при старте
        self.app.post_init = self._post_init

    async def _post_init(self, application):
        """Настройка команд бота после инициализации"""
        from telegram import BotCommand
        commands = [
            BotCommand("start", "🚀 Начать работу с ботом"),
            BotCommand("help", "📖 Помощь и инструкции"),
            BotCommand("adduser", "➕ Добавить пользователя (админ)"),
            BotCommand("removeuser", "➖ Удалить пользователя (админ)"),
            BotCommand("listusers", "👥 Список пользователей (админ)"),
            BotCommand("stats", "📊 Статистика (админ)"),
        ]
        await application.bot.set_my_commands(commands)
        print("✅ Команды бота зарегистрированы")

    def _setup_handlers(self):
        """Настройка обработчиков команд и сообщений"""
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("help", self.help_command))

        # Админ команды
        self.app.add_handler(CommandHandler("adduser", self.add_user_command))
        self.app.add_handler(CommandHandler("removeuser", self.remove_user_command))
        self.app.add_handler(CommandHandler("listusers", self.list_users_command))
        self.app.add_handler(CommandHandler("stats", self.stats_command))

        self.app.add_handler(CallbackQueryHandler(self.handle_callback))
        self.app.add_handler(MessageHandler(filters.Document.ALL, self.handle_document))
        self.app.add_handler(MessageHandler(filters.COMMAND, self.unknown_command))

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        welcome_text = (
            "🤖 *Привет! Я DealMemo Bot*\n\n"
            "Я анализирую питч-деки стартапов и создаю профессиональные "
            "инвестиционные меморандумы.\n\n"
            "📊 *Что я умею:*\n"
            "• Анализ проблемы и решения\n"
            "• Оценка команды и основателей\n"
            "• Исследование рынка (TAM/SAM/SOM)\n"
            "• Поиск конкурентов\n"
            "• Оценка по критериям Y Combinator\n"
            "• VC Decision Tree анализ\n"
            "• Bill Gurley анализ для маркетплейсов\n\n"
            "📄 *Как использовать:*\n"
            "Просто отправьте мне PDF или PPTX файл с питч-деком, "
            "и я создам для вас подробный отчет!\n\n"
            "Используйте /help для дополнительной информации."
        )

        keyboard = [
            [InlineKeyboardButton("📖 Помощь", callback_data="help")],
            [InlineKeyboardButton("💡 Пример отчета", callback_data="example")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            welcome_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=reply_markup
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /help"""
        help_text = (
            "📚 *Справка DealMemo Bot*\n\n"
            "*Поддерживаемые форматы:*\n"
            "• PDF (.pdf)\n"
            "• PowerPoint (.pptx)\n\n"
            "*Что входит в анализ:*\n\n"
            "1️⃣ *Базовый анализ*\n"
            "   • Название и описание компании\n"
            "   • Проблема и решение\n"
            "   • Бизнес-модель\n"
            "   • Тракшн\n\n"
            "2️⃣ *Анализ рынка*\n"
            "   • TAM/SAM/SOM\n"
            "   • Конкуренты (топ-5)\n"
            "   • Последние новости\n\n"
            "3️⃣ *Команда*\n"
            "   • Анализ основателей\n"
            "   • LinkedIn профили\n\n"
            "4️⃣ *Оценки*\n"
            "   • YC критерии (0-100)\n"
            "   • Decision Tree\n"
            "   • Bill Gurley (для маркетплейсов)\n\n"
            "5️⃣ *Инвестиционная рекомендация*\n"
            "   • Pre-parade (факторы успеха)\n"
            "   • Pre-mortem (риски)\n"
            "   • Investment multiplier\n\n"
            "*Время обработки:* 3-5 минут\n\n"
            "❓ Вопросы? Напишите @Yelzhan"
        )

        await update.message.reply_text(
            help_text,
            parse_mode=ParseMode.MARKDOWN
        )

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик нажатий на инлайн кнопки"""
        query = update.callback_query
        await query.answer()

        if query.data == "full_report":
            # Handle full report request
            full_report = context.user_data.get('full_report')
            company_name = context.user_data.get('company_name', 'Unknown')
            file_name = context.user_data.get('file_name', 'document')

            if full_report is None:
                await query.message.reply_text(
                    "❌ Полный отчет недоступен.\n\n"
                    "Пожалуйста, загрузите питч-дек снова.",
                    parse_mode=ParseMode.MARKDOWN
                )
                return

            # Определяем тип файла
            is_pdf = full_report[:4] == b'%PDF' if full_report else False
            file_extension = 'pdf' if is_pdf else 'txt'

            caption = (
                f"✅ *Полный инвестиционный меморандум: {company_name}*\n\n"
                "📊 В отчете вы найдете:\n"
                "• Полный анализ компании\n"
                "• Исследование рынка (TAM/SAM/SOM)\n"
                "• Анализ команды и основателей\n"
                "• Конкурентный анализ\n"
                "• Оценку по критериям YC\n"
                "• Bill Gurley анализ\n"
                "• Инвестиционную рекомендацию\n\n"
                "Спасибо за использование DealMemo Bot! 🚀"
            )

            if not is_pdf:
                caption += "\n\n⚠️ _Отчет в текстовом формате (установите LaTeX для PDF)_"

            safe_name = file_name.replace('.pptx', '').replace('.pdf', '').replace(' ', '_')
            await query.message.reply_document(
                document=full_report,
                filename=f"dealmemo_{safe_name}.{file_extension}",
                caption=caption,
                parse_mode=ParseMode.MARKDOWN
            )
            return

        if query.data == "help":
            help_text = (
                "📚 *Справка DealMemo Bot*\n\n"
                "*Поддерживаемые форматы:*\n"
                "• PDF (.pdf) - до 20 MB\n"
                "• PowerPoint (.pptx) - до 20 MB\n\n"
                "*Что входит в анализ:*\n\n"
                "1️⃣ *Базовый анализ*\n"
                "   • Название и описание компании\n"
                "   • Проблема и решение\n"
                "   • Бизнес-модель\n"
                "   • Тракшн\n\n"
                "2️⃣ *Анализ рынка*\n"
                "   • TAM/SAM/SOM\n"
                "   • Конкуренты (топ-5)\n"
                "   • Последние новости\n\n"
                "3️⃣ *Команда*\n"
                "   • Анализ основателей\n"
                "   • LinkedIn профили\n\n"
                "4️⃣ *Оценки*\n"
                "   • YC критерии (0-100)\n"
                "   • Decision Tree\n"
                "   • Bill Gurley (для маркетплейсов)\n\n"
                "5️⃣ *Инвестиционная рекомендация*\n"
                "   • Pre-parade (факторы успеха)\n"
                "   • Pre-mortem (риски)\n"
                "   • Investment multiplier\n\n"
                "*Время обработки:* 3-5 минут\n\n"
                "❓ Вопросы? Напишите @Yelzhan"
            )
            await query.edit_message_text(
                text=help_text,
                parse_mode=ParseMode.MARKDOWN
            )

        elif query.data == "example":
            example_text = (
                "💡 *Пример отчета*\n\n"
                "После анализа вы получите PDF отчет, который включает:\n\n"
                "📊 *Разделы отчета:*\n\n"
                "1. Executive Summary\n"
                "   • Краткое описание стартапа\n"
                "   • Ключевые метрики\n\n"
                "2. Problem & Solution\n"
                "   • Описание проблемы\n"
                "   • Предлагаемое решение\n"
                "   • Уникальное преимущество\n\n"
                "3. Market Analysis\n"
                "   • TAM: Total Addressable Market\n"
                "   • SAM: Serviceable Available Market\n"
                "   • SOM: Serviceable Obtainable Market\n\n"
                "4. Competitive Landscape\n"
                "   • Топ-5 конкурентов\n"
                "   • Их финансирование\n"
                "   • Последние новости\n\n"
                "5. Team Analysis\n"
                "   • Основатели и их опыт\n"
                "   • LinkedIn профили\n\n"
                "6. Investment Scores\n"
                "   • YC Score: X/100\n"
                "   • VC Decision: YES/NO\n"
                "   • Bill Gurley Score (если маркетплейс)\n\n"
                "7. Investment Recommendation\n"
                "   • Pre-parade: что может пойти хорошо\n"
                "   • Pre-mortem: потенциальные риски\n"
                "   • Investment Multiplier: X.XX\n\n"
                "📄 *Формат:* Профессионально оформленный PDF\n"
                "⏱️ *Время:* 3-5 минут\n\n"
                "Просто отправьте мне ваш питч-дек!"
            )
            await query.edit_message_text(
                text=example_text,
                parse_mode=ParseMode.MARKDOWN
            )

    async def unknown_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик неизвестных команд"""
        await update.message.reply_text(
            "❌ Неизвестная команда.\n"
            "Используйте /help для списка доступных команд."
        )

    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик загруженных файлов"""
        user_id = update.effective_user.id
        username = update.effective_user.username or update.effective_user.first_name

        # Проверка доступа
        if not self.whitelist.is_allowed(user_id):
            await update.message.reply_text(
                "🔒 *Доступ запрещен*\n\n"
                "Этот бот доступен только авторизованным пользователям.\n"
                f"Ваш ID: `{user_id}`\n\n"
                "Для получения доступа свяжитесь с администратором.",
                parse_mode=ParseMode.MARKDOWN
            )
            print(f"❌ Access denied for user {user_id} ({username})")
            return

        document = update.message.document
        file_name = document.file_name.lower()

        # Проверка формата файла
        if not (file_name.endswith('.pdf') or file_name.endswith('.pptx')):
            await update.message.reply_text(
                "❌ *Неподдерживаемый формат*\n\n"
                "Пожалуйста, отправьте файл в формате:\n"
                "• PDF (.pdf)\n"
                "• PowerPoint (.pptx)",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        # Проверка размера файла (макс 20 MB)
        if document.file_size > 20 * 1024 * 1024:
            await update.message.reply_text(
                "❌ Файл слишком большой!\n"
                "Максимальный размер: 20 MB"
            )
            return

        # Отправляем уведомление о начале обработки
        status_msg = await update.message.reply_text(
            "⏳ *Обрабатываю ваш питч-дек...*\n\n"
            "1️⃣ Загрузка файла... ✅\n"
            "2️⃣ Парсинг контента... ⏳\n"
            "3️⃣ Анализ компании... ⏳\n"
            "4️⃣ Исследование рынка... ⏳\n"
            "5️⃣ Генерация отчета... ⏳\n\n"
            "_Это займет 3-5 минут. Пожалуйста, подождите..._",
            parse_mode=ParseMode.MARKDOWN
        )

        try:
            # Показываем индикатор "печатает"
            await update.message.chat.send_action(ChatAction.TYPING)

            # Скачиваем файл
            file = await context.bot.get_file(document.file_id)
            file_bytes = await file.download_as_bytearray()

            # Обновляем статус
            await status_msg.edit_text(
                "⏳ *Обрабатываю ваш питч-дек...*\n\n"
                "1️⃣ Загрузка файла... ✅\n"
                "2️⃣ Парсинг контента... ✅\n"
                "3️⃣ Анализ компании... ⏳\n"
                "4️⃣ Исследование рынка... ⏳\n"
                "5️⃣ Генерация отчета... ⏳\n\n"
                "_Анализирую контент питч-дека..._",
                parse_mode=ParseMode.MARKDOWN
            )

            # Запускаем анализ через ProcessDeckFileBytes
            await update.message.chat.send_action(ChatAction.TYPING)

            # Создаем уникальный ID для файла
            file_id = f"tg_{update.message.chat_id}_{document.file_id[:8]}"

            # Обновляем статус
            await status_msg.edit_text(
                "⏳ *Обрабатываю ваш питч-дек...*\n\n"
                "1️⃣ Загрузка файла... ✅\n"
                "2️⃣ Парсинг контента... ✅\n"
                "3️⃣ Анализ компании... ✅\n"
                "4️⃣ Исследование рынка... ⏳\n"
                "5️⃣ Генерация отчета... ⏳\n\n"
                "_Исследую рынок и конкурентов..._",
                parse_mode=ParseMode.MARKDOWN
            )

            # Запускаем анализ в отдельном потоке
            loop = asyncio.get_event_loop()
            pdf_result = await loop.run_in_executor(
                None,
                self._process_deck,
                bytes(file_bytes),
                file_id
            )

            # Обновляем статус
            await status_msg.edit_text(
                "⏳ *Обрабатываю ваш питч-дек...*\n\n"
                "1️⃣ Загрузка файла... ✅\n"
                "2️⃣ Парсинг контента... ✅\n"
                "3️⃣ Анализ компании... ✅\n"
                "4️⃣ Исследование рынка... ✅\n"
                "5️⃣ Генерация отчета... ⏳\n\n"
                "_Создаю PDF отчет..._",
                parse_mode=ParseMode.MARKDOWN
            )

            if pdf_result is None:
                raise Exception("Ошибка при обработке файла")

            # Extract results
            one_pager = pdf_result.get('one_pager')
            full_report = pdf_result.get('full_report')
            company_name = pdf_result.get('company_name', 'Unknown')

            # Store full report in user_data for later retrieval
            context.user_data['full_report'] = full_report
            context.user_data['company_name'] = company_name
            context.user_data['file_name'] = file_name

            # Финальный статус
            await status_msg.edit_text(
                "✅ *Анализ завершен!*\n\n"
                "1️⃣ Загрузка файла... ✅\n"
                "2️⃣ Парсинг контента... ✅\n"
                "3️⃣ Анализ компании... ✅\n"
                "4️⃣ Исследование рынка... ✅\n"
                "5️⃣ Генерация отчета... ✅\n\n"
                "_Отправляю вам отчет..._",
                parse_mode=ParseMode.MARKDOWN
            )

            # Определяем тип файла - PDF начинается с "%PDF"
            is_pdf = one_pager[:4] == b'%PDF' if one_pager else False
            file_extension = 'pdf' if is_pdf else 'txt'

            caption = (
                f"📋 *One-Pager: {company_name}*\n\n"
                "Это краткий обзор стартапа с ключевыми метриками.\n\n"
                "Нажмите кнопку ниже, чтобы получить полный отчет."
            )

            if not is_pdf:
                caption += "\n\n⚠️ _Отчет в текстовом формате (установите LaTeX для PDF)_"

            # Create inline keyboard with "Generate Full Report" button
            keyboard = [[InlineKeyboardButton("📄 Получить полный отчет", callback_data="full_report")]]
            reply_markup = InlineKeyboardMarkup(keyboard)

            # Отправляем one-pager с кнопкой для полного отчета
            safe_name = file_name.replace('.pptx', '').replace('.pdf', '').replace(' ', '_')
            await update.message.reply_document(
                document=one_pager,
                filename=f"onepager_{safe_name}.{file_extension}",
                caption=caption,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=reply_markup
            )

            # Удаляем статусное сообщение
            await status_msg.delete()

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error processing document: {e}")
            print(f"Full traceback:\n{error_details}")

            await status_msg.edit_text(
                "❌ *Ошибка при обработке файла*\n\n"
                f"Произошла ошибка: {str(e)}\n\n"
                "Пожалуйста, попробуйте:\n"
                "• Проверить формат файла (PDF или PPTX)\n"
                "• Убедиться что файл не поврежден\n"
                "• Попробовать другой файл\n\n"
                "Если проблема повторяется, напишите @Yelzhan",
                parse_mode=ParseMode.MARKDOWN
            )

    def _process_deck(self, file_bytes: bytes, file_id: str) -> dict:
        """
        Синхронная функция для обработки питч-дека
        Вызывается в отдельном потоке

        Returns:
            Dict with keys: 'one_pager', 'full_report', 'company_name'
        """
        try:
            graph = ProcessDeckFileBytes()
            result = graph.run(file_bytes=file_bytes, file_id=file_id)
            print(f"✅ ProcessDeckFileBytes completed, result type: {type(result)}")
            return result
        except Exception as e:
            import traceback
            print(f"❌ Error in _process_deck: {e}")
            print(f"Full traceback:\n{traceback.format_exc()}")
            raise

    # ========== АДМИН КОМАНДЫ ==========

    async def add_user_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Добавить пользователя в whitelist"""
        user_id = update.effective_user.id

        if not self.whitelist.is_admin(user_id):
            await update.message.reply_text("❌ У вас нет прав администратора")
            return

        if not context.args:
            await update.message.reply_text(
                "Использование: `/adduser USER_ID`\n"
                "Пример: `/adduser 123456789`",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        try:
            target_user_id = int(context.args[0])
            if self.whitelist.add_user(target_user_id):
                await update.message.reply_text(
                    f"✅ Пользователь `{target_user_id}` добавлен в whitelist",
                    parse_mode=ParseMode.MARKDOWN
                )
            else:
                await update.message.reply_text("ℹ️ Пользователь уже есть в whitelist")
        except ValueError:
            await update.message.reply_text("❌ Неверный формат ID")

    async def remove_user_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Удалить пользователя из whitelist"""
        user_id = update.effective_user.id

        if not self.whitelist.is_admin(user_id):
            await update.message.reply_text("❌ У вас нет прав администратора")
            return

        if not context.args:
            await update.message.reply_text(
                "Использование: `/removeuser USER_ID`\n"
                "Пример: `/removeuser 123456789`",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        try:
            target_user_id = int(context.args[0])
            if self.whitelist.remove_user(target_user_id):
                await update.message.reply_text(
                    f"✅ Пользователь `{target_user_id}` удален из whitelist",
                    parse_mode=ParseMode.MARKDOWN
                )
            else:
                await update.message.reply_text("ℹ️ Пользователь не найден в whitelist")
        except ValueError:
            await update.message.reply_text("❌ Неверный формат ID")

    async def list_users_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Список всех пользователей в whitelist"""
        user_id = update.effective_user.id

        if not self.whitelist.is_admin(user_id):
            await update.message.reply_text("❌ У вас нет прав администратора")
            return

        users = self.whitelist.get_all_users()
        admins = self.whitelist.get_all_admins()

        text = "👥 *Whitelist пользователей*\n\n"
        text += f"🔑 *Админы* ({len(admins)}):\n"
        for admin_id in admins:
            text += f"  • `{admin_id}`\n"
        text += f"\n✅ *Пользователи* ({len(users)}):\n"
        for uid in users:
            text += f"  • `{uid}`\n"

        if not users and not admins:
            text += "\nСписок пуст"

        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Статистика whitelist"""
        user_id = update.effective_user.id

        if not self.whitelist.is_admin(user_id):
            await update.message.reply_text("❌ У вас нет прав администратора")
            return

        stats = self.whitelist.get_stats()
        text = (
            "📊 *Статистика whitelist*\n\n"
            f"🔑 Админов: {stats['admins_count']}\n"
            f"✅ Пользователей: {stats['users_count']}\n"
            f"📈 Всего: {stats['total']}"
        )
        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

    def run(self):
        """Запуск бота"""
        print("🤖 DealMemo Bot запущен...")
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)


def main():
    """Точка входа"""
    bot = DealMemoBot()
    bot.run()


if __name__ == "__main__":
    main()
