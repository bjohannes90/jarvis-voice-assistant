"""Plugin router for executing external plugins and connectors."""

import logging
import os
from typing import Dict, List, Any, Callable
from importlib import import_module

logger = logging.getLogger(__name__)


class PluginRouter:
    """Routes queries to appropriate plugins/connectors."""

    def __init__(self):
        """Initialize plugin router."""
        self.plugins: Dict[str, Callable] = {}
        self._load_plugins()

    def _load_plugins(self):
        """Load available plugins."""
        # Weather plugin
        try:
            from .plugins.weather_plugin import WeatherPlugin
            weather = WeatherPlugin()
            self.plugins['weather'] = weather.get_weather
            logger.info("Loaded weather plugin")
        except Exception as e:
            logger.warning(f"Failed to load weather plugin: {str(e)}")
        
        # Calendar plugin
        try:
            from .plugins.calendar_plugin import CalendarPlugin
            calendar = CalendarPlugin()
            self.plugins['calendar'] = calendar.get_events
            logger.info("Loaded calendar plugin")
        except Exception as e:
            logger.warning(f"Failed to load calendar plugin: {str(e)}")
        
        # News plugin
        try:
            from .plugins.news_plugin import NewsPlugin
            news = NewsPlugin()
            self.plugins['news'] = news.get_news
            logger.info("Loaded news plugin")
        except Exception as e:
            logger.warning(f"Failed to load news plugin: {str(e)}")
        
        # Spotify plugin
        try:
            from .plugins.spotify_plugin import SpotifyPlugin
            spotify = SpotifyPlugin()
            self.plugins['spotify'] = spotify.get_current_track
            self.plugins['spotify_control'] = spotify.control_playback
            logger.info("Loaded Spotify plugin")
        except Exception as e:
            logger.warning(f"Failed to load Spotify plugin: {str(e)}")
        
        # Traffic plugin
        try:
            from .plugins.traffic_plugin import TrafficPlugin
            traffic = TrafficPlugin()
            self.plugins['traffic'] = traffic.get_commute_info
            logger.info("Loaded traffic plugin")
        except Exception as e:
            logger.warning(f"Failed to load traffic plugin: {str(e)}")

    def execute(self, plugin_name: str, query: str) -> Any:
        """Execute a plugin.
        
        Args:
            plugin_name: Name of plugin to execute
            query: Query/data to pass to plugin
        
        Returns:
            Plugin execution result
        """
        if plugin_name not in self.plugins:
            logger.warning(f"Plugin not found: {plugin_name}")
            return {'error': f'Plugin {plugin_name} not available'}
        
        try:
            plugin_func = self.plugins[plugin_name]
            result = plugin_func(query)
            logger.info(f"Plugin executed: {plugin_name}")
            return result
        except Exception as e:
            logger.error(f"Plugin execution failed: {plugin_name} - {str(e)}")
            return {'error': f'Plugin execution failed: {str(e)}'}

    def get_available_plugins(self) -> List[str]:
        """Get list of available plugins."""
        return list(self.plugins.keys())
