# 3D Point Cloud Codec Comparison

A comprehensive benchmarking framework for comparing performance of open-source point cloud codecs across multiple metrics including compression efficiency, processing time, reconstruction quality, and visual fidelity.

## Project Overview

This project implements a systematic comparison of various 3D point cloud compression codecs to analyze their trade-offs in terms of:
- **Compression Efficiency**: Compression ratio and bits-per-point
- **Processing Speed**: Encoding and decoding times
- **Reconstruction Quality**: PSNR and geometric distortion metrics
- **Visual Comparison**: Qualitative rendering comparisons

## Supported Codecs

- **Draco**: Google's 3D graphics compression library
- **PCL Codec**: Point Cloud Library based compression
- **MPEG G-PCC**: Geometry-based Point Cloud Compression
- **MPEG V-PCC**: Video-based Point Cloud Compression  
- **PCGCv2**: Multiscale Point Cloud Geometry Compression
- **Deep AutoEncoder**: Neural network based compression
- **LASzip**: LiDAR point cloud compression

## Project Structure

```
Point_Cloud_Codecs/
├── src/                     # Source code
│   ├── codecs/             # Codec implementations
│   ├── datasets/           # Dataset management utilities
│   ├── metrics/            # Performance measurement tools
│   └── utils/              # General utilities
├── data/                   # Dataset storage
│   ├── raw/               # Original PLY files
│   └── compressed/        # Compressed outputs
├── results/               # Analysis results
│   ├── metrics/          # Performance measurements
│   └── visualizations/   # Charts and comparisons
├── scripts/              # Automation scripts
├── config/               # Configuration files
└── docs/                 # Documentation
```

## Getting Started

### Prerequisites

- Python 3.8+
- CMake (for building codecs)
- Git LFS (for large datasets)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/COMP590-PointCloud/Point_Cloud_Codecs.git
cd Point_Cloud_Codecs
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Build codec dependencies:
```bash
python scripts/setup_codecs.py
```

### Quick Start

1. Download sample datasets:
```bash
python scripts/download_datasets.py --sample
```

2. Run benchmark comparison:
```bash
python scripts/run_benchmark.py --config config/default_config.yaml
```

3. Generate visualization reports:
```bash
python scripts/generate_report.py --results results/metrics/
```

## Usage

### Running Individual Codec Tests

```python
from src.codecs import DracoCodec, PCLCodec
from src.datasets import load_ply_file

# Load point cloud
point_cloud = load_ply_file("data/raw/bunny.ply")

# Test Draco compression
draco = DracoCodec()
compressed_size, encode_time = draco.compress(point_cloud, quality_level="medium")
reconstructed, decode_time = draco.decompress()

# Calculate metrics
from src.metrics import CompressionMetrics
metrics = CompressionMetrics()
psnr = metrics.calculate_psnr(point_cloud, reconstructed)
compression_ratio = metrics.calculate_compression_ratio(point_cloud, compressed_size)
```

### Running Full Benchmarks

```python
from src.benchmarking import BenchmarkRunner

# Configure benchmark
config = {
    "datasets": ["bunny.ply", "dragon.ply", "armadillo.ply"],
    "codecs": ["draco", "pcl", "mpeg_gpcc"],
    "compression_levels": ["low", "medium", "high"],
    "metrics": ["compression_ratio", "psnr", "processing_time"]
}

# Run benchmark
runner = BenchmarkRunner(config)
results = runner.run_benchmark()

# Generate report
runner.generate_report(results, "results/benchmark_report.html")
```

## Dataset Sources

The project supports datasets from multiple sources:

- [Stanford 3D Scanning Repository](https://graphics.stanford.edu/data/3Dscanrep/)
- [Artec PLY 3D Models](https://www.artec3d.com/3d-models/ply)
- [MPEG PCC Content Database](https://mpeg-pcc.org/index.php/pcc-content-database/)
- [8i Voxelized Full Bodies](https://plenodb.jpeg.org/pc/8ilabs)

## Metrics

### Compression Efficiency
- Compression Ratio: `original_size / compressed_size`
- Bits Per Point: `compressed_size_bits / num_points`
- Rate-Distortion curves

### Processing Performance
- Encoding time (seconds)
- Decoding time (seconds)
- Memory usage during compression

### Quality Assessment
- PSNR (Peak Signal-to-Noise Ratio)
- Hausdorff distance
- Point-to-point distance
- Visual similarity metrics

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/codec-xyz`)
3. Create Pull Request

## Timeline and Milestones

- [x] **Nov 6**: Research Review - codec selection and dependency installation
- [x] **Nov 13**: Data Preprocessing and Baseline Testing
- [ ] **Nov 20**: Standard and Neural Codec Implementation
- [ ] **Nov 20**: Full Benchmarking and Metric Collection
- [ ] **Nov 27**: Analysis and Visualization
- [ ] **Nov 27**: Final Presentation

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## References

1. [Multiscale Point Cloud Geometry Compression](https://ieeexplore.ieee.org/stamp/stamp.jsp?tp=&arnumber=9418789)
2. [Deep AutoEncoder-based Lossy Geometry Compression](https://arxiv.org/pdf/1912.09674)
3. [Point Cloud Compression Survey](https://par.nsf.gov/servlets/purl/10338916)

## Contact

For questions and support, please contact the COMP590 Point Cloud team.