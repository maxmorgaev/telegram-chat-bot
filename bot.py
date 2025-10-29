"""
Main Telegram bot module.
"""
import logging
from datetime import datetime
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
import config
from database import Database
from ai_summarizer import AISummarizer

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class ChatSummaryBot:
    """Telegram bot that collects messages and generates daily summaries."""

    def __init__(self):
        self.db = Database()
        self.summarizer = AISummarizer()

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle the /start command."""
        await update.message.reply_text(
            "👋 Привет! Я бот для создания ежедневных саммари чатов.\n\n"
            "Добавьте меня в групповой чат, и я буду собирать сообщения "
            "и отправлять краткое саммари один раз в день.\n\n"
            "Команды:\n"
            "/start - Показать это сообщение\n"
            "/help - Помощь\n"
            "/summary - Получить саммари за вчерашний день\n"
            "/summary_today - Получить саммари за сегодня"
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle the /help command."""
        await update.message.reply_text(
            "ℹ️ Помощь\n\n"
            "Этот бот автоматически собирает сообщения из группового чата "
            f"и отправляет саммари каждый день в {config.SUMMARY_HOUR:02d}:{config.SUMMARY_MINUTE:02d}.\n\n"
            "Саммари включает:\n"
            "• Основные обсуждаемые темы\n"
            "• Ссылки на первое сообщение каждой темы\n"
            "• Список участников обсуждения\n\n"
            "Команды:\n"
            "/summary - Получить саммари за вчерашний день\n"
            "/summary_today - Получить саммари за сегодня"
        )

    async def summary_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle the /summary command - generate summary for yesterday."""
        chat_id = update.effective_chat.id

        # Only work in group chats
        if update.effective_chat.type not in ['group', 'supergroup']:
            await update.message.reply_text(
                "⚠️ Эта команда работает только в групповых чатах."
            )
            return

        await update.message.reply_text("⏳ Генерирую саммари за вчерашний день...")

        try:
            from datetime import timedelta
            yesterday = datetime.now(config.TIMEZONE) - timedelta(days=1)
            await self.generate_and_send_summary(chat_id, context, yesterday)
        except Exception as e:
            logger.error(f"Error generating summary: {e}", exc_info=True)
            await context.bot.send_message(
                chat_id=chat_id,
                text="❌ Произошла ошибка при генерации саммари."
            )

    async def summary_today_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle the /summary_today command - generate summary for today."""
        chat_id = update.effective_chat.id

        # Only work in group chats
        if update.effective_chat.type not in ['group', 'supergroup']:
            await update.message.reply_text(
                "⚠️ Эта команда работает только в групповых чатах."
            )
            return

        await update.message.reply_text("⏳ Генерирую саммари за сегодня...")

        try:
            today = datetime.now(config.TIMEZONE)
            await self.generate_and_send_summary(chat_id, context, today)
        except Exception as e:
            logger.error(f"Error generating summary: {e}", exc_info=True)
            await context.bot.send_message(
                chat_id=chat_id,
                text="❌ Произошла ошибка при генерации саммари."
            )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle incoming messages and store them in the database."""
        # Only process group messages with text
        if not update.message or not update.message.text:
            return

        chat = update.effective_chat
        if chat.type not in ['group', 'supergroup']:
            return

        user = update.effective_user
        message = update.message

        # Store the message
        try:
            await self.db.store_message(
                chat_id=chat.id,
                message_id=message.message_id,
                user_id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                text=message.text,
                timestamp=datetime.now(config.TIMEZONE)
            )
            logger.info(f"Stored message from {user.username or user.first_name} in chat {chat.id}")
        except Exception as e:
            logger.error(f"Error storing message: {e}", exc_info=True)

    async def generate_and_send_summary(
        self,
        chat_id: int,
        context: ContextTypes.DEFAULT_TYPE,
        date: datetime = None
    ):
        """
        Generate and send a summary for a specific chat and date.

        Args:
            chat_id: The chat ID to generate summary for
            context: The bot context
            date: The date to generate summary for (defaults to yesterday)
        """
        from datetime import timedelta

        if date is None:
            date = datetime.now(config.TIMEZONE) - timedelta(days=1)

        # Get messages from database
        messages = await self.db.get_daily_messages(chat_id, date)

        if not messages:
            date_str = date.strftime("%d.%m.%Y")
            await context.bot.send_message(
                chat_id=chat_id,
                text=f"📊 Саммари за {date_str}\n\nВ этот день в чате не было сообщений."
            )
            return

        # Generate summary using AI
        summary = await self.summarizer.generate_summary(messages, chat_id)

        # Format and send the summary
        date_str = date.strftime("%d.%m.%Y")
        summary_text = self.summarizer.format_summary_message(summary, chat_id, date_str)

        await context.bot.send_message(
            chat_id=chat_id,
            text=summary_text,
            disable_web_page_preview=True
        )

        logger.info(f"Sent daily summary to chat {chat_id} for date {date_str}")

    async def post_init(self, application: Application):
        """Initialize the database after the application starts."""
        await self.db.initialize()
        logger.info("Database initialized")

    async def cleanup_old_messages(self, context: ContextTypes.DEFAULT_TYPE):
        """Scheduled job to clean up old messages."""
        try:
            await self.db.delete_old_messages(days_to_keep=7)
            logger.info("Cleaned up old messages")
        except Exception as e:
            logger.error(f"Error cleaning up messages: {e}", exc_info=True)


def main():
    """Start the bot."""
    # Create bot instance
    bot = ChatSummaryBot()

    # Create application
    application = (
        Application.builder()
        .token(config.TELEGRAM_BOT_TOKEN)
        .post_init(bot.post_init)
        .build()
    )

    # Add handlers
    application.add_handler(CommandHandler("start", bot.start_command))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CommandHandler("summary", bot.summary_command))
    application.add_handler(CommandHandler("summary_today", bot.summary_today_command))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message)
    )

    # Add scheduler for daily summaries and cleanup
    from scheduler import setup_scheduler
    setup_scheduler(application, bot)

    # Start the bot
    logger.info("Starting bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
