import asyncio
import os
import threading
from flask import Flask
from pocketoptionapi_async import AsyncPocketOptionClient
from pocketoptionapi_async.models import OrderDirection

app = Flask(__name__)

SSID = os.environ.get('PO_SSID', '')
ASSET = "EURUSD_otc"
BASE_AMOUNT = 20.0
DURATION = 5
MAX_MARTINGALE = 3

@app.route('/')
def home():
    return "Bot is running!"

async def run_bot():
    if not SSID:
        print("❌ SSID موجود نہیں (PO_SSID environment variable سیٹ کریں)")
        return

    client = AsyncPocketOptionClient(SSID, is_demo=False, enable_logging=False)
    if not await client.connect():
        print("❌ کنکشن ناکام")
        return
    print("✅ کنیکٹ ہو گیا!")

    amount = BASE_AMOUNT
    trades = 0
    wins = 0
    losses = 0
    mstep = 0
    direction = OrderDirection.CALL

    while True:
        bal = await client.get_balance()
        if bal.balance < 80:
            print("⚠️ بیلنس 80 سے کم، رک رہا ہے!")
            break

        print(f"\n===== ٹریڈ #{trades+1} | بیلنس: ${bal.balance} =====")
        result = await client.place_order(ASSET, amount, direction, DURATION)
        win_result = await client.check_win(result.order_id, max_wait_time=DURATION + 20)
        res = win_result.get('result')
        print(f"🏆 نتیجہ: {res}")

        if res == 'win':
            wins += 1
            amount = BASE_AMOUNT
            mstep = 0
        else:
            losses += 1
            mstep += 1
            direction = OrderDirection.PUT if direction == OrderDirection.CALL else OrderDirection.CALL
            if mstep >= MAX_MARTINGALE:
                amount = BASE_AMOUNT
                mstep = 0
            else:
                amount = amount * 2

        trades += 1
        await asyncio.sleep(3)

    await client.disconnect()

def start_bot():
    asyncio.run(run_bot())

if __name__ == "__main__":
    threading.Thread(target=start_bot, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
