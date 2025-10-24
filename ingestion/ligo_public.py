#!/usr/bin/env python3
"""
LIGO Public Data Ingestion
Uses publicly available LIGO data sources
"""

import asyncio
import aiohttp
import json
import logging
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
import argparse
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'api'))

from base import APIClient, normalize_alert, setup_logging

# Public LIGO data sources
LIGO_PUBLIC_API = "https://api.ligo.org"
LIGO_EVENTS_URL = f"{LIGO_PUBLIC_API}/events"

class LIGOPublicIngestion:
    def __init__(self, api_url: str = "http://localhost:8000", poll_interval: int = 3600):
        self.api_client = APIClient(api_url)
        self.poll_interval = poll_interval
        self.logger = logging.getLogger("ligo_public")
        self.processed_events = set()
        
    async def fetch_ligo_events(self) -> List[Dict[str, Any]]:
        """Fetch LIGO events from public API"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(LIGO_EVENTS_URL) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('events', [])
                    else:
                        self.logger.error(f"Failed to fetch LIGO events: {response.status}")
                        return []
        except Exception as e:
            self.logger.error(f"Error fetching LIGO events: {e}")
            return []
    
    def parse_ligo_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse LIGO event into normalized format"""
        try:
            # Extract basic event information
            event_id = event.get('id', 'unknown')
            event_time = event.get('time', datetime.now(timezone.utc).isoformat())
            
            # Create normalized alert data
            alert_data = {
                "stream": "LIGO_PUBLIC",
                "event_time": event_time,
                "ra": event.get('ra', 0.0),
                "dec": event.get('dec', 0.0),
                "energy": None,
                "p_area_sqdeg": event.get('area', 100.0),
                "raw": {
                    "event_id": event_id,
                    "event_type": "gravitational_wave",
                    "detector": event.get('detector', 'LIGO'),
                    "snr": event.get('snr', 0.0),
                    "far": event.get('far', 0.0),
                    "classification": event.get('classification', {}),
                    "distance": event.get('distance', {}),
                    "source": "public_api"
                }
            }
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Error parsing LIGO event: {e}")
            return None
    
    async def process_events(self):
        """Process LIGO events and post to API"""
        self.logger.info("Starting LIGO polling cycle")
        
        # Fetch events
        events = await self.fetch_ligo_events()
        self.logger.info(f"Fetched {len(events)} LIGO events")
        
        processed_count = 0
        
        for event in events:
            event_id = event.get('id', 'unknown')
            
            # Skip if already processed
            if event_id in self.processed_events:
                continue
            
            try:
                # Parse the event
                alert_data = self.parse_ligo_event(event)
                if not alert_data:
                    continue
                
                # Post to API
                success = self.api_client.post_event(alert_data)
                if success:
                    self.processed_events.add(event_id)
                    processed_count += 1
                    self.logger.info(f"Posted LIGO event {event_id}")
                else:
                    self.logger.error(f"Failed to post LIGO event {event_id}")
                    
            except Exception as e:
                self.logger.error(f"Error processing LIGO event {event_id}: {e}")
        
        self.logger.info(f"Processed {processed_count} new LIGO events")
    
    async def run_once(self):
        """Run ingestion once"""
        await self.process_events()
    
    async def run_continuous(self):
        """Run ingestion continuously"""
        self.logger.info(f"Starting LIGO public ingestion (polling every {self.poll_interval}s)")
        
        while True:
            try:
                await self.process_events()
            except Exception as e:
                self.logger.error(f"Error in LIGO ingestion cycle: {e}")
            
            await asyncio.sleep(self.poll_interval)

async def main():
    parser = argparse.ArgumentParser(description="LIGO Public Data Ingestion")
    parser.add_argument("--api-url", default="http://localhost:8000", help="API URL")
    parser.add_argument("--poll-interval", type=int, default=3600, help="Polling interval in seconds")
    parser.add_argument("--once", action="store_true", help="Run once instead of continuously")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    
    # Create ingestion instance
    ingestion = LIGOPublicIngestion(
        api_url=args.api_url,
        poll_interval=args.poll_interval
    )
    
    if args.once:
        await ingestion.run_once()
    else:
        await ingestion.run_continuous()

if __name__ == "__main__":
    asyncio.run(main())
