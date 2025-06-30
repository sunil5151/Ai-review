from SmartApi import SmartConnect 
import pyotp
from logzero import logger

# --- Credentials ---
API_KEY     = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"
PASSWORD    = "2003"
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"

# --- Initialize SmartAPI ---
smartapi = SmartConnect(API_KEY)
totp = pyotp.TOTP(TOTP_SECRET).now()
session_data = smartapi.generateSession(CLIENT_CODE, PASSWORD, totp)

if not session_data.get("status"):
    raise RuntimeError("Login failed: " + str(session_data))

# --- Get feed token (optional) ---
feed_token = session_data["data"]["feedToken"]

# --- Ask for stock name ---
stock_input = input("📥 Enter stock name (e.g., UCOBANK, INFY, TCS): ").strip().upper()
EXCHANGE = "NSE"

# --- Search the stock ---
search_resp = smartapi.searchScrip(EXCHANGE, stock_input)
instruments = search_resp.get("data", [])
eq_instruments = [s for s in instruments if s["tradingsymbol"] == f"{stock_input}-EQ"]

if not eq_instruments:
    raise RuntimeError(f"❌ Couldn't find {stock_input}-EQ on {EXCHANGE}.")

scrip = eq_instruments[0]
symbol_token = scrip["symboltoken"]
tradingsymbol = scrip["tradingsymbol"]

# --- Get LTP (last traded price) ---
ltp_data = smartapi.ltpData(exchange=EXCHANGE, tradingsymbol=tradingsymbol, symboltoken=symbol_token)
current_price = ltp_data["data"]["ltp"]

print(f"\n🆔 Found: {tradingsymbol}")
print(f"📉 Current Price: ₹{current_price}")

# --- Confirm before proceeding ---
confirm = input("✅ Do you want to proceed with SELLING this stock? (yes/no): ").strip().lower()
if confirm != "yes":
    print("❎ Aborting sell.")
    exit()

# --- Ask for bought price to calculate P/L ---
try:
    bought_price = float(input("💰 Enter the price at which you bought the stock: ₹").strip())
except ValueError:
    print("❌ Invalid price entered.")
    exit()

print(f"📈 You bought at ₹{bought_price}, now it's ₹{current_price}")

# --- Final confirmation ---
final = input("⚠️ Confirm final SELL? (yes/no): ").strip().lower()
if final != "yes":
    print("❎ Final confirmation denied. Sell cancelled.")
    exit()

# --- Build sell order ---
sell_order = {
    "variety"        : "NORMAL",
    "tradingsymbol"  : tradingsymbol,
    "symboltoken"    : symbol_token,
    "transactiontype": "SELL",
    "exchange"       : EXCHANGE,
    "ordertype"      : "MARKET",
    "producttype"    : "DELIVERY",
    "duration"       : "DAY",
    "price"          : None,
    "quantity"       : "1"
}

# --- Place the order ---
try:
    order_resp = smartapi.placeOrder(sell_order)

    if isinstance(order_resp, str):
        # backend returned just the order id string
        print(f"✅ Sell order placed! Order ID: {order_resp}")

    elif isinstance(order_resp, dict):
        # usual dict response
        if order_resp.get("status"):
            print(f"✅ Sell order placed! Order ID: {order_resp['data']['orderid']}")
        else:
            print(f"❌ Sell failed: {order_resp.get('message') or order_resp}")

    else:
        # unexpected format
        print(f"ℹ️ Received unexpected response: {order_resp}")

except Exception as e:
    # any other exceptions
    print(f"❌ Exception while placing sell order: {e}")