import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

logging.basicConfig(level=logging.INFO)

WELCOME = (
    "Welcome to forex_BOT! 👋\n\n"
    "Learn forex, business & money basics the simple way.\n"
    "📈 Forex basics\n"
    "💡 Business concepts\n"
    "💰 Financial literacy\n\n"
    "Type /help to explore.\n\n"
    "⚠️ Educational content only — no financial advice or signals."
)

HELP = (
    "📚 *forex_BOT Menu*\n\n"
    "/start – Welcome message\n"
    "/help – Show this menu\n"
    "/forex – Currency market basics\n"
    "/business – Business concepts\n"
    "/literacy – Financial literacy tips\n\n"
    "⚠️ Educational content only — no financial advice or signals."
)

FOREX = (
    "📈 *Forex Basics*\n\n"
    "Forex is the market where currencies are traded.\n"
    "• Prices move based on supply & demand\n"
    "• Currencies are quoted in pairs (e.g. EUR/USD)\n"
    "• Always learn risk management first\n\n"
    "⚠️ Educational content only."
)

BUSINESS = (
    "💡 *Business Concepts*\n\n"
    "• Start small, validate ideas early\n"
    "• Track income vs expenses\n"
    "• Reinvest profits into growth\n\n"
    "⚠️ Educational content only."
)

LITERACY = (
    "💰 *Financial Literacy*\n\n"
    "• Save before you spend\n"
    "• Avoid debt for non-essentials\n"
    "• Build an emergency fund\n"
    "• Understand risk before investing\n\n"
    "⚠️ Educational content only."
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME)

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP, parse_mode="Markdown")

async def forex(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(FOREX, parse_mode="Markdown")

async def business(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(BUSINESS, parse_mode="Markdown")

async def literacy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(LITERACY, parse_mode="Markdown")

def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise ValueError("BOT_TOKEN environment variable not set")
    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("forex", forex))
    app.add_handler(CommandHandler("business", business))
    app.add_handler(CommandHandler("literacy", literacy))
    logging.info("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()
