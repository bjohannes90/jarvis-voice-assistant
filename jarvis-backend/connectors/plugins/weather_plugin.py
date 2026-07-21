"""Weather plugin for getting weather information."""

import logging
import os
from typing import Dict, Any
import requests

logger = logging.getLogger(__name__)


class WeatherPlugin:
    """Weather information plugin."""

    def __init__(self):
        """Initialize weather plugin."""
        self.api_key = os.getenv('WEATHER_API_KEY')
        self.api_url = "https://api.openweathermap.org/data/2.5"

    def get_weather(self, location: str) -> Dict[str, Any]:
        """Get weather for location.
        
        Args:
            location: City name or coordinates
        
        Returns:
            Weather data
        """
        try:
            if not self.api_key:
                return {'error': 'Weather API not configured'}
            
            url = f"{self.api_url}/weather?q={location}&appid={self.api_key}&units=imperial"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            return {
                'location': data.get('name'),
                'temperature': data['main'].get('temp'),
                'feels_like': data['main'].get('feels_like'),
                'humidity': data['main'].get('humidity'),
                'description': data['weather'][0].get('description'),
                'wind_speed': data['wind'].get('speed'),
                'forecast': 'Available on request'
            }
        except Exception as e:
            logger.error(f"Weather fetch failed: {str(e)}")
            return {'error': f'Weather fetch failed: {str(e)}'}
