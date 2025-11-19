"""
Open3D based point cloud compression implementation.
Uses Open3D's built-in PLY compression capabilities.
"""

import os
import tempfile
from typing import Dict, Any, Tuple, Optional
import open3d as o3d
import gzip
import pickle

from .base_codec import BaseCodec


class Open3DCodec(BaseCodec):
    """Open3D point cloud compression codec."""
    
    def __init__(self):
        super().__init__("Open3D PLY", "geometric")
    
    def compress(
        self, 
        point_cloud: o3d.geometry.PointCloud, 
        output_path: str,
        settings: Dict[str, Any]
    ) -> Tuple[int, float]:
        """
        Compress point cloud using Open3D PLY compression.
        
        Args:
            point_cloud: Input point cloud
            output_path: Path for compressed output
            settings: Compression settings
                - write_ascii: False for binary compression
                - compressed: True to enable compression
                - use_gzip: Additional gzip compression
                
        Returns:
            Tuple of (compressed_file_size, encoding_time)
        """
        self.validate_point_cloud(point_cloud)
        
        write_ascii = settings.get('write_ascii', False)
        compressed = settings.get('compressed', True)
        use_gzip = settings.get('use_gzip', False)
        
        def perform_compression():
            if use_gzip:
                # Use gzip compression for additional compression
                with tempfile.NamedTemporaryFile(suffix='.ply', delete=False) as temp_file:
                    temp_path = temp_file.name
                
                try:
                    # Write to temporary PLY file
                    success = o3d.io.write_point_cloud(
                        temp_path, 
                        point_cloud, 
                        write_ascii=write_ascii,
                        compressed=compressed
                    )
                    
                    if not success:
                        raise RuntimeError("Failed to write point cloud with Open3D")
                    
                    # Apply gzip compression
                    with open(temp_path, 'rb') as f_in:
                        with gzip.open(output_path, 'wb') as f_out:
                            f_out.writelines(f_in)
                            
                finally:
                    if os.path.exists(temp_path):
                        os.unlink(temp_path)
            else:
                # Standard PLY compression
                success = o3d.io.write_point_cloud(
                    output_path, 
                    point_cloud, 
                    write_ascii=write_ascii,
                    compressed=compressed
                )
                
                if not success:
                    raise RuntimeError("Failed to write point cloud with Open3D")
        
        _, encoding_time = self._measure_time(perform_compression)
        
        # Get compressed file size
        if not os.path.exists(output_path):
            raise RuntimeError(f"Compressed file not created: {output_path}")
        
        compressed_size = os.path.getsize(output_path)
        
        self.last_compressed_size = compressed_size
        self.last_encoding_time = encoding_time
        
        return compressed_size, encoding_time
    
    def decompress(
        self, 
        compressed_path: str,
        output_path: Optional[str] = None
    ) -> Tuple[o3d.geometry.PointCloud, float]:
        """
        Decompress Open3D compressed point cloud.
        
        Args:
            compressed_path: Path to compressed file
            output_path: Optional path to save decompressed PLY
            
        Returns:
            Tuple of (reconstructed_point_cloud, decoding_time)
        """
        if not os.path.exists(compressed_path):
            raise FileNotFoundError(f"Compressed file not found: {compressed_path}")
        
        def perform_decompression():
            # Check if file is gzip compressed
            if compressed_path.endswith('.gz'):
                with tempfile.NamedTemporaryFile(suffix='.ply', delete=False) as temp_file:
                    temp_path = temp_file.name
                
                try:
                    # Decompress gzip file
                    with gzip.open(compressed_path, 'rb') as f_in:
                        with open(temp_path, 'wb') as f_out:
                            f_out.write(f_in.read())
                    
                    # Load point cloud from decompressed file
                    point_cloud = o3d.io.read_point_cloud(temp_path)
                    
                finally:
                    if os.path.exists(temp_path):
                        os.unlink(temp_path)
            else:
                # Load directly
                point_cloud = o3d.io.read_point_cloud(compressed_path)
            
            return point_cloud
        
        point_cloud, decoding_time = self._measure_time(perform_decompression)
        
        if not point_cloud.has_points():
            raise RuntimeError("Decompressed point cloud is empty")
        
        # Save to output path if specified
        if output_path:
            o3d.io.write_point_cloud(output_path, point_cloud)
        
        self.last_decoding_time = decoding_time
        
        return point_cloud, decoding_time
    
    def get_supported_settings(self) -> Dict[str, Dict[str, Any]]:
        """Get supported compression settings and their ranges."""
        return {
            "write_ascii": {
                "type": "bool",
                "default": False,
                "description": "Write ASCII PLY (larger) vs binary PLY (smaller)"
            },
            "compressed": {
                "type": "bool",
                "default": True,
                "description": "Enable PLY compression features"
            },
            "use_gzip": {
                "type": "bool",
                "default": False,
                "description": "Apply additional gzip compression"
            }
        }