import os
import threading
import subprocess
from flask import Flask, render_template, jsonify

app = Flask(__name__)

# Start the bot in a separate thread
def run_bot():
    subprocess.call(["python", "magma_signal.py"])

bot_thread = threading.Thread(target=run_bot)
bot_thread.daemon = True
bot_thread.start()

@app.route('/')
def index():
    return jsonify({
        "status": "online",
        "message": "Magma Alert Bot is running",
        "version": "1.0.0"
    })

@app.route('/health')
def health():
    return jsonify({
        "status": "healthy"
    })

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)