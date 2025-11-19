"""
Metrics calculation for point cloud compression evaluation.
"""

import numpy as np
import open3d as o3d
from typing import Dict, Any, Tuple, Optional
import time
from scipy.spatial.distance import cdist
from sklearn.neighbors import NearestNeighbors


class CompressionMetrics:
    """Calculates various metrics for point cloud compression evaluation."""
    
    def __init__(self):
        self.results_cache = {}
    
    def calculate_compression_ratio(self, original_size: int, compressed_size: int) -> float:
        """
        Calculate compression ratio.
        
        Args:
            original_size: Size of original file in bytes
            compressed_size: Size of compressed file in bytes
            
        Returns:
            Compression ratio (original_size / compressed_size)
        """
        if compressed_size == 0:
            return float('inf')
        return original_size / compressed_size
    
    def calculate_bits_per_point(self, compressed_size: int, num_points: int) -> float:
        """
        Calculate bits per point.
        
        Args:
            compressed_size: Size of compressed file in bytes
            num_points: Number of points in the point cloud
            
        Returns:
            Bits per point
        """
        if num_points == 0:
            return float('inf')
        return (compressed_size * 8) / num_points
    
    def calculate_psnr(
        self, 
        original: o3d.geometry.PointCloud, 
        reconstructed: o3d.geometry.PointCloud,
        max_distance: Optional[float] = None
    ) -> float:
        """
        Calculate Peak Signal-to-Noise Ratio (PSNR) for point clouds.
        
        Args:
            original: Original point cloud
            reconstructed: Reconstructed point cloud
            max_distance: Maximum distance for PSNR calculation (auto-computed if None)
            
        Returns:
            PSNR value in dB
        """
        # Convert to numpy arrays
        orig_points = np.asarray(original.points)
        recon_points = np.asarray(reconstructed.points)
        
        # Calculate MSE using nearest neighbor distances
        mse = self._calculate_point_to_point_mse(orig_points, recon_points)
        
        if mse == 0:
            return float('inf')
        
        # Calculate max distance if not provided
        if max_distance is None:
            bbox = original.get_axis_aligned_bounding_box()
            max_distance = np.linalg.norm(bbox.get_extent())
        
        # PSNR = 10 * log10(MAX^2 / MSE)
        psnr = 10 * np.log10((max_distance ** 2) / mse)
        return psnr
    
    def calculate_hausdorff_distance(
        self, 
        original: o3d.geometry.PointCloud, 
        reconstructed: o3d.geometry.PointCloud
    ) -> Tuple[float, float, float]:
        """
        Calculate Hausdorff distance between point clouds.
        
        Args:
            original: Original point cloud
            reconstructed: Reconstructed point cloud
            
        Returns:
            Tuple of (max_distance, mean_distance, std_distance)
        """
        orig_points = np.asarray(original.points)
        recon_points = np.asarray(reconstructed.points)
        
        # Calculate distances from original to reconstructed
        dist_orig_to_recon = self._point_to_cloud_distances(orig_points, recon_points)
        
        # Calculate distances from reconstructed to original
        dist_recon_to_orig = self._point_to_cloud_distances(recon_points, orig_points)
        
        # Hausdorff distance is the maximum of the maximum distances
        hausdorff_dist = max(np.max(dist_orig_to_recon), np.max(dist_recon_to_orig))
        
        # Also return mean and std for additional insight
        all_distances = np.concatenate([dist_orig_to_recon, dist_recon_to_orig])
        mean_dist = np.mean(all_distances)
        std_dist = np.std(all_distances)
        
        return hausdorff_dist, mean_dist, std_dist
    
    def calculate_chamfer_distance(
        self, 
        original: o3d.geometry.PointCloud, 
        reconstructed: o3d.geometry.PointCloud
    ) -> float:
        """
        Calculate Chamfer distance between point clouds.
        
        Args:
            original: Original point cloud
            reconstructed: Reconstructed point cloud
            
        Returns:
            Chamfer distance
        """
        orig_points = np.asarray(original.points)
        recon_points = np.asarray(reconstructed.points)
        
        # Calculate distances from original to reconstructed
        dist_orig_to_recon = self._point_to_cloud_distances(orig_points, recon_points)
        
        # Calculate distances from reconstructed to original
        dist_recon_to_orig = self._point_to_cloud_distances(recon_points, orig_points)
        
        # Chamfer distance is the mean of the minimum distances
        chamfer_dist = (np.mean(dist_orig_to_recon) + np.mean(dist_recon_to_orig)) / 2
        
        return chamfer_dist
    
    def calculate_point_retention_ratio(
        self, 
        original: o3d.geometry.PointCloud, 
        reconstructed: o3d.geometry.PointCloud
    ) -> float:
        """
        Calculate point retention ratio.
        
        Args:
            original: Original point cloud
            reconstructed: Reconstructed point cloud
            
        Returns:
            Point retention ratio (reconstructed_points / original_points)
        """
        orig_count = len(original.points)
        recon_count = len(reconstructed.points)
        
        if orig_count == 0:
            return 0.0
        
        return recon_count / orig_count
    
    def calculate_color_psnr(
        self, 
        original: o3d.geometry.PointCloud, 
        reconstructed: o3d.geometry.PointCloud
    ) -> Optional[float]:
        """
        Calculate PSNR for color information if available.
        
        Args:
            original: Original point cloud with colors
            reconstructed: Reconstructed point cloud with colors
            
        Returns:
            Color PSNR or None if colors not available
        """
        if not (original.has_colors() and reconstructed.has_colors()):
            return None
        
        orig_colors = np.asarray(original.colors)
        recon_colors = np.asarray(reconstructed.colors)
        
        if len(orig_colors) != len(recon_colors):
            # Match colors by nearest neighbor
            recon_colors = self._match_colors_by_nearest_neighbor(
                np.asarray(original.points), orig_colors,
                np.asarray(reconstructed.points), recon_colors
            )
        
        # Calculate MSE for colors
        mse = np.mean((orig_colors - recon_colors) ** 2)
        
        if mse == 0:
            return float('inf')
        
        # Color PSNR with max value of 1.0
        color_psnr = 10 * np.log10(1.0 / mse)
        return color_psnr
    
    def _calculate_point_to_point_mse(self, points1: np.ndarray, points2: np.ndarray) -> float:
        """Calculate MSE between two point sets using nearest neighbors."""
        if len(points1) == len(points2):
            # If same number of points, assume correspondence
            mse = np.mean(np.sum((points1 - points2) ** 2, axis=1))
        else:
            # Use nearest neighbor matching
            distances1 = self._point_to_cloud_distances(points1, points2)
            distances2 = self._point_to_cloud_distances(points2, points1)
            mse = (np.mean(distances1 ** 2) + np.mean(distances2 ** 2)) / 2
        
        return mse
    
    def _point_to_cloud_distances(self, points: np.ndarray, cloud: np.ndarray) -> np.ndarray:
        """Calculate minimum distances from points to cloud."""
        if len(cloud) == 0:
            return np.full(len(points), float('inf'))
        
        # Use KDTree for efficient nearest neighbor search
        nbrs = NearestNeighbors(n_neighbors=1, algorithm='kd_tree').fit(cloud)
        distances, _ = nbrs.kneighbors(points)
        return distances.flatten()
    
    def _match_colors_by_nearest_neighbor(
        self, 
        orig_points: np.ndarray, 
        orig_colors: np.ndarray,
        recon_points: np.ndarray, 
        recon_colors: np.ndarray
    ) -> np.ndarray:
        """Match colors from reconstructed to original by nearest neighbor."""
        nbrs = NearestNeighbors(n_neighbors=1, algorithm='kd_tree').fit(recon_points)
        _, indices = nbrs.kneighbors(orig_points)
        return recon_colors[indices.flatten()]
    
    def calculate_all_metrics(
        self,
        original: o3d.geometry.PointCloud,
        reconstructed: o3d.geometry.PointCloud,
        original_size: int,
        compressed_size: int,
        encoding_time: float,
        decoding_time: float
    ) -> Dict[str, Any]:
        """
        Calculate all available metrics for a compression test.
        
        Args:
            original: Original point cloud
            reconstructed: Reconstructed point cloud
            original_size: Size of original file in bytes
            compressed_size: Size of compressed file in bytes
            encoding_time: Time taken to encode in seconds
            decoding_time: Time taken to decode in seconds
            
        Returns:
            Dictionary with all calculated metrics
        """
        metrics = {}
        
        # Compression efficiency metrics
        metrics['compression_ratio'] = self.calculate_compression_ratio(original_size, compressed_size)
        metrics['bits_per_point'] = self.calculate_bits_per_point(compressed_size, len(original.points))
        metrics['size_reduction_percent'] = ((original_size - compressed_size) / original_size) * 100
        
        # Quality metrics
        metrics['psnr'] = self.calculate_psnr(original, reconstructed)
        hausdorff_max, hausdorff_mean, hausdorff_std = self.calculate_hausdorff_distance(original, reconstructed)
        metrics['hausdorff_distance'] = hausdorff_max
        metrics['hausdorff_distance_mean'] = hausdorff_mean
        metrics['hausdorff_distance_std'] = hausdorff_std
        metrics['chamfer_distance'] = self.calculate_chamfer_distance(original, reconstructed)
        metrics['point_retention_ratio'] = self.calculate_point_retention_ratio(original, reconstructed)
        
        # Color metrics if available
        color_psnr = self.calculate_color_psnr(original, reconstructed)
        if color_psnr is not None:
            metrics['color_psnr'] = color_psnr
        
        # Performance metrics
        metrics['encoding_time'] = encoding_time
        metrics['decoding_time'] = decoding_time
        metrics['total_processing_time'] = encoding_time + decoding_time
        
        # Point cloud statistics
        metrics['original_points'] = len(original.points)
        metrics['reconstructed_points'] = len(reconstructed.points)
        metrics['has_colors'] = original.has_colors()
        metrics['has_normals'] = original.has_normals()
        
        return metrics