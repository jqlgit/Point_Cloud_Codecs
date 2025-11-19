"""
Codec factory and registry for point cloud compression algorithms.
"""

from typing import Dict, Type, List
from .base_codec import BaseCodec
from .draco_codec import DracoCodec
from .open3d_codec import Open3DCodec
from .pcl_codec import PCLCodec


class CodecRegistry:
    """Registry for available point cloud codecs."""
    
    def __init__(self):
        self._codecs: Dict[str, Type[BaseCodec]] = {}
        self._register_default_codecs()
    
    def _register_default_codecs(self):
        """Register default available codecs."""
        self.register("draco", DracoCodec)
        self.register("open3d", Open3DCodec)
        self.register("pcl", PCLCodec)
    
    def register(self, name: str, codec_class: Type[BaseCodec]):
        """Register a new codec class."""
        self._codecs[name] = codec_class
    
    def get_codec(self, name: str) -> BaseCodec:
        """Get an instance of the specified codec."""
        if name not in self._codecs:
            raise ValueError(f"Unknown codec: {name}. Available: {list(self._codecs.keys())}")
        
        try:
            return self._codecs[name]()
        except Exception as e:
            raise RuntimeError(f"Failed to initialize codec '{name}': {str(e)}")
    
    def get_available_codecs(self) -> List[str]:
        """Get list of available codec names."""
        available = []
        for name, codec_class in self._codecs.items():
            try:
                # Try to instantiate to check if dependencies are available
                codec_class()
                available.append(name)
            except Exception:
                # Skip codecs with missing dependencies
                continue
        return available
    
    def get_codec_info(self, name: str) -> Dict:
        """Get information about a specific codec."""
        if name not in self._codecs:
            raise ValueError(f"Unknown codec: {name}")
        
        try:
            codec = self._codecs[name]()
            return {
                "name": codec.name,
                "type": codec.codec_type,
                "available": True,
                "settings": codec.get_supported_settings() if hasattr(codec, 'get_supported_settings') else {}
            }
        except Exception as e:
            return {
                "name": name,
                "type": "unknown",
                "available": False,
                "error": str(e)
            }
    
    def list_all_codecs_info(self) -> Dict[str, Dict]:
        """Get information about all registered codecs."""
        info = {}
        for name in self._codecs.keys():
            info[name] = self.get_codec_info(name)
        return info


# Global codec registry instance
codec_registry = CodecRegistry()


def get_codec(name: str) -> BaseCodec:
    """Convenience function to get a codec instance."""
    return codec_registry.get_codec(name)


def get_available_codecs() -> List[str]:
    """Convenience function to get available codecs."""
    return codec_registry.get_available_codecs()


def list_codecs() -> Dict[str, Dict]:
    """Convenience function to list all codec information."""
    return codec_registry.list_all_codecs_info()