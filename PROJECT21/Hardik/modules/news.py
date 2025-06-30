"""
Functions to fetch financial news headlines.
"""
import requests
import pandas as pd
from datetime import datetime, timedelta
from utils.config import NEWS_API_KEY, NEWS_SOURCES, NEWS_QUERY, NEWS_LANGUAGE, NEWS_MAX_ITEMS

def fetch_news():
    """
    Fetch financial news headlines using NewsAPI.
    
    Returns:
        DataFrame: Contains headline, source, and publication date.
    """
    if not NEWS_API_KEY or NEWS_API_KEY == "9a4b8c56ef6a40559960d1e202381a4d":
        # Return sample data if API key is not set
        return get_sample_news()
    
    try:
        # Calculate date for the last 24 hours
        date_from = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Build the API URL
        url = "https://newsapi.org/v2/everything"
        params = {
            'q': NEWS_QUERY,
            'sources': NEWS_SOURCES,
            'language': NEWS_LANGUAGE,
            'from': date_from,
            'sortBy': 'publishedAt',
            'apiKey': NEWS_API_KEY
        }
        
        response = requests.get(url, params=params)
        data = response.json()
        
        if data.get('status') == 'ok':
            articles = data.get('articles', [])[:NEWS_MAX_ITEMS]
            
            news_data = []
            for article in articles:
                news_data.append({
                    'Headline': article.get('title', ''),
                    'Source': article.get('source', {}).get('name', ''),
                    'URL': article.get('url', ''),
                    'Published': article.get('publishedAt', '')
                })
            
            return pd.DataFrame(news_data)
        else:
            print(f"Error from NewsAPI: {data.get('message', 'Unknown error')}")
            return get_sample_news()
    
    except Exception as e:
        print(f"Error fetching news: {e}")
        return get_sample_news()

def get_sample_news():
    """
    Return sample news data when API is unavailable.
    
    Returns:
        DataFrame: Sample news headlines.
    """
    sample_data = [
        {
            'Headline': 'Fed signals potential rate cuts as inflation cools',
            'Source': 'Financial Times',
            'URL': 'https://www.ft.com/content/sample-1',
            'Published': '2023-06-14T14:30:00Z'
        },
        {
            'Headline': 'Tech stocks rally on AI optimism, Nasdaq hits new record',
            'Source': 'Bloomberg',
            'URL': 'https://www.bloomberg.com/content/sample-2',
            'Published': '2023-06-14T13:15:00Z'
        },
        {
            'Headline': 'Oil prices drop amid concerns over global demand',
            'Source': 'Wall Street Journal',
            'URL': 'https://www.wsj.com/content/sample-3',
            'Published': '2023-06-14T10:45:00Z'
        },
        {
            'Headline': 'Indian markets reach all-time high as foreign investments surge',
            'Source': 'Economic Times',
            'URL': 'https://economictimes.com/content/sample-4',
            'Published': '2023-06-14T09:30:00Z'
        },
        {
            'Headline': 'Global supply chain issues ease, retail stocks benefit',
            'Source': 'Business Insider',
            'URL': 'https://www.businessinsider.com/content/sample-5',
            'Published': '2023-06-14T08:20:00Z'
        }
    ]
    
    return pd.DataFrame(sample_data)