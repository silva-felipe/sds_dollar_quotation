import os
import requests
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    filters,
)

load_dotenv()

# Global dictionary to hold user targets (you can later replace this with a DB or file)
user_targets = {}

# Function to check quotation
async def check_quotation_job(context: ContextTypes.DEFAULT_TYPE): # Changed to async def and takes context
    now = datetime.now()

    if now.day < 15 or now.weekday() >= 5 or now.hour < 10 or now.hour >= 17:
        return

    awsomeapi_key = os.getenv('aws_access_key_id')
    reqUrl = "https://economia.awesomeapi.com.br/USD-BRL/5"
    headersList = {"x-api-key": awsomeapi_key}

    try:
        response = requests.get(reqUrl, headers=headersList).json()
        average = sum([float(item['ask']) for item in response]) / len(response)

        # Note: A copy is made to avoid issues if the dict is modified elsewhere
        for user_id, target_rate in user_targets.copy().items():
            if average >= target_rate:
                # This is the crucial change: add 'await'
                await context.bot.send_message(
                    chat_id=user_id,
                    text=f"🎯 Your target USD-BRL rate of {target_rate:.2f} has been reached! Current rate: {average:.2f}"
                )
                del user_targets[user_id]
    except Exception as e:
        print(f"Error checking quotation: {e}")

# Command Handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hello! I am the SDS Cotação Bot. Use /quotation to get the latest USD to BRL exchange rate.\n"
        "Use /target_quotation <value> to set your goal."
    )

async def quotation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    awsomeapi_key = os.getenv('aws_access_key_id')
    reqUrl = "https://economia.awesomeapi.com.br/USD-BRL/5"
    headersList = {"x-api-key": awsomeapi_key}

    response = requests.get(reqUrl, headers=headersList).json()
    average = sum([float(item['ask']) for item in response]) / len(response)

    await update.message.reply_text(f"Current USD to BRL rate: {average:.2f}")

async def target_quotation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if context.args:
        try:
            target_rate = float(context.args[0])
            user_targets[update.effective_chat.id] = target_rate
            await update.message.reply_text(f"✅ Target rate set to: {target_rate:.2f}")
        except ValueError:
            await update.message.reply_text("❌ Please provide a valid number. Example: /target_quotation 5.20")
    else:
        await update.message.reply_text("Please provide a target rate. Example: /target_quotation 5.20")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Use /start to begin, /quotation for latest exchange rate, or /target_quotation <value> to set your goal."
    )

# Main App
def main() -> None:
    token = os.getenv('telegram_sds_bot_token')
    if not token:
        raise ValueError("Telegram bot token not found in environment variables.")

    application = Application.builder().token(token).build()

    # Get the job queue
    job_queue = application.job_queue

    # Schedule the job using the built-in queue
    # The first parameter is the async callback function
    # The second is the interval in seconds
    job_queue.run_repeating(check_quotation_job, interval=120) # 120 seconds = 2 minutes

    # Register command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("quotation", quotation))
    application.add_handler(CommandHandler("target_quotation", target_quotation))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, help_command))

    application.run_polling()

if __name__ == "__main__":
    main()