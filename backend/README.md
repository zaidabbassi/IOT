# Solar Energy Forecasting API

Simple FastAPI backend for solar energy predictions using three XGBoost Quantile Regressors.

## Structure

```
backend/
├── main.py                      # FastAPI application
├── models/
│   └── model_loader.py         # Load XGBoost models
├── utils/
│   ├── feature_engineering.py  # Create 9-feature vectors
│   └── weather_api.py          # Open-Meteo API client
├── requirements.txt
└── test_api.py
```

## Installation

```bash
cd backend
pip install -r requirements.txt
```

## Run Server

```bash
python main.py
```

Server runs at: http://localhost:8000

## API Endpoints

### Prediction Endpoint

```http
POST /api/v1/predict
```

**Request:**
```json
{
  "latitude": 33.4484,
  "longitude": -112.0740,
  "timestamp": "2025-12-26T14:30:00"
}
```

**Response:**
```json
{
  "timestamp": "2025-12-26T14:30:00",
  "location": {"latitude": 33.4484, "longitude": -112.074},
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
    "lower": 450.0,
    "mid": 510.0,
    "upper": 570.0
  }
}
```

## Features

The model requires exactly 9 features:
- Temperature (C)
- Relative humidity (%)
- Cloud coverage (%)
- Visibility (km)
- Wind speed (m/s)
- hour_sin, hour_cos (cyclical hour encoding)
- doy_sin, doy_cos (cyclical day-of-year encoding)

## Testing

Run automated tests:
```bash
python test_api.py
```

Test with curl:
```bash
curl -X POST http://localhost:8000/api/v1/predict -H "Content-Type: application/json" -d "{\"latitude\": 33.4484, \"longitude\": -112.0740}"
```

## Swagger UI

Interactive API documentation: http://localhost:8000/docs

