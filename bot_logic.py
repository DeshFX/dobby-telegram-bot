# bot_logic.py (Versi Final Sebenarnya)
import os
import logging
import asyncio
import re
import aiohttp
import io
import time
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from telegram.constants import ParseMode

logger = logging.getLogger(__name__)

# Variabel Global
CRYPTO_MAP = {}
PRICE_CACHE = {}  # Cache untuk menyimpan harga
PRICE_CACHE_DURATION_SECONDS = 60  # Harga di cache akan valid selama 60 detik


# --- FUNGSI-FUNGSI API ---
async def fetch_coin_page(session: aiohttp.ClientSession,
                          page_num: int) -> list:
    url = f"https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page={page_num}"
    try:
        timeout = aiohttp.ClientTimeout(total=20)
        async with session.get(url, timeout=timeout) as response:
            if response.status == 429:
                logger.warning("Rate limit terdeteksi. Menunggu 60 detik...")
                await asyncio.sleep(60)
                return await fetch_coin_page(session, page_num)
            response.raise_for_status()
            return await response.json()
    except asyncio.TimeoutError:
        logger.error(f"Timeout saat mencoba mengambil halaman {page_num}.")
        return []
    except Exception as e:
        logger.error(f"Gagal mengambil halaman koin {page_num}: {e}")
        return []


async def load_crypto_list():
    global CRYPTO_MAP
    logger.info("Memuat daftar koin...")
    all_results = []
    async with aiohttp.ClientSession() as session:
        for i in range(1, 5):
            page_data = await fetch_coin_page(session, i)
            if page_data:
                all_results.extend(page_data)
                await asyncio.sleep(1.2)
            else:
                logger.warning(
                    f"Tidak dapat memuat halaman {i}, berhenti lebih awal.")
                break

    temp_map = {}
    for coin in all_results:
        if isinstance(coin, dict) and 'symbol' in coin and 'id' in coin:
            temp_map[coin['symbol']] = coin['id']

    CRYPTO_MAP = temp_map
    if CRYPTO_MAP:
        logger.info(f"Berhasil memuat {len(CRYPTO_MAP)} koin. Bot siap.")
    else:
        logger.error(
            "GAGAL memuat daftar koin dari CoinGecko. Bot tidak akan berfungsi."
        )


async def get_crypto_price(session: aiohttp.ClientSession,
                           crypto_id: str) -> float | None:
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={crypto_id}&vs_currencies=usd"
    try:
        async with session.get(url) as response:
            response.raise_for_status()
            data = await response.json()
            return data.get(crypto_id, {}).get('usd')
    except Exception as e:
        logger.error(f"Gagal mengambil harga untuk {crypto_id}: {e}")
        return None


async def get_ai_prediction(session: aiohttp.ClientSession, crypto_name: str,
                            price: float, total_value: float) -> str:
    FIREWORKS_API_KEY = os.environ.get('FIREWORKS_API_KEY')
    if not FIREWORKS_API_KEY:
        return "AI prediction is disabled."

    headers = {
        "Authorization": f"Bearer {FIREWORKS_API_KEY}",
        "Content-Type": "application/json"
    }
    prompt = f"The current price of {crypto_name.upper()} is ${price:,.2f}. A user is checking their holding, worth ${total_value:,.2f}. Give a short, creative, 'unhinged' price prediction in English. Be funny. One or two sentences."

    model_list = [
        "accounts/sentientfoundation/models/dobby-unhinged-llama-3-3-70b-new",
        "accounts/fireworks/models/mixtral-8x7b-instruct"
    ]

    for model_name in model_list:
        payload = {
            "model": model_name,
            "messages": [{
                "role": "user",
                "content": prompt
            }],
            "max_tokens": 100,
            "temperature": 1.2
        }
        try:
            async with session.post(
                    "https://api.fireworks.ai/inference/v1/chat/completions",
                    headers=headers,
                    json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    return data['choices'][0]['message']['content'].strip()
                elif response.status == 404:
                    logger.warning(
                        f"Model {model_name} tidak ditemukan (404). Mencoba model berikutnya..."
                    )
                    continue
                response.raise_for_status()
        except Exception as e:
            logger.error(
                f"Gagal mengambil prediksi dari model {model_name}: {e}")
            if model_name == model_list[-1]:
                return "The AI is thinking too hard... all models failed."

    return "The AI is thinking too hard... couldn't get a response."


async def get_chart_data(session: aiohttp.ClientSession,
                         crypto_id: str) -> tuple[list | None, list | None]:
    url = f"https://api.coingecko.com/api/v3/coins/{crypto_id}/market_chart?vs_currency=usd&days=7"
    try:
        async with session.get(url) as response:
            response.raise_for_status()
            data = await response.json()
            prices = data.get('prices')
            if not prices:
                return None, None
            timestamps = [
                datetime.datetime.fromtimestamp(p[0] / 1000) for p in prices
            ]
            values = [p[1] for p in prices]
            return timestamps, values
    except Exception as e:
        logger.error(f"Gagal mengambil data chart untuk {crypto_id}: {e}")
        return None, None


def create_chart(timestamps: list, prices: list, crypto_id: str,
                 symbol: str) -> io.BytesIO:
    plt.style.use('dark_background')
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(timestamps, prices, color='cyan', linewidth=2)
    ax.set_title(
        f"{crypto_id.capitalize()} ({symbol.upper()}) Price - Last 7 Days",
        fontsize=16,
        color='white')
    ax.set_ylabel("Price (USD)", fontsize=12, color='white')
    ax.grid(True, which='both', linestyle='--', linewidth=0.5, color='gray')
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.2f}'))
    plt.xticks(rotation=30, ha='right', color='white')
    plt.yticks(color='white')
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png', transparent=True)
    buf.seek(0)
    plt.close(fig)
    return buf


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hi! I am the Crypto Price Bot.\n\n"
        "Just type an amount and a crypto symbol (e.g., `0.5 btc`).")


async def handle_crypto_message(update: Update,
                                context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    match = re.match(r'^(\d+\.?\d*)\s+([a-zA-Z\-]+)$',
                     update.message.text.lower().strip())
    if not match:
        return

    amount = float(match.group(1))
    symbol = match.group(2)

    if not CRYPTO_MAP:
        await update.message.reply_text(
            "The bot is still starting up. Please wait a moment...")
        return

    crypto_id = CRYPTO_MAP.get(symbol)
    if not crypto_id:
        await update.message.reply_text(
            f"Sorry, I don't recognize the symbol '{symbol.upper()}'.")
        return

    price = None
    current_time = time.time()

    if crypto_id in PRICE_CACHE and (current_time -
                                     PRICE_CACHE[crypto_id]['timestamp']
                                     < PRICE_CACHE_DURATION_SECONDS):
        price = PRICE_CACHE[crypto_id]['price']
        logger.info(f"Mengambil harga untuk {crypto_id} dari CACHE.")
    else:
        logger.info(
            f"Cache untuk {crypto_id} tidak ada atau kadaluwarsa. Mengambil dari API..."
        )
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(
                total=20)) as session:
            price = await get_crypto_price(session, crypto_id)
            if price is not None:
                PRICE_CACHE[crypto_id] = {
                    'price': price,
                    'timestamp': current_time
                }

    if price is not None:
        total_value = amount * price

        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(
                total=30)) as session:
            prediction = await get_ai_prediction(session, crypto_id, price,
                                                 total_value)

        response_text = (f"*{amount} {symbol.upper()}* is currently worth:\n\n"
                         f"💵 `${total_value:,.2f} USD`\n\n"
                         f"🔮 **AI Prediction:**\n_{prediction}_")
        keyboard = [[
            InlineKeyboardButton("📊 Show 7-Day Chart 📊",
                                 callback_data=f"chart_{crypto_id}_{symbol}")
        ]]
        await update.message.reply_text(
            response_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(
            f"Sorry, I couldn't fetch the price for {symbol.upper()}.")


async def chart_button_handler(update: Update,
                               context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("Generating your chart, please wait...")

    try:
        _, crypto_id, symbol = query.data.split('_')
    except (ValueError, IndexError):
        await query.edit_message_text("Error: Invalid chart request.")
        return

    await query.edit_message_text(
        text=f"Rendering chart for *{symbol.upper()}*...",
        parse_mode=ParseMode.MARKDOWN)

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(
            total=30)) as session:
        timestamps, prices = await get_chart_data(session, crypto_id)

    if timestamps and prices:
        chart_buffer = await asyncio.to_thread(create_chart, timestamps,
                                               prices, crypto_id, symbol)
        await query.delete_message()
        await context.bot.send_photo(
            chat_id=query.message.chat_id,
            photo=chart_buffer,
            caption=f"Here is the 7-day price chart for {symbol.upper()}.")
    else:
        await query.edit_message_text(
            text=f"Sorry, couldn't get historical data to create a chart.")


# --- INI ADALAH VERSI YANG BENAR DAN SEDERHANA ---
def get_bot_application() -> Application:
    """Membangun aplikasi bot TANPA pengaturan timeout yang salah."""
    TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN is not set!")

    # Kembali ke versi sederhana yang sudah terbukti berjalan
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_crypto_message))
    application.add_handler(CallbackQueryHandler(chart_button_handler))

    return application
