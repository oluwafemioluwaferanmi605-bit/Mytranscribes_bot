import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from openai import OpenAI

# Enable logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Load API Keys from environment variables
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Initialize OpenAI Client
openai_client = OpenAI(api_key=OPENAI_API_KEY)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a welcome message when the command /start is issued."""
    await update.message.reply_text("Hi! Send or forward me any voice note, and I will transcribe it to text for you! 🎙️✨")

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Downloads the Telegram voice note and transcribes it via OpenAI Whisper."""
    # Send a placeholder message so the user knows the bot is working
    status_message = await update.message.reply_text("Downloading voice note... ⏳")
    
    try:
        # 1. Get the voice file file_id from Telegram
        voice = update.message.voice
        tg_file = await context.bot.get_file(voice.file_id)
        
        # 2. Define a local path to save it temporarily
        local_filename = f"{voice.file_id}.ogg"
        await tg_file.download_to_drive(local_filename)
        
        await status_message.edit_text("Transcribing audio with Whisper AI... 🤖")
        
        # 3. Open the file and send it to OpenAI Whisper
        with open(local_filename, "rb") as audio_file:
            transcription = openai_client.audio.transcriptions.create(
                model="whisper-1", 
                file=audio_file
            )
        
        # 4. Return the text to the user
        transcribed_text = transcription.text
        if transcribed_text.strip():
            await update.message.reply_text(f"📝 **Transcription:**\n\n{transcribed_text}")
        else:
            await update.message.reply_text("Could not detect any speech in that voice note! 🤔")
            
        # Clean up the placeholder status message
        await status_message.delete()

    except Exception as e:
        logger.error(f"Error during processing: {e}")
        await status_message.edit_text("Oops! Something went wrong while processing your audio. ❌")
        
    finally:
        # 5. Clean up the downloaded local file
        if os.path.exists(local_filename):
            os.remove(local_filename)

def main() -> None:
    """Start the bot using Polling (ideal for Render background workers)."""
    application = Application.builder().token(TELEGRAM_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.VOICE, handle_voice))

    # Start the Bot
    logger.info("Bot started. Listening for messages...")
    application.run_polling()

if __name__ == '__main__':
    main()
