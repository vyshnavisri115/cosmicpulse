"""
Example usage of processing modules
"""
from datetime import datetime
import json

# Import processing modules
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from processing.normalize import normalize_gcn, normalize_event
from processing.crossmatch import crossmatch_galaxies
from processing.observability import compute_observability, compute_dark_time_windows


def example_normalize_gcn():
    """Example: Normalize a GCN gravitational wave alert"""
    print("=" * 60)
    print("Example 1: Normalize GCN Alert")
    print("=" * 60)
    
    # Sample GCN GW alert payload
    gcn_payload = {
        "event_id": "S251013a",
        "event_type": "gravitational_wave",
        "trigger_time": "2025-10-13T14:23:12.456Z",
        "ra": 183.67,
        "dec": -23.45,
        "area_90": 124.8,
        "classification": {
            "BBH": 0.89,
            "BNS": 0.08,
            "NSBH": 0.02,
            "Terrestrial": 0.01
        },
        "far": 1.2e-8,
        "p_astro": 0.99,
        "distance": {
            "mean": 420,
            "std": 180,
            "unit": "Mpc"
        },
        "instruments": ["H1", "L1", "V1"]
    }
    
    # Normalize
    normalized = normalize_gcn(gcn_payload)
    
    print("\nNormalized Event:")
    print(json.dumps(normalized, indent=2, default=str))
    print()


def example_crossmatch():
    """Example: Cross-match event with galaxy catalog"""
    print("=" * 60)
    print("Example 2: Cross-match with Galaxy Catalog")
    print("=" * 60)
    
    # Event position (LIGO GW event)
    ra = 183.67
    dec = -23.45
    
    print(f"\nSearching for galaxies near RA={ra}°, Dec={dec}°")
    
    # Crossmatch
    matches = crossmatch_galaxies(
        ra=ra,
        dec=dec,
        max_distance=10.0,  # Within 10 degrees
        max_results=5
    )
    
    print(f"\nFound {len(matches)} matches:")
    for i, match in enumerate(matches, 1):
        print(f"\n{i}. {match['name']}")
        print(f"   Position: RA={match['ra']:.2f}°, Dec={match['dec']:.2f}°")
        print(f"   Distance from event: {match['angular_distance']:.3f}° ({match['angular_distance_arcmin']:.1f}')")
        print(f"   Distance: {match['distance']} Mpc")
        print(f"   Type: {match['type']}, Magnitude: {match['magnitude']}")
    print()


def example_observability():
    """Example: Compute observability for an event"""
    print("=" * 60)
    print("Example 3: Compute Observability")
    print("=" * 60)
    
    # Event position
    ra = 183.67
    dec = -23.45
    
    print(f"\nComputing observability for RA={ra}°, Dec={dec}°")
    print("Observatory: Palomar")
    print("Duration: 24 hours")
    
    # Compute observability
    obs = compute_observability(
        ra=ra,
        dec=dec,
        observatory="Palomar",
        duration_hours=24.0,
        min_altitude=30.0
    )
    
    print(f"\nResults:")
    print(f"  Maximum altitude: {obs['max_altitude']:.1f}°")
    print(f"  Transit time: {obs['transit_time']}")
    
    # Count observable time
    observable_count = sum(obs['observable'])
    total_count = len(obs['observable'])
    observable_fraction = observable_count / total_count
    
    print(f"  Observable: {observable_fraction*100:.1f}% of time")
    print(f"  ({observable_count} of {total_count} time points)")
    print()


def example_dark_time():
    """Example: Find dark time windows"""
    print("=" * 60)
    print("Example 4: Dark Time Windows")
    print("=" * 60)
    
    # Event position
    ra = 183.67
    dec = -23.45
    
    print(f"\nFinding dark time windows for RA={ra}°, Dec={dec}°")
    print("Observatory: Palomar")
    print("Duration: 24 hours")
    
    # Compute dark time
    dark = compute_dark_time_windows(
        ra=ra,
        dec=dec,
        observatory="Palomar",
        duration_hours=24.0,
        min_altitude=30.0,
        max_sun_altitude=-12.0,
        max_moon_illumination=0.5
    )
    
    print(f"\nResults:")
    print(f"  Total dark time: {dark['total_dark_hours']:.1f} hours")
    print(f"  Number of windows: {dark['n_windows']}")
    
    if dark['windows']:
        print(f"\n  Dark time windows:")
        for i, window in enumerate(dark['windows'], 1):
            start = datetime.fromisoformat(window['start'])
            end = datetime.fromisoformat(window['end'])
            print(f"    {i}. {start.strftime('%Y-%m-%d %H:%M')} - "
                  f"{end.strftime('%H:%M')} ({window['duration_hours']:.1f}h)")
    else:
        print("  No dark time windows found in this period")
    print()


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("CosmicPulse Processing Modules - Examples")
    print("=" * 60 + "\n")
    
    # Run examples
    example_normalize_gcn()
    example_crossmatch()
    example_observability()
    example_dark_time()
    
    print("=" * 60)
    print("Examples complete!")
    print("=" * 60 + "\n")

