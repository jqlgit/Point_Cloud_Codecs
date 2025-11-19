"""
Automated benchmarking pipeline for point cloud codec comparison.
"""

import os
import json
import time
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
import pandas as pd
from tqdm import tqdm
import logging
import sys

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from src.codecs import get_codec, get_available_codecs
    from src.datasets import DatasetManager
    from src.metrics import CompressionMetrics
except ImportError:
    # If running from project root
    from codecs import get_codec, get_available_codecs
    from datasets import DatasetManager
    from metrics import CompressionMetrics


class BenchmarkRunner:
    """Automated benchmarking pipeline for codec comparison."""
    
    def __init__(self, config_path: Optional[str] = None, output_dir: str = "results"):
        """
        Initialize benchmark runner.
        
        Args:
            config_path: Path to configuration file
            output_dir: Directory to save results
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self._setup_logging()
        
        # Load configuration
        if config_path:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Initialize components
        self.dataset_manager = DatasetManager(self.config.get('paths', {}).get('data_root', 'data'))
        self.metrics_calculator = CompressionMetrics()
        
        # Results storage
        self.results = []
        
        self.logger.info("BenchmarkRunner initialized")
    
    def _setup_logging(self):
        """Setup logging configuration."""
        log_file = self.output_dir / "benchmark.log"
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def _get_default_config(self) -> Dict:
        """Get default configuration if none provided."""
        return {
            'datasets': ['stanford_bunny'],
            'codecs': ['open3d', 'draco'],
            'compression_levels': ['low', 'medium', 'high'],
            'num_trials': 1,
            'timeout': 300,
            'save_intermediate': True
        }
    
    def run_benchmark(
        self, 
        datasets: Optional[List[str]] = None,
        codecs: Optional[List[str]] = None,
        compression_levels: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Run comprehensive benchmark across datasets and codecs.
        
        Args:
            datasets: List of datasets to test (uses config if None)
            codecs: List of codecs to test (uses config if None)
            compression_levels: List of compression levels (uses config if None)
            
        Returns:
            DataFrame with benchmark results
        """
        # Use config values if not specified
        datasets = datasets or self.config.get('datasets', ['stanford_bunny'])
        codecs = codecs or self.config.get('codecs', get_available_codecs())
        compression_levels = compression_levels or self.config.get('compression_levels', ['medium'])
        
        self.logger.info(f"Starting benchmark: {len(datasets)} datasets × {len(codecs)} codecs × {len(compression_levels)} levels")
        
        # Filter available codecs
        available_codecs = get_available_codecs()
        codecs = [c for c in codecs if c in available_codecs]
        
        if not codecs:
            raise RuntimeError("No available codecs found")
        
        self.logger.info(f"Available codecs: {codecs}")
        
        # Calculate total operations for progress bar
        total_operations = len(datasets) * len(codecs) * len(compression_levels)
        num_trials = self.config.get('num_trials', 1)
        total_operations *= num_trials
        
        # Run benchmarks
        self.results = []
        
        with tqdm(total=total_operations, desc="Running benchmarks") as pbar:
            for dataset_name in datasets:
                for codec_name in codecs:
                    for compression_level in compression_levels:
                        for trial in range(num_trials):
                            try:
                                result = self._run_single_benchmark(
                                    dataset_name, codec_name, compression_level, trial
                                )
                                if result:
                                    self.results.append(result)
                                    self.logger.info(
                                        f"Completed {dataset_name}/{codec_name}/{compression_level}/trial{trial}"
                                    )
                                
                            except Exception as e:
                                self.logger.error(
                                    f"Failed {dataset_name}/{codec_name}/{compression_level}/trial{trial}: {e}"
                                )
                            
                            pbar.update(1)
        
        # Convert to DataFrame
        df_results = pd.DataFrame(self.results)
        
        # Save results
        self._save_results(df_results)
        
        self.logger.info(f"Benchmark completed. {len(self.results)} successful tests.")
        
        return df_results
    
    def _run_single_benchmark(
        self, 
        dataset_name: str, 
        codec_name: str, 
        compression_level: str,
        trial: int
    ) -> Optional[Dict[str, Any]]:
        """
        Run a single benchmark test.
        
        Args:
            dataset_name: Name of the dataset
            codec_name: Name of the codec
            compression_level: Compression level
            trial: Trial number
            
        Returns:
            Dictionary with test results or None if failed
        """
        try:
            # Load dataset
            point_cloud = self.dataset_manager.load_point_cloud(dataset_name)
            
            # Get codec
            codec = get_codec(codec_name)
            
            # Get compression settings
            codec_config = self.config.get('codecs', {}).get(codec_name, {})
            settings = codec_config.get('settings', {}).get(compression_level, {})
            
            # Create output paths
            compressed_dir = self.output_dir / "compressed" / dataset_name / codec_name
            compressed_dir.mkdir(parents=True, exist_ok=True)
            
            compressed_file = compressed_dir / f"{compression_level}_trial{trial}.compressed"
            reconstructed_file = compressed_dir / f"{compression_level}_trial{trial}_reconstructed.ply"
            
            # Get original file size
            dataset_info = self.dataset_manager.get_dataset_info(dataset_name)
            original_file = self.dataset_manager.raw_data_path / dataset_info["filename"]
            original_size = os.path.getsize(original_file)
            
            # Compress
            compressed_size, encoding_time = codec.compress(
                point_cloud, str(compressed_file), settings
            )
            
            # Decompress
            reconstructed_pc, decoding_time = codec.decompress(
                str(compressed_file), str(reconstructed_file) if self.config.get('save_intermediate') else None
            )
            
            # Calculate metrics
            metrics = self.metrics_calculator.calculate_all_metrics(
                point_cloud, reconstructed_pc, original_size, compressed_size,
                encoding_time, decoding_time
            )
            
            # Prepare result
            result = {
                'dataset': dataset_name,
                'codec': codec_name,
                'compression_level': compression_level,
                'trial': trial,
                'timestamp': time.time(),
                **metrics
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Benchmark failed for {dataset_name}/{codec_name}/{compression_level}/trial{trial}: {e}")
            return None
    
    def _save_results(self, df_results: pd.DataFrame):
        """Save benchmark results to files."""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        # Save as CSV
        csv_file = self.output_dir / "metrics" / f"benchmark_results_{timestamp}.csv"
        csv_file.parent.mkdir(parents=True, exist_ok=True)
        df_results.to_csv(csv_file, index=False)
        
        # Save as JSON
        json_file = self.output_dir / "metrics" / f"benchmark_results_{timestamp}.json"
        df_results.to_json(json_file, orient='records', indent=2)
        
        # Save summary statistics
        summary = self._generate_summary(df_results)
        summary_file = self.output_dir / "metrics" / f"benchmark_summary_{timestamp}.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        self.logger.info(f"Results saved to {csv_file}, {json_file}, {summary_file}")
    
    def _generate_summary(self, df_results: pd.DataFrame) -> Dict[str, Any]:
        """Generate summary statistics from results."""
        if df_results.empty:
            return {"error": "No results to summarize"}
        
        # Group by codec and compression level
        grouped = df_results.groupby(['codec', 'compression_level'])
        
        summary = {
            "total_tests": len(df_results),
            "datasets_tested": df_results['dataset'].unique().tolist(),
            "codecs_tested": df_results['codec'].unique().tolist(),
            "compression_levels_tested": df_results['compression_level'].unique().tolist(),
            "avg_metrics_by_codec_level": {}
        }
        
        # Calculate averages for each codec/level combination
        for (codec, level), group in grouped:
            key = f"{codec}_{level}"
            summary["avg_metrics_by_codec_level"][key] = {
                "compression_ratio": group['compression_ratio'].mean(),
                "bits_per_point": group['bits_per_point'].mean(),
                "psnr": group['psnr'].mean(),
                "encoding_time": group['encoding_time'].mean(),
                "decoding_time": group['decoding_time'].mean(),
                "chamfer_distance": group['chamfer_distance'].mean(),
                "test_count": len(group)
            }
        
        # Find best performers
        summary["best_compression"] = df_results.loc[df_results['compression_ratio'].idxmax()]['codec']
        summary["best_quality"] = df_results.loc[df_results['psnr'].idxmax()]['codec']
        summary["fastest_encoding"] = df_results.loc[df_results['encoding_time'].idxmin()]['codec']
        
        return summary
    
    def load_results(self, results_file: str) -> pd.DataFrame:
        """Load previously saved benchmark results."""
        if results_file.endswith('.csv'):
            return pd.read_csv(results_file)
        elif results_file.endswith('.json'):
            return pd.read_json(results_file)
        else:
            raise ValueError("Results file must be CSV or JSON format")
    
    def compare_codecs(self, df_results: pd.DataFrame, metric: str = 'compression_ratio') -> pd.DataFrame:
        """Compare codec performance on a specific metric."""
        return df_results.groupby(['codec', 'compression_level'])[metric].agg(['mean', 'std', 'count']).round(4)