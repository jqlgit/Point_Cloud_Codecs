"""
Base codec interface for point cloud compression algorithms.
All codec implementations should inherit from this base class.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple, Optional
import time
import numpy as np
import open3d as o3d


class BaseCodec(ABC):
    """Abstract base class for point cloud codecs."""
    
    def __init__(self, name: str, codec_type: str = "geometric"):
        """
        Initialize the codec.
        
        Args:
            name: Human readable name of the codec
            codec_type: Type of codec (geometric, video, neural, etc.)
        """
        self.name = name
        self.codec_type = codec_type
        self.last_compressed_size = 0
        self.last_encoding_time = 0
        self.last_decoding_time = 0
        
    @abstractmethod
    def compress(
        self, 
        point_cloud: o3d.geometry.PointCloud, 
        output_path: str,
        settings: Dict[str, Any]
    ) -> Tuple[int, float]:
        """
        Compress a point cloud to file.
        
        Args:
            point_cloud: Input point cloud to compress
            output_path: Path where compressed file should be saved
            settings: Compression settings/parameters
            
        Returns:
            Tuple of (compressed_file_size_bytes, encoding_time_seconds)
        """
        pass
    
    @abstractmethod
    def decompress(
        self, 
        compressed_path: str,
        output_path: Optional[str] = None
    ) -> Tuple[o3d.geometry.PointCloud, float]:
        """
        Decompress a compressed point cloud file.
        
        Args:
            compressed_path: Path to compressed file
            output_path: Optional path to save decompressed point cloud
            
        Returns:
            Tuple of (reconstructed_point_cloud, decoding_time_seconds)
        """
        pass
    
    def get_compression_info(self) -> Dict[str, Any]:
        """Get information about the last compression operation."""
        return {
            "codec_name": self.name,
            "codec_type": self.codec_type,
            "compressed_size_bytes": self.last_compressed_size,
            "encoding_time_seconds": self.last_encoding_time,
            "decoding_time_seconds": self.last_decoding_time
        }
    
    def _measure_time(self, func, *args, **kwargs):
        """Helper method to measure execution time of a function."""
        start_time = time.perf_counter()
        result = func(*args, **kwargs)
        end_time = time.perf_counter()
        return result, end_time - start_time
    
    def validate_point_cloud(self, point_cloud: o3d.geometry.PointCloud) -> bool:
        """Validate that the point cloud is suitable for compression."""
        if not point_cloud.has_points():
            raise ValueError("Point cloud has no points")
        
        points = np.asarray(point_cloud.points)
        if len(points) == 0:
            raise ValueError("Point cloud is empty")
        
        if not np.isfinite(points).all():
            raise ValueError("Point cloud contains non-finite values")
            
        return True
    
    def estimate_memory_usage(self, point_cloud: o3d.geometry.PointCloud) -> Dict[str, int]:
        """Estimate memory usage for the point cloud."""
        points = np.asarray(point_cloud.points)
        colors = np.asarray(point_cloud.colors) if point_cloud.has_colors() else np.array([])
        normals = np.asarray(point_cloud.normals) if point_cloud.has_normals() else np.array([])
        
        points_bytes = points.nbytes
        colors_bytes = colors.nbytes if len(colors) > 0 else 0
        normals_bytes = normals.nbytes if len(normals) > 0 else 0
        
        total_bytes = points_bytes + colors_bytes + normals_bytes
        
        return {
            "points_bytes": points_bytes,
            "colors_bytes": colors_bytes,
            "normals_bytes": normals_bytes,
            "total_bytes": total_bytes,
            "num_points": len(points)
        }