import os
import time
import logging
import datetime
import asyncio
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import discord
from discord import app_commands
from discord.ext import commands

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('magma_signal')

# Discord configuration
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
CHECK_INTERVAL = int(os.getenv('CHECK_INTERVAL', 60))  # Default to 60 seconds

# Initialize Discord bot
intents = discord.Intents.default()
intents.message_content = True
intents.presences = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Pokemon Center URLs
POKEMON_CENTER_BASE_URL = "https://www.pokemoncenter.com"
CATEGORY_URLS = {
    "TCG": f"{POKEMON_CENTER_BASE_URL}/category/trading-card-game",
    "Pins": f"{POKEMON_CENTER_BASE_URL}/category/pins",
    "Plush": f"{POKEMON_CENTER_BASE_URL}/category/plush"
}

# User Agent for web requests
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"

# Store for previously seen products
previous_products = {}

# Bot start time
start_time = datetime.datetime.now()

@bot.event
async def on_ready():
    """Called when the bot is ready"""
    logger.info(f"Logged in as {bot.user.name}")
    logger.info("Starting restock checker task...")
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        logger.info(f"Synced {len(synced)} command(s)")
    except Exception as e:
        logger.error(f"Failed to sync commands: {e}")
    
    # Start the restock checker task
    bot.loop.create_task(check_restocks_task())

@bot.command(name="status")
async def status_command(ctx):
    """Handle the !status command"""
    logger.info(f"Status command received from {ctx.author}")
    await send_status_notification(ctx)
    await ctx.message.add_reaction('✅')

@bot.tree.command(name="status", description="Get the current status of the Pokemon Center monitor")
async def status_slash(interaction: discord.Interaction):
    """Handle the /status slash command"""
    logger.info(f"Slash status command received from {interaction.user}")
    try:
        await send_status_notification(interaction)
    except Exception as e:
        logger.error(f"Error sending status via slash command: {e}")
        try:
            await interaction.response.send_message("Error generating status report. Check logs.", ephemeral=True)
        except discord.errors.InteractionResponded:
            await interaction.followup.send("Error generating status report. Check logs.", ephemeral=True)

def format_uptime():
    """Format the uptime in a human-readable format"""
    uptime = datetime.datetime.now() - start_time
    days = uptime.days
    hours, remainder = divmod(uptime.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    
    return " ".join(parts)

# Function to simulate receiving commands (for webhook-based solution)
def process_webhook_message(message_content):
    """Process incoming webhook messages for commands"""
    if message_content.strip().lower() == "!status":
        # Store the command for processing in the next check cycle
        last_command["time"] = time.time()
        last_command["content"] = "!status"
        logger.info("Received !status command via webhook")
        return True
    return False

async def send_discord_notification(product, status_type="Restocked"):
    """Send a notification to Discord using bot"""
    
    # Format current time
    current_time = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] + " PM EST"
    
    # Create embed for Discord
    embed = discord.Embed(
        title="Item Restocked",
        url=product['url'],
        color=discord.Color.dark_grey()
    )
    
    # Blue product name
    embed.description = f"[Pokémon TCG: {product['name']}](https://www.pokemoncenter.com/)"
    
    embed.add_field(name="SKU", value=product['sku'], inline=True)
    embed.add_field(name="Price", value=product['price'], inline=True)
    
    embed.add_field(name="Quick Tasks", value="[LightningMobile]", inline=False)
    
    if product['image_url']:
        embed.set_thumbnail(url=product['image_url'])
    
    embed.set_footer(text=f"Magma Alerts • Pokemon Center • {current_time}")
    embed.timestamp = datetime.datetime.now()
    
    # Get notification channel ID from environment
    notification_channel_id = os.getenv('NOTIFICATION_CHANNEL_ID')
    
    # Try to send to the specific notification channel first
    if notification_channel_id:
        try:
            channel = bot.get_channel(int(notification_channel_id))
            if channel:
                await channel.send(embed=embed)
                logger.info(f"Successfully sent notification for {product['name']} to channel ID: {notification_channel_id}")
                return
            else:
                logger.error(f"Could not find channel with ID: {notification_channel_id}")
        except Exception as e:
            logger.error(f"Error sending to notification channel: {e}")
    
    # Fallback: Send to all channels the bot has access to
    sent = False
    for guild in bot.guilds:
        for channel in guild.text_channels:
            try:
                await channel.send(embed=embed)
                logger.info(f"Successfully sent notification for {product['name']} to {guild.name} - {channel.name}")
                sent = True
                break  # Send to one channel per guild
            except Exception as e:
                logger.debug(f"Could not send to {guild.name} - {channel.name}: {e}")
                continue
        
        if sent:
            break
    
    if not sent:
        logger.error(f"Could not send notification for {product['name']} to any channel")

async def send_status_notification(ctx_or_interaction):
    """Send a status notification to Discord"""
    uptime = format_uptime()
    
    # Create embed
    embed = discord.Embed(
        title="Magma Signal Status",
        description="Current monitoring status",
        color=discord.Color.red()  # Red color for Magma theme
    )
    
    embed.add_field(
        name="Monitoring Categories",
        value="\n".join([f"• {category}" for category in CATEGORY_URLS.keys()]),
        inline=False
    )
    
    embed.add_field(
        name="Products Being Monitored",
        value="\n".join([f"• {category}: {len(products)}" for category, products in previous_products.items()]) or "None yet",
        inline=False
    )
    
    embed.add_field(name="Check Interval", value=f"{CHECK_INTERVAL} seconds", inline=True)
    embed.add_field(name="Uptime", value=uptime, inline=True)
    
    # Add timestamp
    current_time = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] + " PM EST"
    embed.set_footer(text=f"Magma Signal • {current_time}")
    embed.timestamp = datetime.datetime.now()
    
    # Send to Discord channel - handle both ctx and interaction
    if isinstance(ctx_or_interaction, discord.Interaction):
        await ctx_or_interaction.response.send_message(embed=embed)
    else:
        await ctx_or_interaction.send(embed=embed)
    
    logger.info("Status notification sent")

def get_products(category_name):
    """
    Scrape products from a specific category
    
    Args:
        category_name (str): Name of the category to scrape
        
    Returns:
        dict: Dictionary of products with product ID as key
    """
    if category_name not in CATEGORY_URLS:
        logger.error(f"Unknown category: {category_name}")
        return {}
        
    url = CATEGORY_URLS[category_name]
    products = {}
    
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Cache-Control": "max-age=0"
    }
    
    try:
        # First check the main category page
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            logger.error(f"Failed to fetch {url}: Status {response.status_code}")
            return products
            
        html = response.text
        soup = BeautifulSoup(html, 'html.parser')
        
        # Find all product items on the page
        product_items = soup.select('.product-item')
        
        # Process products from main category page
        products = process_product_items(product_items, products, category_name)
        
        # Check for pagination and scan additional pages if present
        pagination = soup.select('.pagination a')
        if pagination:
            logger.info(f"Found pagination in {category_name} category, checking additional pages")
            # Get the last page number
            try:
                page_numbers = [int(a.text.strip()) for a in pagination if a.text.strip().isdigit()]
                if page_numbers:
                    max_page = max(page_numbers)
                    # Check pages 2 to max_page
                    for page in range(2, min(max_page + 1, 4)):  # Limit to first 3 pages to avoid too many requests
                        page_url = f"{url}?page={page}"
                        logger.info(f"Checking page {page} of {category_name}")
                        page_response = requests.get(page_url, headers=headers)
                        if page_response.status_code == 200:
                            page_soup = BeautifulSoup(page_response.text, 'html.parser')
                            page_items = page_soup.select('.product-item')
                            products = process_product_items(page_items, products, category_name)
                        # Avoid rate limiting
                        time.sleep(1)
            except Exception as e:
                logger.error(f"Error processing pagination: {e}")
        
        # Also check for featured items or special releases that might not be in the main category listing
        if category_name == "TCG":
            special_url = f"{POKEMON_CENTER_BASE_URL}/category/special-releases"
            try:
                logger.info("Checking special releases section for TCG products")
                special_response = requests.get(special_url, headers=headers)
                if special_response.status_code == 200:
                    special_soup = BeautifulSoup(special_response.text, 'html.parser')
                    special_items = special_soup.select('.product-item')
                    products = process_product_items(special_items, products, category_name)
            except Exception as e:
                logger.error(f"Error checking special releases: {e}")
                
    except Exception as e:
        logger.error(f"Error scraping {category_name} category: {e}")
        
    logger.info(f"Found {len(products)} products in {category_name} category")
    return products

def process_product_items(items, products_dict, category_name):
    """Process a list of product items and add them to the products dictionary"""
    for item in items:
        try:
            # Extract product details
            product_id = extract_product_id(item)
            if not product_id:
                continue
                
            product_name = extract_product_name(item)
            
            # Skip if already processed
            if product_id in products_dict:
                continue
                
            # Check if this is a TCG product (for special releases section)
            if category_name == "TCG" and "box" in product_name.lower():
                logger.info(f"Found potential TCG box product: {product_name}")
                
            product_url = extract_product_url(item)
            product_price = extract_product_price(item)
            product_image = extract_product_image(item)
            in_stock = check_in_stock(item)
            sku = extract_sku(item)
            
            # Create product dictionary
            products_dict[product_id] = {
                'id': product_id,
                'name': product_name,
                'url': product_url,
                'price': product_price,
                'image_url': product_image,
                'in_stock': in_stock,
                'category': category_name,
                'sku': sku
            }
            
        except Exception as e:
            logger.error(f"Error processing product item: {e}")
            continue
    
    return products_dict

def extract_product_id(item):
    """Extract product ID from item"""
    try:
        # Product ID is usually in data attributes or can be extracted from URL
        if item.get('data-product-id'):
            return item['data-product-id']
        
        # Alternative: extract from URL
        link = item.select_one('a.product-link')
        if link and link.get('href'):
            # Extract ID from URL pattern
            href = link['href']
            if '/products/' in href:
                return href.split('/products/')[-1].split('/')[0]
        
        return None
    except Exception as e:
        logger.error(f"Error extracting product ID: {e}")
        return None
        
def extract_product_name(item):
    """Extract product name from item"""
    try:
        name_elem = item.select_one('.product-name')
        if name_elem:
            return name_elem.text.strip()
        return "Unknown Product"
    except Exception:
        return "Unknown Product"
        
def extract_product_url(item):
    """Extract product URL from item"""
    try:
        link = item.select_one('a.product-link')
        if link and link.get('href'):
            href = link['href']
            if href.startswith('/'):
                return f"{POKEMON_CENTER_BASE_URL}{href}"
            return href
        return "#"
    except Exception:
        return "#"
        
def extract_product_price(item):
    """Extract product price from item"""
    try:
        price_elem = item.select_one('.product-price')
        if price_elem:
            return price_elem.text.strip()
        return "Price unavailable"
    except Exception:
        return "Price unavailable"
        
def extract_product_image(item):
    """Extract product image URL from item"""
    try:
        img = item.select_one('.product-image img')
        if img and img.get('src'):
            return img['src']
        return ""
    except Exception:
        return ""
        
def check_in_stock(item):
    """Check if product is in stock"""
    try:
        # Look for out of stock indicators
        out_of_stock = item.select_one('.out-of-stock')
        if out_of_stock:
            return False
            
        # Check for add to cart button
        add_to_cart = item.select_one('.add-to-cart:not(.disabled)')
        if add_to_cart:
            return True
            
        # Default to in stock if no clear indicators
        return True
    except Exception:
        # Default to out of stock on error
        return False
        
def extract_sku(item):
    """Extract SKU from item"""
    try:
        sku_elem = item.select_one('.product-sku')
        if sku_elem:
            return sku_elem.text.strip()
        return "SKU unavailable"
    except Exception:
        return "SKU unavailable"

async def check_restocks_task():
    """Background task to check for restocks"""
    await bot.wait_until_ready()
    logger.info("Starting restock check task")
    
    # Define last_command dictionary
    global last_command
    last_command = {"time": None, "content": None}
    
    # Initial check to populate previous products
    for category_name in CATEGORY_URLS.keys():
        previous_products[category_name] = get_products(category_name)
        await asyncio.sleep(5)  # Avoid rate limiting
    
    logger.info(f"Initial product check complete. Monitoring {len(previous_products)} categories.")
    
    # Main monitoring loop
    last_status_time = time.time()
    status_interval = 3600  # Send status update every 1 hour (3600 seconds)
    
    # Get notification channel ID from environment
    notification_channel_id = os.getenv('NOTIFICATION_CHANNEL_ID')
    
    while not bot.is_closed():
        try:
            # Check each category for restocks
            for category_name, category_url in CATEGORY_URLS.items():
                logger.info(f"Checking {category_name} category")
                
                # Get current products
                current_products = get_products(category_name)
                
                # Initialize category in previous products if not exists
                if category_name not in previous_products:
                    previous_products[category_name] = {}
                    
                # Check for new or restocked items
                for product_id, product in current_products.items():
                    # New product
                    if product_id not in previous_products[category_name]:
                        logger.info(f"New product found: {product['name']}")
                        await send_discord_notification(product, "New Product")
                    
                    # Restocked product (was out of stock before)
                    elif not previous_products[category_name][product_id]['in_stock'] and product['in_stock']:
                        logger.info(f"Restocked product found: {product['name']}")
                        await send_discord_notification(product, "Restocked")
                
                # Update previous products for this category
                previous_products[category_name] = current_products
                
                # Avoid rate limiting
                await asyncio.sleep(5)
            
            # Send status notification every hour
            current_time = time.time()
            if current_time - last_status_time >= status_interval:
                await send_status_notification()
                last_status_time = current_time
                
            # Check if there's a pending command
            if last_command["time"] and time.time() - last_command["time"] < 60:
                if last_command["content"] == "!status":
                    await send_status_notification()
                    last_command["time"] = None
            
            logger.info(f"Checking again in {CHECK_INTERVAL} seconds")
            await asyncio.sleep(CHECK_INTERVAL)
        except Exception as e:
            logger.error(f"Error in check_restocks_task: {e}")
            await asyncio.sleep(60)  # Wait a bit before retrying

async def send_discord_notification(product, status_type="Restocked"):
    """Send a notification to Discord using bot"""
    
    # Format current time
    current_time = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] + " PM EST"
    
    # Create embed for Discord
    embed = discord.Embed(
        title="Item Restocked" if status_type == "Restocked" else "New Item Available",
        url=product['url'],
        color=discord.Color.green() if status_type == "Restocked" else discord.Color.blue()  # Green or Blue
    )
    
    embed.add_field(
        name=f"Pokémon TCG: {product['name']}",
        value=f"[View on Pokémon Center]({product['url']})",
        inline=False
    )
    
    embed.add_field(name="SKU", value=product['sku'], inline=True)
    embed.add_field(name="Price", value=product['price'], inline=True)
    embed.add_field(name="Quick Tasks", value="[LightningMobile]", inline=False)
    
    if product['image_url']:
        embed.set_thumbnail(url=product['image_url'])
    
    embed.set_footer(text=f"Magma Signal • Pokemon Center • {current_time}")
    embed.timestamp = datetime.datetime.now()
    
    # Send to all channels the bot has access to
    sent = False
    for guild in bot.guilds:
        for channel in guild.text_channels:
            try:
                await channel.send(embed=embed)
                logger.info(f"Successfully sent notification for {product['name']} to {guild.name} - {channel.name}")
                sent = True
                break  # Send to one channel per guild
            except Exception as e:
                logger.debug(f"Could not send to {guild.name} - {channel.name}: {e}")
                continue
        
        if sent:
            break
    
    if not sent:
        logger.error(f"Could not send notification for {product['name']} to any channel")

async def send_status_notification(ctx_or_interaction=None):
    """Send a status notification to Discord"""
    
    # Format uptime
    uptime = format_uptime()
    
    # Create embed
    embed = discord.Embed(
        title="Magma Signal Status",
        description="Current monitoring status",
        color=discord.Color.red()  # Red color for Magma theme
    )
    
    embed.add_field(
        name="Monitoring Categories",
        value="\n".join([f"• {category}" for category in CATEGORY_URLS.keys()]),
        inline=False
    )
    
    embed.add_field(
        name="Products Being Monitored",
        value="\n".join([f"• {category}: {len(products)}" for category, products in previous_products.items()]) or "None yet",
        inline=False
    )
    
    embed.add_field(name="Check Interval", value=f"{CHECK_INTERVAL} seconds", inline=True)
    embed.add_field(name="Uptime", value=uptime, inline=True)
    
    # Add timestamp
    current_time = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3] + " PM EST"
    embed.set_footer(text=f"Magma Signal • {current_time}")
    embed.timestamp = datetime.datetime.now()
    
    # Get notification channel ID from environment
    notification_channel_id = os.getenv('NOTIFICATION_CHANNEL_ID')
    
    # Send to Discord channel - handle both ctx and interaction
    if isinstance(ctx_or_interaction, discord.Interaction):
        try:
            await ctx_or_interaction.response.send_message(embed=embed)
        except discord.errors.InteractionResponded:
            await ctx_or_interaction.followup.send(embed=embed)
    elif ctx_or_interaction:
        await ctx_or_interaction.send(embed=embed)
    else:
        # Try to send to the specific notification channel first
        if notification_channel_id:
            try:
                channel = bot.get_channel(int(notification_channel_id))
                if channel:
                    await channel.send(embed=embed)
                    logger.info(f"Status notification sent to channel ID: {notification_channel_id}")
                    return
                else:
                    logger.error(f"Could not find channel with ID: {notification_channel_id}")
            except Exception as e:
                logger.error(f"Error sending to notification channel: {e}")
        
        # Fallback: Send to all channels the bot has access to
        sent = False
        for guild in bot.guilds:
            for channel in guild.text_channels:
                try:
                    await channel.send(embed=embed)
                    logger.info(f"Status notification sent to {guild.name} - {channel.name}")
                    sent = True
                    break
                except Exception as e:
                    logger.debug(f"Could not send status to {guild.name} - {channel.name}: {e}")
                    continue
            if sent:
                break
        
        if not sent:
            logger.error("Could not send status notification to any channel")
    
    logger.info("Status notification sent")

# Set up webhook listener for commands
def process_webhook_message(message):
    """Process incoming webhook messages for commands"""
    if message.startswith('!'):
        command = message.split()[0].lower()
        if command == '!status':
            last_command["time"] = time.time()
            last_command["content"] = "!status"
            logger.info("Status command received")
            return True
    return False

def main():
    """Main function to run the bot"""
    logger.info("Starting Magma Signal - Pokemon Center Restock Monitor")
    
    # Check if webhook URL is set
    if not DISCORD_WEBHOOK_URL:
        logger.error("DISCORD_WEBHOOK_URL not set in .env file")
        return
    
    # Check if Discord token is set
    if not DISCORD_TOKEN:
        logger.error("DISCORD_TOKEN not set in .env file")
        return
    
    # Send initial status notification
    send_status_notification()
    
    # Start the restock check task in a separate thread
    restock_thread = threading.Thread(target=check_restocks_task, daemon=True)
    restock_thread.start()
    
    # Run the Discord bot (this will block until the bot is closed)
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        logger.error(f"Error running Discord bot: {e}")
        # If bot fails, just run the restock checker
        check_restocks_task()

def main():
    """Main function to run the bot"""
    logger.info("Starting Magma Signal - Pokemon Center Restock Monitor")
    
    # Check if webhook URL is set
    if not DISCORD_WEBHOOK_URL:
        logger.error("DISCORD_WEBHOOK_URL not set in .env file")
        return
    
    # Send initial status notification
    send_status_notification()
    
    # Start command listener in a separate thread
    command_thread = threading.Thread(target=command_listener, daemon=True)
    command_thread.start()
    
    # Start the restock check task
    check_restocks_task()

def command_listener():
    """Listen for commands from the console"""
    logger.info("Command listener started. Type '!status' to get a status update.")
    
    while True:
        try:
            command = input("Enter command (e.g., !status): ")
            process_webhook_message(command)
            time.sleep(0.1)  # Small delay to prevent CPU hogging
        except Exception as e:
            logger.error(f"Error in command listener: {e}")
            time.sleep(1)

if __name__ == "__main__":
    if not DISCORD_TOKEN:
        logger.error("DISCORD_TOKEN not set in .env file")
        exit(1)
    
    logger.info("Starting Magma Signal Discord Bot")
    bot.run(DISCORD_TOKEN)