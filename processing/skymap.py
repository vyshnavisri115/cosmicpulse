"""
Skymap Processing Module
HEALPix skymap loading, credible region computation, visualization, and tile generation
"""
import io
import logging
from pathlib import Path
from typing import Tuple, Dict, Any, Optional, List
import tempfile
import math

import numpy as np
import healpy as hp
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
from matplotlib import cm
from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)


def load_skymap(filepath: str) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Load HEALPix FITS skymap file
    
    Args:
        filepath: Path to FITS file (can be .fits or .fits.gz)
        
    Returns:
        Tuple of (probability array, metadata dict)
    """
    try:
        # Read HEALPix map
        prob, header = hp.read_map(filepath, h=True, verbose=False)
        
        # Convert header to dict
        metadata = dict(header)
        
        # Add computed properties
        nside = hp.npix2nside(len(prob))
        pixel_area = hp.nside2pixarea(nside, degrees=True)
        
        metadata['nside'] = nside
        metadata['npix'] = len(prob)
        metadata['pixel_area_sqdeg'] = pixel_area
        metadata['coordsys'] = metadata.get('COORDSYS', 'C')  # C=equatorial, G=galactic
        
        logger.info(f"Loaded skymap: nside={nside}, npix={len(prob)}, coordsys={metadata['coordsys']}")
        
        return prob, metadata
        
    except Exception as e:
        logger.error(f"Failed to load skymap {filepath}: {e}")
        raise


def compute_credible_regions(
    prob: np.ndarray,
    levels: List[float] = [0.50, 0.90, 0.95]
) -> Dict[float, Dict[str, Any]]:
    """
    Compute credible regions for given confidence levels
    
    Args:
        prob: HEALPix probability array (normalized)
        levels: Confidence levels (e.g., [0.50, 0.90, 0.95])
        
    Returns:
        Dict mapping level to region info:
        {
            0.50: {
                'area_sqdeg': float,
                'pixels': np.ndarray,
                'threshold_prob': float
            },
            ...
        }
    """
    # Normalize probability
    prob = prob / prob.sum()
    
    # Sort pixels by probability (descending)
    sorted_indices = np.argsort(prob)[::-1]
    sorted_prob = prob[sorted_indices]
    
    # Compute cumulative probability
    cumsum = np.cumsum(sorted_prob)
    
    # Calculate pixel area
    nside = hp.npix2nside(len(prob))
    pixel_area = hp.nside2pixarea(nside, degrees=True)
    
    regions = {}
    
    for level in levels:
        # Find pixels within this confidence level
        n_pixels = np.searchsorted(cumsum, level) + 1
        pixels_in_region = sorted_indices[:n_pixels]
        
        # Calculate area
        area_sqdeg = n_pixels * pixel_area
        
        # Threshold probability (minimum prob in region)
        threshold_prob = sorted_prob[n_pixels - 1] if n_pixels > 0 else 0.0
        
        regions[level] = {
            'area_sqdeg': area_sqdeg,
            'n_pixels': n_pixels,
            'pixels': pixels_in_region,
            'threshold_prob': threshold_prob,
        }
        
        logger.info(f"{int(level*100)}% credible region: {area_sqdeg:.1f} sq deg")
    
    return regions


def export_skymap_png(
    prob: np.ndarray,
    output_path: str,
    title: str = "Probability Skymap",
    projection: str = "mollweide",
    credible_levels: List[float] = [0.50, 0.90],
    coord: str = "C",
    figsize: Tuple[int, int] = (12, 8),
    dpi: int = 150,
) -> str:
    """
    Export skymap as PNG image with Mollweide or other projection
    
    Args:
        prob: HEALPix probability array
        output_path: Output PNG file path
        title: Plot title
        projection: Projection type (mollweide, cartesian, orthographic)
        credible_levels: Contour levels to draw
        coord: Coordinate system ('C'=equatorial, 'G'=galactic)
        figsize: Figure size (width, height)
        dpi: Resolution
        
    Returns:
        Path to saved PNG file
    """
    try:
        # Create figure
        fig = plt.figure(figsize=figsize)
        
        # Normalize probability
        prob_norm = prob / prob.sum()
        
        # Plot based on projection
        if projection == "mollweide":
            hp.mollview(
                prob_norm,
                title=title,
                coord=coord,
                cmap='YlOrRd',
                cbar=True,
                hold=True,
                fig=fig.number,
            )
            
            # Add contours for credible regions
            if credible_levels:
                regions = compute_credible_regions(prob_norm, credible_levels)
                
                # Create contour levels
                for level in sorted(credible_levels, reverse=True):
                    region = regions[level]
                    threshold = region['threshold_prob']
                    
                    # Draw contour
                    hp.projplot(
                        [], [],  # Dummy data
                        'k-',
                        linewidth=2,
                        alpha=0.7,
                        coord=coord,
                    )
                    
                    # Add label
                    label = f"{int(level*100)}% ({region['area_sqdeg']:.0f} sq°)"
                    plt.text(
                        0.02, 0.98 - 0.05 * list(credible_levels).index(level),
                        label,
                        transform=fig.transFigure,
                        fontsize=10,
                        verticalalignment='top',
                        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5)
                    )
        
        elif projection == "cartesian":
            hp.cartview(
                prob_norm,
                title=title,
                coord=coord,
                cmap='YlOrRd',
                cbar=True,
                hold=True,
                fig=fig.number,
            )
        
        elif projection == "orthographic":
            hp.orthview(
                prob_norm,
                title=title,
                coord=coord,
                cmap='YlOrRd',
                cbar=True,
                hold=True,
                fig=fig.number,
            )
        
        # Add grid
        hp.graticule(verbose=False)
        
        # Save figure
        plt.savefig(output_path, dpi=dpi, bbox_inches='tight')
        plt.close(fig)
        
        logger.info(f"Saved skymap PNG to {output_path}")
        return output_path
        
    except Exception as e:
        logger.error(f"Failed to export skymap PNG: {e}")
        raise


def upload_to_storage(
    file_path: str,
    bucket: str,
    object_name: str,
    storage_client=None,
) -> str:
    """
    Upload file to object storage (MinIO/S3)
    
    Args:
        file_path: Local file path to upload
        bucket: Bucket name
        object_name: Object key/path in bucket
        storage_client: Optional storage client instance (will create if not provided)
        
    Returns:
        S3-style URI of uploaded object (s3://bucket/key)
    """
    try:
        # Use provided client or create a new one
        if storage_client is None:
            # Try to import from API module if available
            try:
                import sys
                import os
                # Add api directory to path
                api_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'api')
                if api_dir not in sys.path:
                    sys.path.insert(0, api_dir)
                
                from storage_s3 import StorageClient
                storage_client = StorageClient(default_bucket=bucket)
            except ImportError:
                # Fallback to direct MinIO if api module not available
                from minio import Minio
                from processing.config import MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY
                
                client = Minio(
                    MINIO_ENDPOINT,
                    access_key=MINIO_ACCESS_KEY,
                    secret_key=MINIO_SECRET_KEY,
                    secure=False,
                )
                
                # Ensure bucket exists
                if not client.bucket_exists(bucket):
                    client.make_bucket(bucket)
                    logger.info(f"Created bucket: {bucket}")
                
                # Upload file
                client.fput_object(bucket, object_name, file_path)
                uri = f"s3://{bucket}/{object_name}"
                logger.info(f"Uploaded to storage: {uri}")
                return uri
        
        # Use storage client
        uri = storage_client.put_object(file_path, bucket, object_name)
        logger.info(f"Uploaded to storage: {uri}")
        return uri
        
    except ImportError:
        logger.warning("Storage client not available, using local path")
        return f"file://{file_path}"
    except Exception as e:
        logger.error(f"Failed to upload to storage: {e}")
        return f"file://{file_path}"


def process_skymap_pipeline(
    skymap_path: str,
    event_id: str,
    output_dir: Optional[str] = None,
    upload_storage: bool = True,
    storage_config: Optional[Dict[str, Any]] = None,
    storage_client=None,
) -> Dict[str, Any]:
    """
    Complete skymap processing pipeline
    
    1. Load HEALPix FITS file
    2. Compute credible regions
    3. Generate PNG visualization
    4. Upload to object storage (optional)
    
    Args:
        skymap_path: Path to input FITS file
        event_id: Event identifier for naming
        output_dir: Output directory (uses temp if None)
        upload_storage: Whether to upload to object storage
        storage_config: Storage configuration dict (bucket, endpoint, etc.)
        storage_client: Optional storage client instance
        
    Returns:
        Dict with processing results and URIs
    """
    # Setup output directory
    if output_dir is None:
        output_dir = tempfile.mkdtemp(prefix=f"skymap_{event_id}_")
    else:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Load skymap
    prob, metadata = load_skymap(skymap_path)
    
    # Compute credible regions
    regions = compute_credible_regions(prob, levels=[0.50, 0.90, 0.95])
    
    # Generate PNG visualization (thumbnail)
    png_path = str(Path(output_dir) / f"{event_id}_skymap.png")
    export_skymap_png(
        prob,
        png_path,
        title=f"Event {event_id} - Localization Skymap",
        credible_levels=[0.50, 0.90],
    )
    
    # Upload to object storage if requested
    png_uri = f"file://{png_path}"
    skymap_uri = f"file://{skymap_path}"
    
    if upload_storage:
        bucket = 'cosmicpulse'
        if storage_config:
            bucket = storage_config.get('bucket', bucket)
        
        try:
            # Upload PNG thumbnail
            png_uri = upload_to_storage(
                png_path,
                bucket=bucket,
                object_name=f"{event_id}/{Path(png_path).name}",
                storage_client=storage_client,
            )
            logger.info(f"Uploaded skymap PNG: {png_uri}")
            
            # Upload original FITS skymap
            skymap_uri = upload_to_storage(
                skymap_path,
                bucket=bucket,
                object_name=f"{event_id}/{Path(skymap_path).name}",
                storage_client=storage_client,
            )
            logger.info(f"Uploaded FITS skymap: {skymap_uri}")
            
        except Exception as e:
            logger.warning(f"Storage upload failed, using local paths: {e}")
    
    # Compile results
    results = {
        'event_id': event_id,
        'skymap_path': skymap_path,
        'skymap_uri': skymap_uri,
        'png_path': png_path,
        'png_uri': png_uri,
        'metadata': {
            'nside': metadata.get('nside'),
            'npix': metadata.get('npix'),
            'coordsys': metadata.get('coordsys'),
        },
        'credible_regions': {
            level: {
                'area_sqdeg': region['area_sqdeg'],
                'n_pixels': region['n_pixels'],
            }
            for level, region in regions.items()
        },
        'area_50': regions[0.50]['area_sqdeg'],
        'area_90': regions[0.90]['area_sqdeg'],
        'area_95': regions[0.95]['area_sqdeg'],
    }
    
    logger.info(f"Skymap processing complete for {event_id}")
    logger.info(f"  - FITS URI: {skymap_uri}")
    logger.info(f"  - PNG URI: {png_uri}")
    
    return results


def generate_tiles(
    fits_path: str,
    out_dir: str,
    event_id: str,
    levels: List[int] = [0, 1, 2, 3, 4],
    tile_size: int = 256,
    thumbnail_size: int = 2048
) -> Dict[str, Any]:
    """
    Generate map tiles from HEALPix FITS skymap
    
    Creates a pyramid of PNG tiles suitable for web viewers (Leaflet, OpenLayers)
    and a thumbnail with contour overlays.
    
    Args:
        fits_path: Path to HEALPix FITS file
        out_dir: Output directory for tiles
        event_id: Event identifier
        levels: Zoom levels to generate (0=lowest resolution)
        tile_size: Size of each tile in pixels (default: 256)
        thumbnail_size: Size of thumbnail in pixels (default: 2048)
        
    Returns:
        Dict with tile metadata, contours, and file paths
    """
    logger.info(f"Generating tiles for {event_id}")
    
    # Create output directory structure
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    tiles_dir = out_path / "tiles" / event_id
    tiles_dir.mkdir(parents=True, exist_ok=True)
    
    # Load skymap
    prob, metadata = load_skymap(fits_path)
    nside = metadata['nside']
    
    # Normalize probability
    prob_norm = prob / prob.sum()
    
    # Compute credible regions for contours
    regions = compute_credible_regions(prob_norm, levels=[0.50, 0.90])
    
    # Extract contour coordinates
    contours = {}
    for level, region_data in regions.items():
        pixels = region_data.get('pixels', [])
        if len(pixels) == 0:
            continue
            
        theta, phi = hp.pix2ang(nside, pixels)
        ra = np.degrees(phi)
        dec = 90.0 - np.degrees(theta)
        
        # Subsample for reasonable file size (every 10th point)
        coords = [[float(r), float(d)] for r, d in zip(ra[::10], dec[::10])]
        contours[f"{int(level*100)}"] = coords
        
        logger.info(f"{int(level*100)}% contour: {len(coords)} points")
    
    # Generate tiles for each zoom level
    tile_paths = []
    
    for zoom_level in levels:
        level_dir = tiles_dir / str(zoom_level)
        level_dir.mkdir(exist_ok=True)
        
        # Calculate number of tiles at this level
        # Using simple equirectangular tiling: 2^level tiles in each direction
        num_tiles_x = 2 ** zoom_level
        num_tiles_y = 2 ** (zoom_level - 1) if zoom_level > 0 else 1
        
        logger.info(f"Generating level {zoom_level}: {num_tiles_x}x{num_tiles_y} tiles")
        
        for tile_y in range(num_tiles_y):
            for tile_x in range(num_tiles_x):
                tile_path = level_dir / f"{tile_x}_{tile_y}.png"
                
                # Calculate tile bounds in RA/Dec
                ra_min = (tile_x / num_tiles_x) * 360.0
                ra_max = ((tile_x + 1) / num_tiles_x) * 360.0
                dec_min = ((tile_y / num_tiles_y) * 180.0) - 90.0
                dec_max = (((tile_y + 1) / num_tiles_y) * 180.0) - 90.0
                
                # Create tile image
                tile_img = create_tile_image(
                    prob_norm,
                    nside,
                    ra_min, ra_max,
                    dec_min, dec_max,
                    tile_size
                )
                
                # Save tile
                tile_img.save(tile_path)
                tile_paths.append(str(tile_path))
        
        logger.info(f"  Saved {num_tiles_x * num_tiles_y} tiles for level {zoom_level}")
    
    # Generate thumbnail with contour overlays
    thumb_path = tiles_dir / "thumb.png"
    thumbnail = create_thumbnail_with_contours(
        prob_norm,
        nside,
        regions,
        thumbnail_size
    )
    thumbnail.save(thumb_path)
    logger.info(f"Generated thumbnail: {thumb_path}")
    
    # Compute bounding box (full sky for now)
    bbox = {
        "ra_min": 0.0,
        "ra_max": 360.0,
        "dec_min": -90.0,
        "dec_max": 90.0
    }
    
    # Return metadata
    result = {
        "event_id": event_id,
        "nside": int(nside),
        "levels": levels,
        "tile_size": tile_size,
        "tile_count": len(tile_paths),
        "tiles_dir": str(tiles_dir),
        "thumbnail_path": str(thumb_path),
        "bbox": bbox,
        "contours": contours,
        "credible_regions": {
            "50": float(regions[0.50]['area_sqdeg']),
            "90": float(regions[0.90]['area_sqdeg']),
        },
        "scheme": "equirectangular"
    }
    
    logger.info(f"Tile generation complete: {len(tile_paths)} tiles + thumbnail")
    
    return result


def create_tile_image(
    prob: np.ndarray,
    nside: int,
    ra_min: float,
    ra_max: float,
    dec_min: float,
    dec_max: float,
    size: int = 256
) -> Image.Image:
    """
    Create a single tile image from HEALPix map
    
    Args:
        prob: Normalized probability array
        nside: HEALPix NSIDE
        ra_min, ra_max: RA bounds in degrees
        dec_min, dec_max: Dec bounds in degrees
        size: Tile size in pixels
        
    Returns:
        PIL Image
    """
    # Create coordinate grid for this tile
    ra_grid = np.linspace(ra_min, ra_max, size)
    dec_grid = np.linspace(dec_min, dec_max, size)
    RA, DEC = np.meshgrid(ra_grid, dec_grid)
    
    # Convert to HEALPix pixels
    theta = np.radians(90.0 - DEC)
    phi = np.radians(RA)
    pix = hp.ang2pix(nside, theta, phi)
    
    # Get probability values
    prob_tile = prob[pix]
    
    # Flip vertically (image coordinates vs world coordinates)
    prob_tile = np.flipud(prob_tile)
    
    # Normalize to 0-255 for image
    # Use log scale to enhance low-probability regions
    prob_tile_safe = np.where(prob_tile > 0, prob_tile, prob_tile.max() * 1e-10)
    prob_log = np.log10(prob_tile_safe)
    prob_log_norm = (prob_log - prob_log.min()) / (prob_log.max() - prob_log.min())
    prob_uint8 = (prob_log_norm * 255).astype(np.uint8)
    
    # Apply colormap (YlOrRd)
    cmap = plt.get_cmap('YlOrRd')
    colored = cmap(prob_uint8)
    
    # Convert to RGB (0-255)
    rgb = (colored[:, :, :3] * 255).astype(np.uint8)
    
    # Create PIL image
    img = Image.fromarray(rgb, mode='RGB')
    
    return img


def create_thumbnail_with_contours(
    prob: np.ndarray,
    nside: int,
    regions: Dict[float, Dict[str, Any]],
    size: int = 2048
) -> Image.Image:
    """
    Create a thumbnail image with probability map and contour overlays
    
    Args:
        prob: Normalized probability array
        nside: HEALPix NSIDE
        regions: Credible regions data
        size: Thumbnail size in pixels
        
    Returns:
        PIL Image with contours
    """
    # Create full-sky image
    ra_grid = np.linspace(0, 360, size)
    dec_grid = np.linspace(-90, 90, size // 2)
    RA, DEC = np.meshgrid(ra_grid, dec_grid)
    
    # Convert to HEALPix pixels
    theta = np.radians(90.0 - DEC)
    phi = np.radians(RA)
    pix = hp.ang2pix(nside, theta, phi)
    
    # Get probability values
    prob_map = prob[pix]
    prob_map = np.flipud(prob_map)
    
    # Normalize to 0-255 with log scale
    prob_safe = np.where(prob_map > 0, prob_map, prob_map.max() * 1e-10)
    prob_log = np.log10(prob_safe)
    prob_log_norm = (prob_log - prob_log.min()) / (prob_log.max() - prob_log.min())
    prob_uint8 = (prob_log_norm * 255).astype(np.uint8)
    
    # Apply colormap
    cmap = plt.get_cmap('YlOrRd')
    colored = cmap(prob_uint8)
    rgb = (colored[:, :, :3] * 255).astype(np.uint8)
    
    # Create PIL image
    img = Image.fromarray(rgb, mode='RGB')
    draw = ImageDraw.Draw(img)
    
    # Overlay contours
    # 90% contour (orange)
    if 0.90 in regions:
        ra_90 = regions[0.90]['ra']
        dec_90 = regions[0.90]['dec']
        
        # Convert to pixel coordinates
        x_coords = (ra_90 / 360.0) * size
        y_coords = ((90.0 - dec_90) / 180.0) * (size // 2)
        
        # Draw as points (PIL doesn't handle large polygons well)
        for x, y in zip(x_coords[::10], y_coords[::10]):  # Subsample for performance
            if 0 <= x < size and 0 <= y < size // 2:
                draw.point((int(x), int(y)), fill=(255, 165, 0))  # Orange
    
    # 50% contour (red)
    if 0.50 in regions:
        ra_50 = regions[0.50]['ra']
        dec_50 = regions[0.50]['dec']
        
        x_coords = (ra_50 / 360.0) * size
        y_coords = ((90.0 - dec_50) / 180.0) * (size // 2)
        
        for x, y in zip(x_coords[::10], y_coords[::10]):
            if 0 <= x < size and 0 <= y < size // 2:
                draw.point((int(x), int(y)), fill=(255, 69, 0))  # Red-orange
    
    return img

