"""
Main Experiment Runner
Executes experiments and collects results
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

from src.three_layer_robot import RobotConfig, RobotSimulation
from scenarios import ScenarioLibrary


class ExperimentRunner:
    """Runs experiments and collects results"""
    
    def __init__(self, results_dir: str = None):
        """Initialize experiment runner"""
        if results_dir is None:
            results_dir = os.path.join(os.path.dirname(__file__), '..', 'results')
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(exist_ok=True)
        self.experiments = []
    
    def run_scenario(self, scenario_name: str, 
                    num_runs: int = 1,
                    robot_config: Optional[RobotConfig] = None,
                    verbose: bool = True) -> Dict:
        """
        Run a scenario multiple times
        
        Args:
            scenario_name: Name of scenario to run
            num_runs: Number of times to run the scenario
            robot_config: Robot configuration (None = use defaults)
            verbose: Print progress
        
        Returns:
            Results dictionary
        """
        if robot_config is None:
            robot_config = RobotConfig()
        
        scenario = ScenarioLibrary.get_scenario(scenario_name)
        results = {
            'scenario': scenario_name,
            'timestamp': datetime.now().isoformat(),
            'num_runs': num_runs,
            'runs': []
        }
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"Running: {scenario_name}")
            print(f"Description: {scenario['description']}")
            print(f"Number of runs: {num_runs}")
            print(f"{'='*60}")
        
        for run_idx in range(num_runs):
            if verbose:
                print(f"\nRun {run_idx + 1}/{num_runs}...", end='', flush=True)
            
            # Create simulation
            sim = RobotSimulation(robot_config)
            sim.setup_scenario(scenario)
            
            # Run simulation
            run_results = sim.run(max_steps=scenario['max_steps'])
            
            # Store results
            results['runs'].append({
                'run_id': run_idx,
                'success': run_results['success'],
                'metrics': run_results['metrics'],
                'num_steps': run_results['metrics']['steps_taken'],
                'completion_time': run_results['metrics']['completion_time']
            })
            
            if verbose:
                success_str = "✓ SUCCESS" if run_results['success'] else "✗ FAILED"
                print(f" {success_str} (time: {run_results['metrics']['completion_time']:.2f}s)")
        
        # Compute aggregate statistics
        results['statistics'] = self._compute_statistics(results['runs'])
        
        if verbose:
            print(f"\n{'-'*60}")
            print("Aggregate Statistics:")
            for key, value in results['statistics'].items():
                if isinstance(value, float):
                    print(f"  {key}: {value:.3f}")
                else:
                    print(f"  {key}: {value}")
        
        self.experiments.append(results)
        return results
    
    def run_all_scenarios(self, num_runs: int = 1,
                         robot_config: Optional[RobotConfig] = None,
                         verbose: bool = True) -> List[Dict]:
        """
        Run all scenarios
        
        Args:
            num_runs: Number of times to run each scenario
            robot_config: Robot configuration
            verbose: Print progress
        
        Returns:
            List of results for each scenario
        """
        all_results = []
        
        for scenario_name in ScenarioLibrary.list_scenarios():
            results = self.run_scenario(scenario_name, num_runs, robot_config, verbose)
            all_results.append(results)
        
        return all_results
    
    def _compute_statistics(self, runs: List[Dict]) -> Dict:
        """Compute aggregate statistics from multiple runs"""
        if not runs:
            return {}
        
        success_count = sum(1 for r in runs if r['success'])
        success_rate = success_count / len(runs)
        
        completion_times = [r['completion_time'] for r in runs if r['success']]
        path_lengths = [r['metrics']['path_length'] for r in runs if r['success']]
        optimality_ratios = [r['metrics']['optimality_ratio'] for r in runs if r['success']]
        avg_dangers = [r['metrics']['average_danger_level'] for r in runs if r['success']]
        
        stats = {
            'success_rate': success_rate,
            'successful_runs': success_count,
            'total_runs': len(runs)
        }
        
        if completion_times:
            stats['avg_completion_time'] = np.mean(completion_times)
            stats['min_completion_time'] = np.min(completion_times)
            stats['max_completion_time'] = np.max(completion_times)
            stats['std_completion_time'] = np.std(completion_times)
        
        if path_lengths:
            stats['avg_path_length'] = np.mean(path_lengths)
            stats['min_path_length'] = np.min(path_lengths)
            stats['max_path_length'] = np.max(path_lengths)
        
        if optimality_ratios:
            stats['avg_optimality_ratio'] = np.mean(optimality_ratios)
            stats['min_optimality_ratio'] = np.min(optimality_ratios)
            stats['max_optimality_ratio'] = np.max(optimality_ratios)
        
        if avg_dangers:
            stats['avg_danger_level'] = np.mean(avg_dangers)
            stats['max_danger_level'] = np.max(avg_dangers)
        
        return stats
    
    def save_results(self, filename: Optional[str] = None):
        """Save results to JSON file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"experiment_results_{timestamp}.json"
        
        filepath = self.results_dir / filename
        
        # Convert numpy types to Python types for JSON serialization
        def convert_types(obj):
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, (np.integer, np.floating)):
                return float(obj)
            elif isinstance(obj, dict):
                return {k: convert_types(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_types(item) for item in obj]
            return obj
        
        data = convert_types(self.experiments)
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"\nResults saved to: {filepath}")
        return filepath
    
    def print_summary(self):
        """Print summary of all experiments"""
        print(f"\n{'='*60}")
        print("EXPERIMENT SUMMARY")
        print(f"{'='*60}")
        
        for exp in self.experiments:
            print(f"\n{exp['scenario'].upper()}")
            print(f"  Runs: {exp['num_runs']}")
            stats = exp['statistics']
            print(f"  Success rate: {stats.get('success_rate', 0):.1%}")
            print(f"  Avg completion time: {stats.get('avg_completion_time', 0):.2f}s")
            print(f"  Avg path length: {stats.get('avg_path_length', 0):.2f}m")
            print(f"  Avg optimality ratio: {stats.get('avg_optimality_ratio', 0):.2f}")
            print(f"  Avg danger level: {stats.get('avg_danger_level', 0):.2f}")


def main():
    """Main experiment execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Run UFL robot experiments')
    parser.add_argument('--scenario', type=str, default='all',
                       help='Scenario to run (or "all")')
    parser.add_argument('--runs', type=int, default=1,
                       help='Number of runs per scenario')
    parser.add_argument('--save', action='store_true',
                       help='Save results to file')
    parser.add_argument('--verbose', action='store_true', default=True,
                       help='Print progress')
    
    args = parser.parse_args()
    
    # Create runner
    runner = ExperimentRunner()
    
    # Run experiments
    if args.scenario == 'all':
        runner.run_all_scenarios(num_runs=args.runs, verbose=args.verbose)
    else:
        runner.run_scenario(args.scenario, num_runs=args.runs, verbose=args.verbose)
    
    # Print summary
    runner.print_summary()
    
    # Save results
    if args.save:
        runner.save_results()


if __name__ == '__main__':
    main()
