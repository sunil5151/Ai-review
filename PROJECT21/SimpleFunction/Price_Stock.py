from SmartApi import SmartConnect
import pyotp
import time

# --- Replace with your own details ---
API_KEY = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"
PASSWORD = "2003"
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"

# Step 1: Login
smartapi = SmartConnect(API_KEY)
totp = pyotp.TOTP(TOTP_SECRET).now()
session = smartapi.generateSession(CLIENT_CODE, PASSWORD, totp)

# Handle login error
if not session.get("status"):
    print("Login failed:", session)
    exit()

print("[✅] Login successful!")

# Step 2: Ask user for stock search term
search_query = input("Enter stock name to search (e.g., IDEA): ").strip().upper()

# Step 3: Search symbol(s)
search_results = smartapi.searchScrip("NSE", search_query)
if not search_results["data"]:
    print(f"[❌] No results found for: {search_query}")
    exit()

print(f"\n🔍 Found {len(search_results['data'])} matching symbols:\n")

working_stocks = []

for stock in search_results["data"]:
    symbol = stock["tradingsymbol"]
    token = stock["symboltoken"]
    try:
        ltp_data = smartapi.ltpData(
            exchange="NSE",
            tradingsymbol=symbol,
            symboltoken=token
        )
        ltp = ltp_data["data"]["ltp"]
        working_stocks.append((symbol, ltp))
        print(f"✅ {symbol}: ₹{ltp}")
    except Exception as e:
        print(f"❌ {symbol}: Error → {e}")

# Step 4: Summary
print("\n📊 Summary of working symbols:")
for symbol, ltp in sorted(working_stocks, key=lambda x: x[1]):
    print(f"{symbol}: ₹{ltp}")


