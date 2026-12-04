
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

# =====================================
# BOT CONFIGURATION
# =====================================

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
DB_PATH = os.environ.get("DB_PATH", "subscribers.db")

INTERVAL_SECONDS = 3 * 60 * 60

BASE_DIR = Path(__file__).resolve().parent

# =====================================
# IMAGE FILES
# Images are in the GitHub root folder
# =====================================

WELCOME_IMAGE = BASE_DIR / "reminder_1.webp"

REMINDER_IMAGES = [
    BASE_DIR / "reminder_2.webp",
    BASE_DIR / "reminder_3.webp",
    BASE_DIR / "reminder_4.webp",
]

# =====================================
# BUTTON LINKS
# =====================================

WEBSITE_URL = (
    "https://portal.tmgm.com/register"
    "?node=NDE4NDU2&language=en"
)

CHANNEL_URL = "https://t.me/SDHDZH"

DM_URL = "https://t.me/xuan2814?utm_source=chatgpt.com"

# =====================================
# EXACT WELCOME MESSAGE
# =====================================

WELCOME_TEXT = (
    "This channel changed my financial story! It helped me pay my debts, "
    "and you can join us to learn Forex and Gold trading and work towards "
    "improving your financial situation.\n\n"
    "🔥 Welcome to our Forex & Gold Trading Community!"
)

# =====================================
# REMINDER MESSAGE
# EXACTLY THE SAME AS WELCOME
# =====================================

REMINDER_TEXT = WELCOME_TEXT

# =====================================
# LOGGING
# =====================================

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

# =====================================
# DATABASE
# =====================================

def db_connect():

    db_file = Path(DB_PATH)

    db_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    return sqlite3.connect(DB_PATH)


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


def initialize_database():

    with closing(db_connect()) as conn:

        with conn:

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS subscribers (
                    chat_id INTEGER PRIMARY KEY,
                    added_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

# =====================================
# TELEGRAM BUTTONS
# =====================================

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

# =====================================
# SEND IMAGE + MESSAGE + BUTTONS
# =====================================

async def send_photo_or_text(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    image_path: Path,
    caption: str
):

    if not image_path.is_file():

        logger.error(
            "IMAGE NOT FOUND: %s",
            image_path
        )

        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    with image_path.open("rb") as photo:

        await context.bot.send_photo(
            chat_id=chat_id,
            photo=photo,
            caption=caption,
            reply_markup=keyboard()
        )

# =====================================
# START COMMAND
# SEND WELCOME IMAGE AND MESSAGE
# =====================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    chat_id = update.effective_chat.id

    add_subscriber(chat_id)

    try:

        await send_photo_or_text(
            context,
            chat_id,
            WELCOME_IMAGE,
            WELCOME_TEXT
        )

        logger.info(
            "Welcome image and message sent to %s",
            chat_id
        )

    except Exception:

        logger.exception(
            "Failed to send welcome image to %s",
            chat_id
        )

        await update.effective_message.reply_text(
            "The welcome image could not be loaded. "
            "Please try again later."
        )

# =====================================
# STOP COMMAND
# =====================================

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

# =====================================
# HELP COMMAND
# =====================================

async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.effective_message.reply_text(
        "Welcome to our Forex & Gold Trading Community!\n\n"
        "Use /start to receive community messages.\n"
        "Use /stop to unsubscribe."
    )

# =====================================
# AUTOMATIC REMINDERS EVERY 3 HOURS
# =====================================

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

            logger.info(
                "Reminder sent successfully to %s",
                chat_id
            )

        except Forbidden:

            logger.warning(
                "User %s blocked the bot. Removing subscriber.",
                chat_id
            )

            remove_subscriber(chat_id)

        except Exception:

            logger.exception(
                "Could not send reminder to %s",
                chat_id
            )

# =====================================
# SCHEDULE REMINDERS
# =====================================

async def post_init(application: Application):

    # Check that all image files exist
    required_images = [
        WELCOME_IMAGE,
        *REMINDER_IMAGES
    ]

    for image_path in required_images:

        if not image_path.is_file():

            logger.error(
                "Missing image file: %s",
                image_path
            )

        else:

            logger.info(
                "Image found: %s",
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

# =====================================
# RUN BOT
# =====================================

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

    logger.info(
        "Forex & Gold Reminder Bot is starting..."
    )

    application.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
