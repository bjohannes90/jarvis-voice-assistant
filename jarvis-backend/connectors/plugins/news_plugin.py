"""News plugin for getting news updates."""

import logging
import os
from typing import Dict, List, Any
import requests

logger = logging.getLogger(__name__)


class NewsPlugin:
    """News plugin for fetching news articles."""

    def __init__(self):
        """Initialize news plugin."""
        self.api_key = os.getenv('NEWS_API_KEY')
        self.api_url = "https://newsapi.org/v2"

    def get_news(self, category: str = 'general') -> Dict[str, Any]:
        """Get news articles.
        
        Args:
            category: News category (general, technology, sports, etc.)
        
        Returns:
            News articles
        """
        try:
            if not self.api_key:
                return {'error': 'News API not configured'}
            
            url = f"{self.api_url}/top-headlines?category={category}&apiKey={self.api_key}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            articles = data.get('articles', [])[:5]  # Top 5
            
            return {
                'articles': [
                    {
                        'title': article.get('title'),
                        'description': article.get('description'),
                        'source': article.get('source', {}).get('name')
                    }
                    for article in articles
                ]
            }
        except Exception as e:
            logger.error(f"News fetch failed: {str(e)}")
            return {'error': f'News fetch failed: {str(e)}'}
