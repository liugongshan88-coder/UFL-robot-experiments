"""
Three-Layer Robot Controller
Integrates Task Management, Adaptive Skill, and Dynamic Instinct layers
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from .environment_simulator import DynamicEnvironment, Obstacle
from .sensor_simulator import RealisticSensor, SensorReading
from .adaptive_skill_layer import AdaptiveSkillLayer, SkillLayerConfig
from .dynamic_instinct_layer import DynamicInstinctLayer, DynamicInstinctConfig


@dataclass
class RobotConfig:
    """Configuration for three-layer robot"""
    # Robot physical properties
    radius: float = 0.2
    max_velocity: float = 1.0
    max_acceleration: float = 0.5
    
    # Sensor configuration
    sensor_fov: float = 120.0
    sensor_range: float = 3.0
    sensor_update_rate: float = 10.0
    
    # Control layers
    skill_layer_config: SkillLayerConfig = None
    instinct_layer_config: DynamicInstinctConfig = None
    
    def __post_init__(self):
        if self.skill_layer_config is None:
            self.skill_layer_config = SkillLayerConfig()
        if self.instinct_layer_config is None:
            self.instinct_layer_config = DynamicInstinctConfig()


class ThreeLayerRobot:
    """
    Three-layer robot controller with:
    1. Task Management Layer - Goal setting and task sequencing
    2. Adaptive Skill Layer - Desired velocity computation with adaptation
    3. Dynamic Instinct Layer - Real-time safety and obstacle avoidance
    """
    
    def __init__(self, config: Optional[RobotConfig] = None):
        """Initialize robot"""
        self.config = config or RobotConfig()
        
        # Robot state
        self.position = np.zeros(2)
        self.velocity = np.zeros(2)
        self.heading = 0.0
        self.time = 0.0
        
        # Control layers
        self.skill_layer = AdaptiveSkillLayer(self.config.skill_layer_config)
        self.instinct_layer = DynamicInstinctLayer(self.config.instinct_layer_config)
        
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
        
        # History for analysis
        self.state_history = []
        self.control_history = []
    
    def set_target(self, target: np.ndarray):
        """Set target position"""
        self.current_target = np.array(target, dtype=float)
        self.task_completed = False
    
    def set_initial_pose(self, position: np.ndarray, heading: float = 0.0):
        """Set initial position and heading"""
        self.position = np.array(position, dtype=float)
        self.heading = heading
        self.sensor.set_robot_state(self.position, self.heading)
    
    def step(self, obstacles: List[Obstacle], dt: float = 0.01):
        """
        Execute one control step
        
        Args:
            obstacles: List of obstacles in environment
            dt: Time step
        """
        self.time += dt
        
        # ===== LAYER 1: PERCEPTION =====
        # Get sensor readings
        sensor_readings = self.sensor.scan(obstacles, self.time)
        
        # ===== LAYER 2: INSTINCT (Safety) =====
        # Update obstacle map with sensor data
        self.instinct_layer.update_obstacle_map(sensor_readings, self.time)
        
        # ===== LAYER 3: SKILL (Strategy) =====
        # Estimate environment complexity from sensor data
        distance_to_target = np.linalg.norm(self.current_target - self.position)
        complexity = self.skill_layer.estimate_environmental_complexity(
            sensor_readings, distance_to_target
        )
        
        # Compute desired velocity
        desired_velocity = self.skill_layer.compute_command(
            current_pos=self.position,
            target_pos=self.current_target,
            environmental_complexity=complexity,
            current_velocity=self.velocity
        )
        
        # ===== LAYER 4: INSTINCT (Safety Field) =====
        # Compute safety gradient
        safety_gradient = self.instinct_layer.compute_dynamic_field(
            robot_pos=self.position,
            robot_vel=self.velocity,
            desired_vel=desired_velocity
        )
        
        # ===== LAYER 5: DECISION (Blending) =====
        # Intelligently blend desired velocity with safety
        danger_level = self.instinct_layer.get_danger_level()
        final_velocity, override_flag = self.instinct_layer.blend_velocities(
            desired_velocity, safety_gradient, danger_level
        )
        
        # ===== LAYER 6: EXECUTION =====
        # Update robot state
        self.velocity = final_velocity
        self.position = self.position + self.velocity * dt
        
        # Update sensor state
        self.sensor.set_robot_state(self.position, self.heading)
        
        # ===== LAYER 7: TASK MANAGEMENT =====
        # Check if goal reached
        if distance_to_target < self.goal_reached_threshold:
            self.task_completed = True
        
        # Record state for analysis
        self._record_state(
            sensor_readings, desired_velocity, safety_gradient, 
            final_velocity, override_flag, complexity, danger_level
        )
    
    def _record_state(self, sensor_readings, desired_vel, safety_grad, 
                     final_vel, override, complexity, danger):
        """Record state for analysis"""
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
    
    def get_state(self) -> Dict:
        """Get current robot state"""
        return {
            'position': self.position.copy(),
            'velocity': self.velocity.copy(),
            'heading': self.heading,
            'time': self.time,
            'target': self.current_target.copy(),
            'distance_to_target': np.linalg.norm(self.current_target - self.position),
            'task_completed': self.task_completed,
            'danger_level': self.instinct_layer.get_danger_level(),
            'is_stuck': self.instinct_layer.is_stuck,
            'escape_mode': self.instinct_layer.escape_mode,
            'num_obstacles': self.instinct_layer.get_obstacle_count()
        }
    
    def get_performance_metrics(self) -> Dict:
        """Compute performance metrics"""
        if not self.state_history:
            return {}
        
        positions = np.array([s['position'] for s in self.state_history])
        velocities = np.array([s['velocity'] for s in self.state_history])
        
        # Path length
        path_segments = np.diff(positions, axis=0)
        path_length = np.sum(np.linalg.norm(path_segments, axis=1))
        
        # Euclidean distance
        start_pos = positions[0]
        end_pos = positions[-1]
        euclidean_distance = np.linalg.norm(end_pos - start_pos)
        
        # Optimality ratio
        optimality_ratio = path_length / (euclidean_distance + 1e-6)
        
        # Smoothness (jerk)
        velocity_changes = np.diff(velocities, axis=0)
        jerks = np.linalg.norm(velocity_changes, axis=1)
        avg_jerk = np.mean(jerks)
        
        # Completion time
        completion_time = self.state_history[-1]['time']
        
        # Average danger level
        avg_danger = np.mean([s['danger_level'] for s in self.state_history])
        
        # Number of stuck events
        stuck_events = sum(1 for s in self.state_history if s['is_stuck'])
        
        # Number of override events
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
        """Reset robot state"""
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
    """
    Complete simulation environment for three-layer robot
    """
    
    def __init__(self, robot_config: Optional[RobotConfig] = None,
                 env_width: float = 10.0, env_height: float = 10.0):
        """Initialize simulation"""
        self.robot = ThreeLayerRobot(robot_config)
        self.environment = DynamicEnvironment(width=env_width, height=env_height)
        self.max_steps = 5000
        self.dt = 0.01
        self.current_step = 0
    
    def setup_scenario(self, scenario_config: Dict):
        """
        Setup scenario from configuration
        
        Args:
            scenario_config: Dictionary with scenario parameters
        """
        # Add static obstacles
        for obs_config in scenario_config.get('static_obstacles', []):
            self.environment.add_static_obstacle(
                obs_config['pos'], obs_config['radius']
            )
        
        # Add moving obstacles
        for obs_config in scenario_config.get('moving_obstacles', []):
            self.environment.add_moving_obstacle(
                obs_config['pos'], obs_config['radius'], obs_config['velocity']
            )
        
        # Schedule events
        for event_config in scenario_config.get('events', []):
            event_config_copy = event_config.copy()
            event_type = event_config_copy.pop('type')
            self.environment.schedule_event(event_type, **event_config_copy)
        
        # Set robot initial pose
        self.robot.set_initial_pose(
            scenario_config['start_pos'],
            scenario_config.get('start_heading', 0.0)
        )
        
        # Set target
        self.robot.set_target(scenario_config['target_pos'])
    
    def run(self, max_steps: Optional[int] = None) -> Dict:
        """
        Run simulation
        
        Args:
            max_steps: Maximum number of steps (None = use default)
        
        Returns:
            Simulation results
        """
        max_steps = max_steps or self.max_steps
        
        for step in range(max_steps):
            self.current_step = step
            
            # Update environment
            self.environment.update(self.dt, self.robot.position)
            
            # Robot control step
            self.robot.step(self.environment.get_obstacles(), self.dt)
            
            # Check if task completed
            if self.robot.task_completed:
                break
        
        # Compute metrics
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
        """Reset simulation"""
        self.robot.reset()
        self.environment.reset()
        self.current_step = 0


# Example usage
if __name__ == "__main__":
    # Create robot
    robot_config = RobotConfig(
        max_velocity=1.0,
        sensor_fov=120.0,
        sensor_range=3.0
    )
    
    # Create simulation
    sim = RobotSimulation(robot_config)
    
    # Setup scenario
    scenario = {
        'start_pos': [0.0, 0.0],
        'target_pos': [5.0, 5.0],
        'static_obstacles': [
            {'pos': [1.0, 1.0], 'radius': 0.5},
            {'pos': [3.0, 2.0], 'radius': 0.4}
        ],
        'moving_obstacles': [
            {'pos': [2.0, 3.0], 'radius': 0.3, 'velocity': [0.5, 0.0]}
        ],
        'events': []
    }
    
    sim.setup_scenario(scenario)
    
    # Run simulation
    results = sim.run(max_steps=1000)
    
    print(f"\nSimulation Results:")
    print(f"Success: {results['success']}")
    print(f"Steps taken: {results['metrics']['steps_taken']}")
    print(f"Path length: {results['metrics']['path_length']:.2f}m")
    print(f"Completion time: {results['metrics']['completion_time']:.2f}s")
    print(f"Average danger level: {results['metrics']['average_danger_level']:.2f}")
