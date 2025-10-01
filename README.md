# Pokémon Center Restock Notification Bot

A Discord bot that monitors the Pokémon Center website for restocked or newly added products in specific categories and sends real-time notifications to a Discord channel.

## Features

- **Category Filtering**: Monitors specific product categories:
  - Trading Card Game (TCG) products
  - Pokémon Pins
  - Plush items
- **Real-Time Alerts**: Sends Discord notifications when products are restocked or newly added
- **Status Checking**: Command to check the current monitoring status

## Setup Instructions

### Prerequisites

- Python 3.8 or higher
- Discord Bot Token (from [Discord Developer Portal](https://discord.com/developers/applications))
- Discord Server with appropriate permissions

### Installation

1. Clone or download this repository

2. Install required dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root directory with the following content:
   ```
   # Discord Bot Configuration
   DISCORD_TOKEN=your_discord_bot_token_here
   NOTIFICATION_CHANNEL_ID=your_discord_channel_id_here
   
   # Monitoring Settings
   CHECK_INTERVAL=300  # Check every 5 minutes (in seconds)
   ```

4. Replace the placeholder values in the `.env` file with your actual Discord bot token and channel ID

### Discord Bot Setup

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application and set up a bot
3. Enable the following Privileged Gateway Intents:
   - Message Content Intent
4. Generate a bot token and add it to your `.env` file
5. Invite the bot to your server using the OAuth2 URL Generator with the following permissions:
   - Send Messages
   - Embed Links
   - Read Message History

## Usage

### Starting the Bot

Run the bot with the following command:
```
python bot.py
```

### Commands

- `!status` - Check the current status of the restock monitoring

## Notification Format

The bot sends notifications in an embedded format that includes:
- Product name with link to the product page
- SKU and price information
- Quick task links
- Product image thumbnail

## Customization

You can customize the bot by modifying the following files:
- `config.py` - Change monitoring intervals, URLs, or add more categories
- `notification.py` - Modify the notification embed format
- `scraper.py` - Adjust the web scraping logic if the website structure changes

## Troubleshooting

- If the bot fails to detect products, check if the Pokémon Center website structure has changed
- Ensure your bot has proper permissions in the Discord channel
- Check the `bot.log` file for detailed error information