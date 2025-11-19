#!/usr/bin/env python3
"""
Script to generate visualization reports from benchmark results.
"""

import argparse
import sys
import pandas as pd
from pathlib import Path

# Add src to Python path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from visualization import BenchmarkVisualizer


def main():
    parser = argparse.ArgumentParser(description="Generate visualization reports")
    parser.add_argument('--results', '-r', type=str, required=True,
                       help='Path to benchmark results file (CSV or JSON)')
    parser.add_argument('--output', '-o', type=str, default='results/visualizations',
                       help='Output directory for visualizations')
    parser.add_argument('--format', '-f', choices=['html', 'png', 'both'], default='both',
                       help='Output format for charts')
    parser.add_argument('--report', action='store_true',
                       help='Generate comprehensive HTML report')
    parser.add_argument('--metric', '-m', type=str, default='compression_ratio',
                       help='Metric for heatmap visualization')
    
    args = parser.parse_args()
    
    try:
        # Load results
        print(f"Loading results from {args.results}...")
        if args.results.endswith('.csv'):
            df = pd.read_csv(args.results)
        elif args.results.endswith('.json'):
            df = pd.read_json(args.results)
        else:
            raise ValueError("Results file must be CSV or JSON format")
        
        print(f"Loaded {len(df)} benchmark results")
        
        # Initialize visualizer
        visualizer = BenchmarkVisualizer(output_dir=args.output)
        
        # Generate visualizations
        print("Generating visualizations...")
        
        if args.format in ['html', 'both']:
            # Interactive HTML charts
            visualizer.plot_compression_efficiency(df, f"{args.output}/compression_efficiency.html")
            visualizer.plot_quality_metrics(df, f"{args.output}/quality_metrics.html")
            visualizer.plot_processing_time(df, f"{args.output}/processing_time.html")
            visualizer.plot_rate_distortion_curves(df, f"{args.output}/rate_distortion.html")
            print("  Interactive charts saved as HTML")
        
        if args.format in ['png', 'both']:
            # Static PNG charts
            visualizer.create_comparison_heatmap(df, args.metric, f"{args.output}/comparison_heatmap.png")
            print("  Heatmap saved as PNG")
        
        # Generate comprehensive report if requested
        if args.report:
            print("Generating comprehensive report...")
            report_path = f"{args.output}/comprehensive_report.html"
            visualizer.generate_comprehensive_report(df, report_path)
            print(f"  Report saved to {report_path}")
        
        print(f"\\nAll visualizations saved to: {args.output}")
        
        # Print summary statistics
        print("\\n=== SUMMARY STATISTICS ===")
        print(f"Datasets tested: {', '.join(df['dataset'].unique())}")
        print(f"Codecs tested: {', '.join(df['codec'].unique())}")
        print(f"Compression levels: {', '.join(df['compression_level'].unique())}")
        
        # Best performers
        print("\\n=== BEST PERFORMERS ===")
        best_compression = df.loc[df['compression_ratio'].idxmax()]
        print(f"Best compression: {best_compression['codec']} ({best_compression['compression_level']}) - {best_compression['compression_ratio']:.2f}x")
        
        best_quality = df.loc[df['psnr'].idxmax()]
        print(f"Best quality: {best_quality['codec']} ({best_quality['compression_level']}) - {best_quality['psnr']:.2f} dB")
        
        fastest_encode = df.loc[df['encoding_time'].idxmin()]
        print(f"Fastest encoding: {fastest_encode['codec']} ({fastest_encode['compression_level']}) - {fastest_encode['encoding_time']:.3f}s")
        
        # Average metrics by codec
        print("\\n=== AVERAGE METRICS BY CODEC ===")
        avg_metrics = df.groupby('codec').agg({
            'compression_ratio': 'mean',
            'psnr': 'mean', 
            'encoding_time': 'mean',
            'bits_per_point': 'mean'
        }).round(3)
        print(avg_metrics)
        
    except FileNotFoundError:
        print(f"Error: Results file not found: {args.results}")
        sys.exit(1)
    except Exception as e:
        print(f"Error generating visualizations: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()