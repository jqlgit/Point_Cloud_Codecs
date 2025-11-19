"""
Google Draco codec implementation for point cloud compression.
Requires Draco library to be installed.
"""

import os
import subprocess
import tempfile
from typing import Dict, Any, Tuple, Optional
import open3d as o3d

from .base_codec import BaseCodec


class DracoCodec(BaseCodec):
    """Google Draco point cloud compression codec."""
    
    def __init__(self):
        super().__init__("Google Draco", "geometric")
        self._check_draco_availability()
    
    def _check_draco_availability(self):
        """Check if Draco encoder/decoder are available."""
        try:
            # Check for draco_encoder
            result = subprocess.run(['draco_encoder', '--help'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                raise FileNotFoundError("draco_encoder not found")
                
            # Check for draco_decoder  
            result = subprocess.run(['draco_decoder', '--help'],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                raise FileNotFoundError("draco_decoder not found")
                
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(
                "Draco encoder/decoder not found. Please install Draco library.\n"
                "On macOS: brew install draco\n"
                "On Ubuntu: apt-get install draco\n"
                "Or build from source: https://github.com/google/draco"
            ) from e
    
    def compress(
        self, 
        point_cloud: o3d.geometry.PointCloud, 
        output_path: str,
        settings: Dict[str, Any]
    ) -> Tuple[int, float]:
        """
        Compress point cloud using Draco.
        
        Args:
            point_cloud: Input point cloud
            output_path: Path for compressed .drc file
            settings: Draco compression settings
                - compression_level: 0-10 (higher = better compression)
                - quantization_bits: 8-16 (higher = better quality)
                - position_quantization: 8-30 (higher = better quality)
                
        Returns:
            Tuple of (compressed_file_size, encoding_time)
        """
        self.validate_point_cloud(point_cloud)
        
        # Save point cloud to temporary PLY file
        with tempfile.NamedTemporaryFile(suffix='.ply', delete=False) as temp_ply:
            temp_ply_path = temp_ply.name
        
        try:
            o3d.io.write_point_cloud(temp_ply_path, point_cloud)
            
            # Build Draco encoder command
            cmd = [
                'draco_encoder',
                '-i', temp_ply_path,
                '-o', output_path,
                '-cl', str(settings.get('compression_level', 7)),
                '-qp', str(settings.get('position_quantization', 14))
            ]
            
            # Add quantization bits if specified
            if 'quantization_bits' in settings:
                cmd.extend(['-qt', str(settings['quantization_bits'])])
            
            # Add color quantization if point cloud has colors
            if point_cloud.has_colors():
                color_bits = settings.get('color_quantization_bits', 8)
                cmd.extend(['-qc', str(color_bits)])
            
            # Add normal quantization if point cloud has normals  
            if point_cloud.has_normals():
                normal_bits = settings.get('normal_quantization_bits', 8)
                cmd.extend(['-qn', str(normal_bits)])
            
            # Execute compression
            def run_compression():
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                if result.returncode != 0:
                    raise RuntimeError(f"Draco compression failed: {result.stderr}")
                return result
            
            _, encoding_time = self._measure_time(run_compression)
            
            # Get compressed file size
            if not os.path.exists(output_path):
                raise RuntimeError(f"Compressed file not created: {output_path}")
            
            compressed_size = os.path.getsize(output_path)
            
            self.last_compressed_size = compressed_size
            self.last_encoding_time = encoding_time
            
            return compressed_size, encoding_time
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_ply_path):
                os.unlink(temp_ply_path)
    
    def decompress(
        self, 
        compressed_path: str,
        output_path: Optional[str] = None
    ) -> Tuple[o3d.geometry.PointCloud, float]:
        """
        Decompress Draco compressed point cloud.
        
        Args:
            compressed_path: Path to .drc file
            output_path: Optional path to save decompressed PLY
            
        Returns:
            Tuple of (reconstructed_point_cloud, decoding_time)
        """
        if not os.path.exists(compressed_path):
            raise FileNotFoundError(f"Compressed file not found: {compressed_path}")
        
        # Create temporary PLY file for decompression
        with tempfile.NamedTemporaryFile(suffix='.ply', delete=False) as temp_ply:
            temp_ply_path = temp_ply.name
        
        try:
            # Build Draco decoder command
            cmd = [
                'draco_decoder',
                '-i', compressed_path,
                '-o', temp_ply_path
            ]
            
            # Execute decompression
            def run_decompression():
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                if result.returncode != 0:
                    raise RuntimeError(f"Draco decompression failed: {result.stderr}")
                return result
            
            _, decoding_time = self._measure_time(run_decompression)
            
            # Load decompressed point cloud
            if not os.path.exists(temp_ply_path):
                raise RuntimeError(f"Decompressed file not created: {temp_ply_path}")
            
            point_cloud = o3d.io.read_point_cloud(temp_ply_path)
            
            if not point_cloud.has_points():
                raise RuntimeError("Decompressed point cloud is empty")
            
            # Save to output path if specified
            if output_path:
                o3d.io.write_point_cloud(output_path, point_cloud)
            
            self.last_decoding_time = decoding_time
            
            return point_cloud, decoding_time
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_ply_path):
                os.unlink(temp_ply_path)
    
    def get_supported_settings(self) -> Dict[str, Dict[str, Any]]:
        """Get supported compression settings and their ranges."""
        return {
            "compression_level": {
                "type": "int",
                "range": [0, 10],
                "default": 7,
                "description": "Compression level (higher = better compression, slower)"
            },
            "position_quantization": {
                "type": "int", 
                "range": [8, 30],
                "default": 14,
                "description": "Position quantization bits (higher = better quality)"
            },
            "quantization_bits": {
                "type": "int",
                "range": [8, 16], 
                "default": 10,
                "description": "General quantization bits"
            },
            "color_quantization_bits": {
                "type": "int",
                "range": [8, 16],
                "default": 8,
                "description": "Color quantization bits (if colors present)"
            },
            "normal_quantization_bits": {
                "type": "int",
                "range": [8, 16],
                "default": 8,
                "description": "Normal quantization bits (if normals present)"
            }
        }