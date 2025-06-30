from SmartApi import SmartConnect 
import pyotp

# 🔐 Replace these with your actual credentials
API_KEY     = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"
PASSWORD    = "2003"
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"

# The order ID you want to verify
order_id_to_check = "250424000114268"

# Step 1: Initialize the SmartAPI client
smartapi = SmartConnect(api_key=API_KEY)

# Step 2: Generate the TOTP
totp = pyotp.TOTP(TOTP_SECRET).now()

# Step 3: Create session
session_data = smartapi.generateSession(CLIENT_CODE, PASSWORD, totp)
if not session_data.get("status"):
    raise RuntimeError("Login failed: " + str(session_data))

# Step 4: Fetch the order book
try:
    orders = smartapi.orderBook()

    if not isinstance(orders, dict) or "data" not in orders:
        raise RuntimeError(f"Failed to fetch order book: {orders}")

    found_order = None
    for order in orders["data"]:
        if order.get("orderid") == order_id_to_check:
            found_order = order
            break

    if found_order:
        print("✅ Order found:")
        print(f"🆔 Order ID: {found_order['orderid']}")
        print(f"🔄 Status  : {found_order['status']}")
        print(f"📦 Symbol  : {found_order['tradingsymbol']}")
        print(f"📈 Type    : {found_order['transactiontype']}")
        print(f"📅 Time    : {found_order['updatetime']}")
        print(f"📊 Quantity: {found_order['quantity']}")
        print(f"💰 Price   : {found_order['averageprice']}")
    else:
        print("❌ Order ID not found in your order book.")

except Exception as e:
    print(f"❌ Error checking order status: {str(e)}")
