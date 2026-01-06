"""
Failure Case Analysis
Analyzes the 6% failure cases to understand root causes
Focus on: mode switching sensitivity vs stuck detection
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, List

from src.three_layer_robot import RobotConfig, RobotSimulation
from experiments.scenarios import ScenarioLibrary


class FailureAnalyzer:
    """Analyzes failure cases in detail"""
    
    def __init__(self):
        self.failures = []
        self.successes = []
    
    def run_scenario_with_detailed_logging(self, scenario_name: str, 
                                          num_runs: int = 20) -> Dict:
        """Run scenario and log all details for failure analysis"""
        
        scenario = ScenarioLibrary.get_scenario(scenario_name)
        results = {
            'scenario': scenario_name,
            'num_runs': num_runs,
            'failures': [],
            'successes': [],
            'summary': {}
        }
        
        for run_idx in range(num_runs):
            print(f"  Run {run_idx + 1}/{num_runs}...", end='', flush=True)
            
            sim = RobotSimulation()
            sim.setup_scenario(scenario)
            sim.run(max_steps=scenario['max_steps'])
            
            metrics = sim.robot.get_performance_metrics()
            success = sim.robot.task_completed
            
            # Detailed state history for analysis
            detailed_log = {
                'run_id': run_idx,
                'success': success,
                'metrics': metrics,
                'state_history': sim.robot.state_history,
                'control_history': sim.robot.control_history,
                'environment_events': sim.environment.events
            }
            
            if success:
                results['successes'].append(detailed_log)
                print(f" ✓")
            else:
                results['failures'].append(detailed_log)
                print(f" ✗")
        
        # Analyze failures
        results['summary'] = self._analyze_failures(results['failures'], 
                                                     results['successes'])
        
        return results
    
    def _analyze_failures(self, failures: List[Dict], 
                         successes: List[Dict]) -> Dict:
        """Analyze failure patterns"""
        
        analysis = {
            'total_failures': len(failures),
            'total_successes': len(successes),
            'success_rate': len(successes) / (len(failures) + len(successes)),
            'failure_patterns': {},
            'mode_switching_analysis': {},
            'stuck_detection_analysis': {},
            'collision_analysis': {}
        }
        
        if not failures:
            return analysis
        
        # Analyze each failure
        for failure in failures:
            state_hist = failure['state_history']
            
            if not state_hist:
                continue
            
            # Find failure point (where task_completed should have been True)
            final_state = state_hist[-1]
            
            # Categorize failure
            failure_type = self._categorize_failure(state_hist, failure['metrics'])
            
            if failure_type not in analysis['failure_patterns']:
                analysis['failure_patterns'][failure_type] = []
            
            analysis['failure_patterns'][failure_type].append({
                'run_id': failure['run_id'],
                'final_distance': final_state['distance_to_target'],
                'completion_time': failure['metrics']['completion_time'],
                'max_danger': max([s['danger_level'] for s in state_hist]),
                'num_stuck_events': failure['metrics']['stuck_events'],
                'num_mode_switches': self._count_mode_switches(state_hist)
            })
        
        # Analyze mode switching sensitivity
        analysis['mode_switching_analysis'] = self._analyze_mode_switching(failures, successes)
        
        # Analyze stuck detection
        analysis['stuck_detection_analysis'] = self._analyze_stuck_detection(failures, successes)
        
        # Analyze collision patterns
        analysis['collision_analysis'] = self._analyze_collisions(failures)
        
        return analysis
    
    def _categorize_failure(self, state_hist: List[Dict], metrics: Dict) -> str:
        """Categorize failure type"""
        
        final_distance = state_hist[-1]['distance_to_target']
        max_danger = max([s['danger_level'] for s in state_hist])
        num_stuck = metrics['stuck_events']
        
        # Categorization logic
        if final_distance > 2.0:
            return "timeout_far_from_goal"
        elif max_danger > 0.8:
            return "collision_imminent"
        elif num_stuck > 5:
            return "excessive_stuck_events"
        elif self._has_oscillation(state_hist):
            return "oscillation"
        else:
            return "other"
    
    def _has_oscillation(self, state_hist: List[Dict]) -> bool:
        """Check if robot is oscillating"""
        if len(state_hist) < 20:
            return False
        
        # Check if position is oscillating
        positions = np.array([s['position'] for s in state_hist[-20:]])
        distances = np.linalg.norm(np.diff(positions, axis=0), axis=1)
        
        # High variance in distances suggests oscillation
        variance = np.var(distances)
        return variance > 0.5
    
    def _count_mode_switches(self, state_hist: List[Dict]) -> int:
        """Count number of mode switches (escape_mode on/off)"""
        count = 0
        prev_escape = False
        
        for state in state_hist:
            curr_escape = state['escape_mode']
            if curr_escape != prev_escape:
                count += 1
            prev_escape = curr_escape
        
        return count
    
    def _analyze_mode_switching(self, failures: List[Dict], 
                               successes: List[Dict]) -> Dict:
        """Analyze mode switching patterns"""
        
        analysis = {
            'avg_mode_switches_failures': 0,
            'avg_mode_switches_successes': 0,
            'excessive_switching_failures': 0,
            'excessive_switching_successes': 0
        }
        
        if failures:
            mode_switches_fail = [
                self._count_mode_switches(f['state_history']) 
                for f in failures
            ]
            analysis['avg_mode_switches_failures'] = np.mean(mode_switches_fail)
            analysis['excessive_switching_failures'] = sum(1 for m in mode_switches_fail if m > 20)
        
        if successes:
            mode_switches_succ = [
                self._count_mode_switches(s['state_history']) 
                for s in successes
            ]
            analysis['avg_mode_switches_successes'] = np.mean(mode_switches_succ)
            analysis['excessive_switching_successes'] = sum(1 for m in mode_switches_succ if m > 20)
        
        return analysis
    
    def _analyze_stuck_detection(self, failures: List[Dict], 
                                successes: List[Dict]) -> Dict:
        """Analyze stuck detection patterns"""
        
        analysis = {
            'avg_stuck_events_failures': 0,
            'avg_stuck_events_successes': 0,
            'excessive_stuck_failures': 0,
            'excessive_stuck_successes': 0
        }
        
        if failures:
            stuck_events_fail = [f['metrics']['stuck_events'] for f in failures]
            analysis['avg_stuck_events_failures'] = np.mean(stuck_events_fail)
            analysis['excessive_stuck_failures'] = sum(1 for s in stuck_events_fail if s > 10)
        
        if successes:
            stuck_events_succ = [s['metrics']['stuck_events'] for s in successes]
            analysis['avg_stuck_events_successes'] = np.mean(stuck_events_succ)
            analysis['excessive_stuck_successes'] = sum(1 for s in stuck_events_succ if s > 10)
        
        return analysis
    
    def _analyze_collisions(self, failures: List[Dict]) -> Dict:
        """Analyze collision patterns"""
        
        analysis = {
            'collision_failures': 0,
            'near_collision_failures': 0,
            'avg_min_distance': 0
        }
        
        min_distances = []
        
        for failure in failures:
            state_hist = failure['state_history']
            
            # Find minimum danger level (proxy for minimum distance)
            min_danger = min([s['danger_level'] for s in state_hist])
            min_distances.append(min_danger)
            
            if min_danger > 0.8:
                analysis['collision_failures'] += 1
            elif min_danger > 0.5:
                analysis['near_collision_failures'] += 1
        
        if min_distances:
            analysis['avg_min_distance'] = np.mean(min_distances)
        
        return analysis


def run_failure_analysis():
    """Run failure analysis"""
    
    print("\n" + "="*70)
    print("FAILURE CASE ANALYSIS")
    print("Analyzing 6% failure rate to understand root causes")
    print("="*70)
    
    analyzer = FailureAnalyzer()
    
    # Focus on scenarios with failures
    scenarios = ['surprise_obstacle', 'moving_maze', 'complex_dynamic']
    
    all_results = {
        'timestamp': datetime.now().isoformat(),
        'scenarios': {}
    }
    
    for scenario_name in scenarios:
        print(f"\nAnalyzing: {scenario_name}")
        print("-" * 70)
        
        results = analyzer.run_scenario_with_detailed_logging(scenario_name, num_runs=20)
        all_results['scenarios'][scenario_name] = results
        
        summary = results['summary']
        print(f"\nSummary for {scenario_name}:")
        print(f"  Success rate: {summary['success_rate']*100:.1f}%")
        print(f"  Total failures: {summary['total_failures']}")
        
        if summary['failure_patterns']:
            print(f"\n  Failure patterns:")
            for pattern, cases in summary['failure_patterns'].items():
                print(f"    {pattern}: {len(cases)} cases")
        
        if summary['mode_switching_analysis']:
            ms = summary['mode_switching_analysis']
            print(f"\n  Mode switching analysis:")
            print(f"    Avg switches (failures): {ms['avg_mode_switches_failures']:.1f}")
            print(f"    Avg switches (successes): {ms['avg_mode_switches_successes']:.1f}")
            print(f"    Excessive switches (failures): {ms['excessive_switching_failures']}")
            print(f"    Excessive switches (successes): {ms['excessive_switching_successes']}")
        
        if summary['stuck_detection_analysis']:
            sd = summary['stuck_detection_analysis']
            print(f"\n  Stuck detection analysis:")
            print(f"    Avg stuck events (failures): {sd['avg_stuck_events_failures']:.1f}")
            print(f"    Avg stuck events (successes): {sd['avg_stuck_events_successes']:.1f}")
        
        if summary['collision_analysis']:
            ca = summary['collision_analysis']
            print(f"\n  Collision analysis:")
            print(f"    Collision failures: {ca['collision_failures']}")
            print(f"    Near-collision failures: {ca['near_collision_failures']}")
            print(f"    Avg min danger level: {ca['avg_min_distance']:.3f}")
    
    # Save results
    output_file = Path(__file__).parent / '..' / 'results' / 'failure_analysis_results.json'
    output_file.parent.mkdir(exist_ok=True)
    
    # Convert to serializable format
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
    
    with open(output_file, 'w') as f:
        json.dump(convert_types(all_results), f, indent=2)
    
    print(f"\n✓ Results saved to: {output_file}")
    
    return all_results


if __name__ == '__main__':
    results = run_failure_analysis()
