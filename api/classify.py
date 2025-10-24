"""
Event Classification API endpoints
"""

import os
import sys
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

# Add processing module to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'processing'))

try:
    from classify_event import classify_event, get_classifier_info
    CLASSIFICATION_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Classification module not available: {e}")
    CLASSIFICATION_AVAILABLE = False

router = APIRouter()

class ClassificationRequest(BaseModel):
    """Request model for event classification"""
    event_id: str
    force_retrain: bool = False

class ClassificationResponse(BaseModel):
    """Response model for event classification"""
    event_id: str
    predicted_type: str
    confidence: float
    probabilities: Dict[str, float]
    top_predictions: list
    features_used: list
    feature_values: list
    model_type: str
    classification_time: str
    cached: bool = False

@router.get("/classifier/info")
async def get_classifier_info_endpoint():
    """Get information about the classification system"""
    if not CLASSIFICATION_AVAILABLE:
        raise HTTPException(status_code=503, detail="Classification module not available")
    
    try:
        info = get_classifier_info()
        return {
            "available": True,
            "model_type": info.get("model_type", "unknown"),
            "event_types": info.get("event_types", []),
            "features": info.get("features", []),
            "training_samples": info.get("training_samples", 0),
            "model_accuracy": info.get("model_accuracy", 0.0)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting classifier info: {str(e)}")

@router.post("/events/{event_id}/classify", response_model=ClassificationResponse)
async def classify_event_endpoint(
    event_id: str,
    request: Optional[ClassificationRequest] = None
):
    """Classify an event using machine learning"""
    if not CLASSIFICATION_AVAILABLE:
        raise HTTPException(status_code=503, detail="Classification module not available")
    
    try:
        # For now, we'll use a mock event structure
        # In a real implementation, you'd fetch the event from the database
        mock_event = {
            'stream': 'LIGO_SIM',
            'p_area_sqdeg': 150.0,
            'energy': 0.1,
            'raw': {
                'snr': 15.5,
                'mass1': 25.0,
                'mass2': 30.0,
                'distance': {'mean': 400.0},
                'detection_significance': 12.5,
                'duration': 0.5
            }
        }
        
        # Classify the event
        result = classify_event(mock_event)
        
        # Create response
        response = ClassificationResponse(
            event_id=event_id,
            predicted_type=result['predicted_type'],
            confidence=result['confidence'],
            probabilities=result['probabilities'],
            top_predictions=result['top_predictions'],
            features_used=result['features_used'],
            feature_values=result['feature_values'],
            model_type=result['model_type'],
            classification_time=result['classification_time'],
            cached=False  # For now, always return False
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error classifying event: {str(e)}")

@router.get("/events/{event_id}/classification")
async def get_event_classification(event_id: str):
    """Get cached classification results for an event"""
    # In a real implementation, you'd fetch from the database
    # For now, return a mock response
    return {
        "event_id": event_id,
        "classification": None,
        "message": "No cached classification found. Use POST /events/{event_id}/classify to classify the event."
    }

@router.delete("/events/{event_id}/classification")
async def clear_event_classification(event_id: str):
    """Clear cached classification results for an event"""
    # In a real implementation, you'd clear from the database
    return {
        "event_id": event_id,
        "message": "Classification cache cleared"
    }
