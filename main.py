# main.py (Versi Final yang Sudah Dikoreksi untuk TypeError dan AttributeError)
import logging
import asyncio
import threading
from flask import Flask
from dotenv import load_dotenv

from bot_logic import get_bot_application, load_crypto_list

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

load_dotenv()

flask_app = Flask(__name__)


@flask_app.route('/')
def index():
    return "Keep-alive server for the bot is running."


def run_flask():
    flask_app.run(host='0.0.0.0', port=8080)


async def main():
    logger.info("Membangun aplikasi bot...")
    application = get_bot_application()

    logger.info("Memulai pemuatan daftar koin secara manual...")
    await load_crypto_list()

    try:
        logger.info("Menghapus webhook yang mungkin ada...")
        await application.bot.delete_webhook(drop_pending_updates=True)
        await application.initialize()

        # PERBAIKAN #1: Menghapus argumen timeout dari start_polling
        logger.info("Memulai polling...")
        await application.updater.start_polling()

        await application.start()
        logger.info("Bot sekarang benar-benar siap dan berjalan!")
        while True:
            await asyncio.sleep(3600)

    except (KeyboardInterrupt, SystemExit):
        logger.info("Shutdown signal received...")
    finally:
        # PERBAIKAN #2: Menggunakan atribut _running yang benar
        if application.updater and application.updater._running:
            await application.updater.stop()
        if application._running:
            await application.stop()
        await application.shutdown()
        logger.info("Bot shutdown process complete.")


if __name__ == "__main__":
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()
    logger.info("Keep-alive Flask server has started.")
    asyncio.run(main())
