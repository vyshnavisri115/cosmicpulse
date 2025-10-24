#!/usr/bin/env python3
"""
Solar Live Data Ingestion
Connects to NASA DONKI API to fetch real-time solar flare data
"""

import asyncio
import aiohttp
import json
import logging
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import argparse
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'api'))

from base import APIClient, normalize_alert, setup_logging

# NASA DONKI API Configuration
DONKI_API_BASE = "https://api.nasa.gov/DONKI"
DONKI_FLR_URL = f"{DONKI_API_BASE}/FLR"

class SolarLiveIngestion:
    def __init__(self, api_url: str = "http://localhost:8000", poll_interval: int = 1800, nasa_key: Optional[str] = None):
        self.api_client = APIClient(api_url)
        self.poll_interval = poll_interval
        self.logger = logging.getLogger("solar_live")
        self.last_poll_time = None
        self.processed_events = set()
        self.nasa_key = nasa_key or os.getenv("NASA_API_KEY", "DEMO_KEY")
        
        if self.nasa_key == "DEMO_KEY":
            self.logger.warning("Using DEMO_KEY for NASA API. Rate limits apply.")
    
    async def fetch_solar_flares(self, session: aiohttp.ClientSession) -> List[Dict[str, Any]]:
        """Fetch recent solar flares from NASA DONKI API"""
        try:
            # Get flares from the last 7 days
            start_date = datetime.now(timezone.utc) - timedelta(days=7)
            end_date = datetime.now(timezone.utc)
            
            params = {
                "startDate": start_date.strftime("%Y-%m-%d"),
                "endDate": end_date.strftime("%Y-%m-%d"),
                "api_key": self.nasa_key
            }
            
            async with session.get(DONKI_FLR_URL, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data if isinstance(data, list) else []
                else:
                    self.logger.error(f"Failed to fetch solar flares: {response.status}")
                    return []
                    
        except Exception as e:
            self.logger.error(f"Error fetching solar flares: {e}")
            return []
    
    def parse_solar_flare(self, flare: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse solar flare into standardized format"""
        try:
            # Extract basic event information
            event_id = flare.get("flrID")
            event_time = flare.get("beginTime")
            flare_class = flare.get("classType", "UNKNOWN")
            
            # Parse event time
            if event_time:
                try:
                    # DONKI uses ISO format
                    event_dt = datetime.fromisoformat(event_time.replace('Z', '+00:00'))
                except:
                    event_dt = datetime.now(timezone.utc)
            else:
                event_dt = datetime.now(timezone.utc)
            
            # Extract coordinates if available
            ra = None
            dec = None
            p_area = None
            
            # Look for coordinate information
            if "sourceLocation" in flare:
                location = flare["sourceLocation"]
                if "coordinates" in location:
                    coords = location["coordinates"]
                    ra = coords.get("ra")
                    dec = coords.get("dec")
                    p_area = coords.get("error_radius")
            
            # Determine energy based on flare class
            energy = None
            if flare_class:
                # Convert flare class to approximate energy
                class_mapping = {
                    "A": 1e-8,  # 10^-8 W/m²
                    "B": 1e-7,  # 10^-7 W/m²
                    "C": 1e-6,  # 10^-6 W/m²
                    "M": 1e-5,  # 10^-5 W/m²
                    "X": 1e-4,  # 10^-4 W/m²
                }
                
                for class_type, energy_value in class_mapping.items():
                    if class_type in flare_class.upper():
                        energy = energy_value
                        break
            
            # Create normalized alert
            alert_data = {
                "id": str(event_id),
                "stream": "SOL",
                "event_time": event_dt.isoformat(),
                "p_area_sqdeg": p_area,
                "status": "active",
                "ra": ra,
                "dec": dec,
                "energy": energy,
                "revision": 1,
                "raw": {
                    "solar_flare": flare,
                    "source": "solar_live",
                    "flare_class": flare_class,
                    "ingestion_time": datetime.now(timezone.utc).isoformat()
                }
            }
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Error parsing solar flare {flare.get('flrID', 'unknown')}: {e}")
            return None
    
    async def process_flares(self, flares: List[Dict[str, Any]]) -> int:
        """Process and post flares to API"""
        processed_count = 0
        
        for flare in flares:
            flare_id = flare.get("flrID")
            if flare_id in self.processed_events:
                continue
                
            try:
                # Parse the flare
                alert_data = self.parse_solar_flare(flare)
                if not alert_data:
                    continue
                
                # Post to API
                success = self.api_client.post_event(alert_data)
                if success:
                    self.processed_events.add(flare_id)
                    processed_count += 1
                    self.logger.info(f"Posted solar flare {flare_id} ({alert_data['raw']['flare_class']})")
                else:
                    self.logger.warning(f"Failed to post solar flare {flare_id}")
                    
            except Exception as e:
                self.logger.error(f"Error processing solar flare {flare_id}: {e}")
        
        return processed_count
    
    async def run_poll_cycle(self):
        """Run a single polling cycle"""
        self.logger.info("Starting solar polling cycle")
        
        async with aiohttp.ClientSession() as session:
            # Fetch flares
            flares = await self.fetch_solar_flares(session)
            self.logger.info(f"Fetched {len(flares)} solar flares")
            
            # Process flares
            processed = await self.process_flares(flares)
            self.logger.info(f"Processed {processed} new solar flares")
    
    async def run_continuous(self):
        """Run continuous polling"""
        self.logger.info(f"Starting solar live ingestion (polling every {self.poll_interval}s)")
        
        while True:
            try:
                await self.run_poll_cycle()
                self.last_poll_time = datetime.now(timezone.utc)
                
                # Wait for next poll
                await asyncio.sleep(self.poll_interval)
                
            except KeyboardInterrupt:
                self.logger.info("Solar ingestion stopped by user")
                break
            except Exception as e:
                self.logger.error(f"Error in solar polling cycle: {e}")
                await asyncio.sleep(60)  # Wait before retrying

async def main():
    parser = argparse.ArgumentParser(description="Solar Live Data Ingestion")
    parser.add_argument("--api-url", default="http://localhost:8000", help="API base URL")
    parser.add_argument("--poll-interval", type=int, default=1800, help="Polling interval in seconds")
    parser.add_argument("--nasa-key", help="NASA API key (or set NASA_API_KEY env var)")
    parser.add_argument("--once", action="store_true", help="Run once instead of continuously")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    
    # Create ingestion instance
    ingestion = SolarLiveIngestion(
        api_url=args.api_url,
        poll_interval=args.poll_interval,
        nasa_key=args.nasa_key
    )
    
    if args.once:
        await ingestion.run_poll_cycle()
    else:
        await ingestion.run_continuous()

if __name__ == "__main__":
    asyncio.run(main())
