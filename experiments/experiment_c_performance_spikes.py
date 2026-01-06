"""
Experiment C: Performance Spike Analysis
Analyzes 24.74ms spikes and their root causes
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import json
import time
import tracemalloc
from pathlib import Path
from datetime import datetime
from typing import Dict, List
import gc

from src.three_layer_robot import RobotConfig, RobotSimulation
from scenarios import ScenarioLibrary


class PerformanceSpikeAnalyzer:
    """Analyzes performance spikes in detail"""
    
    def __init__(self):
        self.spike_frames = []
        self.frame_details = []
        tracemalloc.start()
    
    def run_with_spike_detection(self, scenario_name: str, 
                                 spike_threshold_ms: float = 5.0,
                                 num_runs: int = 5) -> Dict:
        """Run scenario and detect performance spikes"""
        
        scenario = ScenarioLibrary.get_scenario(scenario_name)
        results = {
            'scenario': scenario_name,
            'spike_threshold_ms': spike_threshold_ms,
            'num_runs': num_runs,
            'runs': []
        }
        
        for run_idx in range(num_runs):
            print(f"  Run {run_idx + 1}/{num_runs}...", end='', flush=True)
            
            sim = RobotSimulation()
            sim.setup_scenario(scenario)
            
            run_spikes = []
            run_details = []
            
            for step in range(scenario['max_steps']):
                frame_start = time.time()
                
                # Environment update
                sim.environment.update(sim.dt, sim.robot.position)
                
                # Perception
                sensor_readings = sim.robot.sensor.scan(
                    sim.environment.get_obstacles(), 
                    sim.robot.time
                )
                
                # Instinct layer
                inst_start = time.time()
                sim.robot.instinct_layer.update_obstacle_map(
                    sensor_readings, sim.robot.time
                )
                safety_gradient = sim.robot.instinct_layer.compute_dynamic_field(
                    sim.robot.position, sim.robot.velocity, sim.robot.velocity
                )
                inst_time = (time.time() - inst_start) * 1000
                
                # Skill layer
                skill_start = time.time()
                distance_to_target = np.linalg.norm(
                    sim.robot.current_target - sim.robot.position
                )
                complexity = sim.robot.skill_layer.estimate_environmental_complexity(
                    sensor_readings, distance_to_target
                )
                desired_velocity = sim.robot.skill_layer.compute_command(
                    sim.robot.position, sim.robot.current_target, 
                    complexity, sim.robot.velocity
                )
                skill_time = (time.time() - skill_start) * 1000
                
                # Blending
                blend_start = time.time()
                danger_level = sim.robot.instinct_layer.get_danger_level()
                final_velocity, override = sim.robot.instinct_layer.blend_velocities(
                    desired_velocity, safety_gradient, danger_level
                )
                blend_time = (time.time() - blend_start) * 1000
                
                # Execution
                sim.robot.velocity = final_velocity
                sim.robot.position = sim.robot.position + sim.robot.velocity * sim.dt
                sim.robot.sensor.set_robot_state(sim.robot.position, sim.robot.heading)
                
                # Check task completion
                if distance_to_target < sim.robot.goal_reached_threshold:
                    sim.robot.task_completed = True
                
                # Frame time
                frame_time = (time.time() - frame_start) * 1000
                
                # Detect spikes
                if frame_time > spike_threshold_ms:
                    current, peak = tracemalloc.get_traced_memory()
                    
                    spike_info = {
                        'frame': step,
                        'frame_time_ms': frame_time,
                        'inst_time_ms': inst_time,
                        'skill_time_ms': skill_time,
                        'blend_time_ms': blend_time,
                        'num_obstacles': len(sensor_readings),
                        'robot_pos': sim.robot.position.tolist(),
                        'target_pos': sim.robot.current_target.tolist(),
                        'distance_to_target': distance_to_target,
                        'complexity': complexity,
                        'danger_level': danger_level,
                        'memory_mb': peak / 1024 / 1024,
                        'gc_stats': gc.get_stats()
                    }
                    run_spikes.append(spike_info)
                
                # Record all frames for analysis
                run_details.append({
                    'frame': step,
                    'frame_time_ms': frame_time,
                    'inst_time_ms': inst_time,
                    'num_obstacles': len(sensor_readings)
                })
                
                if sim.robot.task_completed:
                    break
            
            results['runs'].append({
                'run_id': run_idx,
                'success': sim.robot.task_completed,
                'total_frames': step + 1,
                'num_spikes': len(run_spikes),
                'spikes': run_spikes,
                'frame_times': run_details
            })
            
            print(f" ✓ ({len(run_spikes)} spikes detected)")
        
        return results
    
    def analyze_spike_patterns(self, results: Dict) -> Dict:
        """Analyze patterns in performance spikes"""
        
        analysis = {
            'total_spikes': 0,
            'spike_characteristics': {},
            'obstacle_correlation': {},
            'gc_correlation': {}
        }
        
        all_spikes = []
        
        for run in results['runs']:
            all_spikes.extend(run['spikes'])
        
        analysis['total_spikes'] = len(all_spikes)
        
        if all_spikes:
            # Analyze spike characteristics
            spike_times = [s['frame_time_ms'] for s in all_spikes]
            inst_times = [s['inst_time_ms'] for s in all_spikes]
            skill_times = [s['skill_time_ms'] for s in all_spikes]
            
            analysis['spike_characteristics'] = {
                'avg_spike_time_ms': np.mean(spike_times),
                'max_spike_time_ms': np.max(spike_times),
                'min_spike_time_ms': np.min(spike_times),
                'avg_inst_time_ms': np.mean(inst_times),
                'avg_skill_time_ms': np.mean(skill_times),
            }
            
            # Obstacle correlation
            obstacle_counts = [s['num_obstacles'] for s in all_spikes]
            analysis['obstacle_correlation'] = {
                'avg_obstacles_during_spike': np.mean(obstacle_counts),
                'max_obstacles_during_spike': np.max(obstacle_counts),
                'min_obstacles_during_spike': np.min(obstacle_counts),
            }
            
            # Check for GC patterns
            gc_triggered = sum(1 for s in all_spikes if s['gc_stats'])
            analysis['gc_correlation'] = {
                'gc_triggered_spikes': gc_triggered,
                'gc_percentage': gc_triggered / len(all_spikes) * 100 if all_spikes else 0
            }
        
        return analysis


def run_experiment_c():
    """Run Experiment C"""
    
    print("\n" + "="*60)
    print("EXPERIMENT C: PERFORMANCE SPIKE ANALYSIS")
    print("="*60)
    
    analyzer = PerformanceSpikeAnalyzer()
    
    # Test on complex scenario (most likely to have spikes)
    scenarios = ['complex_dynamic', 'moving_maze', 'surprise_obstacle']
    
    all_results = {
        'timestamp': datetime.now().isoformat(),
        'spike_threshold_ms': 5.0,
        'scenarios': {}
    }
    
    for scenario in scenarios:
        print(f"\nAnalyzing: {scenario}")
        print("-" * 40)
        
        results = analyzer.run_with_spike_detection(scenario, 
                                                     spike_threshold_ms=5.0,
                                                     num_runs=5)
        
        analysis = analyzer.analyze_spike_patterns(results)
        
        all_results['scenarios'][scenario] = {
            'results': results,
            'analysis': analysis
        }
        
        print(f"\nAnalysis for {scenario}:")
        print(f"  Total spikes detected: {analysis['total_spikes']}")
        
        if analysis['spike_characteristics']:
            chars = analysis['spike_characteristics']
            print(f"  Spike characteristics:")
            print(f"    Avg spike time: {chars['avg_spike_time_ms']:.2f} ms")
            print(f"    Max spike time: {chars['max_spike_time_ms']:.2f} ms")
            print(f"    Avg instinct time during spike: {chars['avg_inst_time_ms']:.2f} ms")
            print(f"    Avg skill time during spike: {chars['avg_skill_time_ms']:.2f} ms")
        
        if analysis['obstacle_correlation']:
            obs = analysis['obstacle_correlation']
            print(f"  Obstacle correlation:")
            print(f"    Avg obstacles during spike: {obs['avg_obstacles_during_spike']:.1f}")
            print(f"    Max obstacles during spike: {obs['max_obstacles_during_spike']}")
        
        if analysis['gc_correlation']:
            gc = analysis['gc_correlation']
            print(f"  GC correlation:")
            print(f"    GC-triggered spikes: {gc['gc_triggered_spikes']}")
            print(f"    GC percentage: {gc['gc_percentage']:.1f}%")
    
    # Save results
    output_file = Path(__file__).parent / '..' / 'results' / 'experiment_c_results.json'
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
    results = run_experiment_c()
