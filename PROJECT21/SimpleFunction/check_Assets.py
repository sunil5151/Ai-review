from SmartApi import SmartConnect 
import pyotp

# 🔐 Replace with your actual credentials
API_KEY     = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"
PASSWORD    = "2003"
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"

# Step 1: Login
smartapi = SmartConnect(api_key=API_KEY)
totp = pyotp.TOTP(TOTP_SECRET).now()
session_data = smartapi.generateSession(CLIENT_CODE, PASSWORD, totp)
if not session_data.get("status"):
    raise RuntimeError("Login failed: " + str(session_data))

# Step 2: Get Holdings
try:
    holdings_resp = smartapi.holding()
    holdings = holdings_resp.get("data")

    if not holdings:
        print("📭 No holdings found.")
    else:
        print("\n📊 Your Current Holdings:\n")
        print("{:<15} {:>10} {:>15} {:>12} {:>12}".format("Symbol", "Qty", "Avg Price", "LTP", "P&L"))
        print("-" * 70)

        for h in holdings:
            symbol     = h["tradingsymbol"]
            quantity   = float(h["quantity"])
            avg_price  = float(h["averageprice"])
            ltp        = float(h["ltp"])
            pnl        = round((ltp - avg_price) * quantity, 2)

            print("{:<15} {:>10} {:>15.2f} {:>12.2f} {:>12.2f}".format(
                symbol, int(quantity), avg_price, ltp, pnl
            ))

except Exception as e:
    print(f"❌ Error fetching holdings: {str(e)}")
