#!/usr/bin/env python3
"""
NASA Data Ingestion Scheduler
Automated scheduler for NASA DONKI and GCN data ingestion using APScheduler
"""

import sys
import logging
import asyncio
from pathlib import Path
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
import subprocess

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))

from base import setup_logging

class NASADataScheduler:
    """Scheduler for NASA data ingestion using APScheduler"""
    
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url
        self.scheduler = BlockingScheduler()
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
        
        # Setup event listeners
        self.scheduler.add_listener(self._job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self._job_error, EVENT_JOB_ERROR)
    
    def _job_executed(self, event):
        """Handle successful job execution"""
        self.logger.info(f"✅ Job {event.job_id} executed successfully")
    
    def _job_error(self, event):
        """Handle job execution errors"""
        self.logger.error(f"❌ Job {event.job_id} failed: {event.exception}")
    
    def run_script(self, script_name: str, args: list = None) -> bool:
        """Run a NASA ingestion script"""
        script_config = self.scripts.get(script_name)
        if not script_config:
            self.logger.error(f"Unknown script: {script_name}")
            return False
        
        if args is None:
            args = script_config['args']
        
        script_path = self.scripts_dir / script_config['script']
        full_args = [str(script_path)] + args + ['--api-url', self.api_url]
        
        try:
            self.logger.info(f"🔄 Running {script_config['description']}...")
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
    
    def fetch_donki_data(self):
        """Fetch NASA DONKI solar events data"""
        self.logger.info("🌞 Fetching NASA DONKI solar events...")
        return self.run_script('donki')
    
    def fetch_gcn_data(self):
        """Fetch NASA GCN GRB events data"""
        self.logger.info("☄️ Fetching NASA GCN GRB events...")
        return self.run_script('gcn')
    
    def fetch_all_data(self):
        """Fetch all NASA data sources"""
        self.logger.info("🚀 Starting comprehensive NASA data ingestion...")
        
        # Run DONKI
        donki_success = self.fetch_donki_data()
        
        # Run GCN
        gcn_success = self.fetch_gcn_data()
        
        # Summary
        if donki_success and gcn_success:
            self.logger.info("✅ All NASA data sources completed successfully")
        else:
            self.logger.error("❌ Some NASA data sources failed")
        
        return donki_success and gcn_success
    
    def setup_schedules(self):
        """Setup scheduled jobs"""
        # NASA DONKI - every hour
        self.scheduler.add_job(
            self.fetch_donki_data,
            trigger=IntervalTrigger(minutes=60),
            id='nasa_donki',
            name='NASA DONKI Solar Events',
            replace_existing=True
        )
        
        # NASA GCN - every 30 minutes
        self.scheduler.add_job(
            self.fetch_gcn_data,
            trigger=IntervalTrigger(minutes=30),
            id='nasa_gcn',
            name='NASA GCN GRB Events',
            replace_existing=True
        )
        
        # Comprehensive fetch - every 2 hours
        self.scheduler.add_job(
            self.fetch_all_data,
            trigger=IntervalTrigger(hours=2),
            id='nasa_all',
            name='All NASA Data Sources',
            replace_existing=True
        )
        
        # Daily comprehensive fetch at 6 AM
        self.scheduler.add_job(
            self.fetch_all_data,
            trigger=CronTrigger(hour=6, minute=0),
            id='nasa_daily',
            name='Daily NASA Data Fetch',
            replace_existing=True
        )
        
        self.logger.info("📅 Scheduled jobs configured:")
        self.logger.info("  • NASA DONKI: Every 60 minutes")
        self.logger.info("  • NASA GCN: Every 30 minutes")
        self.logger.info("  • All Sources: Every 2 hours")
        self.logger.info("  • Daily Fetch: 6:00 AM daily")
    
    def start(self):
        """Start the scheduler"""
        self.logger.info("🚀 Starting NASA Data Ingestion Scheduler...")
        self.logger.info(f"🌐 API URL: {self.api_url}")
        
        # Setup schedules
        self.setup_schedules()
        
        # Run initial fetch
        self.logger.info("🔄 Running initial data fetch...")
        self.fetch_all_data()
        
        # Start scheduler
        self.logger.info("⏰ Scheduler started - press Ctrl+C to stop")
        try:
            self.scheduler.start()
        except KeyboardInterrupt:
            self.logger.info("🛑 Scheduler stopped by user")
        except Exception as e:
            self.logger.error(f"💥 Scheduler error: {e}")
        finally:
            self.scheduler.shutdown()
            self.logger.info("✅ Scheduler shutdown complete")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='NASA Data Ingestion Scheduler')
    parser.add_argument('--api-url', default='http://localhost:8000', help='CosmicPulse API URL')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose logging')
    parser.add_argument('--test', action='store_true', help='Run single test and exit')
    parser.add_argument('--script', choices=['donki', 'gcn', 'all'], help='Run specific script only')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(level="DEBUG" if args.verbose else "INFO")
    logger = logging.getLogger(__name__)
    
    # Create scheduler
    scheduler = NASADataScheduler(api_url=args.api_url)
    
    if args.test:
        # Test mode - run once and exit
        logger.info("🧪 Running in test mode...")
        if args.script == 'donki':
            success = scheduler.fetch_donki_data()
        elif args.script == 'gcn':
            success = scheduler.fetch_gcn_data()
        else:
            success = scheduler.fetch_all_data()
        
        if success:
            logger.info("✅ Test completed successfully")
            return 0
        else:
            logger.error("❌ Test failed")
            return 1
    
    if args.script:
        # Run specific script once
        logger.info(f"🎯 Running {args.script} script only...")
        if args.script == 'donki':
            success = scheduler.fetch_donki_data()
        elif args.script == 'gcn':
            success = scheduler.fetch_gcn_data()
        else:
            success = scheduler.fetch_all_data()
        
        return 0 if success else 1
    
    # Start continuous scheduler
    scheduler.start()
    return 0

if __name__ == "__main__":
    exit(main())
