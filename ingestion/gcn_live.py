#!/usr/bin/env python3
"""
GCN Live Data Ingestion
Connects to NASA GCN API to fetch real-time event metadata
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

# GCN API Configuration
GCN_API_BASE = "https://gcn.nasa.gov/api/v2"
GCN_NOTICES_URL = f"{GCN_API_BASE}/notices"
GCN_EVENTS_URL = f"{GCN_API_BASE}/events"

class GCNLiveIngestion:
    def __init__(self, api_url: str = "http://localhost:8000", poll_interval: int = 300):
        self.api_client = APIClient(api_url)
        self.poll_interval = poll_interval
        self.logger = logging.getLogger("gcn_live")
        self.last_poll_time = None
        self.processed_notices = set()
        
    async def fetch_gcn_notices(self, session: aiohttp.ClientSession) -> List[Dict[str, Any]]:
        """Fetch recent GCN notices from NASA API"""
        try:
            # Get notices from the last 24 hours
            since = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
            since_str = since.isoformat()
            
            params = {
                "since": since_str,
                "limit": 100
            }
            
            async with session.get(GCN_NOTICES_URL, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("notices", [])
                else:
                    self.logger.error(f"Failed to fetch GCN notices: {response.status}")
                    return []
                    
        except Exception as e:
            self.logger.error(f"Error fetching GCN notices: {e}")
            return []
    
    def parse_gcn_notice(self, notice: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse GCN notice into standardized format"""
        try:
            # Extract basic event information
            event_id = notice.get("id")
            event_time = notice.get("date")
            notice_type = notice.get("notice_type", "UNKNOWN")
            
            # Parse event time
            if event_time:
                try:
                    # GCN uses ISO format
                    event_dt = datetime.fromisoformat(event_time.replace('Z', '+00:00'))
                except:
                    event_dt = datetime.now(timezone.utc)
            else:
                event_dt = datetime.now(timezone.utc)
            
            # Extract coordinates if available
            ra = None
            dec = None
            p_area = None
            
            # Look for coordinate information in the notice
            if "coordinates" in notice:
                coords = notice["coordinates"]
                ra = coords.get("ra")
                dec = coords.get("dec")
                p_area = coords.get("error_radius")
            
            # Determine stream based on notice type
            stream = "GCN"
            if "GRB" in notice_type.upper():
                stream = "GRB"
            elif "NEUTRINO" in notice_type.upper():
                stream = "NEUTRINO"
            elif "GRAVITATIONAL" in notice_type.upper() or "GW" in notice_type.upper():
                stream = "GW"
            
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
                    "gcn_notice": notice,
                    "source": "gcn_live",
                    "notice_type": notice_type,
                    "ingestion_time": datetime.now(timezone.utc).isoformat()
                }
            }
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Error parsing GCN notice {notice.get('id', 'unknown')}: {e}")
            return None
    
    async def process_notices(self, notices: List[Dict[str, Any]]) -> int:
        """Process and post notices to API"""
        processed_count = 0
        
        for notice in notices:
            notice_id = notice.get("id")
            if notice_id in self.processed_notices:
                continue
                
            try:
                # Parse the notice
                alert_data = self.parse_gcn_notice(notice)
                if not alert_data:
                    continue
                
                # Post to API
                success = self.api_client.post_event(alert_data)
                if success:
                    self.processed_notices.add(notice_id)
                    processed_count += 1
                    self.logger.info(f"Posted GCN notice {notice_id} ({alert_data['stream']})")
                else:
                    self.logger.warning(f"Failed to post GCN notice {notice_id}")
                    
            except Exception as e:
                self.logger.error(f"Error processing GCN notice {notice_id}: {e}")
        
        return processed_count
    
    async def run_poll_cycle(self):
        """Run a single polling cycle"""
        self.logger.info("Starting GCN polling cycle")
        
        async with aiohttp.ClientSession() as session:
            # Fetch notices
            notices = await self.fetch_gcn_notices(session)
            self.logger.info(f"Fetched {len(notices)} GCN notices")
            
            # Process notices
            processed = await self.process_notices(notices)
            self.logger.info(f"Processed {processed} new GCN notices")
    
    async def run_continuous(self):
        """Run continuous polling"""
        self.logger.info(f"Starting GCN live ingestion (polling every {self.poll_interval}s)")
        
        while True:
            try:
                await self.run_poll_cycle()
                self.last_poll_time = datetime.now(timezone.utc)
                
                # Wait for next poll
                await asyncio.sleep(self.poll_interval)
                
            except KeyboardInterrupt:
                self.logger.info("GCN ingestion stopped by user")
                break
            except Exception as e:
                self.logger.error(f"Error in GCN polling cycle: {e}")
                await asyncio.sleep(60)  # Wait before retrying

async def main():
    parser = argparse.ArgumentParser(description="GCN Live Data Ingestion")
    parser.add_argument("--api-url", default="http://localhost:8000", help="API base URL")
    parser.add_argument("--poll-interval", type=int, default=300, help="Polling interval in seconds")
    parser.add_argument("--once", action="store_true", help="Run once instead of continuously")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    
    # Create ingestion instance
    ingestion = GCNLiveIngestion(
        api_url=args.api_url,
        poll_interval=args.poll_interval
    )
    
    if args.once:
        await ingestion.run_poll_cycle()
    else:
        await ingestion.run_continuous()

if __name__ == "__main__":
    asyncio.run(main())
