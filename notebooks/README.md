# CosmicPulse Notebook Auto-Generation

This system automatically generates comprehensive Jupyter notebooks for each cosmic event, providing detailed analysis including metadata, visualizations, and crossmatch results.

## Features

- **Event Metadata Analysis**: Complete event information and raw data
- **Machine Learning Classification**: Event type predictions with confidence scores
- **Sky Localization**: Interactive sky maps and uncertainty regions
- **Galaxy Crossmatch**: Potential host galaxy analysis with statistics
- **Observability Predictions**: Visibility charts for major observatories
- **Professional Visualizations**: Publication-ready plots and charts

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Ensure API server is running
cd ../api
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Usage

### Generate Notebook for Specific Event

```bash
# Generate notebook for event ID
python render_template.py --event S251015a

# Use custom API URL
python render_template.py --event S251015a --api-url http://localhost:8000
```

### Open Generated Notebook

```bash
# Start Jupyter server
jupyter notebook

# Or open specific notebook
jupyter notebook event_S251015a.ipynb
```

## Generated Notebook Structure

Each notebook contains:

1. **Event Metadata**: Basic event information and raw data
2. **Classification Analysis**: ML predictions with probability distributions
3. **Sky Localization**: Interactive sky maps with uncertainty regions
4. **Crossmatch Analysis**: Galaxy catalog matching with statistics
5. **Observability**: Visibility predictions for observatories
6. **Summary**: Key findings and next steps

## Notebook Features

### Interactive Visualizations
- Sky maps with event position and uncertainty
- Probability distribution charts
- Crossmatch statistics and distributions
- Observability elevation charts

### Data Analysis
- Automated data fetching from API
- Statistical analysis of crossmatches
- Distance and separation distributions
- Catalog composition analysis

### Professional Output
- Publication-ready figures
- Comprehensive metadata display
- Scientific notation and units
- Clear documentation and conclusions

## API Integration

The notebooks automatically fetch data from:
- `/events/{id}` - Event metadata
- `/events/{id}/crossmatch` - Galaxy crossmatches
- `/events/{id}/classify` - ML classification
- `/events/{id}/observability` - Visibility predictions

## Customization

### Adding New Analysis
Edit `render_template.py` to add new notebook sections:

```python
# Add custom analysis cell
custom_cell = {
    "cell_type": "code",
    "execution_count": None,
    "metadata": {},
    "outputs": [],
    "source": [
        "# Your custom analysis code here\n",
        "print('Custom analysis results')"
    ]
}
cells.append(custom_cell)
```

### Modifying Visualizations
Update the plotting code in the respective sections to customize:
- Color schemes
- Chart types
- Statistical measures
- Output formats

## Examples

### Basic Usage
```bash
# Generate notebook for recent event
python render_template.py --event S251015a
```

### Batch Generation
```bash
# Generate notebooks for multiple events
for event_id in S251015a S251015b S251015c; do
    python render_template.py --event $event_id
done
```

### Custom API
```bash
# Use production API
python render_template.py --event S251015a --api-url https://api.cosmicpulse.org
```

## Output Files

Generated notebooks are saved as:
- `notebooks/event_{id}.ipynb` - Complete analysis notebook
- `notebooks/templates/` - Template files (if used)

## Dependencies

- **requests**: API communication
- **numpy**: Numerical computations
- **pandas**: Data analysis
- **matplotlib**: Plotting and visualization
- **seaborn**: Statistical visualizations
- **jupyter**: Notebook environment

## Troubleshooting

### API Connection Issues
```bash
# Check API server status
curl http://localhost:8000/health

# Verify event exists
curl http://localhost:8000/events/{event_id}
```

### Missing Dependencies
```bash
# Install all requirements
pip install -r requirements.txt

# Update specific packages
pip install --upgrade matplotlib seaborn
```

### Notebook Display Issues
```bash
# Ensure Jupyter is properly installed
jupyter --version

# Start with specific port
jupyter notebook --port 8888
```

## Contributing

To add new analysis features:
1. Edit `render_template.py`
2. Add new cell creation methods
3. Update the main notebook generation logic
4. Test with sample events
5. Update documentation

## License

Part of the CosmicPulse project - see main project license.