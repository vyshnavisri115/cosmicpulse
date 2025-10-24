#!/usr/bin/env python3
"""
LIGO Simulated Data Ingestion
Generates realistic LIGO gravitational wave events for testing
"""

import asyncio
import json
import logging
import time
import random
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import argparse
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'api'))

from base import APIClient, normalize_alert, setup_logging

class LIGOSimIngestion:
    def __init__(self, api_url: str = "http://localhost:8000", poll_interval: int = 7200):
        self.api_client = APIClient(api_url)
        self.poll_interval = poll_interval
        self.logger = logging.getLogger("ligo_sim")
        self.processed_events = set()
        
    def generate_ligo_event(self) -> Dict[str, Any]:
        """Generate a realistic LIGO gravitational wave event"""
        
        # Event types and their probabilities
        event_types = {
            "BBH": 0.6,  # Binary Black Hole
            "BNS": 0.25, # Binary Neutron Star
            "NSBH": 0.1, # Neutron Star-Black Hole
            "BURST": 0.05 # Burst event
        }
        
        event_type = random.choices(list(event_types.keys()), weights=list(event_types.values()))[0]
        
        # Generate realistic parameters
        if event_type == "BBH":
            snr = random.uniform(8.0, 25.0)
            far = random.uniform(1e-8, 1e-4)
            distance = random.uniform(100, 2000)  # Mpc
            mass1 = random.uniform(10, 50)  # Solar masses
            mass2 = random.uniform(10, 50)
        elif event_type == "BNS":
            snr = random.uniform(6.0, 15.0)
            far = random.uniform(1e-6, 1e-3)
            distance = random.uniform(50, 500)  # Mpc
            mass1 = random.uniform(1.1, 2.0)  # Solar masses
            mass2 = random.uniform(1.1, 2.0)
        elif event_type == "NSBH":
            snr = random.uniform(7.0, 20.0)
            far = random.uniform(1e-7, 1e-4)
            distance = random.uniform(100, 1000)  # Mpc
            mass1 = random.uniform(5, 30)  # Solar masses
            mass2 = random.uniform(1.1, 2.0)
        else:  # BURST
            snr = random.uniform(5.0, 12.0)
            far = random.uniform(1e-5, 1e-2)
            distance = random.uniform(50, 1000)  # Mpc
            mass1 = None
            mass2 = None
        
        # Generate sky position
        ra = random.uniform(0, 360)
        dec = random.uniform(-90, 90)
        
        # Generate event time (recent)
        event_time = datetime.now(timezone.utc) - timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )
        
        # Generate event ID
        event_id = f"S{event_time.strftime('%y%m%d')}{random.choice('abcdefghijklmnopqrstuvwxyz')}"
        
        return {
            "id": event_id,
            "time": event_time.isoformat(),
            "ra": ra,
            "dec": dec,
            "snr": snr,
            "far": far,
            "distance": distance,
            "mass1": mass1,
            "mass2": mass2,
            "event_type": event_type,
            "detector": random.choice(["H1", "L1", "V1", "H1L1", "H1L1V1"]),
            "classification": {
                "BBH": 0.8 if event_type == "BBH" else 0.1,
                "BNS": 0.8 if event_type == "BNS" else 0.1,
                "NSBH": 0.8 if event_type == "NSBH" else 0.1,
                "Terrestrial": 0.05
            }
        }
    
    def parse_ligo_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse LIGO event into normalized format"""
        try:
            # Create normalized alert data
            alert_data = {
                "stream": "LIGO_SIM",
                "event_time": event["time"],
                "ra": event["ra"],
                "dec": event["dec"],
                "energy": None,
                "p_area_sqdeg": random.uniform(50, 500),  # Sky area in square degrees
                "raw": {
                    "event_id": event["id"],
                    "event_type": "gravitational_wave",
                    "detector": event["detector"],
                    "snr": event["snr"],
                    "far": event["far"],
                    "distance": {
                        "mean": event["distance"],
                        "std": event["distance"] * 0.1,
                        "unit": "Mpc"
                    },
                    "classification": event["classification"],
                    "mass1": event.get("mass1"),
                    "mass2": event.get("mass2"),
                    "source": "simulated"
                }
            }
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Error parsing LIGO event: {e}")
            return None
    
    async def process_events(self):
        """Process LIGO events and post to API"""
        self.logger.info("Starting LIGO simulation cycle")
        
        # Generate 0-2 events per cycle (realistic rate)
        num_events = random.choices([0, 1, 2], weights=[0.7, 0.25, 0.05])[0]
        
        if num_events == 0:
            self.logger.info("No new LIGO events generated this cycle")
            return
        
        self.logger.info(f"Generated {num_events} LIGO events")
        
        processed_count = 0
        
        for _ in range(num_events):
            try:
                # Generate event
                event = self.generate_ligo_event()
                event_id = event["id"]
                
                # Skip if already processed
                if event_id in self.processed_events:
                    continue
                
                # Parse the event
                alert_data = self.parse_ligo_event(event)
                if not alert_data:
                    continue
                
                # Post to API
                success = self.api_client.post_event(alert_data)
                if success:
                    self.processed_events.add(event_id)
                    processed_count += 1
                    self.logger.info(f"Posted LIGO event {event_id} ({event['event_type']}, SNR={event['snr']:.1f})")
                else:
                    self.logger.error(f"Failed to post LIGO event {event_id}")
                    
            except Exception as e:
                self.logger.error(f"Error processing LIGO event: {e}")
        
        self.logger.info(f"Processed {processed_count} new LIGO events")
    
    async def run_once(self):
        """Run ingestion once"""
        await self.process_events()
    
    async def run_continuous(self):
        """Run ingestion continuously"""
        self.logger.info(f"Starting LIGO simulation ingestion (polling every {self.poll_interval}s)")
        
        while True:
            try:
                await self.process_events()
            except Exception as e:
                self.logger.error(f"Error in LIGO simulation cycle: {e}")
            
            await asyncio.sleep(self.poll_interval)

async def main():
    parser = argparse.ArgumentParser(description="LIGO Simulated Data Ingestion")
    parser.add_argument("--api-url", default="http://localhost:8000", help="API URL")
    parser.add_argument("--poll-interval", type=int, default=7200, help="Polling interval in seconds")
    parser.add_argument("--once", action="store_true", help="Run once instead of continuously")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    
    # Create ingestion instance
    ingestion = LIGOSimIngestion(
        api_url=args.api_url,
        poll_interval=args.poll_interval
    )
    
    if args.once:
        await ingestion.run_once()
    else:
        await ingestion.run_continuous()

if __name__ == "__main__":
    asyncio.run(main())
