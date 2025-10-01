import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Discord Bot Configuration
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
NOTIFICATION_CHANNEL_ID = int(os.getenv('NOTIFICATION_CHANNEL_ID', 0))

# Pokemon Center URLs
POKEMON_CENTER_BASE_URL = "https://www.pokemoncenter.com"
CATEGORY_URLS = {
    "TCG": "https://www.pokemoncenter.com/category/trading-card-game",
    "Pins": "https://www.pokemoncenter.com/pokemon-pins",
    "Plush": "https://www.pokemoncenter.com/category/plush"
}

# Monitoring Settings
CHECK_INTERVAL = int(os.getenv('CHECK_INTERVAL', 300))  # Default: check every 5 minutes

# User Agent for web requests
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"