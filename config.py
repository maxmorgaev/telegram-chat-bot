"""
Configuration module for the Telegram bot.
"""
import os
from dotenv import load_dotenv
import pytz

# Load environment variables
load_dotenv()

# Telegram Bot Token
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN is not set in .env file")

# Anthropic API Key
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
if not ANTHROPIC_API_KEY:
    raise ValueError("ANTHROPIC_API_KEY is not set in .env file")

# Summary Schedule
SUMMARY_HOUR = int(os.getenv('SUMMARY_HOUR', '18'))
SUMMARY_MINUTE = int(os.getenv('SUMMARY_MINUTE', '0'))

# Timezone
TIMEZONE_STR = os.getenv('TIMEZONE', 'Europe/Moscow')
try:
    TIMEZONE = pytz.timezone(TIMEZONE_STR)
except pytz.exceptions.UnknownTimeZoneError:
    print(f"Warning: Unknown timezone '{TIMEZONE_STR}', using UTC")
    TIMEZONE = pytz.UTC

# Database
DATABASE_PATH = 'chat_messages.db'
