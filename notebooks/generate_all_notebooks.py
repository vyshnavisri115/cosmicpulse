#!/usr/bin/env python3
"""
Batch Notebook Generation for CosmicPulse Events
Generates notebooks for all events or a filtered subset
"""

import argparse
import requests
import json
import time
from pathlib import Path
from render_template import NotebookGenerator

def get_all_events(api_url: str, limit: int = None) -> list:
    """Fetch all events from API"""
    try:
        response = requests.get(f"{api_url}/events")
        response.raise_for_status()
        data = response.json()
        events = data.get('items', [])
        
        if limit:
            events = events[:limit]
        
        return events
    except requests.RequestException as e:
        print(f"Error fetching events: {e}")
        return []

def filter_events(events: list, stream_filter: str = None, status_filter: str = None) -> list:
    """Filter events by stream or status"""
    filtered = events
    
    if stream_filter:
        filtered = [e for e in filtered if stream_filter.lower() in e.get('stream', '').lower()]
    
    if status_filter:
        filtered = [e for e in filtered if e.get('status') == status_filter]
    
    return filtered

def main():
    parser = argparse.ArgumentParser(description='Generate notebooks for multiple CosmicPulse events')
    parser.add_argument('--api-url', default='http://localhost:8000', help='API base URL')
    parser.add_argument('--limit', type=int, help='Limit number of events to process')
    parser.add_argument('--stream', help='Filter by stream type (e.g., GCN_SIM, LIGO_SIM)')
    parser.add_argument('--status', help='Filter by status (e.g., active, retracted)')
    parser.add_argument('--delay', type=float, default=1.0, help='Delay between requests (seconds)')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be generated without creating notebooks')
    
    args = parser.parse_args()
    
    print(f"🚀 Batch notebook generation")
    print(f"📡 API URL: {args.api_url}")
    print(f"⏱️  Delay: {args.delay}s between requests")
    
    # Fetch events
    print("\n📋 Fetching events...")
    events = get_all_events(args.api_url, args.limit)
    
    if not events:
        print("❌ No events found")
        return 1
    
    # Apply filters
    if args.stream or args.status:
        events = filter_events(events, args.stream, args.status)
        print(f"🔍 Filtered to {len(events)} events")
    
    if not events:
        print("❌ No events match the filters")
        return 1
    
    print(f"📊 Found {len(events)} events to process")
    
    if args.dry_run:
        print("\n🔍 DRY RUN - Events that would be processed:")
        for i, event in enumerate(events, 1):
            print(f"  {i}. {event.get('id', 'Unknown')} - {event.get('stream', 'Unknown')} - {event.get('status', 'Unknown')}")
        return 0
    
    # Generate notebooks
    generator = NotebookGenerator(api_url=args.api_url)
    success_count = 0
    error_count = 0
    
    print(f"\n📓 Generating notebooks...")
    
    for i, event in enumerate(events, 1):
        event_id = event.get('id', 'Unknown')
        stream = event.get('stream', 'Unknown')
        status = event.get('status', 'Unknown')
        
        print(f"\n[{i}/{len(events)}] Processing {event_id} ({stream}, {status})")
        
        try:
            success = generator.generate_notebook(event_id)
            if success:
                success_count += 1
                print(f"✅ Generated notebook for {event_id}")
            else:
                error_count += 1
                print(f"❌ Failed to generate notebook for {event_id}")
        except Exception as e:
            error_count += 1
            print(f"❌ Error processing {event_id}: {e}")
        
        # Delay between requests
        if i < len(events):
            time.sleep(args.delay)
    
    # Summary
    print(f"\n📊 Generation Summary:")
    print(f"   ✅ Successful: {success_count}")
    print(f"   ❌ Failed: {error_count}")
    print(f"   📈 Total: {len(events)}")
    
    if success_count > 0:
        print(f"\n📓 Generated notebooks:")
        print(f"   📁 Location: {generator.notebooks_dir}")
        print(f"   🌐 Open with: jupyter notebook")
    
    return 0 if error_count == 0 else 1

if __name__ == "__main__":
    exit(main())
