
import logging
import os
import sqlite3
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

# ==============================
# BOT CONFIGURATION
# ==============================

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
DB_PATH = os.environ.get("DB_PATH", "subscribers.db")

INTERVAL_SECONDS = 3 * 60 * 60

BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "images"

# ==============================
# BUTTON LINKS
# ==============================

WEBSITE_URL = (
    "https://portal.tmgm.com/register"
    "?node=NDE4NDU2&language=en"
)

CHANNEL_URL = "https://t.me/SDHDZH"

DM_URL = "https://t.me/xuan2814?utm_source=chatgpt.com"

# ==============================
# MESSAGES
# ==============================

WELCOME_TEXT = (
    "🔥 Welcome to our Forex & Gold Trading Community!\n\n"
    "Explore Forex and Gold market education, community "
    "updates, and trading resources. Use the buttons below "
    "to visit the website, join the channel, or contact the team.\n\n"
    "⚠️ Trading involves significant risk and may not be "
    "suitable for everyone. You can lose some or all of your "
    "invested capital. No profit or result is guaranteed. "
    "Any registration or deposit bonus is subject to the "
    "provider's terms and eligibility."
)

REMINDER_TEXT = (
    "🔥 Forex & Gold Trading Community Update\n\n"
    "Visit the community for market education, updates, "
    "and resources. Tap a button below to continue.\n\n"
    "⚠️ Trading involves significant risk. Results vary, "
    "losses are possible, and no profit is guaranteed. "
    "Check all provider terms before registering or depositing."
)

# ==============================
# IMAGES
# ==============================

WELCOME_IMAGE = IMAGE_DIR / "welcome.webp"

REMINDER_IMAGES = [
    IMAGE_DIR / "reminder_1.webp",
    IMAGE_DIR / "reminder_2.webp",
    IMAGE_DIR / "reminder_3.webp",
]

# ==============================
# LOGGING
# ==============================

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger("forex-reminder-bot")


# ==============================
# DATABASE
# ==============================

def db_connect():
    conn = sqlite3.connect(DB_PATH)

    conn.execute(
        "CREATE TABLE IF NOT EXISTS subscribers ("
        "chat_id INTEGER PRIMARY KEY, "
        "added_at TEXT DEFAULT CURRENT_TIMESTAMP)"
    )

    conn.commit()
    return conn


def add_subscriber(chat_id: int):
    with db_connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO subscribers(chat_id) VALUES (?)",
            (chat_id,),
        )


def remove_subscriber(chat_id: int):
    with db_connect() as conn:
        conn.execute(
            "DELETE FROM subscribers WHERE chat_id = ?",
            (chat_id,),
        )


def get_subscribers():
    with db_connect() as conn:
        return [
            row[0]
            for row in conn.execute(
                "SELECT chat_id FROM subscribers"
            ).fetchall()
        ]


# ==============================
# INLINE BUTTONS
# ==============================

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
        ],
    ])


# ==============================
# SEND IMAGE + MESSAGE
# ==============================

async def send_photo_or_text(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    image_path: Path,
    caption: str,
):

    if image_path.is_file():

        with image_path.open("rb") as photo:

            await context.bot.send_photo(
                chat_id=chat_id,
                photo=photo,
                caption=caption,
                reply_markup=keyboard(),
            )

    else:

        await context.bot.send_message(
            chat_id=chat_id,
            text=caption,
            reply_markup=keyboard(),
        )


# ==============================
# START COMMAND
# ==============================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    chat_id = update.effective_chat.id

    add_subscriber(chat_id)

    await send_photo_or_text(
        context,
        chat_id,
        WELCOME_IMAGE,
        WELCOME_TEXT,
    )

    await update.message.reply_text(
        "You're subscribed to community reminders every "
        "3 hours. Send /stop at any time to stop them."
    )


# ==============================
# STOP COMMAND
# ==============================

async def stop(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    chat_id = update.effective_chat.id

    remove_subscriber(chat_id)

    await update.message.reply_text(
        "You have been unsubscribed and will no longer "
        "receive scheduled reminders. Send /start if "
        "you want to subscribe again."
    )


# ==============================
# HELP COMMAND
# ==============================

async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    await update.message.reply_text(
        "Use /start to subscribe to reminders. "
        "Use /stop to unsubscribe. "
        "Reminders are sent every 3 hours while subscribed."
    )


# ==============================
# EVERY 3 HOURS REMINDER
# ==============================

async def scheduled_broadcast(
    context: ContextTypes.DEFAULT_TYPE,
):

    app_data = context.application.bot_data

    image_index = app_data.get("image_index", 0)

    image_path = REMINDER_IMAGES[
        image_index % len(REMINDER_IMAGES)
    ]

    app_data["image_index"] = (
        image_index + 1
    ) % len(REMINDER_IMAGES)

    for chat_id in get_subscribers():

        try:

            await send_photo_or_text(
                context,
                chat_id,
                image_path,
                REMINDER_TEXT,
            )

        except Exception as exc:

            logger.warning(
                "Could not send reminder to %s: %s",
                chat_id,
                exc,
            )

            remove_subscriber(chat_id)


# ==============================
# SCHEDULE REMINDERS
# ==============================

async def post_init(application: Application):

    application.job_queue.run_repeating(
        scheduled_broadcast,
        interval=INTERVAL_SECONDS,
        first=INTERVAL_SECONDS,
        name="three_hour_reminders",
    )

    logger.info(
        "Reminder job scheduled every 3 hours"
    )


# ==============================
# RUN BOT
# ==============================

def main():

    if not BOT_TOKEN:
        raise RuntimeError(
            "BOT_TOKEN environment variable is missing"
        )

    with db_connect():
        pass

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

    logger.info("Bot is starting")

    application.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
