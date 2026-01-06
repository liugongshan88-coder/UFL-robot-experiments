"""
Profiling Experiment Runner
Collects detailed performance metrics, timing data, and diagnostic logs
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import tracemalloc

from src.three_layer_robot import RobotConfig, RobotSimulation
from scenarios import ScenarioLibrary


class PerformanceProfiler:
    """Profiles system performance with detailed timing and memory tracking"""
    
    def __init__(self):
        self.frame_times = []
        self.perception_times = []
        self.instinct_times = []
        self.skill_times = []
        self.task_times = []
        self.blending_times = []
        self.memory_snapshots = []
        self.obstacle_counts = []
        self.parameter_history = []
        self.sensor_stats = []
        self.danger_history = []
        self.override_history = []
    
    def record_frame(self, frame_time: float):
        """Record total frame time"""
        self.frame_times.append(frame_time)
    
    def record_perception(self, time_ms: float):
        """Record perception time"""
        self.perception_times.append(time_ms)
    
    def record_instinct(self, time_ms: float):
        """Record instinct layer time"""
        self.instinct_times.append(time_ms)
    
    def record_skill(self, time_ms: float):
        """Record skill layer time"""
        self.skill_times.append(time_ms)
    
    def record_task(self, time_ms: float):
        """Record task layer time"""
        self.task_times.append(time_ms)
    
    def record_blending(self, time_ms: float):
        """Record blending time"""
        self.blending_times.append(time_ms)
    
    def record_memory(self, obstacle_count: int, history_length: int, memory_mb: float):
        """Record memory usage"""
        self.memory_snapshots.append({
            'obstacle_count': obstacle_count,
            'history_length': history_length,
            'memory_mb': memory_mb,
            'timestamp': len(self.frame_times)
        })
    
    def record_parameters(self, repel: float, vortex: float, safety_margin: float, 
                         complexity: float, danger: float):
        """Record parameter values"""
        self.parameter_history.append({
            'repel_strength': repel,
            'vortex_strength': vortex,
            'safety_margin': safety_margin,
            'complexity': complexity,
            'danger_level': danger,
            'frame': len(self.frame_times)
        })
    
    def record_sensor_stats(self, num_detections: int, avg_distance: float, 
                           avg_confidence: float):
        """Record sensor statistics"""
        self.sensor_stats.append({
            'num_detections': num_detections,
            'avg_distance': avg_distance,
            'avg_confidence': avg_confidence,
            'frame': len(self.frame_times)
        })
    
    def record_danger(self, danger_level: float, override: bool):
        """Record danger level and override"""
        self.danger_history.append(danger_level)
        if override:
            self.override_history.append(len(self.danger_history))
    
    def get_stats(self) -> Dict:
        """Get profiling statistics"""
        if not self.frame_times:
            return {}
        
        return {
            'total_frames': len(self.frame_times),
            'frame_time': {
                'mean_ms': np.mean(self.frame_times) * 1000,
                'std_ms': np.std(self.frame_times) * 1000,
                'max_ms': np.max(self.frame_times) * 1000,
                'min_ms': np.min(self.frame_times) * 1000,
            },
            'perception_time': {
                'mean_ms': np.mean(self.perception_times) if self.perception_times else 0,
                'max_ms': np.max(self.perception_times) if self.perception_times else 0,
            },
            'instinct_time': {
                'mean_ms': np.mean(self.instinct_times) if self.instinct_times else 0,
                'max_ms': np.max(self.instinct_times) if self.instinct_times else 0,
            },
            'skill_time': {
                'mean_ms': np.mean(self.skill_times) if self.skill_times else 0,
                'max_ms': np.max(self.skill_times) if self.skill_times else 0,
            },
            'task_time': {
                'mean_ms': np.mean(self.task_times) if self.task_times else 0,
                'max_ms': np.max(self.task_times) if self.task_times else 0,
            },
            'blending_time': {
                'mean_ms': np.mean(self.blending_times) if self.blending_times else 0,
                'max_ms': np.max(self.blending_times) if self.blending_times else 0,
            },
            'memory': {
                'peak_mb': max([m['memory_mb'] for m in self.memory_snapshots]) if self.memory_snapshots else 0,
                'avg_obstacles': np.mean([m['obstacle_count'] for m in self.memory_snapshots]) if self.memory_snapshots else 0,
            },
            'danger': {
                'mean_level': np.mean(self.danger_history) if self.danger_history else 0,
                'max_level': np.max(self.danger_history) if self.danger_history else 0,
                'override_count': len(self.override_history),
            },
            'sensor': {
                'avg_detections': np.mean([s['num_detections'] for s in self.sensor_stats]) if self.sensor_stats else 0,
                'avg_distance': np.mean([s['avg_distance'] for s in self.sensor_stats]) if self.sensor_stats else 0,
            }
        }


class ProfilingRobotSimulation(RobotSimulation):
    """Extended simulation with profiling"""
    
    def __init__(self, robot_config: Optional[RobotConfig] = None,
                 env_width: float = 10.0, env_height: float = 10.0):
        super().__init__(robot_config, env_width, env_height)
        self.profiler = PerformanceProfiler()
        self.detailed_logs = []
        tracemalloc.start()
    
    def run_with_profiling(self, max_steps: Optional[int] = None) -> Dict:
        """Run simulation with detailed profiling"""
        max_steps = max_steps or self.max_steps
        
        for step in range(max_steps):
            frame_start = time.time()
            self.current_step = step
            
            # Environment update
            self.environment.update(self.dt, self.robot.position)
            
            # Perception
            perc_start = time.time()
            sensor_readings = self.robot.sensor.scan(self.environment.get_obstacles(), self.robot.time)
            perc_time = (time.time() - perc_start) * 1000
            
            # Instinct layer
            inst_start = time.time()
            self.robot.instinct_layer.update_obstacle_map(sensor_readings, self.robot.time)
            safety_gradient = self.robot.instinct_layer.compute_dynamic_field(
                self.robot.position, self.robot.velocity, self.robot.velocity
            )
            inst_time = (time.time() - inst_start) * 1000
            
            # Skill layer
            skill_start = time.time()
            distance_to_target = np.linalg.norm(self.robot.current_target - self.robot.position)
            complexity = self.robot.skill_layer.estimate_environmental_complexity(
                sensor_readings, distance_to_target
            )
            desired_velocity = self.robot.skill_layer.compute_command(
                self.robot.position, self.robot.current_target, complexity, self.robot.velocity
            )
            skill_time = (time.time() - skill_start) * 1000
            
            # Blending
            blend_start = time.time()
            danger_level = self.robot.instinct_layer.get_danger_level()
            final_velocity, override_flag = self.robot.instinct_layer.blend_velocities(
                desired_velocity, safety_gradient, danger_level
            )
            blend_time = (time.time() - blend_start) * 1000
            
            # Execution
            self.robot.velocity = final_velocity
            self.robot.position = self.robot.position + self.robot.velocity * self.dt
            self.robot.sensor.set_robot_state(self.robot.position, self.robot.heading)
            
            # Task management
            if distance_to_target < self.robot.goal_reached_threshold:
                self.robot.task_completed = True
            
            # Record profiling data
            frame_time = time.time() - frame_start
            self.profiler.record_frame(frame_time)
            self.profiler.record_perception(perc_time)
            self.profiler.record_instinct(inst_time)
            self.profiler.record_skill(skill_time)
            self.profiler.record_blending(blend_time)
            
            # Memory tracking
            current, peak = tracemalloc.get_traced_memory()
            self.profiler.record_memory(
                len(self.robot.instinct_layer.obstacle_tracks),
                len(self.robot.state_history),
                peak / 1024 / 1024
            )
            
            # Parameter tracking
            self.profiler.record_parameters(
                self.robot.instinct_layer.adaptive_params['repel_strength'],
                self.robot.instinct_layer.adaptive_params['vortex_strength'],
                self.robot.instinct_layer.config.safety_margin,
                complexity,
                danger_level
            )
            
            # Sensor stats
            sensor_stats = self.robot.sensor.get_detection_stats()
            self.profiler.record_sensor_stats(
                sensor_stats['num_detections'],
                sensor_stats['avg_distance'],
                sensor_stats['avg_confidence']
            )
            
            # Danger tracking
            self.profiler.record_danger(danger_level, override_flag)
            
            # Detailed log for key frames
            if step % 10 == 0 or override_flag or danger_level > 0.5:
                self.detailed_logs.append({
                    'frame': step,
                    'time': self.robot.time,
                    'position': self.robot.position.tolist(),
                    'velocity': self.robot.velocity.tolist(),
                    'target': self.robot.current_target.tolist(),
                    'distance_to_target': distance_to_target,
                    'num_obstacles': len(sensor_readings),
                    'danger_level': danger_level,
                    'override': override_flag,
                    'complexity': complexity,
                    'repel_strength': self.robot.instinct_layer.adaptive_params['repel_strength'],
                    'vortex_strength': self.robot.instinct_layer.adaptive_params['vortex_strength'],
                    'is_stuck': self.robot.instinct_layer.is_stuck,
                    'escape_mode': self.robot.instinct_layer.escape_mode
                })
            
            if self.robot.task_completed:
                break
        
        # Compute metrics
        metrics = self.robot.get_performance_metrics()
        metrics['steps_taken'] = self.current_step + 1
        
        return {
            'success': self.robot.task_completed,
            'metrics': metrics,
            'profiling': self.profiler.get_stats(),
            'detailed_logs': self.detailed_logs,
            'parameter_history': self.profiler.parameter_history,
            'danger_history': self.profiler.danger_history.copy(),
            'override_history': self.profiler.override_history.copy(),
            'sensor_stats': self.profiler.sensor_stats,
            'memory_snapshots': self.profiler.memory_snapshots
        }


def run_profiling_experiment(scenario_name: str, num_runs: int = 3) -> Dict:
    """Run profiling experiment"""
    scenario = ScenarioLibrary.get_scenario(scenario_name)
    results = {
        'scenario': scenario_name,
        'timestamp': datetime.now().isoformat(),
        'num_runs': num_runs,
        'runs': []
    }
    
    print(f"\nProfiling: {scenario_name}")
    print("=" * 60)
    
    for run_idx in range(num_runs):
        print(f"Run {run_idx + 1}/{num_runs}...", end='', flush=True)
        
        # Create and run simulation
        sim = ProfilingRobotSimulation()
        sim.setup_scenario(scenario)
        run_results = sim.run_with_profiling(max_steps=scenario['max_steps'])
        
        results['runs'].append({
            'run_id': run_idx,
            'success': run_results['success'],
            'metrics': run_results['metrics'],
            'profiling': run_results['profiling'],
            'detailed_logs': run_results['detailed_logs'],
            'parameter_history': run_results['parameter_history'],
            'danger_history': run_results['danger_history'],
            'override_history': run_results['override_history'],
            'sensor_stats': run_results['sensor_stats'],
            'memory_snapshots': run_results['memory_snapshots']
        })
        
        success_str = "✓ SUCCESS" if run_results['success'] else "✗ FAILED"
        print(f" {success_str}")
        
        # Print profiling summary
        prof = run_results['profiling']
        print(f"  Frame time: {prof['frame_time']['mean_ms']:.2f}ms (max: {prof['frame_time']['max_ms']:.2f}ms)")
        print(f"  Instinct: {prof['instinct_time']['mean_ms']:.2f}ms, "
              f"Skill: {prof['skill_time']['mean_ms']:.2f}ms")
        print(f"  Danger: avg={prof['danger']['mean_level']:.3f}, "
              f"overrides={prof['danger']['override_count']}")
    
    return results


if __name__ == '__main__':
    # Run profiling on key scenarios
    print("\n" + "="*60)
    print("PROFILING EXPERIMENTS")
    print("="*60)
    
    all_results = {}
    
    # Profile failure scenario
    print("\n1. Profiling: surprise_obstacle (with failures)")
    all_results['surprise_obstacle'] = run_profiling_experiment('surprise_obstacle', num_runs=5)
    
    # Profile local minimum
    print("\n2. Profiling: local_minimum_trap (100% success)")
    all_results['local_minimum_trap'] = run_profiling_experiment('local_minimum_trap', num_runs=3)
    
    # Profile complex scenario
    print("\n3. Profiling: complex_dynamic (mixed)")
    all_results['complex_dynamic'] = run_profiling_experiment('complex_dynamic', num_runs=3)
    
    # Save results
    output_dir = Path(os.path.dirname(__file__)) / '..' / 'results'
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / 'profiling_results.json'
    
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
    
    print(f"\n✓ Profiling results saved to: {output_file}")
