import httpx
from datetime import datetime
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class WeatherAPIClient:
    """
    Client for fetching weather data from Open-Meteo API
    https://open-meteo.com/
    """
    
    def __init__(self, base_url: str = "https://api.open-meteo.com/v1"):
        """
        Initialize the weather API client
        
        Args:
            base_url: Base URL for the Open-Meteo API
        """
        self.base_url = base_url
        self.timeout = 30.0
    
    async def fetch_weather_data(
        self,
        latitude: float,
        longitude: float,
        timestamp: Optional[datetime] = None
    ) -> Dict[str, float]:
        """
        Fetch current weather data from Open-Meteo API
        
        Args:
            latitude: Latitude of the location
            longitude: Longitude of the location
            timestamp: Specific timestamp (if None, uses current weather)
        
        Returns:
            Dictionary with the 5 required weather features:
            - temperature (°C)
            - relative_humidity (%)
            - cloud_coverage (%)
            - visibility (km)
            - wind_speed (m/s)
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Use current weather endpoint
                url = f"{self.base_url}/forecast"
                
                # Parameters for Open-Meteo API
                params = {
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": [
                        "temperature_2m",
                        "relative_humidity_2m",
                        "cloud_cover",
                        "visibility",
                        "wind_speed_10m"
                    ],
                    "temperature_unit": "celsius",
                    "wind_speed_unit": "ms",
                    "timezone": "auto"
                }
                
                logger.info(f"Fetching weather data for ({latitude}, {longitude})")
                
                response = await client.get(url, params=params)
                response.raise_for_status()
                
                data = response.json()
                
                # Extract current weather data
                current = data.get("current", {})
                
                # Map to our required features
                weather_data = {
                    "temperature": current.get("temperature_2m", 0.0),
                    "relative_humidity": current.get("relative_humidity_2m", 0.0),
                    "cloud_coverage": current.get("cloud_cover", 0.0),
                    "visibility": current.get("visibility", 10000.0) / 1000.0,  # Convert m to km
                    "wind_speed": current.get("wind_speed_10m", 0.0)
                }
                
                logger.info(f"Weather data fetched successfully: {weather_data}")
                
                return weather_data
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching weather data: {e}")
            raise Exception(f"Weather API error: {e.response.status_code}")
        except httpx.RequestError as e:
            logger.error(f"Request error fetching weather data: {e}")
            raise Exception(f"Weather API request failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error fetching weather data: {e}")
            raise
    
    async def fetch_hourly_forecast(
        self,
        latitude: float,
        longitude: float,
        hours: int = 144
    ) -> list:
        """
        Fetch hourly forecast data for the next N hours
        
        Args:
            latitude: Latitude of the location
            longitude: Longitude of the location
            hours: Number of hours to forecast (max 168 = 7 days)
        
        Returns:
            List of hourly weather data dictionaries with timestamps
        """
        try:
            hours = min(hours, 168)
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/forecast"
                
                params = {
                    "latitude": latitude,
                    "longitude": longitude,
                    "hourly": [
                        "temperature_2m",
                        "relative_humidity_2m",
                        "cloud_cover",
                        "visibility",
                        "wind_speed_10m"
                    ],
                    "temperature_unit": "celsius",
                    "wind_speed_unit": "ms",
                    "forecast_days": min(7, (hours // 24) + 1),
                    "timezone": "UTC"
                }
                
                logger.info(f"Fetching {hours} hour forecast for ({latitude}, {longitude})")
                
                response = await client.get(url, params=params)
                response.raise_for_status()
                
                data = response.json()
                hourly = data.get("hourly", {})
                
                times = hourly.get("time", [])
                temperatures = hourly.get("temperature_2m", [])
                humidities = hourly.get("relative_humidity_2m", [])
                clouds = hourly.get("cloud_cover", [])
                visibilities = hourly.get("visibility", [])
                wind_speeds = hourly.get("wind_speed_10m", [])
                
                forecast_data = []
                for i in range(min(hours, len(times))):
                    forecast_data.append({
                        "timestamp": times[i],
                        "temperature": temperatures[i] if temperatures[i] is not None else 0.0,
                        "relative_humidity": humidities[i] if humidities[i] is not None else 0.0,
                        "cloud_coverage": clouds[i] if clouds[i] is not None else 0.0,
                        "visibility": (visibilities[i] / 1000.0) if visibilities[i] else 10.0,
                        "wind_speed": wind_speeds[i] if wind_speeds[i] is not None else 0.0
                    })
                
                logger.info(f"Fetched {len(forecast_data)} hourly forecasts")
                
                return forecast_data
                
        except Exception as e:
            logger.error(f"Error fetching hourly forecast: {e}")
            raise
    
    def validate_coordinates(self, latitude: float, longitude: float) -> bool:
        """
        Validate geographic coordinates
        
        Args:
            latitude: Latitude (-90 to 90)
            longitude: Longitude (-180 to 180)
        
        Returns:
            True if valid, raises ValueError otherwise
        """
        if not -90 <= latitude <= 90:
            raise ValueError(f"Invalid latitude: {latitude}. Must be between -90 and 90")
        
        if not -180 <= longitude <= 180:
            raise ValueError(f"Invalid longitude: {longitude}. Must be between -180 and 180")
        
        return True
