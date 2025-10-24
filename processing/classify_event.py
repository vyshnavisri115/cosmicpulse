#!/usr/bin/env python3
"""
Event Classification Module
Machine learning-based classification of cosmic events
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
import logging
from pathlib import Path
import pickle
import json
from datetime import datetime

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix
import joblib

logger = logging.getLogger(__name__)

class EventClassifier:
    """Machine learning classifier for cosmic events"""
    
    def __init__(self, model_type: str = "random_forest", data_dir: str = "data"):
        self.model_type = model_type
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # Model components
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        
        # Feature names
        self.feature_names = [
            'stream_encoded',
            'p_area_sqdeg',
            'energy_log',
            'signal_duration_log',
            'frequency_band_encoded',
            'sky_location_variance',
            'ra_std',
            'dec_std',
            'revision_count',
            'has_skymap',
            'detection_significance',
            'snr',
            'mass1',
            'mass2',
            'distance_log'
        ]
        
        # Event types we can classify
        self.event_types = ["BH-BH", "NS-NS", "NS-BH", "GRB", "SOLAR", "BURST", "UNKNOWN"]
        
        # Load or create model
        self._load_or_create_model()
    
    def _load_or_create_model(self):
        """Load existing model or create a new one"""
        model_path = self.data_dir / f"event_classifier_{self.model_type}.pkl"
        scaler_path = self.data_dir / f"event_scaler_{self.model_type}.pkl"
        encoder_path = self.data_dir / f"event_encoder_{self.model_type}.pkl"
        
        try:
            if model_path.exists() and scaler_path.exists() and encoder_path.exists():
                self.model = joblib.load(model_path)
                self.scaler = joblib.load(scaler_path)
                self.label_encoder = joblib.load(encoder_path)
                logger.info(f"Loaded existing {self.model_type} model")
            else:
                logger.info(f"Creating new {self.model_type} model")
                self._create_model()
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            self._create_model()
    
    def _create_model(self):
        """Create and train a new model"""
        # Create model based on type
        if self.model_type == "random_forest":
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                class_weight='balanced'
            )
        elif self.model_type == "logistic_regression":
            self.model = LogisticRegression(
                random_state=42,
                max_iter=1000,
                class_weight='balanced'
            )
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
        
        # Generate training data
        X, y = self._generate_training_data()
        
        # Fit scaler and encoder
        self.scaler.fit(X)
        self.label_encoder.fit(y)
        
        # Transform data
        X_scaled = self.scaler.transform(X)
        y_encoded = self.label_encoder.transform(y)
        
        # Train model
        self.model.fit(X_scaled, y_encoded)
        
        # Save model
        self._save_model()
        
        logger.info(f"Created and trained {self.model_type} model")
    
    def _generate_training_data(self) -> Tuple[np.ndarray, np.ndarray]:
        """Generate synthetic training data based on known event characteristics"""
        np.random.seed(42)
        n_samples = 1000
        
        # Initialize arrays
        X = np.zeros((n_samples, len(self.feature_names)))
        y = []
        
        # Generate samples for each event type
        samples_per_type = n_samples // len(self.event_types)
        remaining_samples = n_samples % len(self.event_types)
        
        for i, event_type in enumerate(self.event_types):
            start_idx = i * samples_per_type
            # Add extra samples to the first few event types to handle remainder
            current_samples = samples_per_type + (1 if i < remaining_samples else 0)
            end_idx = start_idx + current_samples
            
            # Create feature arrays for this event type
            features = self._generate_features_for_type(event_type, current_samples)
            X[start_idx:end_idx] = features
            y.extend([event_type] * current_samples)
        
        return X, np.array(y)
    
    def _generate_features_for_type(self, event_type: str, n_samples: int) -> np.ndarray:
        """Generate features for a specific event type"""
        features = np.zeros((n_samples, len(self.feature_names)))
        
        if event_type == "BH-BH":
            # Binary black hole mergers
            features[:, 0] = 0  # LIGO stream
            features[:, 1] = np.random.uniform(50, 500, n_samples)  # Large p_area
            features[:, 2] = np.random.uniform(0, 2, n_samples)  # Low energy
            features[:, 3] = np.random.uniform(-2, 1, n_samples)  # Short duration
            features[:, 4] = 0  # Gravitational wave band
            features[:, 5] = np.random.uniform(0.1, 0.5, n_samples)  # High variance
            features[:, 6] = np.random.uniform(0.1, 0.3, n_samples)  # RA std
            features[:, 7] = np.random.uniform(0.1, 0.3, n_samples)  # Dec std
            features[:, 8] = np.random.uniform(1, 5, n_samples)  # Few revisions
            features[:, 9] = 1  # Has skymap
            features[:, 10] = np.random.uniform(8, 15, n_samples)  # High significance
            features[:, 11] = np.random.uniform(10, 25, n_samples)  # High SNR
            features[:, 12] = np.random.uniform(20, 50, n_samples)  # Large mass1
            features[:, 13] = np.random.uniform(20, 50, n_samples)  # Large mass2
            features[:, 14] = np.random.uniform(200, 1000, n_samples)  # Far distance
            
        elif event_type == "NS-NS":
            # Neutron star mergers
            features[:, 0] = 0  # LIGO stream
            features[:, 1] = np.random.uniform(20, 200, n_samples)  # Medium p_area
            features[:, 2] = np.random.uniform(0, 1, n_samples)  # Medium energy
            features[:, 3] = np.random.uniform(-1, 2, n_samples)  # Medium duration
            features[:, 4] = 0  # Gravitational wave band
            features[:, 5] = np.random.uniform(0.05, 0.3, n_samples)  # Medium variance
            features[:, 6] = np.random.uniform(0.05, 0.2, n_samples)  # RA std
            features[:, 7] = np.random.uniform(0.05, 0.2, n_samples)  # Dec std
            features[:, 8] = np.random.uniform(2, 8, n_samples)  # More revisions
            features[:, 9] = 1  # Has skymap
            features[:, 10] = np.random.uniform(5, 12, n_samples)  # Medium significance
            features[:, 11] = np.random.uniform(8, 20, n_samples)  # Medium SNR
            features[:, 12] = np.random.uniform(1, 3, n_samples)  # Small mass1
            features[:, 13] = np.random.uniform(1, 3, n_samples)  # Small mass2
            features[:, 14] = np.random.uniform(50, 300, n_samples)  # Close distance
            
        elif event_type == "GRB":
            # Gamma-ray bursts
            features[:, 0] = 1  # GCN stream
            features[:, 1] = np.random.uniform(5, 100, n_samples)  # Small p_area
            features[:, 2] = np.random.uniform(1, 10, n_samples)  # High energy
            features[:, 3] = np.random.uniform(0, 3, n_samples)  # Long duration
            features[:, 4] = 1  # Gamma-ray band
            features[:, 5] = np.random.uniform(0.01, 0.2, n_samples)  # Low variance
            features[:, 6] = np.random.uniform(0.01, 0.1, n_samples)  # RA std
            features[:, 7] = np.random.uniform(0.01, 0.1, n_samples)  # Dec std
            features[:, 8] = np.random.uniform(1, 3, n_samples)  # Few revisions
            features[:, 9] = 1  # Has skymap
            features[:, 10] = np.random.uniform(3, 8, n_samples)  # Medium significance
            features[:, 11] = np.random.uniform(5, 15, n_samples)  # Medium SNR
            features[:, 12] = np.random.uniform(0.1, 2, n_samples)  # Very small mass1
            features[:, 13] = np.random.uniform(0.1, 2, n_samples)  # Very small mass2
            features[:, 14] = np.random.uniform(100, 2000, n_samples)  # Variable distance
            
        elif event_type == "SOLAR":
            # Solar flares
            features[:, 0] = 2  # Solar stream
            features[:, 1] = np.random.uniform(1, 20, n_samples)  # Very small p_area
            features[:, 2] = np.random.uniform(0.1, 2, n_samples)  # Low energy
            features[:, 3] = np.random.uniform(-1, 1, n_samples)  # Short duration
            features[:, 4] = 2  # Solar band
            features[:, 5] = np.random.uniform(0.01, 0.1, n_samples)  # Very low variance
            features[:, 6] = np.random.uniform(0.01, 0.05, n_samples)  # RA std
            features[:, 7] = np.random.uniform(0.01, 0.05, n_samples)  # Dec std
            features[:, 8] = np.random.uniform(1, 2, n_samples)  # Very few revisions
            features[:, 9] = 0  # No skymap
            features[:, 10] = np.random.uniform(2, 6, n_samples)  # Low significance
            features[:, 11] = np.random.uniform(3, 10, n_samples)  # Low SNR
            features[:, 12] = np.random.uniform(0.01, 0.1, n_samples)  # Tiny mass1
            features[:, 13] = np.random.uniform(0.01, 0.1, n_samples)  # Tiny mass2
            features[:, 14] = np.random.uniform(0.1, 10, n_samples)  # Very close distance
        
        return features
    
    def _save_model(self):
        """Save the trained model"""
        model_path = self.data_dir / f"event_classifier_{self.model_type}.pkl"
        scaler_path = self.data_dir / f"event_scaler_{self.model_type}.pkl"
        encoder_path = self.data_dir / f"event_encoder_{self.model_type}.pkl"
        
        joblib.dump(self.model, model_path)
        joblib.dump(self.scaler, scaler_path)
        joblib.dump(self.label_encoder, encoder_path)
        
        logger.info(f"Saved {self.model_type} model to {self.data_dir}")
    
    def extract_features(self, event_data: Dict[str, Any]) -> np.ndarray:
        """Extract features from event data"""
        features = np.zeros(len(self.feature_names))
        
        # Stream encoding (0=LIGO, 1=GCN, 2=Solar)
        stream = event_data.get('stream', 'UNKNOWN')
        if 'LIGO' in stream.upper():
            features[0] = 0
        elif 'GCN' in stream.upper():
            features[0] = 1
        elif 'SOL' in stream.upper():
            features[0] = 2
        else:
            features[0] = 3  # Unknown
        
        # Probability area
        features[1] = event_data.get('p_area_sqdeg', 0)
        
        # Energy (log scale)
        energy = event_data.get('energy', 0)
        features[2] = np.log10(energy + 1e-10) if energy and energy > 0 else -10
        
        # Signal duration (log scale)
        raw_data = event_data.get('raw', {})
        duration = raw_data.get('duration', 0)
        features[3] = np.log10(duration + 1e-10) if duration and duration > 0 else -10
        
        # Frequency band encoding
        instrument = raw_data.get('instrument', '')
        if 'H1' in instrument or 'L1' in instrument or 'V1' in instrument:
            features[4] = 0  # Gravitational wave
        elif 'BAT' in instrument or 'GBM' in instrument:
            features[4] = 1  # Gamma-ray
        elif 'GOES' in instrument:
            features[4] = 2  # Solar
        else:
            features[4] = 3  # Unknown
        
        # Sky location variance (from p_area)
        features[5] = np.sqrt(features[1] / np.pi) if features[1] > 0 else 0
        
        # RA and Dec standard deviation (estimated from p_area)
        features[6] = features[5] * 0.5  # RA std
        features[7] = features[5] * 0.5  # Dec std
        
        # Revision count
        features[8] = event_data.get('revision', 0)
        
        # Has skymap (check for skymap artifacts)
        features[9] = 1 if 'skymap' in str(raw_data).lower() else 0
        
        # Detection significance
        features[10] = raw_data.get('detection_significance', 0)
        
        # Signal-to-noise ratio
        features[11] = raw_data.get('snr', 0)
        
        # Mass parameters
        features[12] = raw_data.get('mass1', 0)
        features[13] = raw_data.get('mass2', 0)
        
        # Distance (log scale)
        distance = raw_data.get('distance', 0)
        if isinstance(distance, dict):
            distance = distance.get('mean', distance.get('std', 0))
        features[14] = np.log10(distance + 1e-10) if distance and distance > 0 else 0
        
        return features
    
    def classify_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Classify an event and return predictions"""
        try:
            # Extract features
            features = self.extract_features(event_data)
            features = features.reshape(1, -1)
            
            # Scale features
            features_scaled = self.scaler.transform(features)
            
            # Make prediction
            prediction = self.model.predict(features_scaled)[0]
            prediction_label = self.label_encoder.inverse_transform([prediction])[0]
            
            # Get prediction probabilities
            probabilities = self.model.predict_proba(features_scaled)[0]
            
            # Create probability dictionary
            prob_dict = {}
            for i, event_type in enumerate(self.event_types):
                if i < len(probabilities):
                    prob_dict[event_type] = float(probabilities[i])
                else:
                    prob_dict[event_type] = 0.0
            
            # Sort by probability
            sorted_probs = sorted(prob_dict.items(), key=lambda x: x[1], reverse=True)
            
            return {
                'predicted_type': prediction_label,
                'confidence': float(max(probabilities)),
                'probabilities': prob_dict,
                'top_predictions': sorted_probs[:3],
                'features_used': self.feature_names,
                'feature_values': features[0].tolist(),
                'model_type': self.model_type,
                'classification_time': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error classifying event: {e}")
            return {
                'predicted_type': 'UNKNOWN',
                'confidence': 0.0,
                'probabilities': {event_type: 0.0 for event_type in self.event_types},
                'top_predictions': [('UNKNOWN', 1.0)],
                'error': str(e),
                'classification_time': datetime.utcnow().isoformat()
            }
    
    def retrain_model(self, new_data: List[Dict[str, Any]] = None):
        """Retrain the model with new data"""
        logger.info("Retraining model...")
        
        # Generate new training data
        X, y = self._generate_training_data()
        
        # Add new data if provided
        if new_data:
            for event in new_data:
                features = self.extract_features(event)
                X = np.vstack([X, features.reshape(1, -1)])
                y = np.append(y, event.get('true_type', 'UNKNOWN'))
        
        # Fit scaler and encoder
        self.scaler.fit(X)
        self.label_encoder.fit(y)
        
        # Transform data
        X_scaled = self.scaler.transform(X)
        y_encoded = self.label_encoder.transform(y)
        
        # Train model
        self.model.fit(X_scaled, y_encoded)
        
        # Save model
        self._save_model()
        
        logger.info("Model retrained successfully")
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model"""
        return {
            'model_type': self.model_type,
            'feature_names': self.feature_names,
            'event_types': self.event_types,
            'model_path': str(self.data_dir / f"event_classifier_{self.model_type}.pkl"),
            'scaler_path': str(self.data_dir / f"event_scaler_{self.model_type}.pkl"),
            'encoder_path': str(self.data_dir / f"event_encoder_{self.model_type}.pkl"),
            'model_exists': (self.data_dir / f"event_classifier_{self.model_type}.pkl").exists()
        }

# Global classifier instance
_classifier = None

def get_classifier(model_type: str = "random_forest") -> EventClassifier:
    """Get or create the global classifier instance"""
    global _classifier
    if _classifier is None or _classifier.model_type != model_type:
        _classifier = EventClassifier(model_type=model_type)
    return _classifier

def classify_event(event_data: Dict[str, Any], model_type: str = "random_forest") -> Dict[str, Any]:
    """
    Classify an event using the specified model
    
    Args:
        event_data: Event data dictionary
        model_type: Type of model to use ('random_forest' or 'logistic_regression')
        
    Returns:
        Classification results dictionary
    """
    classifier = get_classifier(model_type)
    return classifier.classify_event(event_data)

def retrain_classifier(model_type: str = "random_forest", new_data: List[Dict[str, Any]] = None):
    """
    Retrain the classifier with new data
    
    Args:
        model_type: Type of model to retrain
        new_data: Optional new training data
    """
    classifier = get_classifier(model_type)
    classifier.retrain_model(new_data)

def get_classifier_info(model_type: str = "random_forest") -> Dict[str, Any]:
    """Get information about the classifier"""
    classifier = get_classifier(model_type)
    return classifier.get_model_info()
