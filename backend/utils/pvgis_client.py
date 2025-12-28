import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import pandas as pd
import numpy as np
from functools import lru_cache
import pytz

logger = logging.getLogger(__name__)

try:
    from pvlib import iotools, location, clearsky
    PVLIB_AVAILABLE = True
except ImportError:
    PVLIB_AVAILABLE = False
    logger.warning("pvlib not installed. PVGIS integration will not work.")


class PVGISClient:
    """
    Client for fetching PVGIS solar production baseline data
    """
    
    def __init__(self):
        if not PVLIB_AVAILABLE:
            raise ImportError("pvlib is required for PVGIS integration. Install with: pip install pvlib")
        
        self.surface_tilt = 30
        self.surface_azimuth = 180
        self.peakpower = 1
        self.pvcalculation = True
    
    @lru_cache(maxsize=100)
    def _get_timezone(self, latitude: float, longitude: float) -> str:
        """
        Get timezone for given coordinates
        """
        try:
            from timezonefinder import TimezoneFinder
            tf = TimezoneFinder()
            tz_name = tf.timezone_at(lat=latitude, lng=longitude)
            return tz_name if tz_name else 'UTC'
        except Exception as e:
            logger.warning(f"TimezoneFinder failed: {e}, using UTC")
            return 'UTC'
    
    def fetch_pvgis_hourly(
        self,
        latitude: float,
        longitude: float,
        start: datetime,
        end: datetime
    ) -> pd.DataFrame:
        """
        Fetch PVGIS hourly data for a date range
        
        Args:
            latitude: Location latitude
            longitude: Location longitude
            start: Start datetime (UTC)
            end: End datetime (UTC)
        
        Returns:
            DataFrame with 'P' column (power in W) indexed by timestamp
        """
        try:
            logger.info(f"Fetching PVGIS data for ({latitude}, {longitude}) from {start} to {end}")
            
            data, inputs, metadata = iotools.get_pvgis_hourly(
                latitude=latitude,
                longitude=longitude,
                start=start,
                end=end,
                surface_tilt=self.surface_tilt,
                surface_azimuth=self.surface_azimuth,
                pvcalculation=self.pvcalculation,
                peakpower=self.peakpower,
                components=False,
                url='https://re.jrc.ec.europa.eu/api/v5_2/'
            )
            
            if data is None or data.empty:
                raise ValueError("PVGIS returned no data")
            
            tz_name = self._get_timezone(latitude, longitude)
            tz = pytz.timezone(tz_name)
            
            if data.index.tz is None:
                data.index = data.index.tz_localize('UTC')
            
            data.index = data.index.tz_convert(tz)
            
            data.index = data.index - pd.Timedelta(minutes=30)
            
            logger.info(f"PVGIS data fetched: {len(data)} records")
            
            return data
            
        except Exception as e:
            logger.error(f"PVGIS fetch failed: {str(e)}")
            raise
    
    def get_baseline_for_timestamp(
        self,
        latitude: float,
        longitude: float,
        timestamp: datetime
    ) -> float:
        """
        Get baseline power for a specific timestamp
        Uses clearsky model since PVGIS doesn't provide future/real-time data
        
        Args:
            latitude: Location latitude
            longitude: Location longitude
            timestamp: Target timestamp (UTC or timezone-aware)
        
        Returns:
            Baseline power in kW
        """
        try:
            logger.info(f"Getting baseline for timestamp: {timestamp}")
            
            baseline_kw = self.get_clearsky_fallback(
                latitude=latitude,
                longitude=longitude,
                timestamp=timestamp
            )
            
            return baseline_kw
                
        except Exception as e:
            logger.error(f"Error getting baseline for timestamp: {str(e)}")
            return 0.0
    
    def get_pvgis_annual_pvout(self, latitude: float, longitude: float) -> float:
        """
        Get annual PVOUT via PVGIS TMY
        Returns kWh/kWp/year for 1 kW peak
        """
        try:
            logger.info(f"Fetching PVGIS TMY annual data for ({latitude}, {longitude})")
            
            data, inputs, metadata = iotools.get_pvgis_tmy(
                latitude=latitude,
                longitude=longitude,
                surface_tilt=self.surface_tilt,
                surface_azimuth=self.surface_azimuth,
                peakpower=self.peakpower
            )
            
            if 'P' in data.columns:
                annual_kwh = data['P'].sum() / 1000.0
                logger.info(f"PVGIS TMY annual PVOUT: {annual_kwh:.0f} kWh/kWp/year")
                return float(annual_kwh)
            else:
                raise ValueError("PVGIS TMY data missing 'P' column")
            
        except Exception as e:
            logger.warning(f"PVGIS TMY failed, using latitude-based fallback: {str(e)}")
            fallback = 1800 + (abs(latitude) * 10)
            return float(fallback)


    def get_baseline_hourly(
        self,
        latitude: float,
        longitude: float,
        hours: int
    ) -> pd.DataFrame:
        """
        Get baseline forecast for next N hours using clearsky model
        PVGIS doesn't provide future data, so we use physics-based clearsky
        
        Args:
            latitude: Location latitude
            longitude: Location longitude
            hours: Number of hours to forecast
        
        Returns:
            DataFrame with baseline power (kW) indexed by UTC timestamp
        """
        try:
            logger.info(f"Generating clearsky baseline forecast for {hours} hours")
            
            loc = location.Location(latitude, longitude)
            
            # Generate times in UTC for consistency with weather API
            start = datetime.utcnow()
            times = pd.date_range(
                start=start,
                periods=hours,
                freq='h',
                tz='UTC'
            )
            
            # Get solar position and clearsky irradiance
            solar_position = loc.get_solarposition(times)
            clearsky_data = loc.get_clearsky(times)
            
            ghi = clearsky_data['ghi']
            zenith = solar_position['apparent_zenith']
            
            # Calculate plane-of-array irradiance with simple tilt correction
            aoi = np.abs(zenith - self.surface_tilt)
            aoi_factor = np.cos(np.radians(aoi))
            aoi_factor = np.clip(aoi_factor, 0, 1)
            
            poa_irradiance = ghi * aoi_factor
            
            # Convert to power (W) with 18% efficiency
            baseline_w = poa_irradiance * self.peakpower * 0.18
            
            # Zero out negative values (nighttime)
            baseline_w = baseline_w.clip(lower=0.0)
            
            # Create result DataFrame with kW values
            result = pd.DataFrame({
                'P_kw': baseline_w / 1000.0
            }, index=times)
            
            logger.info(f"Clearsky baseline forecast generated: {len(result)} hours, peak: {result['P_kw'].max():.3f} kW")
            
            return result
            
        except Exception as e:
            logger.error(f"Error generating clearsky baseline: {str(e)}", exc_info=True)
            raise
    
    def get_clearsky_fallback(
        self,
        latitude: float,
        longitude: float,
        timestamp: datetime
    ) -> float:
        """
        Fallback to pvlib clearsky model if PVGIS fails
        
        Args:
            latitude: Location latitude
            longitude: Location longitude
            timestamp: Target timestamp (UTC or timezone-aware)
        
        Returns:
            Baseline power in kW
        """
        try:
            loc = location.Location(latitude, longitude)
            
            # Ensure timestamp is UTC
            if timestamp.tzinfo is None:
                timestamp = pytz.utc.localize(timestamp)
            else:
                timestamp = timestamp.astimezone(pytz.utc)
            
            # Create hourly time point
            times = pd.DatetimeIndex([timestamp.replace(minute=0, second=0, microsecond=0)])
            times = times.tz_localize('UTC')
            
            # Get solar position and clearsky data
            solar_position = loc.get_solarposition(times)
            cs = loc.get_clearsky(times)
            
            ghi = cs['ghi'].iloc[0]
            zenith = solar_position['apparent_zenith'].iloc[0]
            
            # Return 0 if sun is below horizon
            if zenith > 90:
                return 0.0
            
            # Calculate plane-of-array irradiance
            aoi = abs(zenith - self.surface_tilt)
            aoi_factor = max(0.0, np.cos(np.radians(aoi)))
            
            poa_irradiance = ghi * aoi_factor
            baseline_w = poa_irradiance * self.peakpower * 0.18
            baseline_kw = baseline_w / 1000.0
            
            logger.info(f"Clearsky fallback baseline: {baseline_kw:.3f} kW at zenith {zenith:.1f}°")
            return max(0.0, float(baseline_kw))
            
        except Exception as e:
            logger.warning(f"Clearsky fallback failed: {str(e)}", exc_info=True)
            return 0.0
    
    def get_annual_estimate(
        self,
        latitude: float,
        longitude: float,
        daily_mean_kwh: float
    ) -> float:
        """
        Estimate annual production based on daily mean
        
        Args:
            latitude: Location latitude
            longitude: Location longitude
            daily_mean_kwh: Mean daily production in kWh
        
        Returns:
            Estimated annual production in kWh/year
        """
        try:
            data, inputs, metadata = iotools.get_pvgis_tmy(
                latitude=latitude,
                longitude=longitude,
                surface_tilt=self.surface_tilt,
                surface_azimuth=self.surface_azimuth,
                peakpower=self.peakpower
            )
            
            if 'P' in data.columns:
                annual_kwh = (data['P'].sum() / 1000.0)
                seasonal_factor = annual_kwh / (daily_mean_kwh * 365)
                
                estimated_annual = daily_mean_kwh * 365 * seasonal_factor
                
                logger.info(f"Annual estimate: {estimated_annual:.2f} kWh/year (factor: {seasonal_factor:.3f})")
                return float(estimated_annual)
            else:
                return daily_mean_kwh * 365
                
        except Exception as e:
            logger.warning(f"TMY fetch failed, using simple estimate: {str(e)}")
            return daily_mean_kwh * 365