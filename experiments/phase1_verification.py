"""
Phase 1 Verification Experiment
Tests relaxed escape conditions + progress monitoring
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
from pathlib import Path
from datetime import datetime
import numpy as np

# Import Phase 1 optimized version
from src.three_layer_robot_phase1 import RobotConfig, RobotSimulation
from experiments.scenarios import ScenarioLibrary


def run_phase1_verification():
    """Run Phase 1 verification experiment"""
    
    print("\n" + "="*70)
    print("PHASE 1 VERIFICATION EXPERIMENT")
    print("Relaxed Escape Conditions (0.05, 1.0s) + Progress Monitoring")
    print("="*70)
    
    scenarios = ['surprise_obstacle', 'narrow_corridor', 'local_minimum_trap', 
                 'moving_maze', 'complex_dynamic']
    
    all_results = {
        'timestamp': datetime.now().isoformat(),
        'phase': 'phase1_optimized',
        'escape_conditions': {
            'speed_threshold': 0.05,
            'time_threshold': 1.0
        },
        'progress_monitor': {
            'expected_speed': 0.3,
            'replan_threshold': 2.5
        },
        'scenarios': {}
    }
    
    for scenario_name in scenarios:
        print(f"\n{scenario_name.upper()}")
        print("-" * 70)
        
        scenario = ScenarioLibrary.get_scenario(scenario_name)
        results = {
            'scenario': scenario_name,
            'num_runs': 5,
            'runs': [],
            'summary': {}
        }
        
        successes = 0
        completion_times = []
        path_lengths = []
        danger_levels = []
        
        for run_idx in range(5):
            print(f"  Run {run_idx + 1}/5...", end='', flush=True)
            
            # Create simulation with Phase 1 optimization
            sim = RobotSimulation()
            sim.setup_scenario(scenario)
            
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
                danger_levels.append(metrics['average_danger_level'])
            
            status = "✓ SUCCESS" if success else "✗ FAILED"
            print(f" {status}")
        
        # Compute summary
        results['summary'] = {
            'success_rate': successes / 5,
            'num_successes': successes,
            'avg_completion_time': np.mean(completion_times) if completion_times else None,
            'avg_path_length': np.mean(path_lengths) if path_lengths else None,
            'avg_danger_level': np.mean(danger_levels) if danger_levels else None
        }
        
        all_results['scenarios'][scenario_name] = results
        
        summary = results['summary']
        print(f"  Success rate: {summary['success_rate']*100:.1f}% ({summary['num_successes']}/5)")
        if summary['avg_completion_time']:
            print(f"  Avg time: {summary['avg_completion_time']:.2f}s")
            print(f"  Avg danger: {summary['avg_danger_level']:.3f}")
    
    # Save results
    output_file = Path(__file__).parent / '..' / 'results' / 'phase1_verification_results.json'
    output_file.parent.mkdir(exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n✓ Results saved to: {output_file}")
    
    # Print comparison with baseline
    print("\n" + "="*70)
    print("COMPARISON WITH BASELINE (Original Parameters)")
    print("="*70)
    
    baseline = {
        'surprise_obstacle': 80.0,
        'narrow_corridor': 100.0,
        'local_minimum_trap': 90.0,
        'moving_maze': 100.0,
        'complex_dynamic': 100.0
    }
    
    total_baseline = 0
    total_phase1 = 0
    
    for scenario_name in scenarios:
        baseline_rate = baseline[scenario_name]
        phase1_rate = all_results['scenarios'][scenario_name]['summary']['success_rate'] * 100
        improvement = phase1_rate - baseline_rate
        
        total_baseline += baseline_rate
        total_phase1 += phase1_rate
        
        arrow = "↑" if improvement > 0 else "↓" if improvement < 0 else "="
        print(f"{scenario_name:20} | Baseline: {baseline_rate:5.1f}% | Phase 1: {phase1_rate:5.1f}% | {arrow} {improvement:+6.1f}%")
    
    avg_baseline = total_baseline / len(scenarios)
    avg_phase1 = total_phase1 / len(scenarios)
    total_improvement = avg_phase1 - avg_baseline
    
    print("-" * 70)
    print(f"{'AVERAGE':20} | Baseline: {avg_baseline:5.1f}% | Phase 1: {avg_phase1:5.1f}% | ↑ {total_improvement:+6.1f}%")
    
    print("\n" + "="*70)
    print("PHASE 1 VERIFICATION COMPLETE")
    print("="*70)
    
    return all_results


if __name__ == '__main__':
    results = run_phase1_verification()
