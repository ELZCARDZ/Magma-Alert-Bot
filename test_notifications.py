#!/usr/bin/env python3
"""
Test script to verify Discord notification functionality
"""

import asyncio
import os
import sys
from dotenv import load_dotenv

# Add the current directory to the path so we can import magma_signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

# Mock product data for testing
MOCK_PRODUCTS = [
    {
        'id': 'test-tcg-box-001',
        'name': 'Special Delivery Box - Test Product',
        'url': 'https://www.pokemoncenter.com/test-product',
        'price': '$49.99',
        'sku': 'TEST-001',
        'image_url': 'https://www.pokemoncenter.com/test-image.jpg',
        'in_stock': True,
        'category': 'TCG'
    },
    {
        'id': 'test-plush-002',
        'name': 'Pikachu Plush - Test Restock',
        'url': 'https://www.pokemoncenter.com/test-plush',
        'price': '$24.99',
        'sku': 'TEST-002',
        'image_url': 'https://www.pokemoncenter.com/test-plush.jpg',
        'in_stock': True,
        'category': 'Plush'
    },
    {
        'id': 'test-pins-003',
        'name': 'Limited Edition Pin Set - Test New Product',
        'url': 'https://www.pokemoncenter.com/test-pins',
        'price': '$19.99',
        'sku': 'TEST-003',
        'image_url': 'https://www.pokemoncenter.com/test-pins.jpg',
        'in_stock': True,
        'category': 'Pins'
    }
]

async def test_notifications():
    """Test the notification system with mock data"""
    print("🧪 Starting notification system test...")
    
    # Import the bot and notification function
    from magma_signal import bot, send_discord_notification
    
    # Wait for bot to be ready
    await bot.wait_until_ready()
    print("✅ Bot is ready!")
    
    # Test each mock product
    for i, product in enumerate(MOCK_PRODUCTS, 1):
        print(f"\n📤 Testing notification {i}/{len(MOCK_PRODUCTS)}: {product['name']}")
        
        # Determine notification type based on product name
        if "Restock" in product['name']:
            status_type = "Restocked"
        else:
            status_type = "New Product"
        
        try:
            await send_discord_notification(product, status_type)
            print(f"✅ Successfully sent {status_type.lower()} notification for {product['name']}")
        except Exception as e:
            print(f"❌ Failed to send notification for {product['name']}: {e}")
        
        # Wait between notifications to avoid rate limiting
        await asyncio.sleep(2)
    
    print("\n🎉 Notification test completed!")
    print("Check your Discord server to verify the notifications were received.")

async def main():
    """Main test function"""
    try:
        # Import and start the bot
        from magma_signal import bot, DISCORD_TOKEN
        
        if not DISCORD_TOKEN:
            print("❌ DISCORD_TOKEN not found in .env file")
            return
        
        print("🚀 Starting Discord bot for testing...")
        
        # Create a task for the notification test
        test_task = asyncio.create_task(test_notifications())
        
        # Start the bot (this will run until manually stopped)
        await bot.start(DISCORD_TOKEN)
        
    except KeyboardInterrupt:
        print("\n⏹️ Test interrupted by user")
    except Exception as e:
        print(f"❌ Error during test: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()
        print("👋 Test completed")

if __name__ == "__main__":
    print("🔧 Discord Notification Test Script")
    print("=" * 50)
    print("This script will test the Discord notification system")
    print("by sending mock product notifications to your Discord server.")
    print("=" * 50)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⏹️ Test stopped by user")