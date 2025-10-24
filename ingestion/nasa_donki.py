#!/usr/bin/env python3
"""
NASA DONKI Solar Event Ingestion
Fetches solar flare, CME, and SEP event data from NASA DONKI API
"""

import argparse
import asyncio
import logging
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import requests
import json
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))

from base import APIClient, normalize_alert, setup_logging

class NASADONKIIngester:
    """NASA DONKI API ingester for solar events"""
    
    def __init__(self, api_key: str = "DEMO_KEY", api_url: str = "http://localhost:8000"):
        self.api_key = api_key
        self.api_url = api_url
        self.api_client = APIClient(api_url)
        self.logger = logging.getLogger(__name__)
        
        # DONKI API endpoints
        self.endpoints = {
            'flr': 'https://api.nasa.gov/DONKI/FLR',  # Solar Flares
            'cme': 'https://api.nasa.gov/DONKI/CME',  # Coronal Mass Ejections
            'sep': 'https://api.nasa.gov/DONKI/SEP',  # Solar Energetic Particles
            'gst': 'https://api.nasa.gov/DONKI/GST',  # Geomagnetic Storms
        }
        
        # Track processed events to avoid duplicates
        self.processed_events = set()
    
    def fetch_solar_events(self, event_type: str, days: int = 1) -> List[Dict[str, Any]]:
        """Fetch solar events from NASA DONKI API"""
        endpoint = self.endpoints.get(event_type)
        if not endpoint:
            self.logger.error(f"Unknown event type: {event_type}")
            return []
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        params = {
            'api_key': self.api_key,
            'startDate': start_date.strftime('%Y-%m-%d'),
            'endDate': end_date.strftime('%Y-%m-%d')
        }
        
        try:
            self.logger.info(f"Fetching {event_type} events from {start_date.date()} to {end_date.date()}")
            response = requests.get(endpoint, params=params, timeout=30)
            response.raise_for_status()
            
            events = response.json()
            self.logger.info(f"Retrieved {len(events)} {event_type} events")
            return events
            
        except requests.RequestException as e:
            self.logger.error(f"Failed to fetch {event_type} events: {e}")
            return []
    
    def normalize_flare_event(self, flare: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize solar flare event data"""
        try:
            # Extract key fields
            begin_time = flare.get('beginTime')
            peak_time = flare.get('peakTime')
            end_time = flare.get('endTime')
            class_type = flare.get('classType', 'Unknown')
            source_location = flare.get('sourceLocation', 'Unknown')
            active_region = flare.get('activeRegionNum')
            flr_id = flare.get('flrID', '')
            
            # Use peak time as event time, fallback to begin time
            event_time = peak_time or begin_time
            if not event_time:
                self.logger.warning(f"No event time found for flare {flr_id}")
                return None
            
            # Parse event time
            try:
                event_datetime = datetime.fromisoformat(event_time.replace('Z', '+00:00'))
            except ValueError:
                self.logger.warning(f"Invalid time format for flare {flr_id}: {event_time}")
                return None
            
            # Create unique identifier to prevent duplicates
            event_id = f"SOL_{flr_id}_{event_datetime.strftime('%Y%m%d_%H%M%S')}"
            
            if event_id in self.processed_events:
                self.logger.debug(f"Skipping duplicate event: {event_id}")
                return None
            
            # Calculate duration if available
            duration = None
            if begin_time and end_time:
                try:
                    begin_dt = datetime.fromisoformat(begin_time.replace('Z', '+00:00'))
                    end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                    duration = (end_dt - begin_dt).total_seconds()
                except ValueError:
                    pass
            
            # Normalize event data
            normalized_event = {
                'id': event_id,
                'stream': 'SOL',
                'event_time': event_datetime.isoformat(),
                'status': 'active',
                'revision': 0,
                'p_area_sqdeg': None,  # Solar events don't have sky localization
                'ra': None,
                'dec': None,
                'energy': self._extract_energy_from_class(class_type),
                'raw': {
                    'source': 'nasa_donki',
                    'event_type': 'solar_flare',
                    'flr_id': flr_id,
                    'class_type': class_type,
                    'source_location': source_location,
                    'active_region_num': active_region,
                    'begin_time': begin_time,
                    'peak_time': peak_time,
                    'end_time': end_time,
                    'duration_seconds': duration,
                    'instruments': flare.get('instruments', []),
                    'linked_events': flare.get('linkedEvents', []),
                    'note': flare.get('note', ''),
                    'version_id': flare.get('versionId', 1),
                    'submission_time': flare.get('submissionTime'),
                    'sent_notifications': flare.get('sentNotifications'),
                    'catalog': flare.get('catalog', 'M2M_CATALOG')
                }
            }
            
            self.processed_events.add(event_id)
            return normalized_event
            
        except Exception as e:
            self.logger.error(f"Error normalizing flare event: {e}")
            return None
    
    def normalize_cme_event(self, cme: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize CME event data"""
        try:
            # Extract key fields
            start_time = cme.get('startTime')
            activity_id = cme.get('activityID', '')
            note = cme.get('note', '')
            
            if not start_time:
                self.logger.warning(f"No start time found for CME {activity_id}")
                return None
            
            # Parse event time
            try:
                event_datetime = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            except ValueError:
                self.logger.warning(f"Invalid time format for CME {activity_id}: {start_time}")
                return None
            
            # Create unique identifier
            event_id = f"CME_{activity_id}_{event_datetime.strftime('%Y%m%d_%H%M%S')}"
            
            if event_id in self.processed_events:
                self.logger.debug(f"Skipping duplicate event: {event_id}")
                return None
            
            # Normalize event data
            normalized_event = {
                'id': event_id,
                'stream': 'SOL',
                'event_time': event_datetime.isoformat(),
                'status': 'active',
                'revision': 0,
                'p_area_sqdeg': None,
                'ra': None,
                'dec': None,
                'energy': None,  # CMEs don't have energy classification
                'raw': {
                    'source': 'nasa_donki',
                    'event_type': 'coronal_mass_ejection',
                    'activity_id': activity_id,
                    'start_time': start_time,
                    'note': note,
                    'catalog': cme.get('catalog', 'M2M_CATALOG'),
                    'version_id': cme.get('versionId', 1),
                    'submission_time': cme.get('submissionTime'),
                    'linked_events': cme.get('linkedEvents', []),
                    'sent_notifications': cme.get('sentNotifications')
                }
            }
            
            self.processed_events.add(event_id)
            return normalized_event
            
        except Exception as e:
            self.logger.error(f"Error normalizing CME event: {e}")
            return None
    
    def normalize_sep_event(self, sep: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Normalize SEP event data"""
        try:
            # Extract key fields
            start_time = sep.get('startTime')
            activity_id = sep.get('activityID', '')
            
            if not start_time:
                self.logger.warning(f"No start time found for SEP {activity_id}")
                return None
            
            # Parse event time
            try:
                event_datetime = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            except ValueError:
                self.logger.warning(f"Invalid time format for SEP {activity_id}: {start_time}")
                return None
            
            # Create unique identifier
            event_id = f"SEP_{activity_id}_{event_datetime.strftime('%Y%m%d_%H%M%S')}"
            
            if event_id in self.processed_events:
                self.logger.debug(f"Skipping duplicate event: {event_id}")
                return None
            
            # Normalize event data
            normalized_event = {
                'id': event_id,
                'stream': 'SOL',
                'event_time': event_datetime.isoformat(),
                'status': 'active',
                'revision': 0,
                'p_area_sqdeg': None,
                'ra': None,
                'dec': None,
                'energy': None,
                'raw': {
                    'source': 'nasa_donki',
                    'event_type': 'solar_energetic_particles',
                    'activity_id': activity_id,
                    'start_time': start_time,
                    'catalog': sep.get('catalog', 'M2M_CATALOG'),
                    'version_id': sep.get('versionId', 1),
                    'submission_time': sep.get('submissionTime'),
                    'linked_events': sep.get('linkedEvents', []),
                    'sent_notifications': sep.get('sentNotifications')
                }
            }
            
            self.processed_events.add(event_id)
            return normalized_event
            
        except Exception as e:
            self.logger.error(f"Error normalizing SEP event: {e}")
            return None
    
    def _extract_energy_from_class(self, class_type: str) -> Optional[float]:
        """Extract energy value from flare class (e.g., M1.0 -> 1.0)"""
        if not class_type or class_type == 'Unknown':
            return None
        
        try:
            # Extract numeric part from class (e.g., "M1.0" -> 1.0)
            if class_type.startswith(('X', 'M', 'C', 'B', 'A')):
                numeric_part = class_type[1:]
                return float(numeric_part)
        except (ValueError, IndexError):
            pass
        
        return None
    
    async def ingest_solar_events(self, days: int = 1, event_types: List[str] = None) -> int:
        """Ingest solar events from NASA DONKI"""
        if event_types is None:
            event_types = ['flr', 'cme', 'sep']
        
        total_ingested = 0
        
        for event_type in event_types:
            self.logger.info(f"Processing {event_type} events...")
            
            # Fetch events
            events = self.fetch_solar_events(event_type, days)
            
            for event in events:
                try:
                    # Normalize based on event type
                    if event_type == 'flr':
                        normalized = self.normalize_flare_event(event)
                    elif event_type == 'cme':
                        normalized = self.normalize_cme_event(event)
                    elif event_type == 'sep':
                        normalized = self.normalize_sep_event(event)
                    else:
                        continue
                    
                    if normalized:
                        # Post to API
                        success = self.api_client.post_event(normalized)
                        if success:
                            total_ingested += 1
                            self.logger.info(f"Ingested {event_type} event: {normalized['id']}")
                        else:
                            self.logger.error(f"Failed to post {event_type} event: {normalized['id']}")
                
                except Exception as e:
                    self.logger.error(f"Error processing {event_type} event: {e}")
                    continue
        
        return total_ingested

async def main():
    parser = argparse.ArgumentParser(description='NASA DONKI Solar Event Ingestion')
    parser.add_argument('--days', type=int, default=1, help='Number of days to look back (default: 1)')
    parser.add_argument('--api-key', default='DEMO_KEY', help='NASA API key (default: DEMO_KEY)')
    parser.add_argument('--api-url', default='http://localhost:8000', help='CosmicPulse API URL')
    parser.add_argument('--event-types', nargs='+', choices=['flr', 'cme', 'sep', 'gst'], 
                       default=['flr'], help='Event types to ingest')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose logging')
    parser.add_argument('--continuous', action='store_true', help='Run continuously (for cron)')
    parser.add_argument('--interval', type=int, default=3600, help='Interval in seconds for continuous mode')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    logger = logging.getLogger(__name__)
    
    # Create ingester
    ingester = NASADONKIIngester(api_key=args.api_key, api_url=args.api_url)
    
    if args.continuous:
        logger.info(f"Starting continuous ingestion (interval: {args.interval}s)")
        while True:
            try:
                total = await ingester.ingest_solar_events(args.days, args.event_types)
                logger.info(f"Ingested {total} solar events")
                await asyncio.sleep(args.interval)
            except KeyboardInterrupt:
                logger.info("Stopping continuous ingestion")
                break
            except Exception as e:
                logger.error(f"Error in continuous mode: {e}")
                await asyncio.sleep(60)  # Wait before retry
    else:
        # Single run
        total = await ingester.ingest_solar_events(args.days, args.event_types)
        logger.info(f"Ingested {total} solar events")
        return total

if __name__ == "__main__":
    asyncio.run(main())
