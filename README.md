dobby-telegram-bot
A Telegram bot that provides real-time cryptocurrency prices, creative AI-powered price predictions, and 7-day price charts.

Features
Get the current price of supported cryptocurrencies by typing an amount and symbol (e.g. 0.5 btc).
Fetches price data from CoinGecko API with caching to minimize rate limits.
Generates fun and quirky price predictions with AI models via the Fireworks AI API.
Shows interactive 7-day price charts as images inline in Telegram.
Keep-alive web server using Flask to maintain uptime on hosting platforms like Heroku.
Graceful startup, shutdown, and webhook management.
Handles API rate limits and errors smoothly.

Getting Started
Prerequisites
Python 3.10 or newer
Telegram Bot API token (TELEGRAM_BOT_TOKEN)
Fireworks AI API key (FIREWORKS_API_KEY) for AI predictions (optional)

Installation
Clone this repository:

   
   git clone https://github.com/DeshFX/dobby-telegram-bot.git
   cd dobby-telegram-bot
   


Create and activate a Python virtual environment:

   
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   


Install the required packages:

   
   pip install -r requirements.txt
   


Create a .env file in the project root containing your credentials:

   
   TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
   FIREWORKS_API_KEY=your_fireworks_ai_api_key_here
   


Running the Bot
Start the bot with:

python main.py


This starts the Telegram bot and a Flask keep-alive server on port 8080.

Usage
Send messages with an amount and a cryptocurrency symbol, for example:
1.2 eth
The bot replies with the current value in USD, an AI-generated price prediction, and an inline button to sh
ow a 7-day price chart.

Code Structure
main.py: Entry point. Starts the bot and the Flask server to keep the app alive.
bot_logic.py: Main bot logic, commands, API calls, caching, AI integration, and chart generation.

Notes
The bot loads top cryptocurrencies from CoinGecko at startup to support symbol-to-ID mapping.
Price data is cached for 60 seconds to avoid excessive API calls.
The AI predictions use multiple models with fallback to ensure a response.
Inline chart images are generated using matplotlib and sent as photos.

Improvements and Known Limitations
Currently no automated tests or detailed documentation.
API keys and sensitive data should be securely managed when deploying.
Limited error handling for external API failures.
The project can be modularized further for easier maintenance.

License
This project is open-source under the [MIT License](LICENSE).

---

If you want, I can help create a more detailed or formatted README, just let me know.
