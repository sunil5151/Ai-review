from SmartApi import SmartConnect
import pyotp
import sys

# ── 1) Your credentials ──────────────────────────────────────────────────────
API_KEY     = "KWSuzoNW"
CLIENT_CODE = "GGWW1084"    # e.g. "AB1234"
PASSWORD    = "2003"    # the 4-digit PIN you set
TOTP_SECRET = "GDEGX4HX2SN3BDCB7CPFIRNIWE"    # the QR-code secret, e.g. "JBSWY3DPEHPK3PXP"

# ── 2) Log in and create session ────────────────────────────────────────────
smartapi = SmartConnect(API_KEY)
totp     = pyotp.TOTP(TOTP_SECRET).now()
session  = smartapi.generateSession(CLIENT_CODE, PASSWORD, totp)
if not session.get("status"):
    print("❌ Login failed:", session.get("message") or session)
    sys.exit(1)

# ── 3) Fetch your margin / fund details ─────────────────────────────────────
rms_resp = smartapi.rmsLimit()

if not rms_resp or not rms_resp.get("status"):
    print("❌ Failed to fetch account balance:", rms_resp.get("message") or rms_resp)
    sys.exit(1)

# ── 4) Display the relevant fields ──────────────────────────────────────────
funds = rms_resp["data"]
print("💰 Your Account Funds & Margins:")
print(f"  • Net Available Balance:       {funds.get('net')}")
print(f"  • Available Cash (Buy Power):  {funds.get('availablecash')}")
print(f"  • Intraday Pay-in Available:   {funds.get('availableintradaypayin')}")
print(f"  • Margin Available:            {funds.get('availablelimitmargin')}")
print(f"  • Collateral Held:             {funds.get('collateral')}")
print(f"  • Utilised Debits:             {funds.get('utiliseddebits')}")
