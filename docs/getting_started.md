# Getting Started with Point Cloud Codec Comparison

This guide will help you get started with the point cloud codec comparison framework.

## Quick Start

### 1. Installation

First, make sure you have Python 3.8+ installed, then:

```bash
# Clone the repository
git clone https://github.com/COMP590-PointCloud/Point_Cloud_Codecs.git
cd Point_Cloud_Codecs

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies and setup codecs
python scripts/setup_codecs.py
```

### 2. Download Sample Data

```bash
# Download sample datasets (Stanford Bunny)
python scripts/download_datasets.py --sample

# Or download all available datasets
python scripts/download_datasets.py
```

### 3. Run Your First Benchmark

```bash
# Run a quick benchmark with default settings
python scripts/run_benchmark.py

# Run benchmark with visualization
python scripts/run_benchmark.py --visualize --report
```

### 4. View Results

```bash
# Generate detailed report from results
python scripts/generate_report.py --results results/metrics/benchmark_results_*.csv --report
```

Open `results/comprehensive_report.html` in your browser to see the interactive results.

## Understanding the Results

### Key Metrics

- **Compression Ratio**: Original size ÷ compressed size (higher is better)
- **Bits Per Point**: Compressed size in bits ÷ number of points (lower is better) 
- **PSNR**: Peak Signal-to-Noise Ratio in dB (higher is better)
- **Processing Time**: Encoding and decoding times in seconds (lower is better)
- **Chamfer Distance**: Geometric similarity metric (lower is better)

### Interpreting Charts

1. **Compression Efficiency**: Shows compression ratio and bits per point for each codec
2. **Quality Metrics**: Displays PSNR, Chamfer distance, and other quality measures
3. **Processing Time**: Compares encoding and decoding speeds
4. **Rate-Distortion Curves**: Shows the trade-off between compression and quality

## Customization

### Adding New Datasets

1. Place PLY files in `data/raw/` directory
2. Or add new datasets to the catalog in `src/datasets/dataset_manager.py`

### Adding Custom Compression Settings

Edit `config/default_config.yaml` to modify compression parameters:

```yaml
codecs:
  draco:
    settings:
      custom:
        compression_level: 8
        position_quantization: 15
        quantization_bits: 12
```

### Running Specific Tests

```bash
# Test only specific codecs
python scripts/run_benchmark.py --codecs draco open3d

# Test only specific datasets  
python scripts/run_benchmark.py --datasets stanford_bunny

# Test only specific compression levels
python scripts/run_benchmark.py --levels medium high
```

## Jupyter Notebook Tutorial

For an interactive walkthrough, open `Point_Cloud_Codec_Demo.ipynb` in Jupyter:

```bash
jupyter notebook Point_Cloud_Codec_Demo.ipynb
```

This notebook demonstrates:
- Loading and exploring datasets
- Testing individual codecs
- Running automated benchmarks
- Analyzing results with visualizations

## Common Issues

### Draco Not Found

If you see "Draco encoder/decoder not found":

- **macOS**: `brew install draco`
- **Ubuntu**: `sudo apt-get install draco`
- **Or build from source**: https://github.com/google/draco

### Memory Issues with Large Datasets

For large point clouds, consider:
- Using downsampling in preprocessing
- Running fewer trials
- Processing datasets one at a time

### Performance Tips

- Use SSD storage for faster I/O
- Close other applications during benchmarking
- Use `--save_intermediate false` to save disk space

## Next Steps

1. Try the Jupyter notebook tutorial
2. Add your own PLY files to test
3. Experiment with different compression settings
4. Install additional codecs (MPEG G-PCC, neural codecs)
5. Customize metrics for your specific use case

For detailed API documentation, see the individual module files in `src/`.