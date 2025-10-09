from flask import Flask, jsonify
import threading
import time
import os
import magma_signal

app = Flask(__name__)

# Bot status tracking
bot_status = {
    "status": "starting",
    "last_check": None,
    "uptime": 0,
    "start_time": time.time()
}

@app.route('/')
def home():
    """Root endpoint for Railway health checks"""
    uptime = int(time.time() - bot_status["start_time"])
    return jsonify({
        "message": "Magma Alert Bot is running",
        "status": "online",
        "version": "1.0.0",
        "uptime_seconds": uptime,
        "bot_status": bot_status["status"]
    })

@app.route('/health')
def health():
    """Health check endpoint for Railway"""
    return jsonify({"status": "healthy"}), 200

@app.route('/status')
def status():
    """Detailed status endpoint"""
    uptime = int(time.time() - bot_status["start_time"])
    return jsonify({
        "bot_status": bot_status["status"],
        "uptime_seconds": uptime,
        "last_check": bot_status["last_check"],
        "categories_monitored": ["TCG", "Pins", "Plush"],
        "check_interval": os.getenv('CHECK_INTERVAL', 300)
    })

def start_bot():
    """Start the Discord bot in a separate thread"""
    try:
        bot_status["status"] = "running"
        # Run the bot directly using the bot instance
        magma_signal.bot.run(magma_signal.DISCORD_TOKEN)
    except Exception as e:
        print(f"Bot error: {e}")
        bot_status["status"] = "error"

if __name__ == '__main__':
    # Start the Discord bot in a separate thread
    bot_thread = threading.Thread(target=start_bot, daemon=True)
    bot_thread.start()
    
    # Get port from environment variable (Railway sets this)
    port = int(os.environ.get('PORT', 8080))
    
    # Start Flask app
    app.run(host='0.0.0.0', port=port, debug=False)