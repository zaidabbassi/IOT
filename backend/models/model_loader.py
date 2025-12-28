import os
import json
import logging
from typing import Dict
import xgboost as xgb

logger = logging.getLogger(__name__)


class ModelLoader:
    """
    Loads and manages the three XGBoost quantile regression models:
    - Lower quantile (0.15)
    - Mid quantile (0.5)
    - Upper quantile (0.85)
    """
    
    def __init__(self, models_dir: str = None):
        """
        Initialize the model loader
        
        Args:
            models_dir: Directory containing the model JSON files.
                       If None, will look in ../Models relative to backend directory
        """
        if models_dir is None:
            # Get the directory where this file is located (backend/models/)
            current_file_dir = os.path.dirname(os.path.abspath(__file__))
            # Go up to backend/, then up to IOT/, then into Models/
            backend_dir = os.path.dirname(current_file_dir)
            project_root = os.path.dirname(backend_dir)
            models_dir = os.path.join(project_root, "Models")
        
        self.models_dir = models_dir
        self.models: Dict[str, xgb.Booster] = {}
        self.models_loaded = False
        
        # Expected model files
        self.model_paths = {
            'lower': os.path.join(models_dir, 'solar_model_merged_lower.json'),
            'mid': os.path.join(models_dir, 'solar_model_merged_mid.json'),
            'upper': os.path.join(models_dir, 'solar_model_merged_upper.json')
        }
    
    def load_models(self):
        logger.info(f"Loading models from {self.models_dir}")
        
        # Check if models directory exists
        if not os.path.exists(self.models_dir):
            raise FileNotFoundError(
                f"Models directory not found: {self.models_dir}\n"
                f"Please ensure the Models folder exists with the required model files."
            )
        
        for quantile_name, model_path in self.model_paths.items():
            if not os.path.exists(model_path):
                # List available files to help debug
                available_files = os.listdir(self.models_dir) if os.path.exists(self.models_dir) else []
                raise FileNotFoundError(
                    f"Model file not found: {model_path}\n"
                    f"Available files in {self.models_dir}: {available_files}"
                )
            
            try:
                logger.info(f"Loading {quantile_name} quantile model from {model_path}")
                
                booster = xgb.Booster()
                booster.load_model(model_path)
                
                self.models[quantile_name] = booster
                logger.info(f"{quantile_name} model loaded successfully")
                
            except Exception as e:
                logger.error(f"Failed to load {quantile_name} model: {str(e)}")
                raise Exception(f"Failed to load {quantile_name} model from {model_path}: {str(e)}")
        
        self.models_loaded = True
        logger.info(f"All {len(self.models)} models loaded successfully")
    
    def predict(self, features, quantile: str = 'mid'):
        """
        Make a prediction using a specific quantile model
        
        Args:
            features: Feature array (shape: [n_samples, 9])
            quantile: Which quantile model to use ('lower', 'mid', 'upper')
        
        Returns:
            Predicted residual value(s)
        """
        if not self.models_loaded:
            raise RuntimeError("Models not loaded. Call load_models() first.")
        
        if quantile not in self.models:
            raise ValueError(f"Invalid quantile: {quantile}. Must be 'lower', 'mid', or 'upper'")
        
        # Convert to DMatrix for XGBoost
        dmatrix = xgb.DMatrix(features)
        
        # Make prediction
        prediction = self.models[quantile].predict(dmatrix)
        
        return prediction
    
    def predict_all_quantiles(self, features):
        """
        Make predictions using all three quantile models
        
        Args:
            features: Feature array (shape: [n_samples, 9])
        
        Returns:
            Dictionary with predictions from all three quantiles
        """
        if not self.models_loaded:
            raise RuntimeError("Models not loaded. Call load_models() first.")
        
        # Convert to DMatrix once for efficiency
        dmatrix = xgb.DMatrix(features)
        
        predictions = {}
        for quantile_name, model in self.models.items():
            predictions[quantile_name] = model.predict(dmatrix)
        
        return predictions
    
    def get_model_info(self):
        """
        Get information about the loaded models
        
        Returns:
            Dictionary with model information
        """
        if not self.models_loaded:
            return {"loaded": False, "message": "Models not loaded"}
        
        info = {
            "loaded": True,
            "quantiles": list(self.models.keys()),
            "model_paths": self.model_paths,
        }
        
        # Try to get feature names from the first model
        try:
            first_model = next(iter(self.models.values()))
            info["num_features"] = first_model.num_features()
        except:
            pass
        
        return info