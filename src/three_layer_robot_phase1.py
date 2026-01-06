"""
Three-Layer Robot Controller - Phase 1 Optimized Version
Includes relaxed escape conditions and progress monitoring
"""

import numpy as np
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from .environment_simulator import DynamicEnvironment, Obstacle
from .sensor_simulator import RealisticSensor, SensorReading
from .adaptive_skill_layer import AdaptiveSkillLayer, SkillLayerConfig
from .dynamic_instinct_layer import DynamicInstinctLayer, DynamicInstinctConfig


@dataclass
class RobotConfig:
    """Configuration for three-layer robot"""
    radius: float = 0.2
    max_velocity: float = 1.0
    max_acceleration: float = 0.5
    sensor_fov: float = 120.0
    sensor_range: float = 3.0
    sensor_update_rate: float = 10.0
    skill_layer_config: SkillLayerConfig = None
    instinct_layer_config: DynamicInstinctConfig = None
    
    def __post_init__(self):
        if self.skill_layer_config is None:
            self.skill_layer_config = SkillLayerConfig()
        if self.instinct_layer_config is None:
            self.instinct_layer_config = DynamicInstinctConfig()


class SimpleProgressMonitor:
    """Simple progress monitoring to detect low-efficiency navigation (Phase 1 optimization)"""
    
    def __init__(self, expected_speed: float = 0.3):
        self.expected_speed = expected_speed
        self.start_pos = None
        self.target = None
        self.start_time = None
        self.expected_duration = None
    
    def start_task(self, start_pos: np.ndarray, target_pos: np.ndarray):
        """Initialize progress monitoring"""
        self.start_pos = start_pos.copy()
        self.target = target_pos.copy()
        self.start_time = time.time()
        distance = np.linalg.norm(target_pos - start_pos)
        self.expected_duration = distance / self.expected_speed
    
    def should_replan(self, current_pos: np.ndarray, current_time: float) -> bool:
        """Check if progress is insufficient"""
        if self.start_time is None:
            return False
        
        elapsed = current_time - self.start_time
        # If elapsed time > 2.5x expected duration, consider replanning
        return elapsed > self.expected_duration * 2.5


class ThreeLayerRobot:
    """Three-layer robot controller with Phase 1 optimizations"""
    
    def __init__(self, config: Optional[RobotConfig] = None):
        self.config = config or RobotConfig()
        
        # Robot state
        self.position = np.zeros(2)
        self.velocity = np.zeros(2)
        self.heading = 0.0
        self.time = 0.0
        
        # Control layers
        self.skill_layer = AdaptiveSkillLayer(self.config.skill_layer_config)
        self.instinct_layer = DynamicInstinctLayer(self.config.instinct_layer_config)
        
        # Phase 1 optimization: Relaxed escape conditions
        self.instinct_layer.stuck_speed_threshold = 0.05  # From 0.01
        self.instinct_layer.stuck_time_threshold = 1.0    # From 2.0
        
        # Sensor
        self.sensor = RealisticSensor(
            fov_degrees=self.config.sensor_fov,
            detection_range=self.config.sensor_range,
            update_rate_hz=self.config.sensor_update_rate
        )
        
        # Task management
        self.current_target = np.zeros(2)
        self.task_completed = False
        self.goal_reached_threshold = 0.2
        
        # History
        self.state_history = []
        self.control_history = []
    
    def set_target(self, target: np.ndarray):
        self.current_target = np.array(target, dtype=float)
        self.task_completed = False
    
    def set_initial_pose(self, position: np.ndarray, heading: float = 0.0):
        self.position = np.array(position, dtype=float)
        self.heading = heading
        self.sensor.set_robot_state(self.position, self.heading)
    
    def step(self, obstacles: List[Obstacle], dt: float = 0.01):
        self.time += dt
        
        # Perception
        sensor_readings = self.sensor.scan(obstacles, self.time)
        
        # Instinct layer
        self.instinct_layer.update_obstacle_map(sensor_readings, self.time)
        
        # Skill layer
        distance_to_target = np.linalg.norm(self.current_target - self.position)
        complexity = self.skill_layer.estimate_environmental_complexity(
            sensor_readings, distance_to_target
        )
        
        desired_velocity = self.skill_layer.compute_command(
            current_pos=self.position,
            target_pos=self.current_target,
            environmental_complexity=complexity,
            current_velocity=self.velocity
        )
        
        # Safety field
        safety_gradient = self.instinct_layer.compute_dynamic_field(
            robot_pos=self.position,
            robot_vel=self.velocity,
            desired_vel=desired_velocity
        )
        
        # Blending
        danger_level = self.instinct_layer.get_danger_level()
        final_velocity, override_flag = self.instinct_layer.blend_velocities(
            desired_velocity, safety_gradient, danger_level
        )
        
        # Execution
        self.velocity = final_velocity
        self.position = self.position + self.velocity * dt
        self.sensor.set_robot_state(self.position, self.heading)
        
        # Task check
        if distance_to_target < self.goal_reached_threshold:
            self.task_completed = True
        
        # Record
        self._record_state(
            sensor_readings, desired_velocity, safety_gradient, 
            final_velocity, override_flag, complexity, danger_level
        )
    
    def _record_state(self, sensor_readings, desired_vel, safety_grad, 
                     final_vel, override, complexity, danger):
        self.state_history.append({
            'time': self.time,
            'position': self.position.copy(),
            'velocity': self.velocity.copy(),
            'target': self.current_target.copy(),
            'distance_to_target': np.linalg.norm(self.current_target - self.position),
            'num_obstacles': len(sensor_readings),
            'complexity': complexity,
            'danger_level': danger,
            'is_stuck': self.instinct_layer.is_stuck,
            'escape_mode': self.instinct_layer.escape_mode
        })
        
        self.control_history.append({
            'time': self.time,
            'desired_velocity': desired_vel.copy(),
            'safety_gradient': safety_grad.copy(),
            'final_velocity': final_vel.copy(),
            'override_flag': override,
            'instinct_stats': self.instinct_layer.get_stats()
        })
    
    def get_performance_metrics(self) -> Dict:
        if not self.state_history:
            return {}
        
        positions = np.array([s['position'] for s in self.state_history])
        velocities = np.array([s['velocity'] for s in self.state_history])
        
        path_segments = np.diff(positions, axis=0)
        path_length = np.sum(np.linalg.norm(path_segments, axis=1))
        
        start_pos = positions[0]
        end_pos = positions[-1]
        euclidean_distance = np.linalg.norm(end_pos - start_pos)
        
        optimality_ratio = path_length / (euclidean_distance + 1e-6)
        
        velocity_changes = np.diff(velocities, axis=0)
        jerks = np.linalg.norm(velocity_changes, axis=1)
        avg_jerk = np.mean(jerks)
        
        completion_time = self.state_history[-1]['time']
        avg_danger = np.mean([s['danger_level'] for s in self.state_history])
        stuck_events = sum(1 for s in self.state_history if s['is_stuck'])
        override_events = len(self.instinct_layer.override_events)
        
        return {
            'path_length': path_length,
            'euclidean_distance': euclidean_distance,
            'optimality_ratio': optimality_ratio,
            'completion_time': completion_time,
            'average_jerk': avg_jerk,
            'average_danger_level': avg_danger,
            'stuck_events': stuck_events,
            'override_events': override_events,
            'task_completed': self.task_completed
        }
    
    def reset(self):
        self.position = np.zeros(2)
        self.velocity = np.zeros(2)
        self.heading = 0.0
        self.time = 0.0
        self.task_completed = False
        self.state_history.clear()
        self.control_history.clear()
        self.skill_layer.reset()
        self.instinct_layer.reset()


class RobotSimulation:
    """Simulation with Phase 1 optimizations"""
    
    def __init__(self, robot_config: Optional[RobotConfig] = None,
                 env_width: float = 10.0, env_height: float = 10.0):
        self.robot = ThreeLayerRobot(robot_config)
        self.environment = DynamicEnvironment(width=env_width, height=env_height)
        self.max_steps = 5000
        self.dt = 0.01
        self.current_step = 0
        self.progress_monitor = SimpleProgressMonitor(expected_speed=0.3)  # Phase 1
    
    def setup_scenario(self, scenario_config: Dict):
        for obs_config in scenario_config.get('static_obstacles', []):
            self.environment.add_static_obstacle(
                obs_config['pos'], obs_config['radius']
            )
        
        for obs_config in scenario_config.get('moving_obstacles', []):
            self.environment.add_moving_obstacle(
                obs_config['pos'], obs_config['radius'], obs_config['velocity']
            )
        
        for event_config in scenario_config.get('events', []):
            event_config_copy = event_config.copy()
            event_type = event_config_copy.pop('type')
            self.environment.schedule_event(event_type, **event_config_copy)
        
        self.robot.set_initial_pose(
            scenario_config['start_pos'],
            scenario_config.get('start_heading', 0.0)
        )
        
        self.robot.set_target(scenario_config['target_pos'])
    
    def run(self, max_steps: Optional[int] = None) -> Dict:
        max_steps = max_steps or self.max_steps
        
        # Initialize progress monitoring (Phase 1 optimization)
        self.progress_monitor.start_task(self.robot.position, self.robot.current_target)
        
        for step in range(max_steps):
            self.current_step = step
            
            self.environment.update(self.dt, self.robot.position)
            self.robot.step(self.environment.get_obstacles(), self.dt)
            
            # Phase 1 optimization: Check progress
            if self.progress_monitor.should_replan(self.robot.position, self.robot.time):
                self.robot.instinct_layer.escape_mode = True
            
            if self.robot.task_completed:
                break
        
        metrics = self.robot.get_performance_metrics()
        metrics['steps_taken'] = self.current_step + 1
        
        return {
            'success': self.robot.task_completed,
            'metrics': metrics,
            'state_history': self.robot.state_history,
            'control_history': self.robot.control_history,
            'environment_events': self.environment.events
        }
    
    def reset(self):
        self.robot.reset()
        self.environment.reset()
        self.current_step = 0
