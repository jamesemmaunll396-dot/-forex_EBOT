
import logging
import os
import sqlite3
from pathlib import Path
from contextlib import closing

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import Forbidden
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

# ==========================================
# BOT CONFIGURATION
# ==========================================

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
DB_PATH = os.environ.get("DB_PATH", "subscribers.db")

INTERVAL_SECONDS = 3 * 60 * 60

BASE_DIR = Path(__file__).resolve().parent

# ==========================================
# IMAGE FILES
# Supports both single-dot and double-dot names
# ==========================================

def find_image(number):

    possible_names = [
        f"reminder_{number}.webp",
        f"reminder_{number}..webp",
    ]

    for filename in possible_names:

        image_path = BASE_DIR / filename

        if image_path.is_file():
            return image_path

    return BASE_DIR / possible_names[0]


WELCOME_IMAGE = find_image(1)

REMINDER_IMAGES = [
    find_image(2),
    find_image(3),
    find_image(4),
]

# ==========================================
# BUTTON LINKS
# ==========================================

WEBSITE_URL = (
    "https://portal.tmgm.com/register"
    "?node=NDE4NDU2&language=en"
)

CHANNEL_URL = "https://t.me/SDHDZH"

DM_URL = "https://t.me/xuan2814?utm_source=chatgpt.com"

# ==========================================
# EXACT MESSAGE REQUESTED
# ==========================================

WELCOME_TEXT = (
    "This channel changed my financial story! "
    "It helped me pay my debts, and you can join us "
    "to learn Forex and Gold trading and work towards "
    "improving your financial situation.\n\n"
    "🔥 Welcome to our Forex & Gold Trading Community!"
)

# Same exact message for every reminder
REMINDER_TEXT = WELCOME_TEXT

# ==========================================
# LOGGING
# ==========================================

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger("forex-reminder-bot")

# ==========================================
# DATABASE
# ==========================================

def db_connect():

    db_file = Path(DB_PATH)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    return sqlite3.connect(DB_PATH)


def initialize_database():

    with closing(db_connect()) as conn:

        with conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS subscribers (
                    chat_id INTEGER PRIMARY KEY,
                    added_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)


def add_subscriber(chat_id):

    with closing(db_connect()) as conn:

        with conn:

            conn.execute(
                """
                INSERT OR IGNORE INTO subscribers(chat_id)
                VALUES (?)
                """,
                (chat_id,)
            )


def remove_subscriber(chat_id):

    with closing(db_connect()) as conn:

        with conn:

            conn.execute(
                "DELETE FROM subscribers WHERE chat_id = ?",
                (chat_id,)
            )


def get_subscribers():

    with closing(db_connect()) as conn:

        rows = conn.execute(
            "SELECT chat_id FROM subscribers"
        ).fetchall()

        return [row[0] for row in rows]


# ==========================================
# TELEGRAM BUTTONS
# ==========================================

def keyboard():

    return InlineKeyboardMarkup([

        [
            InlineKeyboardButton(
                "🌐 WEBSITE",
                url=WEBSITE_URL
            )
        ],

        [
            InlineKeyboardButton(
                "📢 JOIN CHANNEL",
                url=CHANNEL_URL
            )
        ],

        [
            InlineKeyboardButton(
                "💬 DM NOW",
                url=DM_URL
            )
        ]

    ])


# ==========================================
# SEND IMAGE + EXACT MESSAGE + BUTTONS
# ==========================================

async def send_photo_or_text(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    image_path: Path,
    caption: str
):

    if image_path.is_file():

        try:

            with image_path.open("rb") as photo:

                await context.bot.send_photo(
                    chat_id=chat_id,
                    photo=photo,
                    caption=caption,
                    reply_markup=keyboard()
                )

            logger.info(
                "Image and message sent to %s",
                chat_id
            )

            return

        except Exception:

            logger.exception(
                "Could not send image: %s",
                image_path
            )

    else:

        logger.error(
            "IMAGE FILE NOT FOUND: %s",
            image_path
        )

    # Fallback: send the exact message and buttons
    # even if the image is missing or cannot be sent.

    await context.bot.send_message(
        chat_id=chat_id,
        text=caption,
        reply_markup=keyboard()
    )


# ==========================================
# START COMMAND
# ==========================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    chat_id = update.effective_chat.id

    add_subscriber(chat_id)

    await send_photo_or_text(
        context,
        chat_id,
        WELCOME_IMAGE,
        WELCOME_TEXT
    )

    logger.info(
        "Welcome message processed for %s",
        chat_id
    )


# ==========================================
# STOP COMMAND
# ==========================================

async def stop(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    chat_id = update.effective_chat.id

    remove_subscriber(chat_id)

    await update.effective_message.reply_text(
        "You have successfully unsubscribed. "
        "You will no longer receive scheduled reminders.\n\n"
        "Send /start to subscribe again."
    )


# ==========================================
# HELP COMMAND
# ==========================================

async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.effective_message.reply_text(
        "Welcome to our Forex & Gold Trading Community!\n\n"
        "Use /start to receive community messages.\n"
        "Use /stop to unsubscribe."
    )


# ==========================================
# AUTOMATIC REMINDERS EVERY 3 HOURS
# ==========================================

async def scheduled_broadcast(
    context: ContextTypes.DEFAULT_TYPE
):

    app_data = context.application.bot_data

    image_index = app_data.get("image_index", 0)

    image_path = REMINDER_IMAGES[
        image_index % len(REMINDER_IMAGES)
    ]

    app_data["image_index"] = (
        image_index + 1
    ) % len(REMINDER_IMAGES)

    subscribers = get_subscribers()

    logger.info(
        "Sending reminders to %s subscribers",
        len(subscribers)
    )

    for chat_id in subscribers:

        try:

            await send_photo_or_text(
                context,
                chat_id,
                image_path,
                REMINDER_TEXT
            )

        except Forbidden:

            logger.warning(
                "User %s blocked the bot. Removing subscriber.",
                chat_id
            )

            remove_subscriber(chat_id)

        except Exception:

            logger.exception(
                "Reminder failed for user %s",
                chat_id
            )


# ==========================================
# SCHEDULE REMINDERS
# ==========================================

async def post_init(application: Application):

    logger.info("Checking image files...")

    required_images = [
        WELCOME_IMAGE,
        *REMINDER_IMAGES
    ]

    for image_path in required_images:

        if image_path.is_file():

            logger.info(
                "IMAGE FOUND: %s",
                image_path.name
            )

        else:

            logger.error(
                "IMAGE MISSING: %s",
                image_path.name
            )

    application.job_queue.run_repeating(
        scheduled_broadcast,
        interval=INTERVAL_SECONDS,
        first=INTERVAL_SECONDS,
        name="three_hour_reminders"
    )

    logger.info(
        "Automatic reminders scheduled every 3 hours."
    )


# ==========================================
# ERROR HANDLER
# ==========================================

async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE
):

    logger.exception(
        "Telegram bot encountered an error:",
        exc_info=context.error
    )


# ==========================================
# RUN BOT
# ==========================================

def main():

    if not BOT_TOKEN:

        raise RuntimeError(
            "BOT_TOKEN environment variable is missing!"
        )

    initialize_database()

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CommandHandler("stop", stop)
    )

    application.add_handler(
        CommandHandler("help", help_command)
    )

    application.add_error_handler(error_handler)

    logger.info(
        "Forex & Gold Reminder Bot is starting..."
    )

    application.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
