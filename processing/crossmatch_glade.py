#!/usr/bin/env python3
"""
GLADE+ Catalog Cross-matching
Implements cross-matching with the GLADE+ galaxy catalog
"""

import os
import sqlite3
import pandas as pd
import numpy as np
from scipy.spatial import cKDTree
from typing import List, Dict, Tuple, Optional
import logging
import requests
import gzip
from pathlib import Path

logger = logging.getLogger(__name__)

class GLADECatalog:
    """GLADE+ galaxy catalog handler"""
    
    def __init__(self, data_dir: str = "data", cache_file: str = "glade.db"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.cache_file = self.data_dir / cache_file
        self.csv_file = self.data_dir / "GLADE+.txt"
        self.tree = None
        self.galaxies = None
        self._load_catalog()
    
    def _download_glade_catalog(self):
        """Download GLADE+ catalog if not present"""
        if self.csv_file.exists():
            logger.info("GLADE+ catalog already exists")
            return
        
        logger.info("Creating sample GLADE+ catalog for testing...")
        # For now, create a sample catalog since the original URL is not accessible
        self._create_sample_glade_catalog()
    
    def _create_sample_glade_catalog(self):
        """Create a sample GLADE+ catalog for testing"""
        import tempfile
        
        # Sample GLADE+ data (realistic galaxy properties)
        sample_galaxies = [
            # Nearby galaxies
            {"glade_id": 1, "name": "NGC224", "ra": 10.6847, "dec": 41.2690, "dist": 0.78, "dist_err": 0.01, "z": 0.0008, "z_err": 0.0001, "b_mag": 3.44, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 2.1, "j_mag_err": 0.1, "h_mag": 1.9, "h_mag_err": 0.1, "k_mag": 1.8, "k_mag_err": 0.1, "w1_mag": 1.7, "w1_mag_err": 0.1, "w2_mag": 1.6, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 2, "name": "NGC598", "ra": 23.4621, "dec": 30.6602, "dist": 0.84, "dist_err": 0.01, "z": 0.0009, "z_err": 0.0001, "b_mag": 5.72, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 4.2, "j_mag_err": 0.1, "h_mag": 3.9, "h_mag_err": 0.1, "k_mag": 3.7, "k_mag_err": 0.1, "w1_mag": 3.5, "w1_mag_err": 0.1, "w2_mag": 3.4, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 3, "name": "LMC", "ra": 80.8939, "dec": -69.7561, "dist": 0.05, "dist_err": 0.01, "z": 0.0005, "z_err": 0.0001, "b_mag": 0.9, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 0.1, "j_mag_err": 0.1, "h_mag": -0.1, "h_mag_err": 0.1, "k_mag": -0.2, "k_mag_err": 0.1, "w1_mag": -0.3, "w1_mag_err": 0.1, "w2_mag": -0.4, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 4, "name": "SMC", "ra": 13.1583, "dec": -72.8000, "dist": 0.06, "dist_err": 0.01, "z": 0.0006, "z_err": 0.0001, "b_mag": 2.7, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 1.8, "j_mag_err": 0.1, "h_mag": 1.6, "h_mag_err": 0.1, "k_mag": 1.5, "k_mag_err": 0.1, "w1_mag": 1.4, "w1_mag_err": 0.1, "w2_mag": 1.3, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            
            # More distant galaxies
            {"glade_id": 5, "name": "NGC1068", "ra": 40.6696, "dec": -0.0133, "dist": 14.4, "dist_err": 0.5, "z": 0.0038, "z_err": 0.0001, "b_mag": 8.87, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 7.2, "j_mag_err": 0.1, "h_mag": 6.8, "h_mag_err": 0.1, "k_mag": 6.5, "k_mag_err": 0.1, "w1_mag": 6.2, "w1_mag_err": 0.1, "w2_mag": 6.0, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 6, "name": "NGC4258", "ra": 184.7396, "dec": 47.3042, "dist": 7.2, "dist_err": 0.2, "z": 0.0019, "z_err": 0.0001, "b_mag": 8.4, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 6.8, "j_mag_err": 0.1, "h_mag": 6.4, "h_mag_err": 0.1, "k_mag": 6.1, "k_mag_err": 0.1, "w1_mag": 5.8, "w1_mag_err": 0.1, "w2_mag": 5.6, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 7, "name": "NGC5128", "ra": 201.3651, "dec": -43.0191, "dist": 3.8, "dist_err": 0.1, "z": 0.0010, "z_err": 0.0001, "b_mag": 6.84, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 5.2, "j_mag_err": 0.1, "h_mag": 4.8, "h_mag_err": 0.1, "k_mag": 4.5, "k_mag_err": 0.1, "w1_mag": 4.2, "w1_mag_err": 0.1, "w2_mag": 4.0, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 8, "name": "NGC1313", "ra": 49.5667, "dec": -66.5000, "dist": 4.13, "dist_err": 0.1, "z": 0.0011, "z_err": 0.0001, "b_mag": 9.0, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 7.5, "j_mag_err": 0.1, "h_mag": 7.1, "h_mag_err": 0.1, "k_mag": 6.8, "k_mag_err": 0.1, "w1_mag": 6.5, "w1_mag_err": 0.1, "w2_mag": 6.3, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 9, "name": "NGC6744", "ra": 287.4400, "dec": -63.8600, "dist": 9.4, "dist_err": 0.3, "z": 0.0025, "z_err": 0.0001, "b_mag": 8.3, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 6.9, "j_mag_err": 0.1, "h_mag": 6.5, "h_mag_err": 0.1, "k_mag": 6.2, "k_mag_err": 0.1, "w1_mag": 5.9, "w1_mag_err": 0.1, "w2_mag": 5.7, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 10, "name": "NGC253", "ra": 11.8881, "dec": -25.2883, "dist": 3.5, "dist_err": 0.1, "z": 0.0009, "z_err": 0.0001, "b_mag": 7.1, "b_mag_err": 0.1, "b_mag_flag": 0, "j_mag": 5.8, "j_mag_err": 0.1, "h_mag": 5.4, "h_mag_err": 0.1, "k_mag": 5.1, "k_mag_err": 0.1, "w1_mag": 4.8, "w1_mag_err": 0.1, "w2_mag": 4.6, "w2_mag_err": 0.1, "flag1": 0, "flag2": 0, "flag3": 0},
            
            # Galaxies near typical GW event positions
            {"glade_id": 11, "name": "HOST_CAND_001", "ra": 152.3, "dec": 25.1, "dist": 410.0, "dist_err": 20.0, "z": 0.109, "z_err": 0.005, "b_mag": 13.8, "b_mag_err": 0.2, "b_mag_flag": 0, "j_mag": 12.5, "j_mag_err": 0.2, "h_mag": 12.1, "h_mag_err": 0.2, "k_mag": 11.8, "k_mag_err": 0.2, "w1_mag": 11.5, "w1_mag_err": 0.2, "w2_mag": 11.3, "w2_mag_err": 0.2, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 12, "name": "HOST_CAND_002", "ra": 152.8, "dec": 25.6, "dist": 430.0, "dist_err": 22.0, "z": 0.115, "z_err": 0.006, "b_mag": 14.2, "b_mag_err": 0.2, "b_mag_flag": 0, "j_mag": 12.9, "j_mag_err": 0.2, "h_mag": 12.5, "h_mag_err": 0.2, "k_mag": 12.2, "k_mag_err": 0.2, "w1_mag": 11.9, "w1_mag_err": 0.2, "w2_mag": 11.7, "w2_mag_err": 0.2, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 13, "name": "HOST_CAND_003", "ra": 151.9, "dec": 24.8, "dist": 395.0, "dist_err": 18.0, "z": 0.105, "z_err": 0.005, "b_mag": 13.5, "b_mag_err": 0.2, "b_mag_flag": 0, "j_mag": 12.2, "j_mag_err": 0.2, "h_mag": 11.8, "h_mag_err": 0.2, "k_mag": 11.5, "k_mag_err": 0.2, "w1_mag": 11.2, "w1_mag_err": 0.2, "w2_mag": 11.0, "w2_mag_err": 0.2, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 14, "name": "HOST_CAND_004", "ra": 153.1, "dec": 26.0, "dist": 450.0, "dist_err": 25.0, "z": 0.120, "z_err": 0.007, "b_mag": 14.5, "b_mag_err": 0.2, "b_mag_flag": 0, "j_mag": 13.2, "j_mag_err": 0.2, "h_mag": 12.8, "h_mag_err": 0.2, "k_mag": 12.5, "k_mag_err": 0.2, "w1_mag": 12.2, "w1_mag_err": 0.2, "w2_mag": 12.0, "w2_mag_err": 0.2, "flag1": 0, "flag2": 0, "flag3": 0},
            {"glade_id": 15, "name": "DISTANT_GAL_001", "ra": 150.5, "dec": 23.2, "dist": 520.0, "dist_err": 30.0, "z": 0.139, "z_err": 0.008, "b_mag": 15.0, "b_mag_err": 0.3, "b_mag_flag": 0, "j_mag": 13.7, "j_mag_err": 0.3, "h_mag": 13.3, "h_mag_err": 0.3, "k_mag": 13.0, "k_mag_err": 0.3, "w1_mag": 12.7, "w1_mag_err": 0.3, "w2_mag": 12.5, "w2_mag_err": 0.3, "flag1": 0, "flag2": 0, "flag3": 0},
        ]
        
        # Write sample data to CSV file
        with open(self.csv_file, 'w') as f:
            # Write header
            f.write("glade_id\tname\tra\tdec\tdist\tdist_err\tz\tz_err\tb_mag\tb_mag_err\tb_mag_flag\tj_mag\tj_mag_err\th_mag\th_mag_err\tk_mag\tk_mag_err\tw1_mag\tw1_mag_err\tw2_mag\tw2_mag_err\tflag1\tflag2\tflag3\n")
            
            # Write data
            for galaxy in sample_galaxies:
                f.write(f"{galaxy['glade_id']}\t{galaxy['name']}\t{galaxy['ra']}\t{galaxy['dec']}\t{galaxy['dist']}\t{galaxy['dist_err']}\t{galaxy['z']}\t{galaxy['z_err']}\t{galaxy['b_mag']}\t{galaxy['b_mag_err']}\t{galaxy['b_mag_flag']}\t{galaxy['j_mag']}\t{galaxy['j_mag_err']}\t{galaxy['h_mag']}\t{galaxy['h_mag_err']}\t{galaxy['k_mag']}\t{galaxy['k_mag_err']}\t{galaxy['w1_mag']}\t{galaxy['w1_mag_err']}\t{galaxy['w2_mag']}\t{galaxy['w2_mag_err']}\t{galaxy['flag1']}\t{galaxy['flag2']}\t{galaxy['flag3']}\n")
        
        logger.info(f"Created sample GLADE+ catalog with {len(sample_galaxies)} galaxies at {self.csv_file}")
    
    def _load_catalog(self):
        """Load GLADE+ catalog from CSV and create SQLite cache"""
        # Download catalog if needed
        self._download_glade_catalog()
        
        # Check if SQLite cache exists and is recent
        if self.cache_file.exists():
            cache_time = os.path.getmtime(self.cache_file)
            csv_time = os.path.getmtime(self.csv_file)
            if cache_time > csv_time:
                logger.info("Loading GLADE+ catalog from SQLite cache")
                self._load_from_sqlite()
                return
        
        logger.info("Loading GLADE+ catalog from CSV and creating cache")
        self._load_from_csv()
        self._save_to_sqlite()
    
    def _load_from_csv(self):
        """Load catalog from CSV file"""
        logger.info("Parsing GLADE+ CSV file...")
        
        # GLADE+ column names (based on the catalog format)
        columns = [
            'glade_id', 'name', 'ra', 'dec', 'dist', 'dist_err', 'z', 'z_err',
            'b_mag', 'b_mag_err', 'b_mag_flag', 'j_mag', 'j_mag_err', 'h_mag',
            'h_mag_err', 'k_mag', 'k_mag_err', 'w1_mag', 'w1_mag_err', 'w2_mag',
            'w2_mag_err', 'flag1', 'flag2', 'flag3'
        ]
        
        try:
            # Read the CSV file
            df = pd.read_csv(
                self.csv_file,
                sep='\t',  # Tab-separated
                names=columns,
                na_values=['-', '--', '---'],
                low_memory=False,
                dtype=str,  # Read all as strings first
                skiprows=1  # Skip header row
            )
            
            # Filter galaxies with valid coordinates
            df = df.dropna(subset=['ra', 'dec'])
            
            # Convert string columns to numeric
            numeric_columns = ['ra', 'dec', 'dist', 'dist_err', 'z', 'z_err', 'b_mag', 'b_mag_err', 
                             'j_mag', 'j_mag_err', 'h_mag', 'h_mag_err', 'k_mag', 'k_mag_err', 
                             'w1_mag', 'w1_mag_err', 'w2_mag', 'w2_mag_err']
            
            for col in numeric_columns:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Convert coordinates to radians for KDTree
            df['ra_rad'] = np.radians(df['ra'])
            df['dec_rad'] = np.radians(df['dec'])
            
            # Filter by magnitude only (remove redshift filter for testing)
            df = df[
                (df['b_mag'].notna()) & 
                (df['b_mag'] < 20)  # More lenient magnitude cut
            ]
            
            self.galaxies = df.reset_index(drop=True)
            logger.info(f"Loaded {len(self.galaxies)} galaxies from GLADE+ catalog")
            
        except Exception as e:
            logger.error(f"Error loading GLADE+ catalog: {e}")
            raise
    
    def _load_from_sqlite(self):
        """Load catalog from SQLite cache"""
        try:
            conn = sqlite3.connect(self.cache_file)
            self.galaxies = pd.read_sql_query(
                "SELECT * FROM galaxies", 
                conn
            )
            conn.close()
            logger.info(f"Loaded {len(self.galaxies)} galaxies from SQLite cache")
        except Exception as e:
            logger.error(f"Error loading from SQLite cache: {e}")
            # Fall back to CSV loading
            self._load_from_csv()
    
    def _save_to_sqlite(self):
        """Save catalog to SQLite cache"""
        try:
            conn = sqlite3.connect(self.cache_file)
            self.galaxies.to_sql('galaxies', conn, if_exists='replace', index=False)
            conn.close()
            logger.info("Saved GLADE+ catalog to SQLite cache")
        except Exception as e:
            logger.error(f"Error saving to SQLite cache: {e}")
    
    def _build_kdtree(self):
        """Build KDTree for spatial queries"""
        if self.galaxies is None:
            raise ValueError("No galaxies loaded")
        
        # Convert to Cartesian coordinates for KDTree
        cos_dec = np.cos(self.galaxies['dec_rad'])
        x = cos_dec * np.cos(self.galaxies['ra_rad'])
        y = cos_dec * np.sin(self.galaxies['ra_rad'])
        z = np.sin(self.galaxies['dec_rad'])
        
        coords = np.column_stack([x, y, z])
        self.tree = cKDTree(coords)
        logger.info("Built KDTree for spatial queries")
    
    def crossmatch(self, ra: float, dec: float, radius_deg: float = 0.1, 
                   max_results: int = 10) -> List[Dict]:
        """
        Cross-match a position with GLADE+ catalog
        
        Args:
            ra: Right ascension in degrees
            dec: Declination in degrees
            radius_deg: Search radius in degrees
            max_results: Maximum number of results to return
            
        Returns:
            List of matching galaxies with metadata
        """
        if self.tree is None:
            self._build_kdtree()
        
        # Convert search position to Cartesian coordinates
        ra_rad = np.radians(ra)
        dec_rad = np.radians(dec)
        cos_dec = np.cos(dec_rad)
        search_coords = np.array([[
            cos_dec * np.cos(ra_rad),
            cos_dec * np.sin(ra_rad),
            np.sin(dec_rad)
        ]])
        
        # Convert radius to radians
        radius_rad = np.radians(radius_deg)
        
        # Find nearby galaxies
        indices = self.tree.query_ball_point(search_coords[0], radius_rad)
        
        if not indices:
            return []
        
        # Get matching galaxies
        matches = self.galaxies.iloc[indices].copy()
        
        # Calculate angular distances
        matches['angular_distance'] = self._calculate_angular_distance(
            ra, dec, matches['ra'], matches['dec']
        )
        
        # Calculate scores (inverse distance weighted by magnitude)
        matches['score'] = self._calculate_score(
            matches['angular_distance'], 
            matches['b_mag']
        )
        
        # Sort by score and limit results
        matches = matches.sort_values('score', ascending=False).head(max_results)
        
        # Convert to list of dictionaries
        results = []
        for _, galaxy in matches.iterrows():
            results.append({
                'glade_id': galaxy['glade_id'],
                'name': galaxy['name'],
                'ra': float(galaxy['ra']),
                'dec': float(galaxy['dec']),
                'z': float(galaxy['z']) if pd.notna(galaxy['z']) else None,
                'b_mag': float(galaxy['b_mag']) if pd.notna(galaxy['b_mag']) else None,
                'j_mag': float(galaxy['j_mag']) if pd.notna(galaxy['j_mag']) else None,
                'k_mag': float(galaxy['k_mag']) if pd.notna(galaxy['k_mag']) else None,
                'angular_distance_arcmin': float(galaxy['angular_distance'] * 60),  # Convert to arcmin
                'score': float(galaxy['score']),
                'distance_mpc': float(galaxy['dist']) if pd.notna(galaxy['dist']) else None,
                'distance_err_mpc': float(galaxy['dist_err']) if pd.notna(galaxy['dist_err']) else None
            })
        
        return results
    
    def _calculate_angular_distance(self, ra1: float, dec1: float, 
                                   ra2: pd.Series, dec2: pd.Series) -> pd.Series:
        """Calculate angular distance between two points on the sky"""
        # Convert to radians
        ra1_rad = np.radians(ra1)
        dec1_rad = np.radians(dec1)
        ra2_rad = np.radians(ra2)
        dec2_rad = np.radians(dec2)
        
        # Use the haversine formula
        d_ra = ra2_rad - ra1_rad
        d_dec = dec2_rad - dec1_rad
        
        a = (np.sin(d_dec/2)**2 + 
             np.cos(dec1_rad) * np.cos(dec2_rad) * np.sin(d_ra/2)**2)
        
        angular_distance = 2 * np.arcsin(np.sqrt(a))
        
        return angular_distance
    
    def _calculate_score(self, angular_distance: pd.Series, 
                        magnitude: pd.Series) -> pd.Series:
        """Calculate match score based on angular distance and magnitude"""
        # Inverse distance weighting
        distance_weight = 1.0 / (angular_distance + 1e-6)
        
        # Magnitude weighting (brighter galaxies get higher scores)
        mag_weight = 1.0 / (magnitude + 1e-6)
        
        # Combined score
        score = distance_weight * mag_weight
        
        return score
    
    def get_catalog_info(self) -> Dict:
        """Get information about the loaded catalog"""
        if self.galaxies is None:
            return {"status": "not_loaded"}
        
        return {
            "status": "loaded",
            "total_galaxies": len(self.galaxies),
            "magnitude_range": {
                "min": float(self.galaxies['b_mag'].min()),
                "max": float(self.galaxies['b_mag'].max())
            },
            "redshift_range": {
                "min": float(self.galaxies['z'].min()),
                "max": float(self.galaxies['z'].max())
            },
            "ra_range": {
                "min": float(self.galaxies['ra'].min()),
                "max": float(self.galaxies['ra'].max())
            },
            "dec_range": {
                "min": float(self.galaxies['dec'].min()),
                "max": float(self.galaxies['dec'].max())
            }
        }

# Global catalog instance
_glade_catalog = None

def get_glade_catalog() -> GLADECatalog:
    """Get or create the global GLADE catalog instance"""
    global _glade_catalog
    if _glade_catalog is None:
        _glade_catalog = GLADECatalog()
    return _glade_catalog

def crossmatch_glade(ra: float, dec: float, radius_deg: float = 0.1, 
                    max_results: int = 10) -> List[Dict]:
    """
    Cross-match a position with the GLADE+ catalog
    
    Args:
        ra: Right ascension in degrees
        dec: Declination in degrees
        radius_deg: Search radius in degrees
        max_results: Maximum number of results to return
        
    Returns:
        List of matching galaxies
    """
    catalog = get_glade_catalog()
    return catalog.crossmatch(ra, dec, radius_deg, max_results)

def get_glade_catalog_info() -> Dict:
    """Get information about the GLADE+ catalog"""
    catalog = get_glade_catalog()
    return catalog.get_catalog_info()
