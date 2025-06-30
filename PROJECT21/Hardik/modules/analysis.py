"""
Functions to combine data and compute market summary.
"""
import pandas as pd
from modules.indices import get_all_indices
from modules.news import fetch_news
from modules.sentiment import analyze_news_sentiment
from utils.helpers import get_market_status

def get_current_analysis():
    """
    Get current market analysis including indices and news sentiment.
    
    Returns:
        dict: Contains indices data, news with sentiment, and market status.
    """
    # Get market indices
    indices_df = get_all_indices()
    
    # Get news headlines
    news_df = fetch_news()
    
    # Analyze sentiment for news headlines
    news_with_sentiment = analyze_news_sentiment(news_df)
    
    # Get market status
    market_status = get_market_status()
    
    # Calculate overall market sentiment
    overall_sentiment = calculate_overall_sentiment(news_with_sentiment)
    
    return {
        "indices": indices_df,
        "news": news_with_sentiment,
        "market_status": market_status,
        "overall_sentiment": overall_sentiment
    }

def calculate_overall_sentiment(news_df):
    """
    Calculate overall market sentiment based on news headlines.
    
    Args:
        news_df (DataFrame): DataFrame containing news with sentiment.
        
    Returns:
        str: Overall market sentiment (POSITIVE, NEGATIVE, or NEUTRAL).
    """
    if news_df.empty or 'Sentiment' not in news_df.columns:
        return "NEUTRAL"
    
    # Count sentiments
    sentiment_counts = news_df['Sentiment'].value_counts()
    
    positive_count = sentiment_counts.get('POSITIVE', 0)
    negative_count = sentiment_counts.get('NEGATIVE', 0)
    neutral_count = sentiment_counts.get('NEUTRAL', 0)
    
    # Determine overall sentiment
    if positive_count > negative_count and positive_count > neutral_count:
        return "POSITIVE"
    elif negative_count > positive_count and negative_count > neutral_count:
        return "NEGATIVE"
    else:
        return "NEUTRAL"