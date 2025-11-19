"""
Visualization tools for point cloud codec comparison results.
"""

import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import open3d as o3d


class BenchmarkVisualizer:
    """Generates charts and visualizations for benchmark results."""
    
    def __init__(self, output_dir: str = "results/visualizations"):
        """
        Initialize visualizer.
        
        Args:
            output_dir: Directory to save visualizations
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Set style
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
    
    def plot_compression_efficiency(
        self, 
        df: pd.DataFrame, 
        save_path: Optional[str] = None
    ) -> go.Figure:
        """
        Create compression efficiency comparison chart.
        
        Args:
            df: DataFrame with benchmark results
            save_path: Optional path to save the chart
            
        Returns:
            Plotly figure
        """
        # Group by codec and compression level
        grouped = df.groupby(['codec', 'compression_level']).agg({
            'compression_ratio': ['mean', 'std'],
            'bits_per_point': ['mean', 'std']
        }).round(3)
        
        # Create subplots
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=['Compression Ratio', 'Bits Per Point'],
            specs=[[{'secondary_y': False}, {'secondary_y': False}]]
        )
        
        # Plot compression ratio
        for codec in df['codec'].unique():
            codec_data = grouped.loc[codec]
            levels = codec_data.index.tolist()
            ratios = codec_data['compression_ratio']['mean'].tolist()
            errors = codec_data['compression_ratio']['std'].tolist()
            
            fig.add_trace(
                go.Bar(
                    name=codec,
                    x=levels,
                    y=ratios,
                    error_y=dict(type='data', array=errors),
                    showlegend=True
                ),
                row=1, col=1
            )
        
        # Plot bits per point
        for codec in df['codec'].unique():
            codec_data = grouped.loc[codec]
            levels = codec_data.index.tolist()
            bpp = codec_data['bits_per_point']['mean'].tolist()
            errors = codec_data['bits_per_point']['std'].tolist()
            
            fig.add_trace(
                go.Bar(
                    name=codec,
                    x=levels,
                    y=bpp,
                    error_y=dict(type='data', array=errors),
                    showlegend=False
                ),
                row=1, col=2
            )
        
        fig.update_layout(
            title="Compression Efficiency Comparison",
            height=500,
            barmode='group'
        )
        
        fig.update_xaxes(title_text="Compression Level", row=1, col=1)
        fig.update_xaxes(title_text="Compression Level", row=1, col=2)
        fig.update_yaxes(title_text="Compression Ratio", row=1, col=1)
        fig.update_yaxes(title_text="Bits Per Point", row=1, col=2)
        
        if save_path:
            fig.write_html(save_path)
        
        return fig
    
    def plot_quality_metrics(
        self, 
        df: pd.DataFrame, 
        save_path: Optional[str] = None
    ) -> go.Figure:
        """
        Create quality metrics comparison chart.
        
        Args:
            df: DataFrame with benchmark results
            save_path: Optional path to save the chart
            
        Returns:
            Plotly figure
        """
        # Create subplots for different quality metrics
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=['PSNR (dB)', 'Chamfer Distance', 'Hausdorff Distance', 'Point Retention Ratio'],
            specs=[[{'secondary_y': False}, {'secondary_y': False}],
                   [{'secondary_y': False}, {'secondary_y': False}]]
        )
        
        metrics = ['psnr', 'chamfer_distance', 'hausdorff_distance', 'point_retention_ratio']
        positions = [(1, 1), (1, 2), (2, 1), (2, 2)]
        
        for i, (metric, pos) in enumerate(zip(metrics, positions)):
            for codec in df['codec'].unique():
                codec_data = df[df['codec'] == codec]
                
                fig.add_trace(
                    go.Box(
                        y=codec_data[metric],
                        x=codec_data['compression_level'],
                        name=codec,
                        showlegend=(i == 0)  # Only show legend for first subplot
                    ),
                    row=pos[0], col=pos[1]
                )
        
        fig.update_layout(
            title="Quality Metrics Comparison",
            height=800
        )
        
        if save_path:
            fig.write_html(save_path)
        
        return fig
    
    def plot_processing_time(
        self, 
        df: pd.DataFrame, 
        save_path: Optional[str] = None
    ) -> go.Figure:
        """
        Create processing time comparison chart.
        
        Args:
            df: DataFrame with benchmark results
            save_path: Optional path to save the chart
            
        Returns:
            Plotly figure
        """
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=['Encoding Time', 'Decoding Time']
        )
        
        # Encoding time
        for codec in df['codec'].unique():
            codec_data = df[df['codec'] == codec]
            
            fig.add_trace(
                go.Box(
                    y=codec_data['encoding_time'],
                    x=codec_data['compression_level'],
                    name=f"{codec} (encode)",
                    showlegend=True
                ),
                row=1, col=1
            )
        
        # Decoding time
        for codec in df['codec'].unique():
            codec_data = df[df['codec'] == codec]
            
            fig.add_trace(
                go.Box(
                    y=codec_data['decoding_time'],
                    x=codec_data['compression_level'],
                    name=f"{codec} (decode)",
                    showlegend=False
                ),
                row=1, col=2
            )
        
        fig.update_layout(
            title="Processing Time Comparison",
            height=500
        )
        
        fig.update_yaxes(title_text="Time (seconds)", row=1, col=1)
        fig.update_yaxes(title_text="Time (seconds)", row=1, col=2)
        
        if save_path:
            fig.write_html(save_path)
        
        return fig
    
    def plot_rate_distortion_curves(
        self, 
        df: pd.DataFrame, 
        save_path: Optional[str] = None
    ) -> go.Figure:
        """
        Create rate-distortion curves.
        
        Args:
            df: DataFrame with benchmark results
            save_path: Optional path to save the chart
            
        Returns:
            Plotly figure
        """
        fig = go.Figure()
        
        for codec in df['codec'].unique():
            codec_data = df[df['codec'] == codec]
            
            # Group by dataset to create curves
            for dataset in codec_data['dataset'].unique():
                dataset_codec = codec_data[codec_data['dataset'] == dataset]
                
                fig.add_trace(
                    go.Scatter(
                        x=dataset_codec['bits_per_point'],
                        y=dataset_codec['psnr'],
                        mode='lines+markers',
                        name=f"{codec} ({dataset})",
                        text=dataset_codec['compression_level'],
                        hovertemplate="<b>%{fullData.name}</b><br>" +
                                     "Bits per point: %{x:.2f}<br>" +
                                     "PSNR: %{y:.2f} dB<br>" +
                                     "Level: %{text}<extra></extra>"
                    )
                )
        
        fig.update_layout(
            title="Rate-Distortion Curves",
            xaxis_title="Bits Per Point",
            yaxis_title="PSNR (dB)",
            hovermode='closest'
        )
        
        if save_path:
            fig.write_html(save_path)
        
        return fig
    
    def create_comparison_heatmap(
        self, 
        df: pd.DataFrame, 
        metric: str = 'compression_ratio',
        save_path: Optional[str] = None
    ) -> plt.Figure:
        """
        Create a heatmap comparing codecs across datasets.
        
        Args:
            df: DataFrame with benchmark results
            metric: Metric to visualize
            save_path: Optional path to save the chart
            
        Returns:
            Matplotlib figure
        """
        # Pivot data for heatmap
        pivot_data = df.pivot_table(
            values=metric,
            index='dataset',
            columns=['codec', 'compression_level'],
            aggfunc='mean'
        )
        
        # Create figure
        fig, ax = plt.subplots(figsize=(15, 8))
        
        # Create heatmap
        sns.heatmap(
            pivot_data,
            annot=True,
            fmt='.2f',
            cmap='RdYlBu_r',
            ax=ax,
            cbar_kws={'label': metric}
        )
        
        ax.set_title(f'{metric.replace("_", " ").title()} Comparison Across Datasets')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        
        return fig
    
    def visualize_point_cloud_comparison(
        self,
        original_path: str,
        compressed_paths: Dict[str, str],
        save_dir: Optional[str] = None
    ):
        """
        Create visual comparison of original vs compressed point clouds.
        
        Args:
            original_path: Path to original point cloud
            compressed_paths: Dict mapping codec names to compressed file paths
            save_dir: Directory to save visualizations
        """
        if save_dir:
            save_dir = Path(save_dir)
            save_dir.mkdir(parents=True, exist_ok=True)
        
        # Load original point cloud
        original_pc = o3d.io.read_point_cloud(original_path)
        
        # Create visualization for each codec
        for codec_name, compressed_path in compressed_paths.items():
            try:
                # Load compressed point cloud
                compressed_pc = o3d.io.read_point_cloud(compressed_path)
                
                # Create side-by-side visualization
                vis = o3d.visualization.Visualizer()
                vis.create_window(
                    window_name=f"Original vs {codec_name}",
                    width=1200,
                    height=600,
                    left=50,
                    top=50
                )
                
                # Add original point cloud (left side)
                original_copy = original_pc.copy()
                original_copy.translate([-1, 0, 0])
                if not original_copy.has_colors():
                    original_copy.paint_uniform_color([0.7, 0.7, 0.7])
                vis.add_geometry(original_copy)
                
                # Add compressed point cloud (right side)
                compressed_copy = compressed_pc.copy()
                compressed_copy.translate([1, 0, 0])
                if not compressed_copy.has_colors():
                    compressed_copy.paint_uniform_color([0.2, 0.6, 0.8])
                vis.add_geometry(compressed_copy)
                
                # Set view
                vis.get_view_control().set_front([0, 0, 1])
                vis.get_view_control().set_up([0, 1, 0])
                vis.get_view_control().set_zoom(0.8)
                
                # Capture screenshot if save directory provided
                if save_dir:
                    vis.update_renderer()
                    vis.capture_screen_image(str(save_dir / f"comparison_{codec_name}.png"))
                
                vis.run()
                vis.destroy_window()
                
            except Exception as e:
                print(f"Failed to visualize {codec_name}: {e}")
    
    def generate_comprehensive_report(
        self, 
        df: pd.DataFrame, 
        save_path: Optional[str] = None
    ) -> str:
        """
        Generate a comprehensive HTML report with all visualizations.
        
        Args:
            df: DataFrame with benchmark results
            save_path: Optional path to save the report
            
        Returns:
            HTML content of the report
        """
        # Generate all charts
        compression_fig = self.plot_compression_efficiency(df)
        quality_fig = self.plot_quality_metrics(df)
        timing_fig = self.plot_processing_time(df)
        rd_fig = self.plot_rate_distortion_curves(df)
        
        # Create HTML report
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Point Cloud Codec Comparison Report</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 40px;
                    line-height: 1.6;
                }}
                h1, h2 {{
                    color: #333;
                    border-bottom: 2px solid #333;
                    padding-bottom: 10px;
                }}
                .chart-container {{
                    margin: 30px 0;
                    text-align: center;
                }}
                table {{
                    border-collapse: collapse;
                    width: 100%;
                    margin: 20px 0;
                }}
                th, td {{
                    border: 1px solid #ddd;
                    padding: 8px;
                    text-align: left;
                }}
                th {{
                    background-color: #f2f2f2;
                }}
            </style>
            <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        </head>
        <body>
            <h1>Point Cloud Codec Comparison Report</h1>
            
            <h2>Summary Statistics</h2>
            <p><strong>Total Tests:</strong> {len(df)}</p>
            <p><strong>Datasets Tested:</strong> {', '.join(df['dataset'].unique())}</p>
            <p><strong>Codecs Tested:</strong> {', '.join(df['codec'].unique())}</p>
            <p><strong>Compression Levels:</strong> {', '.join(df['compression_level'].unique())}</p>
            
            <h2>Compression Efficiency</h2>
            <div class="chart-container">
                {compression_fig.to_html(include_plotlyjs=False, div_id="compression-chart")}
            </div>
            
            <h2>Quality Metrics</h2>
            <div class="chart-container">
                {quality_fig.to_html(include_plotlyjs=False, div_id="quality-chart")}
            </div>
            
            <h2>Processing Time</h2>
            <div class="chart-container">
                {timing_fig.to_html(include_plotlyjs=False, div_id="timing-chart")}
            </div>
            
            <h2>Rate-Distortion Analysis</h2>
            <div class="chart-container">
                {rd_fig.to_html(include_plotlyjs=False, div_id="rd-chart")}
            </div>
            
            <h2>Detailed Results</h2>
            {df.describe().to_html(classes='table')}
            
        </body>
        </html>
        """
        
        if save_path:
            with open(save_path, 'w') as f:
                f.write(html_content)
        
        return html_content