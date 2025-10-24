#!/usr/bin/env python3
"""
Create sample FITS skymap files for testing
"""
import numpy as np
import healpy as hp
from pathlib import Path

def create_grb_skymap(output_path: str, ra: float = 123.456, dec: float = -12.345, error_radius: float = 5.0):
    """Create a GRB-like skymap with small localization"""
    nside = 64
    npix = hp.nside2npix(nside)
    
    # Convert RA/Dec to theta/phi
    theta_center = np.radians(90.0 - dec)
    phi_center = np.radians(ra)
    
    # Get pixel centers
    theta, phi = hp.pix2ang(nside, np.arange(npix))
    
    # Calculate angular distance from center
    vec_center = hp.ang2vec(theta_center, phi_center)
    vecs = hp.ang2vec(theta, phi)
    cos_dist = np.dot(vecs, vec_center)
    ang_dist = np.arccos(np.clip(cos_dist, -1, 1))
    
    # Create Gaussian probability distribution
    sigma = np.radians(error_radius)
    prob = np.exp(-0.5 * (ang_dist / sigma) ** 2)
    
    # Add noise
    prob += np.random.uniform(0, 0.01, size=npix)
    
    # Normalize
    prob = prob / prob.sum()
    
    # Write FITS file
    hp.write_map(output_path, prob, overwrite=True, nest=False)
    print(f"Created GRB skymap: {output_path}")
    print(f"  RA={ra:.2f}°, Dec={dec:.2f}°, Error={error_radius:.1f}°")
    print(f"  NSIDE={nside}, NPIX={npix}")
    
    return output_path


def create_gw_skymap(output_path: str, ra: float = 180.0, dec: float = -30.0, spread: float = 15.0):
    """Create a GW-like skymap with larger localization"""
    nside = 128
    npix = hp.nside2npix(nside)
    
    # Convert RA/Dec to theta/phi
    theta_center = np.radians(90.0 - dec)
    phi_center = np.radians(ra)
    
    # Get pixel centers
    theta, phi = hp.pix2ang(nside, np.arange(npix))
    
    # Calculate angular distance from center
    vec_center = hp.ang2vec(theta_center, phi_center)
    vecs = hp.ang2vec(theta, phi)
    cos_dist = np.dot(vecs, vec_center)
    ang_dist = np.arccos(np.clip(cos_dist, -1, 1))
    
    # Create elongated/banana-shaped distribution (typical of GW)
    sigma_major = np.radians(spread)
    sigma_minor = np.radians(spread * 0.5)
    
    # Rotate coordinates slightly for elongation
    rotation_angle = np.radians(45)
    x = ang_dist * np.cos(phi - phi_center)
    y = ang_dist * np.sin(phi - phi_center)
    
    x_rot = x * np.cos(rotation_angle) - y * np.sin(rotation_angle)
    y_rot = x * np.sin(rotation_angle) + y * np.cos(rotation_angle)
    
    prob = np.exp(-0.5 * ((x_rot / sigma_major) ** 2 + (y_rot / sigma_minor) ** 2))
    
    # Add noise and secondary peaks (multi-modal)
    prob += np.random.uniform(0, 0.05, size=npix)
    
    # Add a secondary peak
    theta_second = np.radians(90.0 - (dec + 20))
    phi_second = np.radians(ra + 30)
    vec_second = hp.ang2vec(theta_second, phi_second)
    cos_dist_second = np.dot(vecs, vec_second)
    ang_dist_second = np.arccos(np.clip(cos_dist_second, -1, 1))
    sigma_second = np.radians(10)
    prob += 0.3 * np.exp(-0.5 * (ang_dist_second / sigma_second) ** 2)
    
    # Normalize
    prob = prob / prob.sum()
    
    # Write FITS file
    hp.write_map(output_path, prob, overwrite=True, nest=False)
    print(f"Created GW skymap: {output_path}")
    print(f"  RA={ra:.2f}°, Dec={dec:.2f}°, Spread={spread:.1f}°")
    print(f"  NSIDE={nside}, NPIX={npix}")
    
    return output_path


if __name__ == "__main__":
    data_dir = Path(__file__).parent / "data"
    data_dir.mkdir(exist_ok=True)
    
    print("Creating sample FITS skymaps...")
    print()
    
    # Create GRB skymap (well-localized, small error circle)
    grb_file = data_dir / "sample_grb_skymap.fits"
    create_grb_skymap(str(grb_file), ra=123.456, dec=-12.345, error_radius=3.0)
    print()
    
    # Create GW skymap (larger localization, banana-shaped)
    gw_file = data_dir / "sample_gw_skymap.fits"
    create_gw_skymap(str(gw_file), ra=180.5, dec=-30.25, spread=12.0)
    print()
    
    print("✓ Sample skymaps created successfully!")
    print(f"  GRB: {grb_file}")
    print(f"  GW:  {gw_file}")

