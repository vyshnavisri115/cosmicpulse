#!/usr/bin/env python3
"""
LIGO Authenticated Data Ingestion
Uses official LIGO GraceDB API with proper authentication
"""

import asyncio
import aiohttp
import json
import logging
import time
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
import argparse
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'api'))

from base import APIClient, normalize_alert, setup_logging

# LIGO GraceDB API Configuration
GRACEDB_API_BASE = "https://gracedb.ligo.org/api"
GRACEDB_EVENTS_URL = f"{GRACEDB_API_BASE}/events"

class LIGOAuthenticatedIngestion:
    def __init__(self, api_url: str = "http://localhost:8000", poll_interval: int = 3600, 
                 auth_token: Optional[str] = None, cert_file: Optional[str] = None):
        self.api_client = APIClient(api_url)
        self.poll_interval = poll_interval
        self.logger = logging.getLogger("ligo_authenticated")
        self.processed_events = set()
        self.auth_token = auth_token or os.getenv("LIGO_TOKEN")
        self.cert_file = cert_file or os.getenv("LIGO_CERT_FILE")
        
    def get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers for LIGO API"""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        if self.auth_token:
            # Use SciToken authentication
            headers["Authorization"] = f"Bearer {self.auth_token}"
            self.logger.info("Using SciToken authentication")
        elif self.cert_file:
            # Use X.509 certificate authentication
            headers["X-Certificate"] = self.cert_file
            self.logger.info("Using X.509 certificate authentication")
        else:
            self.logger.warning("No authentication method provided")
            
        return headers
    
    async def fetch_ligo_events(self) -> List[Dict[str, Any]]:
        """Fetch LIGO events from GraceDB API"""
        try:
            headers = self.get_auth_headers()
            
            async with aiohttp.ClientSession() as session:
                async with session.get(GRACEDB_EVENTS_URL, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('events', [])
                    elif response.status == 401:
                        self.logger.error("Authentication failed - check your credentials")
                        return []
                    elif response.status == 403:
                        self.logger.error("Access forbidden - insufficient permissions")
                        return []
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
            
            # Extract coordinates
            ra = event.get('ra', 0.0)
            dec = event.get('dec', 0.0)
            
            # Extract event properties
            snr = event.get('snr', 0.0)
            far = event.get('far', 0.0)
            distance = event.get('distance', {})
            
            # Create normalized alert data
            alert_data = {
                "stream": "LIGO",
                "event_time": event_time,
                "ra": ra,
                "dec": dec,
                "energy": None,
                "p_area_sqdeg": event.get('area', 100.0),
                "raw": {
                    "event_id": event_id,
                    "event_type": "gravitational_wave",
                    "detector": event.get('detector', 'LIGO'),
                    "snr": snr,
                    "far": far,
                    "distance": distance,
                    "classification": event.get('classification', {}),
                    "mass1": event.get('mass1'),
                    "mass2": event.get('mass2'),
                    "source": "gracedb_api"
                }
            }
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Error parsing LIGO event: {e}")
            return None
    
    async def process_events(self):
        """Process LIGO events and post to API"""
        self.logger.info("Starting LIGO authenticated polling cycle")
        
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
                    self.logger.info(f"Posted LIGO event {event_id} (SNR={event.get('snr', 0):.1f})")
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
        self.logger.info(f"Starting LIGO authenticated ingestion (polling every {self.poll_interval}s)")
        
        while True:
            try:
                await self.process_events()
            except Exception as e:
                self.logger.error(f"Error in LIGO authenticated cycle: {e}")
            
            await asyncio.sleep(self.poll_interval)

async def main():
    parser = argparse.ArgumentParser(description="LIGO Authenticated Data Ingestion")
    parser.add_argument("--api-url", default="http://localhost:8000", help="API URL")
    parser.add_argument("--poll-interval", type=int, default=3600, help="Polling interval in seconds")
    parser.add_argument("--ligo-token", help="LIGO SciToken for authentication")
    parser.add_argument("--ligo-cert", help="Path to LIGO X.509 certificate file")
    parser.add_argument("--once", action="store_true", help="Run once instead of continuously")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    
    # Create ingestion instance
    ingestion = LIGOAuthenticatedIngestion(
        api_url=args.api_url,
        poll_interval=args.poll_interval,
        auth_token=args.ligo_token,
        cert_file=args.ligo_cert
    )
    
    if args.once:
        await ingestion.run_once()
    else:
        await ingestion.run_continuous()

if __name__ == "__main__":
    asyncio.run(main())
