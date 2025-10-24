#!/usr/bin/env python3
"""
GCN Circulars Data Ingestion
Scrapes GCN Circulars for recent cosmic events
"""

import asyncio
import aiohttp
import json
import logging
import time
import re
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import argparse
import sys
import os
from bs4 import BeautifulSoup

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'api'))

from base import APIClient, normalize_alert, setup_logging

# GCN Circulars Configuration
GCN_CIRCULARS_URL = "https://gcn.nasa.gov/circulars"
GCN_CIRCULARS_API = "https://gcn.nasa.gov/api/v1/circulars"

class GCNCircularsIngestion:
    def __init__(self, api_url: str = "http://localhost:8000", poll_interval: int = 1800):
        self.api_client = APIClient(api_url)
        self.poll_interval = poll_interval
        self.logger = logging.getLogger("gcn_circulars")
        self.processed_events = set()
        
    async def fetch_gcn_circulars(self) -> List[Dict[str, Any]]:
        """Fetch GCN Circulars from the website"""
        try:
            async with aiohttp.ClientSession() as session:
                # Try API first
                try:
                    async with session.get(GCN_CIRCULARS_API) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data.get('circulars', [])
                except:
                    pass
                
                # Fallback to web scraping
                async with session.get(GCN_CIRCULARS_URL) as response:
                    if response.status == 200:
                        html = await response.text()
                        return self.parse_circulars_html(html)
                    else:
                        self.logger.error(f"Failed to fetch GCN circulars: {response.status}")
                        return []
        except Exception as e:
            self.logger.error(f"Error fetching GCN circulars: {e}")
            return []
    
    def parse_circulars_html(self, html: str) -> List[Dict[str, Any]]:
        """Parse GCN Circulars from HTML"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            circulars = []
            
            # Look for circular entries in the HTML
            # This is a simplified parser - you might need to adjust based on actual HTML structure
            entries = soup.find_all(['div', 'tr'], class_=re.compile(r'circular|entry'))
            
            for entry in entries[:10]:  # Limit to recent entries
                try:
                    # Extract circular data
                    title_elem = entry.find(['h3', 'h4', 'a'], class_=re.compile(r'title|subject'))
                    date_elem = entry.find(['span', 'div'], class_=re.compile(r'date|time'))
                    content_elem = entry.find(['p', 'div'], class_=re.compile(r'content|body'))
                    
                    if title_elem:
                        title = title_elem.get_text().strip()
                        date = date_elem.get_text().strip() if date_elem else datetime.now().isoformat()
                        content = content_elem.get_text().strip() if content_elem else ""
                        
                        circulars.append({
                            'id': f"circular_{hash(title)}",
                            'title': title,
                            'date': date,
                            'content': content,
                            'source': 'gcn_circulars'
                        })
                except Exception as e:
                    self.logger.debug(f"Error parsing circular entry: {e}")
                    continue
            
            return circulars
            
        except Exception as e:
            self.logger.error(f"Error parsing circulars HTML: {e}")
            return []
    
    def parse_gcn_circular(self, circular: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse GCN circular into normalized format"""
        try:
            # Extract event information from circular content
            content = circular.get('content', '').lower()
            title = circular.get('title', '').lower()
            
            # Look for event types
            event_type = "unknown"
            if any(keyword in content for keyword in ['grb', 'gamma-ray burst', 'gamma ray burst']):
                event_type = "gamma_ray_burst"
            elif any(keyword in content for keyword in ['neutrino', 'icecube']):
                event_type = "neutrino"
            elif any(keyword in content for keyword in ['gravitational wave', 'ligo', 'virgo']):
                event_type = "gravitational_wave"
            elif any(keyword in content for keyword in ['supernova', 'sn']):
                event_type = "supernova"
            
            # Extract coordinates if available
            ra, dec = self.extract_coordinates(content)
            
            # Extract event time
            event_time = self.extract_event_time(circular.get('date', ''))
            
            # Create normalized alert data
            alert_data = {
                "stream": "GCN_CIRCULARS",
                "event_time": event_time,
                "ra": ra,
                "dec": dec,
                "energy": None,
                "p_area_sqdeg": 100.0,  # Default sky area
                "raw": {
                    "event_id": circular.get('id', 'unknown'),
                    "event_type": event_type,
                    "title": circular.get('title', ''),
                    "content": circular.get('content', ''),
                    "source": "gcn_circulars"
                }
            }
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Error parsing GCN circular: {e}")
            return None
    
    def extract_coordinates(self, content: str) -> tuple:
        """Extract RA and Dec from circular content"""
        try:
            # Look for coordinate patterns
            ra_pattern = r'ra[:\s]*(\d+\.?\d*)[°\s]*(\d+\.?\d*)[°\s]*(\d+\.?\d*)[°\s]*'
            dec_pattern = r'dec[:\s]*([+-]?\d+\.?\d*)[°\s]*(\d+\.?\d*)[°\s]*(\d+\.?\d*)[°\s]*'
            
            ra_match = re.search(ra_pattern, content, re.IGNORECASE)
            dec_match = re.search(dec_pattern, content, re.IGNORECASE)
            
            if ra_match and dec_match:
                # Convert to decimal degrees
                ra_hours = float(ra_match.group(1))
                ra_minutes = float(ra_match.group(2))
                ra_seconds = float(ra_match.group(3))
                ra = (ra_hours + ra_minutes/60 + ra_seconds/3600) * 15  # Convert to degrees
                
                dec_degrees = float(dec_match.group(1))
                dec_minutes = float(dec_match.group(2))
                dec_seconds = float(dec_match.group(3))
                dec = dec_degrees + dec_minutes/60 + dec_seconds/3600
                
                return ra, dec
            
            return 0.0, 0.0
            
        except Exception as e:
            self.logger.debug(f"Error extracting coordinates: {e}")
            return 0.0, 0.0
    
    def extract_event_time(self, date_str: str) -> str:
        """Extract event time from date string"""
        try:
            # Try to parse various date formats
            for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%d %b %Y', '%B %d, %Y']:
                try:
                    dt = datetime.strptime(date_str, fmt)
                    return dt.replace(tzinfo=timezone.utc).isoformat()
                except ValueError:
                    continue
            
            # Default to current time
            return datetime.now(timezone.utc).isoformat()
            
        except Exception as e:
            self.logger.debug(f"Error extracting event time: {e}")
            return datetime.now(timezone.utc).isoformat()
    
    async def process_events(self):
        """Process GCN circulars and post to API"""
        self.logger.info("Starting GCN circulars polling cycle")
        
        # Fetch circulars
        circulars = await self.fetch_gcn_circulars()
        self.logger.info(f"Fetched {len(circulars)} GCN circulars")
        
        processed_count = 0
        
        for circular in circulars:
            circular_id = circular.get('id', 'unknown')
            
            # Skip if already processed
            if circular_id in self.processed_events:
                continue
            
            try:
                # Parse the circular
                alert_data = self.parse_gcn_circular(circular)
                if not alert_data:
                    continue
                
                # Post to API
                success = self.api_client.post_event(alert_data)
                if success:
                    self.processed_events.add(circular_id)
                    processed_count += 1
                    self.logger.info(f"Posted GCN circular {circular_id} ({alert_data['raw']['event_type']})")
                else:
                    self.logger.error(f"Failed to post GCN circular {circular_id}")
                    
            except Exception as e:
                self.logger.error(f"Error processing GCN circular {circular_id}: {e}")
        
        self.logger.info(f"Processed {processed_count} new GCN circulars")
    
    async def run_once(self):
        """Run ingestion once"""
        await self.process_events()
    
    async def run_continuous(self):
        """Run ingestion continuously"""
        self.logger.info(f"Starting GCN circulars ingestion (polling every {self.poll_interval}s)")
        
        while True:
            try:
                await self.process_events()
            except Exception as e:
                self.logger.error(f"Error in GCN circulars cycle: {e}")
            
            await asyncio.sleep(self.poll_interval)

async def main():
    parser = argparse.ArgumentParser(description="GCN Circulars Data Ingestion")
    parser.add_argument("--api-url", default="http://localhost:8000", help="API URL")
    parser.add_argument("--poll-interval", type=int, default=1800, help="Polling interval in seconds")
    parser.add_argument("--once", action="store_true", help="Run once instead of continuously")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    
    # Create ingestion instance
    ingestion = GCNCircularsIngestion(
        api_url=args.api_url,
        poll_interval=args.poll_interval
    )
    
    if args.once:
        await ingestion.run_once()
    else:
        await ingestion.run_continuous()

if __name__ == "__main__":
    asyncio.run(main())
