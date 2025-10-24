#!/usr/bin/env python3
"""
GCN Simulated Data Ingestion
Generates realistic GCN events for testing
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

class GCNSimIngestion:
    def __init__(self, api_url: str = "http://localhost:8000", poll_interval: int = 3600):
        self.api_client = APIClient(api_url)
        self.poll_interval = poll_interval
        self.logger = logging.getLogger("gcn_sim")
        self.processed_events = set()
        
    def generate_gcn_event(self) -> Dict[str, Any]:
        """Generate a realistic GCN event"""
        
        # Event types and their probabilities
        event_types = {
            "gamma_ray_burst": 0.4,
            "neutrino": 0.2,
            "gravitational_wave": 0.2,
            "supernova": 0.1,
            "fast_radio_burst": 0.1
        }
        
        event_type = random.choices(list(event_types.keys()), weights=list(event_types.values()))[0]
        
        # Generate realistic parameters based on event type
        if event_type == "gamma_ray_burst":
            ra = random.uniform(0, 360)
            dec = random.uniform(-90, 90)
            energy = random.uniform(100, 1000)  # keV
            duration = random.uniform(0.1, 100)  # seconds
            fluence = random.uniform(1e-7, 1e-4)  # erg/cm²
            redshift = random.uniform(0.1, 5.0)
            
            event_data = {
                "id": f"GRB{datetime.now().strftime('%y%m%d')}{random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}",
                "time": (datetime.now(timezone.utc) - timedelta(
                    hours=random.randint(0, 24),
                    minutes=random.randint(0, 59)
                )).isoformat(),
                "ra": ra,
                "dec": dec,
                "energy": energy,
                "event_type": event_type,
                "instrument": random.choice(["Fermi-GBM", "Swift-BAT", "INTEGRAL", "Konus-Wind"]),
                "duration": duration,
                "fluence": fluence,
                "redshift": redshift,
                "classification": random.choice(["long_grb", "short_grb", "ultra_long_grb"]),
                "detection_significance": random.uniform(5, 20)
            }
            
        elif event_type == "neutrino":
            ra = random.uniform(0, 360)
            dec = random.uniform(-90, 90)
            energy = random.uniform(100, 10000)  # GeV
            event_data = {
                "id": f"IceCube-{datetime.now().strftime('%y%m%d')}{random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}",
                "time": (datetime.now(timezone.utc) - timedelta(
                    hours=random.randint(0, 48),
                    minutes=random.randint(0, 59)
                )).isoformat(),
                "ra": ra,
                "dec": dec,
                "energy": energy,
                "event_type": event_type,
                "instrument": "IceCube",
                "alert_type": random.choice(["NU_TRACK", "NU_CASCADE"]),
                "event_energy_tev": energy / 1000,
                "detection_significance": random.uniform(2, 10)
            }
            
        elif event_type == "gravitational_wave":
            ra = random.uniform(0, 360)
            dec = random.uniform(-90, 90)
            distance = random.uniform(50, 2000)  # Mpc
            mass1 = random.uniform(5, 50)  # Solar masses
            mass2 = random.uniform(5, 50)
            snr = random.uniform(8, 25)
            
            event_data = {
                "id": f"S{datetime.now().strftime('%y%m%d')}{random.choice('abcdefghijklmnopqrstuvwxyz')}",
                "time": (datetime.now(timezone.utc) - timedelta(
                    hours=random.randint(0, 72),
                    minutes=random.randint(0, 59)
                )).isoformat(),
                "ra": ra,
                "dec": dec,
                "energy": None,
                "event_type": event_type,
                "instrument": random.choice(["H1L1", "H1L1V1", "H1L1V1K1"]),
                "distance": distance,
                "mass1": mass1,
                "mass2": mass2,
                "snr": snr,
                "far": random.uniform(1e-8, 1e-4),
                "classification": {
                    "BBH": random.uniform(0.5, 0.9),
                    "BNS": random.uniform(0.05, 0.3),
                    "NSBH": random.uniform(0.05, 0.2),
                    "Terrestrial": random.uniform(0.01, 0.1)
                }
            }
            
        elif event_type == "supernova":
            ra = random.uniform(0, 360)
            dec = random.uniform(-90, 90)
            magnitude = random.uniform(12, 20)
            redshift = random.uniform(0.01, 0.5)
            
            event_data = {
                "id": f"SN{datetime.now().strftime('%y%m%d')}{random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}",
                "time": (datetime.now(timezone.utc) - timedelta(
                    days=random.randint(0, 30),
                    hours=random.randint(0, 23)
                )).isoformat(),
                "ra": ra,
                "dec": dec,
                "energy": None,
                "event_type": event_type,
                "instrument": random.choice(["ZTF", "ATLAS", "Pan-STARRS", "LSST"]),
                "magnitude": magnitude,
                "redshift": redshift,
                "classification": random.choice(["Ia", "Ib", "Ic", "II", "IIn"])
            }
            
        else:  # fast_radio_burst
            ra = random.uniform(0, 360)
            dec = random.uniform(-90, 90)
            dm = random.uniform(100, 2000)  # pc/cm³
            width = random.uniform(0.1, 100)  # ms
            
            event_data = {
                "id": f"FRB{datetime.now().strftime('%y%m%d')}{random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}",
                "time": (datetime.now(timezone.utc) - timedelta(
                    hours=random.randint(0, 168),  # Up to a week
                    minutes=random.randint(0, 59)
                )).isoformat(),
                "ra": ra,
                "dec": dec,
                "energy": None,
                "event_type": event_type,
                "instrument": random.choice(["CHIME", "ASKAP", "Parkes", "FAST"]),
                "dm": dm,
                "width": width,
                "fluence": random.uniform(0.1, 100)  # Jy ms
            }
        
        return event_data
    
    def parse_gcn_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse GCN event into normalized format"""
        try:
            # Create normalized alert data
            alert_data = {
                "stream": "GCN_SIM",
                "event_time": event["time"],
                "ra": event["ra"],
                "dec": event["dec"],
                "energy": event.get("energy"),
                "p_area_sqdeg": random.uniform(10, 100),  # Sky area in square degrees
                "raw": {
                    "event_id": event["id"],
                    "event_type": event["event_type"],
                    "instrument": event.get("instrument", "Unknown"),
                    "source": "simulated"
                }
            }
            
            # Add event-specific data
            if event["event_type"] == "gamma_ray_burst":
                alert_data["raw"].update({
                    "duration": event.get("duration"),
                    "fluence": event.get("fluence"),
                    "redshift": event.get("redshift"),
                    "classification": event.get("classification"),
                    "detection_significance": event.get("detection_significance")
                })
            elif event["event_type"] == "neutrino":
                alert_data["raw"].update({
                    "alert_type": event.get("alert_type"),
                    "event_energy_tev": event.get("event_energy_tev"),
                    "detection_significance": event.get("detection_significance")
                })
            elif event["event_type"] == "gravitational_wave":
                alert_data["raw"].update({
                    "distance": event.get("distance"),
                    "mass1": event.get("mass1"),
                    "mass2": event.get("mass2"),
                    "snr": event.get("snr"),
                    "far": event.get("far"),
                    "classification": event.get("classification")
                })
            elif event["event_type"] == "supernova":
                alert_data["raw"].update({
                    "magnitude": event.get("magnitude"),
                    "redshift": event.get("redshift"),
                    "classification": event.get("classification")
                })
            elif event["event_type"] == "fast_radio_burst":
                alert_data["raw"].update({
                    "dm": event.get("dm"),
                    "width": event.get("width"),
                    "fluence": event.get("fluence")
                })
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Error parsing GCN event: {e}")
            return None
    
    async def process_events(self):
        """Process GCN events and post to API"""
        self.logger.info("Starting GCN simulation cycle")
        
        # Generate 0-2 events per cycle (realistic rate)
        # For testing, increase probability of events
        num_events = random.choices([0, 1, 2], weights=[0.3, 0.5, 0.2])[0]
        
        if num_events == 0:
            self.logger.info("No new GCN events generated this cycle")
            return
        
        self.logger.info(f"Generated {num_events} GCN events")
        
        processed_count = 0
        
        for _ in range(num_events):
            try:
                # Generate event
                event = self.generate_gcn_event()
                event_id = event["id"]
                
                # Skip if already processed
                if event_id in self.processed_events:
                    continue
                
                # Parse the event
                alert_data = self.parse_gcn_event(event)
                if not alert_data:
                    continue
                
                # Post to API
                success = self.api_client.post_event(alert_data)
                if success:
                    self.processed_events.add(event_id)
                    processed_count += 1
                    self.logger.info(f"Posted GCN event {event_id} ({event['event_type']})")
                else:
                    self.logger.error(f"Failed to post GCN event {event_id}")
                    
            except Exception as e:
                self.logger.error(f"Error processing GCN event: {e}")
        
        self.logger.info(f"Processed {processed_count} new GCN events")
    
    async def run_once(self):
        """Run ingestion once"""
        await self.process_events()
    
    async def run_continuous(self):
        """Run ingestion continuously"""
        self.logger.info(f"Starting GCN simulation ingestion (polling every {self.poll_interval}s)")
        
        while True:
            try:
                await self.process_events()
            except Exception as e:
                self.logger.error(f"Error in GCN simulation cycle: {e}")
            
            await asyncio.sleep(self.poll_interval)

async def main():
    parser = argparse.ArgumentParser(description="GCN Simulated Data Ingestion")
    parser.add_argument("--api-url", default="http://localhost:8000", help="API URL")
    parser.add_argument("--poll-interval", type=int, default=3600, help="Polling interval in seconds")
    parser.add_argument("--once", action="store_true", help="Run once instead of continuously")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    
    # Create ingestion instance
    ingestion = GCNSimIngestion(
        api_url=args.api_url,
        poll_interval=args.poll_interval
    )
    
    if args.once:
        await ingestion.run_once()
    else:
        await ingestion.run_continuous()

if __name__ == "__main__":
    asyncio.run(main())
