from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Optional, List
import numpy as np
from datetime import datetime
import logging
import os
import xgboost as xgb
import pytz

from models.model_loader import ModelLoader
from utils.feature_engineering import FeatureEngineer
from utils.weather_api import WeatherAPIClient
from utils.pvgis_client import PVGISClient  # ADD THIS IMPORT

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Solar Energy Forecasting API",
    description="Real-time solar energy predictions using XGBoost Quantile Regressors",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

model_loader = None
feature_engineer = None
weather_client = None
pvgis_client = None  # ADD THIS GLOBAL VARIABLE


@app.on_event("startup")
async def startup_event():
    global model_loader, feature_engineer, weather_client, pvgis_client  # ADD pvgis_client HERE
    
    logger.info("Starting Solar Energy Forecasting API...")
    
    try:
        logger.info("Loading XGBoost models...")
        
        # Get the correct path to Models directory (one level up from backend)
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(backend_dir)
        models_path = os.path.join(project_root, "Models")
        
        logger.info(f"Models directory path: {models_path}")
        
        model_loader = ModelLoader(models_dir=models_path)
        model_loader.load_models()
        logger.info(f"Loaded {len(model_loader.models)} models successfully")
        
        feature_engineer = FeatureEngineer()
        logger.info("Feature engineer initialized")
        
        weather_client = WeatherAPIClient()
        logger.info("Weather API client initialized")
        
        # ADD PVGIS CLIENT INITIALIZATION
        try:
            pvgis_client = PVGISClient()
            logger.info("PVGIS client initialized successfully")
        except ImportError as e:
            logger.warning(f"PVGIS client not available: {str(e)}")
            pvgis_client = None
        
        logger.info("Server startup complete")
        
    except Exception as e:
        logger.error(f"Startup failed: {str(e)}")
        raise


class PredictionRequest(BaseModel):
    """Request model for solar energy prediction"""
    latitude: float
    longitude: float
    timestamp: Optional[str] = None  # ISO format, defaults to current time
    
    class Config:
        json_schema_extra = {
            "example": {
                "latitude": 33.4484,
                "longitude": -112.0740,
                "timestamp": "2025-12-26T14:30:00"
            }
        }


class ForecastRequest(BaseModel):
    """Request model for multi-hour forecast"""
    latitude: float
    longitude: float
    hours: Optional[int] = 144
    
    class Config:
        json_schema_extra = {
            "example": {
                "latitude": 33.4484,
                "longitude": -112.0740,
                "hours": 144
            }
        }


class PredictionResponse(BaseModel):
    timestamp: str
    location: Dict[str, float]
    weather: Dict[str, float]
    features: Dict[str, float]
    predictions: Dict[str, float]
    baseline_pvgis: Optional[float] = None
    hybrid_predictions: Optional[Dict[str, float]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2025-12-26T14:30:00",
                "location": {"latitude": 33.4484, "longitude": -112.0740},
                "weather": {
                    "temperature": 25.5,
                    "relative_humidity": 45.0,
                    "cloud_coverage": 20.0,
                    "visibility": 10.0,
                    "wind_speed": 3.5
                },
                "features": {
                    "Temperature": 25.5,
                    "Relative humidity": 45.0,
                    "Cloud coverage": 20.0,
                    "Visibility": 10.0,
                    "Wind speed": 3.5,
                    "hour_sin": 0.866,
                    "hour_cos": 0.5,
                    "doy_sin": 0.707,
                    "doy_cos": 0.707
                },
                "predictions": {
                    "lower": 0.45,
                    "mid": 0.51,
                    "upper": 0.57
                },
                "baseline_pvgis": 0.48,
                "hybrid_predictions": {
                    "lower": 0.93,
                    "mid": 0.99,
                    "upper": 1.05
                }
            }
        }


class DailyPrediction(BaseModel):
    date: str
    predictions: Dict[str, float]
    hybrid_predictions: Optional[Dict[str, float]] = None
    baseline_daily_kwh: Optional[float] = None
    hours_in_day: int


class ForecastResponse(BaseModel):
    location: Dict[str, float]
    forecast_days: int
    daily_predictions: List[DailyPrediction]
    estimated_annual_kwh: Optional[float] = None


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Solar Energy Forecasting API",
        "version": "1.0.0",
        "status": "operational",
        "models_loaded": model_loader.models_loaded if model_loader else False,
        "endpoints": {
            "predict": "/api/v1/predict",
            "forecast": "/api/v1/forecast",
            "health": "/health",
            "docs": "/docs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "models_loaded": model_loader.models_loaded if model_loader else False,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/api/v1/info")
async def model_info():
    """Get information about loaded models and expected features"""
    if not model_loader or not model_loader.models_loaded:
        raise HTTPException(status_code=503, detail="Models not loaded")
    
    return {
        "models_loaded": True,
        "quantiles": list(model_loader.models.keys()),
        "model_paths": model_loader.model_paths,
        "expected_features": feature_engineer.get_feature_names(),
        "feature_count": 9
    }


@app.post("/api/v1/predict", response_model=PredictionResponse)
async def predict_solar_energy(request: PredictionRequest):
    """
    Main prediction endpoint for solar energy forecasting
    
    This endpoint:
    1. Fetches real-time weather data from Open-Meteo API
    2. Engineers the 9 required features
    3. Predicts residuals using three quantile regressors
    4. Calculates hybrid predictions (baseline + residuals)
    
    Returns predictions for lower (0.15), mid (0.5), and upper (0.85) quantiles
    """
    
    try:
        # Parse timestamp
        if request.timestamp:
            try:
                dt = datetime.fromisoformat(request.timestamp.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid timestamp format. Use ISO format (e.g., 2025-12-26T14:30:00)")
        else:
            dt = datetime.utcnow()
        
        logger.info(f"Prediction request for ({request.latitude}, {request.longitude}) at {dt}")
        
        # Fetch weather data
        weather_data = await weather_client.fetch_weather_data(
            latitude=request.latitude,
            longitude=request.longitude,
            timestamp=dt
        )
        
        # Create feature vector
        features = feature_engineer.create_feature_vector(
            weather_data=weather_data,
            timestamp=dt
        )
        
        # Validate feature count
        if len(features) != 9:
            raise ValueError(f"Expected 9 features, got {len(features)}")
        
        # Convert to numpy array for prediction
        feature_array = np.array([list(features.values())]).astype(np.float32)
        feature_names = list(features.keys())
        
        # Get predictions from all three quantile models
        predictions = {}
        for quantile_name, model in model_loader.models.items():
            dmatrix = xgb.DMatrix(feature_array, feature_names=feature_names)
            power = model.predict(dmatrix)[0]
            predictions[quantile_name] = max(0.0, float(power))
        
        baseline_pvgis = None
        hybrid_predictions = None
        
        if pvgis_client:
            try:
                baseline_pvgis = pvgis_client.get_baseline_for_timestamp(
                    latitude=request.latitude,
                    longitude=request.longitude,
                    timestamp=dt
                )
                
                hybrid_predictions = {
                    'lower': max(0.0, baseline_pvgis + predictions['lower']),
                    'mid': max(0.0, baseline_pvgis + predictions['mid']),
                    'upper': max(0.0, baseline_pvgis + predictions['upper'])
                }
                
                logger.info(f"PVGIS baseline: {baseline_pvgis:.3f} kW")
                logger.info(f"Hybrid predictions: Lower={hybrid_predictions['lower']:.3f}kW, Mid={hybrid_predictions['mid']:.3f}kW, Upper={hybrid_predictions['upper']:.3f}kW")
                
            except Exception as e:
                logger.warning(f"PVGIS baseline calculation failed: {str(e)}")
        
        logger.info(f"Prediction complete: Lower={predictions['lower']:.3f}kW, Mid={predictions['mid']:.3f}kW, Upper={predictions['upper']:.3f}kW")
        
        # Build response
        response = PredictionResponse(
            timestamp=dt.isoformat(),
            location={
                "latitude": request.latitude,
                "longitude": request.longitude
            },
            weather=weather_data,
            features=features,
            predictions=predictions,
            baseline_pvgis=baseline_pvgis,
            hybrid_predictions=hybrid_predictions
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.post("/api/v1/forecast", response_model=ForecastResponse)
async def forecast_solar_energy(request: ForecastRequest):
    """
    Forecast solar energy for multiple days into the future
    
    Fetches hourly weather forecasts and predicts power output for each hour,
    then aggregates by day and calculates mean for each quantile (lower, mid, upper).
    Maximum 168 hours (7 days) supported by Open-Meteo API.
    
    Returns:
        Daily mean predictions for lower, mid, and upper quantiles
    """
    
    try:
        hours = min(max(1, request.hours), 168)
        
        logger.info(f"Forecast request for ({request.latitude}, {request.longitude}), {hours} hours")
        
        # Fetch hourly weather forecast
        hourly_weather = await weather_client.fetch_hourly_forecast(
            latitude=request.latitude,
            longitude=request.longitude,
            hours=hours
        )
        
        # Fetch PVGIS baseline data
        pvgis_baselines = {}
        if pvgis_client:
            try:
                logger.info("Fetching PVGIS clearsky baseline data...")
                pvgis_data = pvgis_client.get_baseline_hourly(
                    latitude=request.latitude,
                    longitude=request.longitude,
                    hours=hours
                )
                
                # Convert index to timezone-naive UTC for easier matching
                for idx, row in pvgis_data.iterrows():
                    # Normalize to UTC and remove timezone info for consistent matching
                    if idx.tzinfo is not None:
                        idx_utc = idx.astimezone(pytz.utc).replace(tzinfo=None)
                    else:
                        idx_utc = idx
                    
                    timestamp_key = idx_utc.strftime('%Y-%m-%dT%H:00:00')
                    pvgis_baselines[timestamp_key] = row['P_kw']
                
                logger.info(f"PVGIS baseline data fetched: {len(pvgis_baselines)} records")
                logger.info(f"Sample baseline keys: {list(pvgis_baselines.keys())[:3]}")
            except Exception as e:
                logger.error(f"PVGIS baseline fetch failed: {str(e)}", exc_info=True)
                pvgis_baselines = {}
        
        daily_data = {}
        
        # Process each hour
        for hourly_data in hourly_weather:
            dt = datetime.fromisoformat(hourly_data["timestamp"])
            
            # Normalize to UTC for consistent matching
            if dt.tzinfo is not None:
                dt_utc = dt.astimezone(pytz.utc).replace(tzinfo=None)
            else:
                dt_utc = dt
            
            date_key = dt_utc.date().isoformat()
            
            weather_features = {
                "temperature": hourly_data["temperature"],
                "relative_humidity": hourly_data["relative_humidity"],
                "cloud_coverage": hourly_data["cloud_coverage"],
                "visibility": hourly_data["visibility"],
                "wind_speed": hourly_data["wind_speed"]
            }
            
            # Create feature vector
            features = feature_engineer.create_feature_vector(
                weather_data=weather_features,
                timestamp=dt_utc
            )
            
            if len(features) != 9:
                logger.warning(f"Skipping hour {dt_utc}: invalid feature count")
                continue
            
            # Prepare features for prediction
            feature_array = np.array([list(features.values())]).astype(np.float32)
            feature_names = list(features.keys())
            
            # Get residual predictions from all three quantile models
            predictions = {}
            for quantile_name, model in model_loader.models.items():
                dmatrix = xgb.DMatrix(feature_array, feature_names=feature_names)
                power = model.predict(dmatrix)[0]
                predictions[quantile_name] = max(0.0, float(power))
            
            # Get PVGIS baseline for this hour
            baseline_kw = 0.0
            if pvgis_baselines:
                # Create matching key (hour-aligned)
                timestamp_key = dt_utc.strftime('%Y-%m-%dT%H:00:00')
                
                if timestamp_key in pvgis_baselines:
                    baseline_kw = float(pvgis_baselines[timestamp_key])
                    logger.debug(f"Matched baseline for {timestamp_key}: {baseline_kw:.3f} kW")
                else:
                    logger.debug(f"No baseline match for {timestamp_key}")
            
            # Initialize daily data structure
            if date_key not in daily_data:
                daily_data[date_key] = {
                    'lower': [], 
                    'mid': [], 
                    'upper': [],
                    'baseline': [],
                    'hybrid_lower': [],
                    'hybrid_mid': [],
                    'hybrid_upper': []
                }
            
            # Append hourly data
            daily_data[date_key]['lower'].append(predictions['lower'])
            daily_data[date_key]['mid'].append(predictions['mid'])
            daily_data[date_key]['upper'].append(predictions['upper'])
            daily_data[date_key]['baseline'].append(baseline_kw)
            daily_data[date_key]['hybrid_lower'].append(baseline_kw + predictions['lower'])
            daily_data[date_key]['hybrid_mid'].append(baseline_kw + predictions['mid'])
            daily_data[date_key]['hybrid_upper'].append(baseline_kw + predictions['upper'])
        
        # Aggregate daily predictions
        daily_predictions = []
        total_mid_kwh = 0.0
        
        for date_key in sorted(daily_data.keys()):
            day_data = daily_data[date_key]
            
            # Sum hourly residuals to get daily residual kWh
            daily_residual_kwh = {
                'lower': float(np.sum(day_data['lower'])),
                'mid': float(np.sum(day_data['mid'])),
                'upper': float(np.sum(day_data['upper']))
            }
            
            # Sum hourly baselines to get daily baseline kWh
            daily_baseline_kwh = float(np.sum(day_data['baseline']))
            
            # Calculate hybrid predictions (baseline + residuals)
            daily_hybrid_kwh = {
                'lower': max(0.0, float(np.sum(day_data['hybrid_lower']))),
                'mid': max(0.0, float(np.sum(day_data['hybrid_mid']))),
                'upper': max(0.0, float(np.sum(day_data['hybrid_upper'])))
            }
            
            # Use hybrid for annual estimate calculation
            total_mid_kwh += daily_hybrid_kwh['mid']
            
            logger.info(f"Day {date_key}: Baseline={daily_baseline_kwh:.2f} kWh, Hybrid mid={daily_hybrid_kwh['mid']:.2f} kWh")
            
            daily_predictions.append(DailyPrediction(
                date=date_key,
                predictions=daily_residual_kwh,
                hybrid_predictions=daily_hybrid_kwh,
                baseline_daily_kwh=daily_baseline_kwh if daily_baseline_kwh > 0 else None,
                hours_in_day=len(day_data['lower'])
            ))
        
        # Calculate annual estimate
        estimated_annual_kwh = None
        if pvgis_client and len(daily_predictions) > 0:
            try:
                # 1. Calculate daily mean hybrid production from test period
                daily_mean_kwh = total_mid_kwh / len(daily_predictions)
                
                # 2. Get PVGIS annual PVOUT (reliable reference)
                pvgis_annual_kwh = pvgis_client.get_pvgis_annual_pvout(
                    latitude=request.latitude,
                    longitude=request.longitude
                )
                
                # 3. Calculate correction ratio based on test period
                pvgis_period_mean = np.mean([dp.baseline_daily_kwh or 0 for dp in daily_predictions])
                if pvgis_period_mean > 0:
                    correction_ratio = daily_mean_kwh / pvgis_period_mean
                else:
                    correction_ratio = 1.0
                
                # 4. Apply correction to PVGIS annual
                estimated_annual_kwh = max(1000, pvgis_annual_kwh * correction_ratio)
                
                logger.info(f"Annual estimate calculation:")
                logger.info(f"  Daily mean (test): {daily_mean_kwh:.2f} kWh/day")
                logger.info(f"  PVGIS period mean: {pvgis_period_mean:.2f} kWh/day")
                logger.info(f"  Correction ratio: {correction_ratio:.3f}")
                logger.info(f"  PVGIS annual: {pvgis_annual_kwh:.0f} kWh/year")
                logger.info(f"  Estimated annual: {estimated_annual_kwh:.0f} kWh/year")
                
            except Exception as e:
                logger.warning(f"Annual estimate calculation failed: {str(e)}")
                try:
                    estimated_annual_kwh = pvgis_client.get_pvgis_annual_pvout(
                        latitude=request.latitude,
                        longitude=request.longitude
                    )
                    logger.info(f"Fallback to PVGIS annual: {estimated_annual_kwh:.0f} kWh/year")
                except:
                    estimated_annual_kwh = None
        
        logger.info(f"Forecast complete: {len(daily_predictions)} days, annual estimate: {estimated_annual_kwh:.2f} kWh/year" if estimated_annual_kwh else "Forecast complete (no annual estimate)")
        
        return ForecastResponse(
            location={
                "latitude": request.latitude,
                "longitude": request.longitude
            },
            forecast_days=len(daily_predictions),
            daily_predictions=daily_predictions,
            estimated_annual_kwh=estimated_annual_kwh
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Forecast error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Forecast failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")