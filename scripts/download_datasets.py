#!/usr/bin/env python3
"""
Script to download and setup test datasets.
"""

import argparse
import sys
from pathlib import Path

# Add src to Python path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from datasets import DatasetManager


def main():
    parser = argparse.ArgumentParser(description="Download point cloud datasets")
    parser.add_argument('--datasets', '-d', nargs='+', 
                       help='Specific datasets to download (default: all available)')
    parser.add_argument('--sample', '-s', action='store_true',
                       help='Download sample datasets only (bunny)')
    parser.add_argument('--data-root', type=str, default='data',
                       help='Root directory for datasets')
    parser.add_argument('--list', '-l', action='store_true',
                       help='List available datasets')
    parser.add_argument('--info', type=str,
                       help='Show information about a specific dataset')
    parser.add_argument('--force', '-f', action='store_true',
                       help='Force re-download of existing datasets')
    
    args = parser.parse_args()
    
    try:
        # Initialize dataset manager
        dataset_manager = DatasetManager(data_root=args.data_root)
        
        # List available datasets
        if args.list:
            print("Available datasets:")
            for name in dataset_manager.list_available_datasets():
                info = dataset_manager.get_dataset_info(name)
                print(f"  {name}: {info['description']}")
            return
        
        # Show dataset info
        if args.info:
            info = dataset_manager.get_dataset_info(args.info)
            print(f"Dataset: {args.info}")
            for key, value in info.items():
                print(f"  {key}: {value}")
            
            # Try to load and show stats
            try:
                stats = dataset_manager.get_dataset_stats(args.info)
                print("\\nDataset statistics:")
                for key, value in stats.items():
                    print(f"  {key}: {value}")
            except Exception as e:
                print(f"  Could not load dataset stats: {e}")
            return
        
        # Determine which datasets to download
        if args.sample:
            datasets_to_download = ['stanford_bunny']
        elif args.datasets:
            datasets_to_download = args.datasets
        else:
            datasets_to_download = dataset_manager.list_available_datasets()
        
        # Download datasets
        print(f"Downloading {len(datasets_to_download)} dataset(s)...")
        for dataset_name in datasets_to_download:
            try:
                print(f"\\nDownloading {dataset_name}...")
                path = dataset_manager.download_dataset(dataset_name, force_download=args.force)
                print(f"  Saved to: {path}")
                
                # Show dataset stats
                stats = dataset_manager.get_dataset_stats(dataset_name)
                print(f"  Points: {stats['num_points']:,}")
                print(f"  Has colors: {stats['has_colors']}")
                print(f"  Has normals: {stats['has_normals']}")
                
            except Exception as e:
                print(f"  Failed to download {dataset_name}: {e}")
        
        print("\\nDataset download completed!")
        
    except KeyboardInterrupt:
        print("\\nDownload interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\\nError downloading datasets: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()