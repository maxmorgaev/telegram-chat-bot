"""
Scheduler module for automated daily summaries.
"""
import logging
from datetime import datetime, timedelta
from telegram.ext import Application
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import config

logger = logging.getLogger(__name__)


async def send_daily_summaries(bot_instance):
    """
    Send daily summaries to all chats.

    This function is called by the scheduler daily.
    """
    logger.info("Starting daily summary generation for all chats")

    try:
        # Get all chat IDs
        chat_ids = await bot_instance.db.get_chat_ids()

        logger.info(f"Found {len(chat_ids)} chats with messages")

        # Generate summary for each chat
        yesterday = datetime.now(config.TIMEZONE) - timedelta(days=1)

        for chat_id in chat_ids:
            try:
                # Get the application context
                # We need to pass the context to generate_and_send_summary
                # Since this is called from scheduler, we get it from the bot instance
                from telegram.ext import ContextTypes

                # Create a dummy context for sending messages
                # The bot instance should have application set
                context = bot_instance.application

                await bot_instance.generate_and_send_summary(
                    chat_id=chat_id,
                    context=context,
                    date=yesterday
                )

                logger.info(f"Sent daily summary to chat {chat_id}")

            except Exception as e:
                logger.error(f"Error sending summary to chat {chat_id}: {e}", exc_info=True)

        logger.info("Completed daily summary generation for all chats")

    except Exception as e:
        logger.error(f"Error in daily summary task: {e}", exc_info=True)


def setup_scheduler(application: Application, bot_instance):
    """
    Set up the scheduler for automated tasks.

    Args:
        application: The Telegram application instance
        bot_instance: The ChatSummaryBot instance
    """
    # Store application reference in bot instance for scheduler access
    bot_instance.application = application

    scheduler = AsyncIOScheduler(timezone=str(config.TIMEZONE))

    # Schedule daily summary
    scheduler.add_job(
        send_daily_summaries,
        trigger=CronTrigger(
            hour=config.SUMMARY_HOUR,
            minute=config.SUMMARY_MINUTE,
            timezone=config.TIMEZONE
        ),
        args=[bot_instance],
        id='daily_summary',
        name='Send daily summaries',
        replace_existing=True
    )

    # Schedule cleanup of old messages (run daily at 3 AM)
    scheduler.add_job(
        bot_instance.cleanup_old_messages,
        trigger=CronTrigger(
            hour=3,
            minute=0,
            timezone=config.TIMEZONE
        ),
        args=[application],
        id='cleanup_messages',
        name='Clean up old messages',
        replace_existing=True
    )

    scheduler.start()

    logger.info(
        f"Scheduler started. Daily summaries will be sent at "
        f"{config.SUMMARY_HOUR:02d}:{config.SUMMARY_MINUTE:02d} {config.TIMEZONE}"
    )
