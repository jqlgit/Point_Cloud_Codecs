#!/usr/bin/env python3
"""
Main script to run point cloud codec benchmarks.
"""

import argparse
import sys
import os
from pathlib import Path

# Add src to Python path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from benchmarking import BenchmarkRunner
from visualization import BenchmarkVisualizer


def main():
    parser = argparse.ArgumentParser(description="Run point cloud codec benchmarks")
    parser.add_argument('--config', '-c', type=str, default='config/default_config.yaml',
                       help='Configuration file path')
    parser.add_argument('--datasets', '-d', nargs='+', 
                       help='Datasets to test (default: from config)')
    parser.add_argument('--codecs', nargs='+',
                       help='Codecs to test (default: available codecs)')
    parser.add_argument('--levels', '-l', nargs='+', default=['low', 'medium', 'high'],
                       help='Compression levels to test')
    parser.add_argument('--output', '-o', type=str, default='results',
                       help='Output directory for results')
    parser.add_argument('--visualize', action='store_true',
                       help='Generate visualizations after benchmarking')
    parser.add_argument('--report', action='store_true',
                       help='Generate HTML report')
    
    args = parser.parse_args()
    
    # Check if config file exists
    config_path = args.config if os.path.exists(args.config) else None
    
    try:
        # Initialize benchmark runner
        print("Initializing benchmark runner...")
        runner = BenchmarkRunner(config_path=config_path, output_dir=args.output)
        
        # Run benchmarks
        print("Starting benchmarks...")
        results_df = runner.run_benchmark(
            datasets=args.datasets,
            codecs=args.codecs,
            compression_levels=args.levels
        )
        
        print(f"\\nBenchmark completed! {len(results_df)} tests performed.")
        
        # Print summary
        if not results_df.empty:
            print("\\n=== SUMMARY ===")
            print(f"Best compression ratio: {results_df.loc[results_df['compression_ratio'].idxmax()]['codec']}")
            print(f"Best quality (PSNR): {results_df.loc[results_df['psnr'].idxmax()]['codec']}")
            print(f"Fastest encoding: {results_df.loc[results_df['encoding_time'].idxmin()]['codec']}")
            
            # Show average metrics by codec
            print("\\nAverage metrics by codec:")
            summary = results_df.groupby('codec').agg({
                'compression_ratio': 'mean',
                'psnr': 'mean',
                'encoding_time': 'mean',
                'bits_per_point': 'mean'
            }).round(3)
            print(summary)
        
        # Generate visualizations if requested
        if args.visualize or args.report:
            print("\\nGenerating visualizations...")
            visualizer = BenchmarkVisualizer(output_dir=f"{args.output}/visualizations")
            
            # Generate individual charts
            visualizer.plot_compression_efficiency(results_df, 
                                                 f"{args.output}/visualizations/compression_efficiency.html")
            visualizer.plot_quality_metrics(results_df,
                                           f"{args.output}/visualizations/quality_metrics.html")
            visualizer.plot_processing_time(results_df,
                                          f"{args.output}/visualizations/processing_time.html")
            visualizer.plot_rate_distortion_curves(results_df,
                                                  f"{args.output}/visualizations/rate_distortion.html")
            
            # Generate heatmap
            visualizer.create_comparison_heatmap(results_df, 'compression_ratio',
                                                f"{args.output}/visualizations/compression_heatmap.png")
        
        # Generate comprehensive report if requested
        if args.report:
            print("\\nGenerating comprehensive report...")
            visualizer = BenchmarkVisualizer(output_dir=f"{args.output}/visualizations")
            visualizer.generate_comprehensive_report(results_df,
                                                   f"{args.output}/comprehensive_report.html")
            print(f"Report saved to {args.output}/comprehensive_report.html")
        
        print(f"\\nAll results saved to: {args.output}")
        
    except KeyboardInterrupt:
        print("\\nBenchmark interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\\nError running benchmark: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()