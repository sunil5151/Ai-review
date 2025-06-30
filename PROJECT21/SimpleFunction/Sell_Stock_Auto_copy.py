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

# --- Feed token (optional) ---
feed_token = session_data["data"]["feedToken"]

# --- Stock details ---
STOCK_NAME = "UJJIVANSFB"
TRADINGSYMBOL = "UJJIVANSFB-EQ"
EXCHANGE = "NSE"
QUANTITY = "3"

# --- Search the stock ---
search_resp = smartapi.searchScrip(EXCHANGE, STOCK_NAME)
instruments = search_resp.get("data", [])
eq_instruments = [s for s in instruments if s["tradingsymbol"] == TRADINGSYMBOL]

if not eq_instruments:
    raise RuntimeError(f"❌ Couldn't find {TRADINGSYMBOL} on {EXCHANGE}.")

scrip = eq_instruments[0]
symbol_token = scrip["symboltoken"]

# --- Get current market price ---
ltp_data = smartapi.ltpData(exchange=EXCHANGE, tradingsymbol=TRADINGSYMBOL, symboltoken=symbol_token)
current_price = ltp_data["data"]["ltp"]
print(f"📉 Current price of {TRADINGSYMBOL}: ₹{current_price}")

# --- Build and place SELL order ---
sell_order = {
    "variety"        : "NORMAL",
    "tradingsymbol"  : TRADINGSYMBOL,
    "symboltoken"    : symbol_token,
    "transactiontype": "SELL",
    "exchange"       : EXCHANGE,
    "ordertype"      : "MARKET",
    "producttype"    : "DELIVERY",
    "duration"       : "DAY",
    "price"          : None,
    "quantity"       : QUANTITY
}

# --- Place order ---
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