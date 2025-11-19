#!/usr/bin/env python3
"""
Setup script to install codec dependencies and check system requirements.
"""

import subprocess
import sys
import platform
from pathlib import Path


def run_command(cmd, description, check_only=False):
    """Run a command and handle errors."""
    print(f"{'Checking' if check_only else 'Running'}: {description}")
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            print(f"  ✓ Success: {description}")
            if check_only:
                print(f"    {result.stdout.strip()}")
        else:
            print(f"  ✗ Failed: {description}")
            print(f"    Error: {result.stderr.strip()}")
            return False
    except subprocess.TimeoutExpired:
        print(f"  ✗ Timeout: {description}")
        return False
    except Exception as e:
        print(f"  ✗ Exception: {description} - {e}")
        return False
    return True


def check_python_version():
    """Check Python version."""
    version = sys.version_info
    print(f"Python version: {version.major}.{version.minor}.{version.micro}")
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("  ✗ Python 3.8+ required")
        return False
    print("  ✓ Python version OK")
    return True


def check_system_requirements():
    """Check system requirements."""
    print("=== System Requirements ===")
    
    # Check Python
    if not check_python_version():
        return False
    
    # Check platform
    system = platform.system()
    print(f"Operating System: {system}")
    
    # Check required tools
    tools_to_check = [
        ("python3 --version", "Python 3"),
        ("pip --version", "pip"),
        ("git --version", "Git")
    ]
    
    for cmd, description in tools_to_check:
        if not run_command(cmd, description, check_only=True):
            return False
    
    return True


def install_python_packages():
    """Install Python packages."""
    print("\\n=== Installing Python Packages ===")
    
    # Install from requirements.txt
    requirements_file = Path(__file__).parent.parent / "requirements.txt"
    if requirements_file.exists():
        cmd = f"pip install -r {requirements_file}"
        return run_command(cmd, "Installing Python packages from requirements.txt")
    else:
        print("  ✗ requirements.txt not found")
        return False


def install_draco():
    """Install Google Draco codec."""
    print("\\n=== Installing Google Draco ===")
    
    system = platform.system()
    
    if system == "Darwin":  # macOS
        # Check if Homebrew is available
        if run_command("brew --version", "Homebrew", check_only=True):
            return run_command("brew install draco", "Installing Draco via Homebrew")
        else:
            print("  ✗ Homebrew not found. Please install Homebrew first.")
            return False
    
    elif system == "Linux":
        # Try apt-get for Ubuntu/Debian
        if run_command("which apt-get", "apt-get", check_only=True):
            run_command("sudo apt-get update", "Updating package list")
            return run_command("sudo apt-get install -y draco", "Installing Draco via apt-get")
        else:
            print("  ! apt-get not found. Please install Draco manually.")
            print("    Build from source: https://github.com/google/draco")
            return False
    
    else:
        print(f"  ! Unsupported platform: {system}")
        print("    Please install Draco manually: https://github.com/google/draco")
        return False


def check_codec_availability():
    """Check which codecs are available."""
    print("\\n=== Checking Codec Availability ===")
    
    codecs_to_check = [
        ("draco_encoder --help", "Draco encoder"),
        ("draco_decoder --help", "Draco decoder"),
    ]
    
    available_codecs = []
    for cmd, description in codecs_to_check:
        if run_command(cmd, description, check_only=True):
            available_codecs.append(description)
    
    # Always available (Python-based)
    available_codecs.extend(["Open3D codec", "PCL codec (Python implementation)"])
    
    print(f"\\nAvailable codecs: {', '.join(available_codecs)}")
    return len(available_codecs) > 0


def create_sample_config():
    """Create sample configuration files."""
    print("\\n=== Creating Sample Configuration ===")
    
    project_root = Path(__file__).parent.parent
    sample_config = project_root / "config" / "sample_config.yaml"
    
    if sample_config.exists():
        print("  ✓ Sample configuration already exists")
        return True
    
    try:
        sample_content = """
# Sample configuration for quick testing
datasets:
  stanford_bunny:
    filename: "bunny.ply"
    url: "https://graphics.stanford.edu/data/3Dscanrep/bunny.tar.gz"
    source: "stanford"

codecs:
  open3d:
    name: "Open3D PLY"
    settings:
      medium:
        write_ascii: false
        compressed: true

benchmark:
  compression_levels: ["medium"]
  num_trials: 1
  timeout: 120

visualization:
  formats: ["html", "png"]
"""
        
        with open(sample_config, 'w') as f:
            f.write(sample_content.strip())
        
        print("  ✓ Sample configuration created")
        return True
        
    except Exception as e:
        print(f"  ✗ Failed to create sample configuration: {e}")
        return False


def main():
    """Main setup function."""
    print("Point Cloud Codec Benchmark Setup")
    print("=" * 40)
    
    success = True
    
    # Check system requirements
    if not check_system_requirements():
        success = False
    
    # Install Python packages
    if not install_python_packages():
        success = False
    
    # Install Draco (optional but recommended)
    if not install_draco():
        print("  ! Draco installation failed, but you can still use other codecs")
    
    # Check codec availability
    if not check_codec_availability():
        success = False
    
    # Create sample configuration
    if not create_sample_config():
        print("  ! Failed to create sample configuration")
    
    print("\\n" + "=" * 40)
    if success:
        print("✓ Setup completed successfully!")
        print("\\nNext steps:")
        print("1. Download sample datasets: python scripts/download_datasets.py --sample")
        print("2. Run benchmark: python scripts/run_benchmark.py")
        print("3. Generate report: python scripts/generate_report.py --results results/metrics/benchmark_results_*.csv --report")
    else:
        print("✗ Setup completed with errors")
        print("Check the messages above and resolve any issues before running benchmarks.")
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())