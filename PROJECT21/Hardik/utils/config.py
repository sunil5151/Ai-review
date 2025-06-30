"""
Configuration settings for the Stock Market Dashboard.
Store API keys and other settings here.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file (if it exists)
load_dotenv()

# API Keys (preferably loaded from environment variables)
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your-openai-api-key")  # Replaced with Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyAq5jHCmC2nvUFxJNJYkkWJC8uw0mvz4hw")  # Default to provided key
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "9a4b8c56ef6a40559960d1e202381a4d")
ANGEL_ONE_API_KEY = os.getenv("ANGEL_ONE_API_KEY", "your-angel-one-api-key")

# Gemini Model Settings
GEMINI_MODEL = "gemini-2.0-flash"

# Market Data Settings
GLOBAL_INDICES = [
    "^DJI",    # Dow Jones Industrial Average
    "^GSPC",   # S&P 500
    "^IXIC",   # NASDAQ Composite
]

INDIAN_INDICES = [
    "^NSEI",   # NIFTY 50
    "^NSEBANK", # BANK NIFTY
]

# News API Settings
NEWS_SOURCES = "bloomberg,financial-times,business-insider,the-wall-street-journal"
NEWS_QUERY = "stock market OR finance OR economy"
NEWS_LANGUAGE = "en"
NEWS_COUNTRY = "us,in"
NEWS_MAX_ITEMS = 10

# Sentiment Analysis Settings
SENTIMENT_PROMPT = """
Analyze the sentiment of the following financial news headline. 
Classify it as POSITIVE, NEGATIVE, or NEUTRAL from an investor's perspective.
Provide a brief explanation for your classification.

Headline: {headline}

Format your response as:
Sentiment: [POSITIVE/NEGATIVE/NEUTRAL]
Explanation: [Your brief explanation]
"""

# Dashboard Settings
REFRESH_INTERVAL_SECONDS = 300  # 5 minutes