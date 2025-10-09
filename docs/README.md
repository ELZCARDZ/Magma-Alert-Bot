# Magma Alert Bot Documentation

## Overview

Magma Alert Bot is a Discord bot that monitors the Pokémon Center website for restocked or newly added products in specific categories and sends real-time notifications to a Discord channel. The bot is designed to be deployed on Railway with a Flask server wrapper.

## Table of Contents

1. [Features](#features)
2. [Architecture](#architecture)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Deployment](#deployment)
6. [API Endpoints](#api-endpoints)
7. [Commands](#commands)
8. [Troubleshooting](#troubleshooting)

## Features

- **Category Filtering**: Monitors specific product categories:
  - Trading Card Game (TCG) products
  - Pokémon Pins
  - Plush items
- **Real-Time Alerts**: Sends Discord notifications when products are restocked or newly added
- **Status Checking**: Command to check the current monitoring status
- **Web Server**: Flask server for health checks and deployment monitoring
- **Automatic Restart**: Configured to restart on failure when deployed

## Architecture

The project consists of two main components:

1. **Discord Bot (`magma_signal.py`)**: Core functionality that monitors the Pokémon Center website and sends notifications to Discord.
2. **Flask Server (`app.py`)**: Web server wrapper that runs the bot in a separate thread and provides health check endpoints.

### System Diagram

```
┌─────────────────────────┐
│     Railway Platform    │
└───────────┬─────────────┘
            │
            ▼
┌─────────────────────────┐
│    Flask Web Server     │
│      (app.py)           │
└───────────┬─────────────┘
            │
            │ Spawns Thread
            ▼
┌─────────────────────────┐     ┌─────────────────────────┐
│    Discord Bot          │     │                         │
│   (magma_signal.py)     │◄────►    Pokémon Center       │
└───────────┬─────────────┘     │       Website           │
            │                   └─────────────────────────┘
            ▼
┌─────────────────────────┐
│    Discord Server       │
└─────────────────────────┘
```

## Installation

### Prerequisites

- Python 3.8 or higher
- Discord Bot Token (from [Discord Developer Portal](https://discord.com/developers/applications))
- Discord Server with appropriate permissions

### Local Setup

1. Clone the repository:
   ```
   git clone https://github.com/YOURUSERNAME/Magma-Alert-Bot.git
   cd Magma-Alert-Bot
   ```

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

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DISCORD_TOKEN` | Your Discord bot token | Required |
| `NOTIFICATION_CHANNEL_ID` | Discord channel ID for notifications | Required |
| `CHECK_INTERVAL` | Interval between checks in seconds | 60 |
| `PORT` | Port for the Flask web server | 8080 |

### Discord Bot Setup

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application and set up a bot
3. Enable the following Privileged Gateway Intents:
   - Message Content Intent
4. Generate a bot token and add it to your `.env` file
5. Invite the bot to your server using the OAuth2 URL Generator with the appropriate permissions

## Deployment

### Railway Deployment

1. Create a new project on [Railway](https://railway.app/)
2. Connect your GitHub repository
3. Add the required environment variables in the Railway dashboard:
   - `DISCORD_TOKEN`
   - `NOTIFICATION_CHANNEL_ID`
   - `CHECK_INTERVAL` (optional)
4. Deploy the application

The project includes the following files for Railway deployment:

- `Procfile`: Specifies the command to run the application (`web: gunicorn app:app`)
- `runtime.txt`: Specifies the Python version (`python-3.10.12`)
- `railway.json`: Configuration for Railway deployment:
  ```json
  {
    "$schema": "https://railway.app/railway.schema.json",
    "build": {
      "builder": "NIXPACKS"
    },
    "deploy": {
      "startCommand": "gunicorn app:app",
      "restartPolicyType": "ON_FAILURE",
      "restartPolicyMaxRetries": 10
    }
  }
  ```

## API Endpoints

The Flask server provides the following endpoints:

### GET /

Returns the status of the bot.

**Response:**
```json
{
  "status": "online",
  "message": "Magma Alert Bot is running",
  "version": "1.0.0"
}
```

### GET /health

Health check endpoint for monitoring.

**Response:**
```json
{
  "status": "healthy"
}
```

## Commands

The bot supports the following Discord commands:

| Command | Description |
|---------|-------------|
| `!status` | Check the current monitoring status |
| (Additional commands as implemented in the bot) |

## Troubleshooting

### Common Issues

1. **Bot not responding**: 
   - Check if the bot is online in your Discord server
   - Verify that the `DISCORD_TOKEN` is correct
   - Check the logs for any errors

2. **No notifications being sent**:
   - Verify that the `NOTIFICATION_CHANNEL_ID` is correct
   - Check if the bot has permission to send messages in the channel
   - Check the logs for any errors in the product monitoring process
   - Note that the bot now checks multiple pages and special release sections to improve detection

3. **Railway deployment issues**:
   - Ensure all required environment variables are set
   - Check the deployment logs in the Railway dashboard
   - Verify that the bot is running by accessing the `/health` endpoint

### Recent Improvements

The bot has been enhanced with the following improvements to address detection issues:

1. **Enhanced Product Detection**
   - Now scans multiple pages in each category to catch paginated products
   - Checks the special releases section for TCG products like limited edition boxes
   - Improved logging for special TCG box products to help with troubleshooting

2. **Test Coverage**
   - Added specific tests for special product detection
   - Test cases now verify the bot can detect products in special release sections

### Logs

Logs are stored in the `bot.log` file and also output to the console. When deployed on Railway, logs can be viewed in the Railway dashboard.