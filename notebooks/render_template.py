#!/usr/bin/env python3
"""
Jupyter Notebook Auto-Generation for CosmicPulse Events
Generates comprehensive analysis notebooks for each event with:
- Event metadata and classification
- Skymap visualization
- Crossmatch analysis
- Observability charts
"""

import json
import argparse
import requests
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

class NotebookGenerator:
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url
        self.notebooks_dir = Path(__file__).parent
        self.template_dir = self.notebooks_dir / "templates"
        
        # Ensure directories exist
        self.notebooks_dir.mkdir(exist_ok=True)
        self.template_dir.mkdir(exist_ok=True)
    
    def fetch_event_data(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Fetch event data from API"""
        try:
            response = requests.get(f"{self.api_url}/events/{event_id}")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching event {event_id}: {e}")
            return None
    
    def fetch_crossmatches(self, event_id: str) -> Optional[list]:
        """Fetch crossmatch data from API"""
        try:
            response = requests.get(f"{self.api_url}/events/{event_id}/crossmatch")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching crossmatches for {event_id}: {e}")
            return None
    
    def fetch_classification(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Fetch classification data from API"""
        try:
            response = requests.post(f"{self.api_url}/events/{event_id}/classify", 
                                   json={"event_id": event_id})
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching classification for {event_id}: {e}")
            return None
    
    def fetch_observability(self, event_id: str, site: str = "paranal") -> Optional[Dict[str, Any]]:
        """Fetch observability data from API"""
        try:
            response = requests.get(f"{self.api_url}/events/{event_id}/observability?site={site}")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching observability for {event_id}: {e}")
            return None
    
    def create_notebook_cells(self, event_id: str, event_data: Dict[str, Any], 
                            crossmatches: Optional[list], classification: Optional[Dict[str, Any]],
                            observability: Optional[Dict[str, Any]]) -> list:
        """Create Jupyter notebook cells for the event"""
        cells = []
        
        # Title cell
        title_cell = {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                f"# Event {event_id} Analysis\n",
                f"**Generated on:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}\n",
                f"**Stream:** {event_data.get('stream', 'Unknown')}\n",
                f"**Status:** {event_data.get('status', 'Unknown')}\n",
                f"**Event Time:** {event_data.get('event_time', 'Unknown')}\n\n",
                "This notebook provides a comprehensive analysis of the cosmic event, including metadata, ",
                "sky localization, crossmatch results, and observability predictions."
            ]
        }
        cells.append(title_cell)
        
        # Setup and imports
        setup_cell = {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "import numpy as np\n",
                "import pandas as pd\n",
                "import matplotlib.pyplot as plt\n",
                "import seaborn as sns\n",
                "import requests\n",
                "import json\n",
                "from datetime import datetime\n",
                "import warnings\n",
                "warnings.filterwarnings('ignore')\n\n",
                "# Set up plotting\n",
                "plt.style.use('seaborn-v0_8')\n",
                "sns.set_palette('husl')\n",
                "%matplotlib inline\n\n",
                "# API configuration\n",
                "API_URL = 'http://localhost:8000'\n",
                "EVENT_ID = '{}'\n".format(event_id)
            ]
        }
        cells.append(setup_cell)
        
        # Event metadata
        metadata_cell = {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "## Event Metadata\n",
                "Basic information about the cosmic event."
            ]
        }
        cells.append(metadata_cell)
        
        metadata_code = {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "# Fetch event data\n",
                "response = requests.get(f'{API_URL}/events/{EVENT_ID}')\n",
                "event_data = response.json()\n\n",
                "print('=== EVENT METADATA ===')\n",
                "print(f'Event ID: {event_data.get(\"id\", \"N/A\")}')\n",
                "print(f'Stream: {event_data.get(\"stream\", \"N/A\")}')\n",
                "print(f'Status: {event_data.get(\"status\", \"N/A\")}')\n",
                "print(f'Event Time: {event_data.get(\"event_time\", \"N/A\")}')\n",
                "print(f'Probability Area: {event_data.get(\"p_area_sqdeg\", \"N/A\")} deg²')\n",
                "print(f'Right Ascension: {event_data.get(\"ra\", \"N/A\")}°')\n",
                "print(f'Declination: {event_data.get(\"dec\", \"N/A\")}°')\n",
                "print(f'Revision: {event_data.get(\"revision\", \"N/A\")}')\n\n",
                "# Display raw data if available\n",
                "if event_data.get('raw'):\n",
                "    print('\\n=== RAW EVENT DATA ===')\n",
                "    for key, value in event_data['raw'].items():\n",
                "        print(f'{key}: {value}')"
            ]
        }
        cells.append(metadata_code)
        
        # Classification analysis
        if classification:
            classification_cell = {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## Event Classification\n",
                    "Machine learning-based classification of the event type."
                ]
            }
            cells.append(classification_cell)
            
            classification_code = {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Fetch classification data\n",
                    "classification_response = requests.post(f'{API_URL}/events/{EVENT_ID}/classify', \n",
                    "                                     json={'event_id': EVENT_ID})\n",
                    "classification = classification_response.json()\n\n",
                    "print('=== CLASSIFICATION RESULTS ===')\n",
                    "print(f'Predicted Type: {classification.get(\"predicted_type\", \"N/A\")}')\n",
                    "print(f'Confidence: {classification.get(\"confidence\", 0):.2%}')\n",
                    "print(f'Model Type: {classification.get(\"model_type\", \"N/A\")}')\n\n",
                    "# Plot probability distribution\n",
                    "if 'probabilities' in classification:\n",
                    "    probs = classification['probabilities']\n",
                    "    \n",
                    "    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))\n",
                    "    \n",
                    "    # Bar plot\n",
                    "    types = list(probs.keys())\n",
                    "    values = list(probs.values())\n",
                    "    colors = plt.cm.viridis(np.linspace(0, 1, len(types)))\n",
                    "    \n",
                    "    bars = ax1.bar(types, values, color=colors)\n",
                    "    ax1.set_title('Event Type Probabilities')\n",
                    "    ax1.set_ylabel('Probability')\n",
                    "    ax1.set_ylim(0, 1)\n",
                    "    ax1.tick_params(axis='x', rotation=45)\n",
                    "    \n",
                    "    # Add value labels on bars\n",
                    "    for bar, value in zip(bars, values):\n",
                    "        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,\n",
                    "                f'{value:.2%}', ha='center', va='bottom')\n",
                    "    \n",
                    "    # Pie chart\n",
                    "    ax2.pie(values, labels=types, autopct='%1.1f%%', startangle=90)\n",
                    "    ax2.set_title('Probability Distribution')\n",
                    "    \n",
                    "    plt.tight_layout()\n",
                    "    plt.show()\n",
                    "    \n",
                    "    # Top predictions\n",
                    "    print('\\n=== TOP PREDICTIONS ===')\n",
                    "    for i, (pred_type, confidence) in enumerate(classification.get('top_predictions', []), 1):\n",
                    "        print(f'{i}. {pred_type}: {confidence:.2%}')"
                ]
            }
            cells.append(classification_code)
        
        # Sky localization
        if event_data.get('ra') is not None and event_data.get('dec') is not None:
            skymap_cell = {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## Sky Localization\n",
                    "Visualization of the event's sky position and uncertainty region."
                ]
            }
            cells.append(skymap_cell)
            
            skymap_code = {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "import matplotlib.pyplot as plt\n",
                    "from matplotlib.patches import Circle\n",
                    "import numpy as np\n\n",
                    "# Event coordinates\n",
                    "ra = event_data.get('ra')\n",
                    "dec = event_data.get('dec')\n",
                    "p_area = event_data.get('p_area_sqdeg', 0)\n\n",
                    "if ra is not None and dec is not None:\n",
                    "    # Create sky map\n",
                    "    fig, ax = plt.subplots(figsize=(12, 8), subplot_kw=dict(projection='mollweide'))\n",
                    "    \n",
                    "    # Convert to radians for plotting\n",
                    "    ra_rad = np.radians(ra)\n",
                    "    dec_rad = np.radians(dec)\n",
                    "    \n",
                    "    # Plot event position\n",
                    "    ax.plot(ra_rad, dec_rad, 'ro', markersize=10, label=f'Event {EVENT_ID}')\n",
                    "    \n",
                    "    # Add uncertainty circle (approximate)\n",
                    "    if p_area > 0:\n",
                    "        # Convert area to radius (approximate)\n",
                    "        radius_deg = np.sqrt(p_area / np.pi)\n",
                    "        radius_rad = np.radians(radius_deg)\n",
                    "        \n",
                    "        circle = Circle((ra_rad, dec_rad), radius_rad, \n",
                    "                       fill=False, color='red', linestyle='--', alpha=0.7)\n",
                    "        ax.add_patch(circle)\n",
                    "    \n",
                    "    # Add grid and labels\n",
                    "    ax.grid(True, alpha=0.3)\n",
                    "    ax.set_xlabel('Right Ascension (hours)')\n",
                    "    ax.set_ylabel('Declination (degrees)')\n",
                    "    ax.set_title(f'Sky Localization for Event {EVENT_ID}')\n",
                    "    ax.legend()\n",
                    "    \n",
                    "    # Format RA axis\n",
                    "    ra_ticks = np.linspace(-np.pi, np.pi, 13)\n",
                    "    ra_labels = [f'{int(12 + t*6/np.pi) % 24}h' for t in ra_ticks]\n",
                    "    ax.set_xticks(ra_ticks)\n",
                    "    ax.set_xticklabels(ra_labels)\n",
                    "    \n",
                    "    plt.tight_layout()\n",
                    "    plt.show()\n",
                    "    \n",
                    "    print(f'Event Position: RA = {ra:.4f}°, Dec = {dec:.4f}°')\n",
                    "    print(f'Probability Area: {p_area:.2f} deg²')\n",
                    "    if p_area > 0:\n",
                    "        print(f'Approximate Uncertainty Radius: {np.sqrt(p_area/np.pi):.2f}°')\n",
                    "else:\n",
                    "    print('No sky coordinates available for this event.')"
                ]
            }
            cells.append(skymap_code)
        
        # Crossmatch analysis
        if crossmatches:
            crossmatch_cell = {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## Galaxy Crossmatch Analysis\n",
                    "Potential host galaxies within the event's localization region."
                ]
            }
            cells.append(crossmatch_cell)
            
            crossmatch_code = {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Fetch crossmatch data\n",
                    "crossmatch_response = requests.get(f'{API_URL}/events/{EVENT_ID}/crossmatch')\n",
                    "crossmatches = crossmatch_response.json()\n\n",
                    "if crossmatches:\n",
                    "    print(f'Found {len(crossmatches)} potential host galaxies')\n",
                    "    print('\\n=== TOP 10 CANDIDATES ===')\n",
                    "    \n",
                    "    # Create DataFrame for analysis\n",
                    "    df = pd.DataFrame(crossmatches)\n",
                    "    \n",
                    "    # Display top candidates\n",
                    "    for i, match in enumerate(crossmatches[:10], 1):\n",
                    "        print(f'{i}. {match.get(\"name\", \"Unknown\")} - '\n",
                    "              f'Distance: {match.get(\"z\", \"N/A\")} - '\n",
                    "              f'Separation: {match.get(\"ang_sep\", \"N/A\")} arcmin - '\n",
                    "              f'Score: {match.get(\"match_probability\", \"N/A\")}')\n",
                    "    \n",
                    "    # Visualization\n",
                    "    if len(crossmatches) > 0:\n",
                    "        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))\n",
                    "        \n",
                    "        # Distance distribution\n",
                    "        distances = [m.get('z', 0) for m in crossmatches if m.get('z') is not None]\n",
                    "        if distances:\n",
                    "            ax1.hist(distances, bins=20, alpha=0.7, color='skyblue', edgecolor='black')\n",
                    "            ax1.set_xlabel('Redshift (z)')\n",
                    "            ax1.set_ylabel('Number of Galaxies')\n",
                    "            ax1.set_title('Distance Distribution')\n",
                    "            ax1.grid(True, alpha=0.3)\n",
                    "        \n",
                    "        # Separation distribution\n",
                    "        separations = [m.get('ang_sep', 0) for m in crossmatches if m.get('ang_sep') is not None]\n",
                    "        if separations:\n",
                    "            ax2.hist(separations, bins=20, alpha=0.7, color='lightcoral', edgecolor='black')\n",
                    "            ax2.set_xlabel('Angular Separation (arcmin)')\n",
                    "            ax2.set_ylabel('Number of Galaxies')\n",
                    "            ax2.set_title('Separation Distribution')\n",
                    "            ax2.grid(True, alpha=0.3)\n",
                    "        \n",
                    "        # Score distribution\n",
                    "        scores = [m.get('match_probability', 0) for m in crossmatches if m.get('match_probability') is not None]\n",
                    "        if scores:\n",
                    "            ax3.hist(scores, bins=20, alpha=0.7, color='lightgreen', edgecolor='black')\n",
                    "            ax3.set_xlabel('Match Probability')\n",
                    "            ax3.set_ylabel('Number of Galaxies')\n",
                    "            ax3.set_title('Score Distribution')\n",
                    "            ax3.grid(True, alpha=0.3)\n",
                    "        \n",
                    "        # Catalog distribution\n",
                    "        catalogs = [m.get('catalog', 'Unknown') for m in crossmatches]\n",
                    "        catalog_counts = pd.Series(catalogs).value_counts()\n",
                    "        if not catalog_counts.empty:\n",
                    "            ax4.pie(catalog_counts.values, labels=catalog_counts.index, autopct='%1.1f%%')\n",
                    "            ax4.set_title('Catalog Distribution')\n",
                    "        \n",
                    "        plt.tight_layout()\n",
                    "        plt.show()\n",
                    "        \n",
                    "        # Summary statistics\n",
                    "        print('\\n=== CROSSMATCH STATISTICS ===')\n",
                    "        print(f'Total candidates: {len(crossmatches)}')\n",
                    "        if distances:\n",
                    "            print(f'Distance range: {min(distances):.3f} - {max(distances):.3f}')\n",
                    "        if separations:\n",
                    "            print(f'Separation range: {min(separations):.2f} - {max(separations):.2f} arcmin')\n",
                    "        if scores:\n",
                    "            print(f'Score range: {min(scores):.3f} - {max(scores):.3f}')\n",
                    "else:\n",
                    "    print('No crossmatch data available for this event.')"
                ]
            }
            cells.append(crossmatch_code)
        
        # Observability analysis
        if observability:
            observability_cell = {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## Observability Analysis\n",
                    "Visibility predictions for major observatories."
                ]
            }
            cells.append(observability_cell)
            
            observability_code = {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "# Fetch observability data\n",
                    "observability_response = requests.get(f'{API_URL}/events/{EVENT_ID}/observability')\n",
                    "observability = observability_response.json()\n\n",
                    "if observability and 'data' in observability:\n",
                    "    data = observability['data']\n",
                    "    \n",
                    "    # Create observability plot\n",
                    "    fig, ax = plt.subplots(figsize=(15, 8))\n",
                    "    \n",
                    "    # Plot observability for different sites\n",
                    "    sites = data.get('sites', {})\n",
                    "    \n",
                    "    for site_name, site_data in sites.items():\n",
                    "        if 'hours' in site_data and 'elevation' in site_data:\n",
                    "            hours = site_data['hours']\n",
                    "            elevation = site_data['elevation']\n",
                    "            \n",
                    "            # Convert hours to datetime\n",
                    "            start_time = datetime.fromisoformat(data.get('start_time', '').replace('Z', '+00:00'))\n",
                    "            times = [start_time + timedelta(hours=h) for h in hours]\n",
                    "            \n",
                    "            ax.plot(times, elevation, label=site_name, linewidth=2, marker='o', markersize=4)\n",
                    "    \n",
                    "    ax.set_xlabel('Time')\n",
                    "ax.set_ylabel('Elevation (degrees)')\n",
                    "    ax.set_title(f'Observability for Event {EVENT_ID}')\n",
                    "    ax.legend()\n",
                    "    ax.grid(True, alpha=0.3)\n",
                    "    \n",
                    "    # Format x-axis\n",
                    "    ax.tick_params(axis='x', rotation=45)\n",
                    "    \n",
                    "    plt.tight_layout()\n",
                    "    plt.show()\n",
                    "    \n",
                    "    print('\\n=== OBSERVABILITY SUMMARY ===')\n",
                    "    for site_name, site_data in sites.items():\n",
                    "        if 'hours' in site_data and 'elevation' in site_data:\n",
                    "            max_elevation = max(site_data['elevation'])\n",
                    "            good_observing = sum(1 for e in site_data['elevation'] if e > 30)\n",
                    "            print(f'{site_name}: Max elevation = {max_elevation:.1f}°, '\n",
                    "                  f'Good observing hours = {good_observing}')\n",
                    "else:\n",
                    "    print('No observability data available for this event.')"
                ]
            }
            cells.append(observability_code)
        
        # Summary and conclusions
        summary_cell = {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "## Analysis Summary\n",
                "### Key Findings:\n",
                f"- **Event Type:** {event_data.get('stream', 'Unknown')}\n",
                f"- **Localization Quality:** {event_data.get('p_area_sqdeg', 'N/A')} deg²\n",
                f"- **Status:** {event_data.get('status', 'Unknown')}\n",
                "\n",
                "### Next Steps:\n",
                "1. **Follow-up Observations:** Schedule observations at optimal times\n",
                "2. **Multi-wavelength Analysis:** Coordinate with other observatories\n",
                "3. **Host Galaxy Studies:** Investigate potential host galaxies\n",
                "4. **Theoretical Modeling:** Compare with theoretical predictions\n",
                "\n",
                "### Data Access:\n",
                f"- **API Endpoint:** `{self.api_url}/events/{event_id}`\n",
                f"- **Crossmatch Data:** `{self.api_url}/events/{event_id}/crossmatch`\n",
                f"- **Classification:** `{self.api_url}/events/{event_id}/classify`\n",
                f"- **Observability:** `{self.api_url}/events/{event_id}/observability`\n",
                "\n",
                "---\n",
                f"*Notebook generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')} by CosmicPulse*"
            ]
        }
        cells.append(summary_cell)
        
        return cells
    
    def generate_notebook(self, event_id: str) -> bool:
        """Generate a complete Jupyter notebook for the event"""
        print(f"Generating notebook for event {event_id}...")
        
        # Fetch all data
        event_data = self.fetch_event_data(event_id)
        if not event_data:
            print(f"Failed to fetch event data for {event_id}")
            return False
        
        crossmatches = self.fetch_crossmatches(event_id)
        classification = self.fetch_classification(event_id)
        observability = self.fetch_observability(event_id)
        
        # Create notebook cells
        cells = self.create_notebook_cells(event_id, event_data, crossmatches, classification, observability)
        
        # Create notebook structure
        notebook = {
            "cells": cells,
            "metadata": {
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3"
                },
                "language_info": {
                    "codemirror_mode": {
                        "name": "ipython",
                        "version": 3
                    },
                    "file_extension": ".py",
                    "mimetype": "text/x-python",
                    "name": "python",
                    "nbconvert_exporter": "python",
                    "pygments_lexer": "ipython3",
                    "version": "3.8.0"
                }
            },
            "nbformat": 4,
            "nbformat_minor": 4
        }
        
        # Save notebook
        notebook_path = self.notebooks_dir / f"event_{event_id}.ipynb"
        with open(notebook_path, 'w') as f:
            json.dump(notebook, f, indent=2)
        
        print(f"Notebook saved to: {notebook_path}")
        return True

def main():
    parser = argparse.ArgumentParser(description='Generate Jupyter notebooks for CosmicPulse events')
    parser.add_argument('--event', required=True, help='Event ID to generate notebook for')
    parser.add_argument('--api-url', default='http://localhost:8000', help='API base URL')
    
    args = parser.parse_args()
    
    generator = NotebookGenerator(api_url=args.api_url)
    success = generator.generate_notebook(args.event)
    
    if success:
        print(f"✅ Successfully generated notebook for event {args.event}")
        print(f"📓 Open with: jupyter notebook notebooks/event_{args.event}.ipynb")
    else:
        print(f"❌ Failed to generate notebook for event {args.event}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())