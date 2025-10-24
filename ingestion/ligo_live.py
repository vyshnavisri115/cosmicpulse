#!/usr/bin/env python3
"""
LIGO Live Data Ingestion
Connects to GraceDB API to fetch real-time gravitational wave alerts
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

# LIGO GraceDB API Configuration
GRACEDB_API_BASE = "https://gracedb.ligo.org/api"
GRACEDB_EVENTS_URL = f"{GRACEDB_API_BASE}/events"

class LIGOLiveIngestion:
    def __init__(self, api_url: str = "http://localhost:8000", poll_interval: int = 600, ligo_token: Optional[str] = None):
        self.api_client = APIClient(api_url)
        self.poll_interval = poll_interval
        self.logger = logging.getLogger("ligo_live")
        self.last_poll_time = None
        self.processed_events = set()
        self.ligo_token = ligo_token or os.getenv("LIGO_API_TOKEN")
        
        if not self.ligo_token:
            self.logger.warning("No LIGO API token provided. Some endpoints may be limited.")
    
    async def fetch_ligo_events(self, session: aiohttp.ClientSession) -> List[Dict[str, Any]]:
        """Fetch recent LIGO events from GraceDB API"""
        try:
            # Get events from the last 7 days
            since = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
            since_str = since.strftime("%Y-%m-%d")
            
            params = {
                "start": since_str,
                "limit": 50
            }
            
            headers = {}
            if self.ligo_token:
                headers["Authorization"] = f"token {self.ligo_token}"
            
            async with session.get(GRACEDB_EVENTS_URL, params=params, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("events", [])
                else:
                    self.logger.error(f"Failed to fetch LIGO events: {response.status}")
                    return []
                    
        except Exception as e:
            self.logger.error(f"Error fetching LIGO events: {e}")
            return []
    
    def parse_ligo_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse LIGO event into standardized format"""
        try:
            # Extract basic event information
            event_id = event.get("graceid")
            event_time = event.get("gpstime")
            event_type = event.get("group", "UNKNOWN")
            
            # Parse event time (GPS time to UTC)
            if event_time:
                try:
                    # Convert GPS time to UTC (GPS time is seconds since Jan 6, 1980)
                    gps_epoch = datetime(1980, 1, 6, tzinfo=timezone.utc)
                    event_dt = gps_epoch + time.timedelta(seconds=float(event_time))
                except:
                    event_dt = datetime.now(timezone.utc)
            else:
                event_dt = datetime.now(timezone.utc)
            
            # Extract coordinates if available
            ra = None
            dec = None
            p_area = None
            
            # Look for sky map or coordinate information
            if "extra_attributes" in event:
                extra = event["extra_attributes"]
                
                # Check for sky map
                if "sky_map" in extra:
                    sky_map = extra["sky_map"]
                    if "area_90" in sky_map:
                        p_area = sky_map["area_90"]
                
                # Check for coordinates
                if "coordinates" in extra:
                    coords = extra["coordinates"]
                    ra = coords.get("ra")
                    dec = coords.get("dec")
            
            # Determine stream based on event type
            stream = "GW"
            if event_type.upper() == "CBC":
                stream = "CBC"
            elif event_type.upper() == "BURST":
                stream = "BURST"
            elif event_type.upper() == "TEST":
                stream = "TEST"
            
            # Create normalized alert
            alert_data = {
                "id": str(event_id),
                "stream": stream,
                "event_time": event_dt.isoformat(),
                "p_area_sqdeg": p_area,
                "status": "active",
                "ra": ra,
                "dec": dec,
                "energy": None,
                "revision": 1,
                "raw": {
                    "ligo_event": event,
                    "source": "ligo_live",
                    "event_type": event_type,
                    "ingestion_time": datetime.now(timezone.utc).isoformat()
                }
            }
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Error parsing LIGO event {event.get('graceid', 'unknown')}: {e}")
            return None
    
    async def process_events(self, events: List[Dict[str, Any]]) -> int:
        """Process and post events to API"""
        processed_count = 0
        
        for event in events:
            event_id = event.get("graceid")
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
                    self.logger.info(f"Posted LIGO event {event_id} ({alert_data['stream']})")
                else:
                    self.logger.warning(f"Failed to post LIGO event {event_id}")
                    
            except Exception as e:
                self.logger.error(f"Error processing LIGO event {event_id}: {e}")
        
        return processed_count
    
    async def run_poll_cycle(self):
        """Run a single polling cycle"""
        self.logger.info("Starting LIGO polling cycle")
        
        async with aiohttp.ClientSession() as session:
            # Fetch events
            events = await self.fetch_ligo_events(session)
            self.logger.info(f"Fetched {len(events)} LIGO events")
            
            # Process events
            processed = await self.process_events(events)
            self.logger.info(f"Processed {processed} new LIGO events")
    
    async def run_continuous(self):
        """Run continuous polling"""
        self.logger.info(f"Starting LIGO live ingestion (polling every {self.poll_interval}s)")
        
        while True:
            try:
                await self.run_poll_cycle()
                self.last_poll_time = datetime.now(timezone.utc)
                
                # Wait for next poll
                await asyncio.sleep(self.poll_interval)
                
            except KeyboardInterrupt:
                self.logger.info("LIGO ingestion stopped by user")
                break
            except Exception as e:
                self.logger.error(f"Error in LIGO polling cycle: {e}")
                await asyncio.sleep(60)  # Wait before retrying

async def main():
    parser = argparse.ArgumentParser(description="LIGO Live Data Ingestion")
    parser.add_argument("--api-url", default="http://localhost:8000", help="API base URL")
    parser.add_argument("--poll-interval", type=int, default=600, help="Polling interval in seconds")
    parser.add_argument("--ligo-token", help="LIGO API token (or set LIGO_API_TOKEN env var)")
    parser.add_argument("--once", action="store_true", help="Run once instead of continuously")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    
    # Create ingestion instance
    ingestion = LIGOLiveIngestion(
        api_url=args.api_url,
        poll_interval=args.poll_interval,
        ligo_token=args.ligo_token
    )
    
    if args.once:
        await ingestion.run_poll_cycle()
    else:
        await ingestion.run_continuous()

if __name__ == "__main__":
    asyncio.run(main())
