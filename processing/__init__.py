"""
CosmicPulse Processing Modules
Data processing pipelines for cosmic events
"""
__version__ = "0.1.0"

from processing.normalize import normalize_gcn, normalize_event
from processing.skymap import (
    load_skymap,
    compute_credible_regions,
    export_skymap_png,
    process_skymap_pipeline,
)
from processing.crossmatch import crossmatch_galaxies, load_catalog
from processing.observability import (
    compute_observability,
    compute_dark_time_windows,
    get_observatory_location,
)

__all__ = [
    "normalize_gcn",
    "normalize_event",
    "load_skymap",
    "compute_credible_regions",
    "export_skymap_png",
    "process_skymap_pipeline",
    "crossmatch_galaxies",
    "load_catalog",
    "compute_observability",
    "compute_dark_time_windows",
    "get_observatory_location",
]

