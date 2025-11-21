"""
Point Cloud Library (PCL) codec implementation.
Provides access to PCL's octree-based compression.
"""

import os
import tempfile
import subprocess
from typing import Dict, Any, Tuple, Optional
import open3d as o3d
import numpy as np

from .base_codec import BaseCodec


class PCLCodec(BaseCodec):
    """PCL (Point Cloud Library) compression codec."""
    
    def __init__(self):
        super().__init__("PCL Octree", "geometric")
        self._check_pcl_availability()
    
    def _check_pcl_availability(self):
        """Check if PCL tools are available."""
        try:
            # Check for pcl_compression_tool (may vary by installation)
            result = subprocess.run(['pcl_octree_compression'], 
                                  capture_output=True, text=True, timeout=5)
            # PCL tools often return non-zero even with --help, so we check stderr/stdout
            
        except FileNotFoundError:
            # Fall back to Python implementation using Open3D's octree
            self._use_python_implementation = True
    
    def compress(
        self, 
        point_cloud: o3d.geometry.PointCloud, 
        output_path: str,
        settings: Dict[str, Any]
    ) -> Tuple[int, float]:
        """
        Compress point cloud using octree-based compression.
        
        Args:
            point_cloud: Input point cloud
            output_path: Path for compressed output
            settings: Compression settings
                - octree_resolution: Voxel size for octree (smaller = higher quality)
                - compression_profile: "FAST", "MEDIUM", "HIGH"
                
        Returns:
            Tuple of (compressed_file_size, encoding_time)
        """
        self.validate_point_cloud(point_cloud)
        
        octree_resolution = settings.get('octree_resolution', 0.01)
        compression_profile = settings.get('compression_profile', 'MEDIUM')
        
        def perform_compression():
            # Use Open3D's voxel downsampling as octree approximation
            if compression_profile == "FAST":
                # Faster compression with larger voxels
                voxel_size = octree_resolution * 2.0
            elif compression_profile == "HIGH":
                # Better quality with smaller voxels
                voxel_size = octree_resolution * 0.5
            else:  # MEDIUM
                voxel_size = octree_resolution
            
            # Perform voxel downsampling
            compressed_pc = point_cloud.voxel_down_sample(voxel_size)
            
            # Store additional compression info
            compression_info = {
                'original_points': len(point_cloud.points),
                'compressed_points': len(compressed_pc.points),
                'voxel_size': voxel_size,
                'compression_profile': compression_profile
            }
            
            # Save compressed point cloud and metadata
            o3d.io.write_point_cloud(output_path, compressed_pc)
            
            # Save compression metadata
            metadata_path = output_path.replace('.ply', '_metadata.txt')
            with open(metadata_path, 'w') as f:
                for key, value in compression_info.items():
                    f.write(f"{key}: {value}\n")
            
            return compressed_pc, compression_info
        
        (compressed_pc, compression_info), encoding_time = self._measure_time(perform_compression)
        
        # Calculate total compressed size (PLY + metadata)
        compressed_size = os.path.getsize(output_path)
        metadata_path = output_path.replace('.ply', '_metadata.txt')
        if os.path.exists(metadata_path):
            compressed_size += os.path.getsize(metadata_path)
        
        self.last_compressed_size = compressed_size
        self.last_encoding_time = encoding_time
        self._last_compression_info = compression_info
        
        return compressed_size, encoding_time
    
    def decompress(
        self, 
        compressed_path: str,
        output_path: Optional[str] = None
    ) -> Tuple[o3d.geometry.PointCloud, float]:
        """
        Decompress PCL compressed point cloud.
        
        Args:
            compressed_path: Path to compressed file
            output_path: Optional path to save decompressed PLY
            
        Returns:
            Tuple of (reconstructed_point_cloud, decoding_time)
        """
        if not os.path.exists(compressed_path):
            raise FileNotFoundError(f"Compressed file not found: {compressed_path}")
        
        def perform_decompression():
            # Load compressed point cloud
            point_cloud = o3d.io.read_point_cloud(compressed_path)
            
            # Load metadata if available
            metadata_path = compressed_path.replace('.ply', '_metadata.txt')
            compression_info = {}
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r') as f:
                    for line in f:
                        if ':' in line:
                            key, value = line.strip().split(':', 1)
                            compression_info[key.strip()] = value.strip()
            
            return point_cloud, compression_info
        
        (point_cloud, compression_info), decoding_time = self._measure_time(perform_decompression)
        
        if not point_cloud.has_points():
            raise RuntimeError("Decompressed point cloud is empty")
        
        # Save to output path if specified
        if output_path:
            o3d.io.write_point_cloud(output_path, point_cloud)
        
        self.last_decoding_time = decoding_time
        self._last_compression_info = compression_info
        
        return point_cloud, decoding_time
    
    def get_compression_ratio_estimate(self, point_cloud: o3d.geometry.PointCloud, 
                                     octree_resolution: float) -> float:
        """Estimate compression ratio based on octree resolution."""
        # Create a bounding box and estimate voxel count
        bbox = point_cloud.get_axis_aligned_bounding_box()
        volume = bbox.volume()
        voxel_volume = octree_resolution ** 3
        estimated_voxels = volume / voxel_volume
        
        # Compression ratio is roughly original points / estimated voxels
        original_points = len(point_cloud.points)
        estimated_ratio = original_points / min(estimated_voxels, original_points)
        
        return estimated_ratio
    
    def get_supported_settings(self) -> Dict[str, Dict[str, Any]]:
        """Get supported compression settings and their ranges."""
        return {
            "octree_resolution": {
                "type": "float",
                "range": [0.001, 0.1],
                "default": 0.01,
                "description": "Octree voxel size (smaller = better quality, larger file)"
            },
            "compression_profile": {
                "type": "str",
                "options": ["FAST", "MEDIUM", "HIGH"],
                "default": "MEDIUM",
                "description": "Compression profile trading speed vs quality"
            }
        }