from SmartApi import SmartConnect 
import pyotp
from logzero import logger

# 🔐 Replace with your actual credentials
API_KEY     = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"
PASSWORD    = "2003"
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"

# 1) Initialize SmartAPI client
smartapi = SmartConnect(API_KEY)

# 2) Generate TOTP for login
totp = pyotp.TOTP(TOTP_SECRET).now()

# 3) Create session
session_data = smartapi.generateSession(CLIENT_CODE, PASSWORD, totp)
if not session_data.get("status"):
    raise RuntimeError("Login failed: " + str(session_data))

# 4) Extract tokens (optional)
jwt_token     = session_data["data"]["jwtToken"]
refresh_token = session_data["data"]["refreshToken"]
feed_token    = session_data["data"]["feedToken"]

# 5) Search for UCOBANK on NSE
search_resp = smartapi.searchScrip("NSE", "UCOBANK")
instruments = search_resp["data"]

# Filter specifically for UCOBANK-EQ
eq_instruments = [s for s in instruments if s["tradingsymbol"] == "UCOBANK-EQ"]
if not eq_instruments:
    raise RuntimeError("Couldn't find UCOBANK-EQ instrument")

scrip = eq_instruments[0]
symbol_token = scrip["symboltoken"]
tradingsymbol = scrip["tradingsymbol"]

print(f"Using {tradingsymbol} with token {symbol_token}")

# 6) Build order parameters
orderparams = {
    "variety"        : "NORMAL",
    "tradingsymbol"  : tradingsymbol,
    "symboltoken"    : symbol_token,
    "transactiontype": "BUY",
    "exchange"       : "NSE",
    "ordertype"      : "MARKET",
    "producttype"    : "DELIVERY",
    "duration"       : "DAY",
    "price"          : None,
    "quantity"       : "1"
}

# 7) Place the order with safe error handling
try:
    order_resp = smartapi.placeOrder(orderparams)

    if isinstance(order_resp, dict) and order_resp.get("status"):
        order_id = order_resp["data"]["orderid"]
        print(f"✅ Order placed successfully! Order ID: {order_id}")
    elif isinstance(order_resp, dict):
        error_msg = order_resp.get("message") or str(order_resp)
        print(f"❌ Order failed: {error_msg}")
    else:
        # Non-dict response (likely raw error string)
        print(f"❤️ This is the order id : {order_resp}")

except Exception as e:
    print(f"❌ Exception while placing order: {str(e)}")
