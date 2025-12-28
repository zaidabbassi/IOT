import numpy as np
from datetime import datetime
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class FeatureEngineer:
    """
    Handles feature engineering for solar energy prediction
    
    Creates exactly 9 features:
    1. Temperature (°C)
    2. Relative humidity (%)
    3. Cloud coverage (%)
    4. Visibility (km)
    5. Wind speed (m/s)
    6. hour_sin (cyclical hour encoding)
    7. hour_cos (cyclical hour encoding)
    8. doy_sin (cyclical day-of-year encoding)
    9. doy_cos (cyclical day-of-year encoding)
    """
    
    def __init__(self):
        """Initialize the feature engineer"""
        self.feature_names = [
            'Temperature',
            'Relative humidity',
            'Cloud coverage',
            'Visibility',
            'Wind speed',
            'hour_sin',
            'hour_cos',
            'doy_sin',
            'doy_cos'
        ]
    
    def create_feature_vector(self, weather_data: Dict, timestamp: datetime) -> Dict[str, float]:
        """
        Create the 9-feature vector from weather data and timestamp
        
        Args:
            weather_data: Dictionary with weather variables
            timestamp: datetime object for time encoding
        
        Returns:
            Dictionary with exactly 9 features in the correct order
        """
        # Extract weather features
        temperature = weather_data.get('temperature', 0.0)
        relative_humidity = weather_data.get('relative_humidity', 0.0)
        cloud_coverage = weather_data.get('cloud_coverage', 0.0)
        visibility = weather_data.get('visibility', 0.0)
        wind_speed = weather_data.get('wind_speed', 0.0)
        
        # Calculate cyclical time features
        hour_sin, hour_cos = self._encode_hour(timestamp)
        doy_sin, doy_cos = self._encode_day_of_year(timestamp)
        
        # Create feature dictionary in exact order
        features = {
            'Temperature': float(temperature),
            'Relative humidity': float(relative_humidity),
            'Cloud coverage': float(cloud_coverage),
            'Visibility': float(visibility),
            'Wind speed': float(wind_speed),
            'hour_sin': float(hour_sin),
            'hour_cos': float(hour_cos),
            'doy_sin': float(doy_sin),
            'doy_cos': float(doy_cos)
        }
        
        logger.debug(f"Created feature vector: {features}")
        
        return features
    
    def _encode_hour(self, dt: datetime) -> tuple:
        """
        Encode hour of day as cyclical features using sine and cosine
        
        Args:
            dt: datetime object
        
        Returns:
            (hour_sin, hour_cos) tuple
        """
        # Convert hour to 0-23 range with fractional minutes
        hour_decimal = dt.hour + dt.minute / 60.0 + dt.second / 3600.0
        
        # Encode as sine and cosine (24-hour period)
        hour_sin = np.sin(2 * np.pi * hour_decimal / 24.0)
        hour_cos = np.cos(2 * np.pi * hour_decimal / 24.0)
        
        return hour_sin, hour_cos
    
    def _encode_day_of_year(self, dt: datetime) -> tuple:
        """
        Encode day of year as cyclical features using sine and cosine
        
        Args:
            dt: datetime object
        
        Returns:
            (doy_sin, doy_cos) tuple
        """
        # Get day of year (1-365 or 1-366 for leap years)
        day_of_year = dt.timetuple().tm_yday
        
        # Determine if leap year
        year = dt.year
        is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
        days_in_year = 366 if is_leap else 365
        
        # Encode as sine and cosine
        doy_sin = np.sin(2 * np.pi * day_of_year / days_in_year)
        doy_cos = np.cos(2 * np.pi * day_of_year / days_in_year)
        
        return doy_sin, doy_cos
    
    def get_feature_names(self) -> list:
        """
        Get the list of feature names in order
        
        Returns:
            List of 9 feature names
        """
        return self.feature_names.copy()
    
    def validate_features(self, features: Dict[str, float]) -> bool:
        """
        Validate that features dictionary has correct structure
        
        Args:
            features: Dictionary of features
        
        Returns:
            True if valid, raises ValueError otherwise
        """
        if len(features) != 9:
            raise ValueError(f"Expected 9 features, got {len(features)}")
        
        for expected_name in self.feature_names:
            if expected_name not in features:
                raise ValueError(f"Missing feature: {expected_name}")
        
        # Check for valid values (no NaN or Inf)
        for name, value in features.items():
            if not np.isfinite(value):
                raise ValueError(f"Invalid value for {name}: {value}")
        
        return True


def encode_cyclical_feature(value: float, max_value: float) -> tuple:
    """
    Utility function to encode any cyclical feature
    
    Args:
        value: The value to encode
        max_value: The maximum value in the cycle
    
    Returns:
        (sin, cos) tuple
    """
    sin_value = np.sin(2 * np.pi * value / max_value)
    cos_value = np.cos(2 * np.pi * value / max_value)
    return sin_value, cos_value
