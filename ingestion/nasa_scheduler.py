#!/usr/bin/env python3
"""
NASA Data Ingestion Scheduler
Unified scheduler for NASA DONKI and GCN data ingestion
"""

import argparse
import asyncio
import logging
import sys
import subprocess
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))

from base import setup_logging

class NASAScheduler:
    """Scheduler for NASA data ingestion"""
    
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url
        self.logger = logging.getLogger(__name__)
        self.scripts_dir = Path(__file__).parent
        
        # Script configurations
        self.scripts = {
            'donki': {
                'script': 'nasa_donki.py',
                'args': ['--days', '1', '--event-types', 'flr', 'cme', 'sep'],
                'interval': 3600,  # 1 hour
                'description': 'NASA DONKI Solar Events'
            },
            'gcn': {
                'script': 'nasa_gcn.py',
                'args': ['--recent', '--limit', '50'],
                'interval': 1800,  # 30 minutes
                'description': 'NASA GCN GRB Events'
            }
        }
    
    async def run_script(self, script_name: str, args: List[str]) -> bool:
        """Run a NASA ingestion script"""
        script_config = self.scripts.get(script_name)
        if not script_config:
            self.logger.error(f"Unknown script: {script_name}")
            return False
        
        script_path = self.scripts_dir / script_config['script']
        full_args = [str(script_path)] + args + ['--api-url', self.api_url]
        
        try:
            self.logger.info(f"Running {script_config['description']}...")
            result = subprocess.run(
                [sys.executable] + full_args,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                self.logger.info(f"✅ {script_config['description']} completed successfully")
                if result.stdout:
                    self.logger.debug(f"Output: {result.stdout}")
                return True
            else:
                self.logger.error(f"❌ {script_config['description']} failed with return code {result.returncode}")
                if result.stderr:
                    self.logger.error(f"Error: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error(f"⏰ {script_config['description']} timed out")
            return False
        except Exception as e:
            self.logger.error(f"💥 Error running {script_config['description']}: {e}")
            return False
    
    async def run_single_ingestion(self, script_name: str) -> bool:
        """Run a single ingestion cycle"""
        script_config = self.scripts.get(script_name)
        if not script_config:
            self.logger.error(f"Unknown script: {script_name}")
            return False
        
        return await self.run_script(script_name, script_config['args'])
    
    async def run_all_ingestion(self) -> Dict[str, bool]:
        """Run all NASA ingestion scripts"""
        results = {}
        
        for script_name in self.scripts:
            self.logger.info(f"🔄 Starting {self.scripts[script_name]['description']}...")
            success = await self.run_single_ingestion(script_name)
            results[script_name] = success
            
            if success:
                self.logger.info(f"✅ {self.scripts[script_name]['description']} completed")
            else:
                self.logger.error(f"❌ {self.scripts[script_name]['description']} failed")
        
        return results
    
    async def run_continuous(self, interval: int = 3600):
        """Run continuous ingestion with specified interval"""
        self.logger.info(f"🚀 Starting continuous NASA data ingestion (interval: {interval}s)")
        
        while True:
            try:
                start_time = datetime.now()
                self.logger.info(f"⏰ Starting ingestion cycle at {start_time}")
                
                results = await self.run_all_ingestion()
                
                # Log summary
                successful = sum(1 for success in results.values() if success)
                total = len(results)
                self.logger.info(f"📊 Cycle complete: {successful}/{total} scripts successful")
                
                # Wait for next cycle
                self.logger.info(f"⏳ Waiting {interval} seconds until next cycle...")
                await asyncio.sleep(interval)
                
            except KeyboardInterrupt:
                self.logger.info("🛑 Stopping continuous ingestion")
                break
            except Exception as e:
                self.logger.error(f"💥 Error in continuous mode: {e}")
                self.logger.info("⏳ Waiting 60 seconds before retry...")
                await asyncio.sleep(60)
    
    def get_status(self) -> Dict[str, Any]:
        """Get status of NASA data sources"""
        status = {
            'timestamp': datetime.now().isoformat(),
            'scripts': {}
        }
        
        for script_name, config in self.scripts.items():
            status['scripts'][script_name] = {
                'description': config['description'],
                'script': config['script'],
                'interval': config['interval'],
                'args': config['args']
            }
        
        return status

async def main():
    parser = argparse.ArgumentParser(description='NASA Data Ingestion Scheduler')
    parser.add_argument('--api-url', default='http://localhost:8000', help='CosmicPulse API URL')
    parser.add_argument('--script', choices=['donki', 'gcn'], help='Run specific script only')
    parser.add_argument('--continuous', action='store_true', help='Run continuously')
    parser.add_argument('--interval', type=int, default=3600, help='Interval in seconds for continuous mode')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose logging')
    parser.add_argument('--status', action='store_true', help='Show status and exit')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    logger = logging.getLogger(__name__)
    
    # Create scheduler
    scheduler = NASAScheduler(api_url=args.api_url)
    
    if args.status:
        status = scheduler.get_status()
        print("🔍 NASA Data Ingestion Status:")
        print(f"📅 Timestamp: {status['timestamp']}")
        print(f"🌐 API URL: {args.api_url}")
        print("\n📋 Available Scripts:")
        for script_name, config in status['scripts'].items():
            print(f"  • {script_name}: {config['description']}")
            print(f"    Script: {config['script']}")
            print(f"    Interval: {config['interval']}s")
            print(f"    Args: {' '.join(config['args'])}")
        return 0
    
    if args.script:
        # Run specific script
        logger.info(f"🎯 Running {args.script} script only")
        success = await scheduler.run_single_ingestion(args.script)
        return 0 if success else 1
    
    if args.continuous:
        # Run continuously
        await scheduler.run_continuous(args.interval)
        return 0
    else:
        # Run once
        logger.info("🔄 Running single NASA data ingestion cycle")
        results = await scheduler.run_all_ingestion()
        
        successful = sum(1 for success in results.values() if success)
        total = len(results)
        
        if successful == total:
            logger.info(f"✅ All {total} scripts completed successfully")
            return 0
        else:
            logger.error(f"❌ {total - successful}/{total} scripts failed")
            return 1

if __name__ == "__main__":
    exit(asyncio.run(main()))
