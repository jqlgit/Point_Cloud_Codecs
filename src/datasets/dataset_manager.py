"""
Dataset management utilities for loading and preprocessing point cloud data.
"""

import os
import urllib.request
import tarfile
import zipfile
from typing import List, Dict, Optional, Tuple
import open3d as o3d
import numpy as np
from pathlib import Path
import yaml


class DatasetManager:
    """Manages point cloud datasets for benchmarking."""
    
    def __init__(self, data_root: str = "data"):
        """
        Initialize dataset manager.
        
        Args:
            data_root: Root directory for dataset storage
        """
        self.data_root = Path(data_root)
        self.raw_data_path = self.data_root / "raw"
        self.processed_data_path = self.data_root / "processed"
        
        # Create directories if they don't exist
        self.raw_data_path.mkdir(parents=True, exist_ok=True)
        self.processed_data_path.mkdir(parents=True, exist_ok=True)
        
        # Load dataset catalog
        self.catalog = self._load_dataset_catalog()
    
    def _load_dataset_catalog(self) -> Dict:
        """Load dataset catalog with download URLs and metadata."""
        return {
            "stanford_bunny": {
                "filename": "bunny.ply",
                "url": "https://graphics.stanford.edu/data/3Dscanrep/bunny.tar.gz",
                "source": "Stanford 3D Scanning Repository",
                "complexity": "medium",
                "description": "Stanford Bunny - 35,947 points",
                "extract_path": "bunny/reconstruction/bun_zipper.ply",
                "archive_type": "tar.gz"
            },
            "stanford_dragon": {
                "filename": "dragon.ply",
                "url": "https://graphics.stanford.edu/data/3Dscanrep/dragon.tar.gz", 
                "source": "Stanford 3D Scanning Repository",
                "complexity": "high",
                "description": "Stanford Dragon - 437,645 points",
                "extract_path": "dragon_vrip/dragon_vrip.ply",
                "archive_type": "tar.gz"
            },
            "stanford_armadillo": {
                "filename": "armadillo.ply",
                "url": "https://graphics.stanford.edu/data/3Dscanrep/armadillo.tar.gz",
                "source": "Stanford 3D Scanning Repository", 
                "complexity": "high",
                "description": "Stanford Armadillo - 172,974 points",
                "extract_path": "armadillo/armadillo.ply",
                "archive_type": "tar.gz"
            },
            # Add more datasets as needed
        }
    
    def download_dataset(self, dataset_name: str, force_download: bool = False) -> str:
        """
        Download a dataset if it doesn't exist locally.
        
        Args:
            dataset_name: Name of the dataset to download
            force_download: Whether to re-download if file exists
            
        Returns:
            Path to the downloaded dataset file
        """
        if dataset_name not in self.catalog:
            raise ValueError(f"Unknown dataset: {dataset_name}")
        
        dataset_info = self.catalog[dataset_name]
        local_path = self.raw_data_path / dataset_info["filename"]
        
        # Check if file already exists
        if local_path.exists() and not force_download:
            return str(local_path)
        
        print(f"Downloading {dataset_name} from {dataset_info['url']}...")
        
        # Download archive
        archive_path = self.raw_data_path / f"{dataset_name}_archive"
        urllib.request.urlretrieve(dataset_info["url"], archive_path)
        
        try:
            # Extract based on archive type
            if dataset_info["archive_type"] == "tar.gz":
                with tarfile.open(archive_path, 'r:gz') as tar:
                    # Extract specific file
                    member = tar.getmember(dataset_info["extract_path"])
                    member.name = dataset_info["filename"]
                    tar.extract(member, self.raw_data_path)
            elif dataset_info["archive_type"] == "zip":
                with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                    zip_ref.extract(dataset_info["extract_path"], self.raw_data_path)
                    # Rename extracted file
                    extracted_path = self.raw_data_path / dataset_info["extract_path"]
                    extracted_path.rename(local_path)
            
            print(f"Successfully downloaded {dataset_name} to {local_path}")
            
        finally:
            # Clean up archive
            if archive_path.exists():
                archive_path.unlink()
        
        return str(local_path)
    
    def load_point_cloud(self, dataset_name: str, download_if_missing: bool = True) -> o3d.geometry.PointCloud:
        """
        Load a point cloud dataset.
        
        Args:
            dataset_name: Name of the dataset
            download_if_missing: Whether to download if not found locally
            
        Returns:
            Loaded point cloud
        """
        if dataset_name not in self.catalog:
            # Try to load as direct file path
            if os.path.exists(dataset_name):
                return o3d.io.read_point_cloud(dataset_name)
            else:
                raise ValueError(f"Unknown dataset: {dataset_name}")
        
        dataset_info = self.catalog[dataset_name]
        local_path = self.raw_data_path / dataset_info["filename"]
        
        # Download if missing and allowed
        if not local_path.exists() and download_if_missing:
            self.download_dataset(dataset_name)
        
        if not local_path.exists():
            raise FileNotFoundError(f"Dataset file not found: {local_path}")
        
        # Load point cloud
        point_cloud = o3d.io.read_point_cloud(str(local_path))
        
        if not point_cloud.has_points():
            raise ValueError(f"Failed to load point cloud from {local_path}")
        
        return point_cloud
    
    def preprocess_point_cloud(
        self, 
        point_cloud: o3d.geometry.PointCloud,
        remove_outliers: bool = True,
        normalize: bool = True,
        downsample_factor: Optional[float] = None
    ) -> o3d.geometry.PointCloud:
        """
        Preprocess a point cloud for benchmarking.
        
        Args:
            point_cloud: Input point cloud
            remove_outliers: Whether to remove statistical outliers
            normalize: Whether to normalize to unit cube
            downsample_factor: Optional downsampling factor (0.0-1.0)
            
        Returns:
            Preprocessed point cloud
        """
        processed_pc = point_cloud.copy()
        
        # Remove outliers
        if remove_outliers:
            processed_pc, _ = processed_pc.remove_statistical_outlier(
                nb_neighbors=20, std_ratio=2.0
            )
        
        # Normalize to unit cube
        if normalize:
            # Center at origin
            processed_pc = processed_pc.translate(-processed_pc.get_center())
            
            # Scale to unit cube
            bbox = processed_pc.get_axis_aligned_bounding_box()
            scale = 1.0 / max(bbox.get_extent())
            processed_pc = processed_pc.scale(scale, center=processed_pc.get_center())
        
        # Downsample if requested
        if downsample_factor is not None and 0 < downsample_factor < 1:
            num_points = len(processed_pc.points)
            target_points = int(num_points * downsample_factor)
            processed_pc = processed_pc.random_down_sample(
                target_points / num_points
            )
        
        return processed_pc
    
    def get_dataset_info(self, dataset_name: str) -> Dict:
        """Get information about a dataset."""
        if dataset_name not in self.catalog:
            raise ValueError(f"Unknown dataset: {dataset_name}")
        return self.catalog[dataset_name].copy()
    
    def list_available_datasets(self) -> List[str]:
        """List all available datasets."""
        return list(self.catalog.keys())
    
    def get_dataset_stats(self, dataset_name: str) -> Dict:
        """Get statistics about a dataset."""
        point_cloud = self.load_point_cloud(dataset_name)
        
        points = np.asarray(point_cloud.points)
        colors = np.asarray(point_cloud.colors) if point_cloud.has_colors() else None
        normals = np.asarray(point_cloud.normals) if point_cloud.has_normals() else None
        
        stats = {
            "num_points": len(points),
            "has_colors": point_cloud.has_colors(),
            "has_normals": point_cloud.has_normals(),
            "bbox_min": points.min(axis=0).tolist(),
            "bbox_max": points.max(axis=0).tolist(),
            "bbox_extent": (points.max(axis=0) - points.min(axis=0)).tolist(),
            "centroid": points.mean(axis=0).tolist()
        }
        
        if colors is not None:
            stats["color_range"] = {
                "min": colors.min(axis=0).tolist(),
                "max": colors.max(axis=0).tolist()
            }
        
        return stats


def load_ply_file(file_path: str) -> o3d.geometry.PointCloud:
    """
    Convenience function to load a PLY file.
    
    Args:
        file_path: Path to PLY file
        
    Returns:
        Loaded point cloud
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"PLY file not found: {file_path}")
    
    point_cloud = o3d.io.read_point_cloud(file_path)
    
    if not point_cloud.has_points():
        raise ValueError(f"Failed to load point cloud from {file_path}")
    
    return point_cloud


def save_ply_file(point_cloud: o3d.geometry.PointCloud, file_path: str, 
                  binary: bool = True) -> bool:
    """
    Save a point cloud to PLY file.
    
    Args:
        point_cloud: Point cloud to save
        file_path: Output file path
        binary: Whether to save in binary format
        
    Returns:
        True if successful
    """
    return o3d.io.write_point_cloud(file_path, point_cloud, write_ascii=not binary)