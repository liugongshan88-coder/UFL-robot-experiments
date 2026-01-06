"""
Visualization of Experiment Results
Generates plots and charts for analysis
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pathlib import Path
from typing import Dict, List


class ResultsVisualizer:
    """Visualizes experiment results"""
    
    def __init__(self, results_file: str):
        """Load results from JSON file"""
        with open(results_file, 'r') as f:
            self.results = json.load(f)
    
    def plot_success_rates(self, save_path: str = None):
        """Plot success rates for all scenarios"""
        scenarios = [r['scenario'] for r in self.results]
        success_rates = [r['statistics']['success_rate'] * 100 for r in self.results]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        colors = ['#2ecc71' if sr >= 95 else '#f39c12' if sr >= 80 else '#e74c3c' 
                  for sr in success_rates]
        
        bars = ax.bar(scenarios, success_rates, color=colors, edgecolor='black', linewidth=1.5)
        
        # Add value labels on bars
        for bar, rate in zip(bars, success_rates):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{rate:.0f}%',
                   ha='center', va='bottom', fontsize=12, fontweight='bold')
        
        ax.set_ylabel('Success Rate (%)', fontsize=12, fontweight='bold')
        ax.set_xlabel('Scenario', fontsize=12, fontweight='bold')
        ax.set_title('Success Rates by Scenario', fontsize=14, fontweight='bold')
        ax.set_ylim([0, 110])
        ax.axhline(y=85, color='r', linestyle='--', alpha=0.5, label='Target (85%)')
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        return fig
    
    def plot_completion_times(self, save_path: str = None):
        """Plot completion times for all scenarios"""
        scenarios = [r['scenario'] for r in self.results]
        avg_times = [r['statistics'].get('avg_completion_time', 0) for r in self.results]
        min_times = [r['statistics'].get('min_completion_time', 0) for r in self.results]
        max_times = [r['statistics'].get('max_completion_time', 0) for r in self.results]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        x = np.arange(len(scenarios))
        width = 0.35
        
        # Plot average with error bars
        errors = [
            [avg - min_t for avg, min_t in zip(avg_times, min_times)],
            [max_t - avg for max_t, avg in zip(max_times, avg_times)]
        ]
        
        bars = ax.bar(x, avg_times, width, label='Average', 
                      yerr=errors, capsize=5, color='#3498db', edgecolor='black')
        
        ax.set_ylabel('Completion Time (s)', fontsize=12, fontweight='bold')
        ax.set_xlabel('Scenario', fontsize=12, fontweight='bold')
        ax.set_title('Completion Times by Scenario', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(scenarios, rotation=45, ha='right')
        ax.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        return fig
    
    def plot_path_quality(self, save_path: str = None):
        """Plot path optimality ratios"""
        scenarios = [r['scenario'] for r in self.results]
        opt_ratios = [r['statistics'].get('avg_optimality_ratio', 0) for r in self.results]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        colors = ['#2ecc71' if ratio <= 1.5 else '#f39c12' if ratio <= 2.0 else '#e74c3c' 
                  for ratio in opt_ratios]
        
        bars = ax.bar(scenarios, opt_ratios, color=colors, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for bar, ratio in zip(bars, opt_ratios):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{ratio:.2f}',
                   ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        ax.axhline(y=1.0, color='g', linestyle='--', alpha=0.5, label='Optimal (1.0)')
        ax.axhline(y=1.5, color='orange', linestyle='--', alpha=0.5, label='Good (1.5)')
        ax.axhline(y=2.0, color='r', linestyle='--', alpha=0.5, label='Acceptable (2.0)')
        
        ax.set_ylabel('Optimality Ratio', fontsize=12, fontweight='bold')
        ax.set_xlabel('Scenario', fontsize=12, fontweight='bold')
        ax.set_title('Path Quality (Optimality Ratio)', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        return fig
    
    def plot_safety_levels(self, save_path: str = None):
        """Plot average danger levels"""
        scenarios = [r['scenario'] for r in self.results]
        danger_levels = [r['statistics'].get('avg_danger_level', 0) for r in self.results]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        colors = ['#2ecc71' if d <= 0.1 else '#f39c12' if d <= 0.15 else '#e74c3c' 
                  for d in danger_levels]
        
        bars = ax.bar(scenarios, danger_levels, color=colors, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for bar, danger in zip(bars, danger_levels):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{danger:.3f}',
                   ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        ax.axhline(y=0.1, color='g', linestyle='--', alpha=0.5, label='Safe (0.1)')
        ax.axhline(y=0.15, color='orange', linestyle='--', alpha=0.5, label='Caution (0.15)')
        
        ax.set_ylabel('Average Danger Level', fontsize=12, fontweight='bold')
        ax.set_xlabel('Scenario', fontsize=12, fontweight='bold')
        ax.set_title('Safety Levels by Scenario', fontsize=14, fontweight='bold')
        ax.set_ylim([0, 0.25])
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        return fig
    
    def plot_comprehensive_comparison(self, save_path: str = None):
        """Plot comprehensive comparison of all metrics"""
        scenarios = [r['scenario'] for r in self.results]
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # Success rates
        success_rates = [r['statistics']['success_rate'] * 100 for r in self.results]
        axes[0, 0].bar(scenarios, success_rates, color='#3498db', edgecolor='black')
        axes[0, 0].set_ylabel('Success Rate (%)')
        axes[0, 0].set_title('Success Rates')
        axes[0, 0].set_ylim([0, 110])
        axes[0, 0].axhline(y=85, color='r', linestyle='--', alpha=0.5)
        axes[0, 0].grid(axis='y', alpha=0.3)
        
        # Completion times
        avg_times = [r['statistics'].get('avg_completion_time', 0) for r in self.results]
        axes[0, 1].bar(scenarios, avg_times, color='#2ecc71', edgecolor='black')
        axes[0, 1].set_ylabel('Time (s)')
        axes[0, 1].set_title('Average Completion Times')
        axes[0, 1].grid(axis='y', alpha=0.3)
        
        # Path quality
        opt_ratios = [r['statistics'].get('avg_optimality_ratio', 0) for r in self.results]
        axes[1, 0].bar(scenarios, opt_ratios, color='#f39c12', edgecolor='black')
        axes[1, 0].set_ylabel('Optimality Ratio')
        axes[1, 0].set_title('Path Quality')
        axes[1, 0].axhline(y=1.5, color='r', linestyle='--', alpha=0.5)
        axes[1, 0].grid(axis='y', alpha=0.3)
        
        # Safety levels
        danger_levels = [r['statistics'].get('avg_danger_level', 0) for r in self.results]
        axes[1, 1].bar(scenarios, danger_levels, color='#e74c3c', edgecolor='black')
        axes[1, 1].set_ylabel('Danger Level')
        axes[1, 1].set_title('Safety Levels')
        axes[1, 1].set_ylim([0, 0.25])
        axes[1, 1].grid(axis='y', alpha=0.3)
        
        # Rotate labels
        for ax in axes.flat:
            ax.set_xticklabels(scenarios, rotation=45, ha='right')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        return fig
    
    def generate_all_plots(self, output_dir: str = '.'):
        """Generate all plots"""
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        
        print("Generating plots...")
        
        self.plot_success_rates(output_dir / 'success_rates.png')
        print("✓ Success rates plot saved")
        
        self.plot_completion_times(output_dir / 'completion_times.png')
        print("✓ Completion times plot saved")
        
        self.plot_path_quality(output_dir / 'path_quality.png')
        print("✓ Path quality plot saved")
        
        self.plot_safety_levels(output_dir / 'safety_levels.png')
        print("✓ Safety levels plot saved")
        
        self.plot_comprehensive_comparison(output_dir / 'comprehensive_comparison.png')
        print("✓ Comprehensive comparison plot saved")
        
        print(f"\nAll plots saved to: {output_dir}")


def main():
    """Main visualization"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Visualize experiment results')
    parser.add_argument('--results', type=str, required=True,
                       help='Path to results JSON file')
    parser.add_argument('--output', type=str, default='.',
                       help='Output directory for plots')
    
    args = parser.parse_args()
    
    visualizer = ResultsVisualizer(args.results)
    visualizer.generate_all_plots(args.output)


if __name__ == '__main__':
    main()
