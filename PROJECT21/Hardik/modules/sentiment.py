"""
Functions to analyze sentiment of news headlines using Google's Gemini API.
"""
import pandas as pd
import time
import google.generativeai as genai
from utils.config import GEMINI_API_KEY, GEMINI_MODEL, SENTIMENT_PROMPT

# Configure Gemini API
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(GEMINI_MODEL)

def analyze_sentiment(headline):
    """
    Analyze the sentiment of a news headline using Google's Gemini API.
    
    Args:
        headline (str): The news headline to analyze.
        
    Returns:
        dict: Contains sentiment classification and explanation.
    """
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your-gemini-api-key":
        # Return mock sentiment if API key is not set
        return get_mock_sentiment(headline)
    
    try:
        prompt = SENTIMENT_PROMPT.format(headline=headline)
        
        # Generate response from Gemini
        response = model.generate_content(prompt)
        result = response.text.strip()
        
        # Parse the response
        sentiment = "NEUTRAL"
        explanation = "No explanation provided."
        
        for line in result.split('\n'):
            if line.startswith("Sentiment:"):
                sentiment = line.replace("Sentiment:", "").strip()
            elif line.startswith("Explanation:"):
                explanation = line.replace("Explanation:", "").strip()
        
        return {
            "sentiment": sentiment,
            "explanation": explanation
        }
    
    except Exception as e:
        print(f"Error analyzing sentiment: {e}")
        return get_mock_sentiment(headline)

def get_mock_sentiment(headline):
    """
    Generate mock sentiment analysis for testing without API.
    
    Args:
        headline (str): The news headline.
        
    Returns:
        dict: Contains mock sentiment classification and explanation.
    """
    # Simple keyword-based sentiment analysis
    positive_keywords = ["surge", "rally", "gain", "rise", "growth", "optimism", "bullish", "high"]
    negative_keywords = ["drop", "fall", "decline", "concern", "risk", "bearish", "low", "fear", "crisis"]
    
    headline_lower = headline.lower()
    
    # Count positive and negative keywords
    positive_count = sum(1 for word in positive_keywords if word in headline_lower)
    negative_count = sum(1 for word in negative_keywords if word in headline_lower)
    
    if positive_count > negative_count:
        sentiment = "POSITIVE"
        explanation = "The headline contains positive financial terms suggesting market optimism."
    elif negative_count > positive_count:
        sentiment = "NEGATIVE"
        explanation = "The headline contains negative financial terms suggesting market concerns."
    else:
        sentiment = "NEUTRAL"
        explanation = "The headline doesn't contain strong positive or negative financial indicators."
    
    return {
        "sentiment": sentiment,
        "explanation": explanation
    }

def analyze_news_sentiment(news_df):
    """
    Analyze sentiment for a dataframe of news headlines.
    
    Args:
        news_df (DataFrame): DataFrame containing news headlines.
        
    Returns:
        DataFrame: Original DataFrame with added sentiment columns.
    """
    if news_df.empty:
        return news_df
    
    # Create a copy to avoid modifying the original
    result_df = news_df.copy()
    
    # Add sentiment columns
    result_df['Sentiment'] = None
    result_df['Explanation'] = None
    
    # Analyze each headline
    for idx, row in result_df.iterrows():
        headline = row['Headline']
        sentiment_result = analyze_sentiment(headline)
        
        result_df.at[idx, 'Sentiment'] = sentiment_result['sentiment']
        result_df.at[idx, 'Explanation'] = sentiment_result['explanation']
        
        # Add a small delay to avoid rate limiting
        time.sleep(0.5)
    
    return result_df