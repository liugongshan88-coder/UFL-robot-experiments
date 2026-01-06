"""
Experiment A: Escape Condition Sensitivity Testing
Tests how different escape conditions affect success rate
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple

from src.three_layer_robot import RobotConfig, RobotSimulation
from scenarios import ScenarioLibrary


class EscapeConditionTester:
    """Tests different escape conditions"""
    
    def __init__(self):
        self.results = {}
    
    def run_with_conditions(self, scenario_name: str, 
                           speed_threshold: float,
                           time_threshold: float,
                           num_runs: int = 10) -> Dict:
        """Run scenario with specific escape conditions"""
        
        scenario = ScenarioLibrary.get_scenario(scenario_name)
        results = {
            'scenario': scenario_name,
            'speed_threshold': speed_threshold,
            'time_threshold': time_threshold,
            'num_runs': num_runs,
            'runs': [],
            'summary': {}
        }
        
        successes = 0
        completion_times = []
        path_lengths = []
        
        for run_idx in range(num_runs):
            # Create simulation
            sim = RobotSimulation()
            sim.setup_scenario(scenario)
            
            # Modify escape conditions
            sim.robot.instinct_layer.stuck_speed_threshold = speed_threshold
            sim.robot.instinct_layer.stuck_time_threshold = time_threshold
            
            # Run
            sim.run(max_steps=scenario['max_steps'])
            
            metrics = sim.robot.get_performance_metrics()
            success = sim.robot.task_completed
            
            results['runs'].append({
                'run_id': run_idx,
                'success': success,
                'completion_time': metrics['completion_time'],
                'path_length': metrics['path_length'],
                'danger_level': metrics['average_danger_level'],
                'stuck_events': metrics['stuck_events'],
                'override_events': metrics['override_events']
            })
            
            if success:
                successes += 1
                completion_times.append(metrics['completion_time'])
                path_lengths.append(metrics['path_length'])
        
        # Compute summary
        results['summary'] = {
            'success_rate': successes / num_runs,
            'avg_completion_time': np.mean(completion_times) if completion_times else None,
            'avg_path_length': np.mean(path_lengths) if path_lengths else None,
            'num_successes': successes
        }
        
        return results
    
    def run_all_conditions(self, scenarios: List[str], num_runs: int = 10) -> Dict:
        """Run all condition combinations"""
        
        conditions = [
            {'name': 'original', 'speed': 0.01, 'time': 2.0},
            {'name': 'relaxed', 'speed': 0.05, 'time': 1.0},
            {'name': 'aggressive', 'speed': 0.02, 'time': 0.5},
            {'name': 'adaptive', 'speed': 'adaptive', 'time': 'adaptive'},
        ]
        
        all_results = {
            'timestamp': datetime.now().isoformat(),
            'scenarios': scenarios,
            'conditions': conditions,
            'results': {}
        }
        
        for scenario in scenarios:
            print(f"\n{'='*60}")
            print(f"Testing: {scenario}")
            print(f"{'='*60}")
            
            scenario_results = {}
            
            for condition in conditions:
                print(f"\n  Condition: {condition['name']}")
                print(f"    Speed threshold: {condition['speed']}")
                print(f"    Time threshold: {condition['time']}")
                print(f"    Running {num_runs} trials...", end='', flush=True)
                
                if condition['name'] == 'adaptive':
                    # For adaptive, use base values and mark as adaptive
                    result = self.run_with_conditions(
                        scenario, 0.01, 2.0, num_runs
                    )
                    result['adaptive'] = True
                else:
                    result = self.run_with_conditions(
                        scenario, 
                        condition['speed'],
                        condition['time'],
                        num_runs
                    )
                
                scenario_results[condition['name']] = result
                
                summary = result['summary']
                print(f" ✓")
                print(f"    Success rate: {summary['success_rate']*100:.1f}%")
                if summary['avg_completion_time']:
                    print(f"    Avg time: {summary['avg_completion_time']:.2f}s")
            
            all_results['results'][scenario] = scenario_results
        
        return all_results


def run_experiment_a():
    """Run Experiment A"""
    
    print("\n" + "="*60)
    print("EXPERIMENT A: ESCAPE CONDITION SENSITIVITY TESTING")
    print("="*60)
    
    tester = EscapeConditionTester()
    
    # Test on key scenarios
    scenarios = ['surprise_obstacle', 'narrow_corridor', 'local_minimum_trap']
    
    results = tester.run_all_conditions(scenarios, num_runs=10)
    
    # Save results
    output_file = Path(__file__).parent / '..' / 'results' / 'experiment_a_results.json'
    output_file.parent.mkdir(exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n✓ Results saved to: {output_file}")
    
    # Print summary comparison
    print("\n" + "="*60)
    print("SUMMARY COMPARISON")
    print("="*60)
    
    for scenario in scenarios:
        print(f"\n{scenario.upper()}:")
        print("-" * 40)
        
        scenario_results = results['results'][scenario]
        
        for condition_name in ['original', 'relaxed', 'aggressive']:
            if condition_name in scenario_results:
                result = scenario_results[condition_name]
                summary = result['summary']
                print(f"  {condition_name:12} → {summary['success_rate']*100:5.1f}% success", end='')
                if summary['avg_completion_time']:
                    print(f" ({summary['avg_completion_time']:5.2f}s avg)")
                else:
                    print()
    
    return results


if __name__ == '__main__':
    results = run_experiment_a()
