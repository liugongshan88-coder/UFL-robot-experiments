"""
Dynamic Instinct Layer
Core module for real-time potential field updates and safety control
This is the key innovation that addresses the industry feedback
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import deque
import time


@dataclass
class ObstacleTrack:
    """Tracks a single obstacle over time"""
    obstacle_id: int
    position_history: deque = field(default_factory=lambda: deque(maxlen=10))
    velocity_history: deque = field(default_factory=lambda: deque(maxlen=10))
    confidence: float = 1.0
    last_seen_time: float = 0.0
    first_seen_time: float = 0.0
    is_moving: bool = False
    predicted_position: np.ndarray = field(default_factory=lambda: np.zeros(2))
    
    def update(self, position: np.ndarray, velocity: Optional[np.ndarray], 
               confidence: float, current_time: float):
        """Update track with new observation"""
        self.position_history.append(position.copy())
        if velocity is not None:
            self.velocity_history.append(velocity.copy())
            self.is_moving = np.linalg.norm(velocity) > 0.05
        
        self.confidence = min(1.0, confidence + 0.2)
        self.last_seen_time = current_time
        
        # Predict next position
        if len(self.velocity_history) > 0:
            avg_velocity = np.mean(list(self.velocity_history), axis=0)
            self.predicted_position = position + avg_velocity * 0.5  # Predict 0.5s ahead
        else:
            self.predicted_position = position.copy()
    
    def decay_confidence(self, decay_rate: float = 0.95):
        """Decay confidence if not updated"""
        self.confidence *= decay_rate
    
    def get_current_position(self) -> np.ndarray:
        """Get current position (or last known)"""
        if len(self.position_history) > 0:
            return self.position_history[-1].copy()
        return self.predicted_position.copy()


@dataclass
class DynamicInstinctConfig:
    """Configuration for dynamic instinct layer"""
    # Potential field parameters
    repel_strength: float = 5.0
    vortex_strength: float = 3.0
    safety_margin: float = 1.0
    influence_radius: float = 2.0
    
    # Obstacle tracking
    decay_rate: float = 0.95
    confidence_threshold: float = 0.1
    max_association_distance: float = 0.5
    
    # Stuck detection
    stuck_velocity_threshold: float = 0.01
    stuck_duration_threshold: float = 2.0
    
    # Escape strategies
    exploration_force_magnitude: float = 2.0
    vortex_persistence: float = 0.7


class StuckDetector:
    """Detects when robot is stuck in local minimum"""
    
    def __init__(self, velocity_threshold: float = 0.01, 
                 duration_threshold: float = 2.0):
        self.velocity_threshold = velocity_threshold
        self.duration_threshold = duration_threshold
        self.stuck_start_time = None
        self.position_history = deque(maxlen=20)
    
    def update(self, position: np.ndarray, velocity: np.ndarray, 
               current_time: float) -> bool:
        """
        Check if robot is stuck
        
        Returns:
            True if stuck, False otherwise
        """
        self.position_history.append(position.copy())
        velocity_magnitude = np.linalg.norm(velocity)
        
        # Check if velocity is very low
        if velocity_magnitude < self.velocity_threshold:
            if self.stuck_start_time is None:
                self.stuck_start_time = current_time
            
            # Check if position hasn't changed much
            if len(self.position_history) > 10:
                position_variance = np.var(list(self.position_history), axis=0)
                if np.all(position_variance < 1e-6):
                    stuck_duration = current_time - self.stuck_start_time
                    if stuck_duration > self.duration_threshold:
                        return True
        else:
            self.stuck_start_time = None
        
        return False
    
    def reset(self):
        """Reset stuck detector"""
        self.stuck_start_time = None
        self.position_history.clear()


class DynamicInstinctLayer:
    """
    Dynamic Instinct Layer - The core innovation
    
    Key features:
    1. Real-time obstacle map updates (addresses industry feedback)
    2. Velocity prediction for moving obstacles
    3. Dynamic potential field computation
    4. Local minimum escape strategies
    5. Parameter adaptation
    """
    
    def __init__(self, config: Optional[DynamicInstinctConfig] = None):
        """Initialize dynamic instinct layer"""
        self.config = config or DynamicInstinctConfig()
        
        # Obstacle tracking
        self.obstacle_tracks: Dict[int, ObstacleTrack] = {}
        self.next_track_id = 0
        
        # Stuck detection
        self.stuck_detector = StuckDetector(
            velocity_threshold=self.config.stuck_velocity_threshold,
            duration_threshold=self.config.stuck_duration_threshold
        )
        
        # State tracking
        self.current_safety_gradient = np.zeros(2)
        self.danger_level = 0.0
        self.is_stuck = False
        self.escape_mode = False
        self.escape_direction = np.zeros(2)
        
        # History for analysis
        self.gradient_history = deque(maxlen=100)
        self.danger_history = deque(maxlen=100)
        self.override_events = []
        
        # Adaptive parameters
        self.adaptive_params = self.config.__dict__.copy()
        self.param_adjustment_history = []
    
    def update_obstacle_map(self, sensor_readings: List, current_time: float):
        """
        Update internal obstacle map from sensor data
        This is the KEY innovation - dynamic updates instead of static
        
        Args:
            sensor_readings: List of SensorReading objects
            current_time: Current simulation time
        """
        # 1. Decay confidence of unobserved obstacles
        for track_id in list(self.obstacle_tracks.keys()):
            self.obstacle_tracks[track_id].decay_confidence(self.config.decay_rate)
            
            # Remove if confidence too low
            if self.obstacle_tracks[track_id].confidence < self.config.confidence_threshold:
                del self.obstacle_tracks[track_id]
        
        # 2. Data association - match new detections to existing tracks
        associated_detections = set()
        
        for detection in sensor_readings:
            best_match_id = None
            best_distance = float('inf')
            
            # Find closest existing track
            for track_id, track in self.obstacle_tracks.items():
                track_pos = track.get_current_position()
                distance = np.linalg.norm(detection.pos - track_pos)
                
                if distance < best_distance and distance < self.config.max_association_distance:
                    best_distance = distance
                    best_match_id = track_id
            
            if best_match_id is not None:
                # Update existing track
                self.obstacle_tracks[best_match_id].update(
                    detection.pos,
                    detection.velocity,
                    detection.confidence,
                    current_time
                )
                associated_detections.add(best_match_id)
            else:
                # Create new track
                new_track = ObstacleTrack(
                    obstacle_id=self.next_track_id,
                    first_seen_time=current_time,
                    last_seen_time=current_time
                )
                new_track.update(
                    detection.pos,
                    detection.velocity,
                    detection.confidence,
                    current_time
                )
                self.obstacle_tracks[self.next_track_id] = new_track
                self.next_track_id += 1
    
    def compute_dynamic_field(self, 
                             robot_pos: np.ndarray,
                             robot_vel: np.ndarray,
                             desired_vel: np.ndarray) -> np.ndarray:
        """
        Compute dynamic safety gradient
        This replaces static potential field with real-time updates
        
        Args:
            robot_pos: Current robot position
            robot_vel: Current robot velocity
            desired_vel: Desired velocity from skill layer
        
        Returns:
            Safety gradient (repulsive force)
        """
        safety_gradient = np.zeros(2)
        max_repulsion = 0.0
        
        # 1. Compute repulsive forces from all tracked obstacles
        for track in self.obstacle_tracks.values():
            if track.confidence < 0.3:
                continue
            
            # Use predicted position for moving obstacles
            obstacle_pos = track.predicted_position
            diff = robot_pos - obstacle_pos
            distance = np.linalg.norm(diff)
            
            # Check if in danger zone
            danger_distance = track.get_current_position()[0] * 0.1 + self.config.safety_margin
            
            if distance < danger_distance + self.config.influence_radius:
                if distance < 0.01:
                    distance = 0.01
                
                # 1a. Repulsive force (stronger as distance decreases)
                repulsion_magnitude = self.adaptive_params['repel_strength'] * \
                                     track.confidence / (distance ** 2 + 0.1)
                repulsion_force = (diff / distance) * repulsion_magnitude
                safety_gradient += repulsion_force
                max_repulsion = max(max_repulsion, repulsion_magnitude)
                
                # 1b. Vortex field for smooth obstacle avoidance
                tangent = np.array([-diff[1], diff[0]]) / (distance + 0.01)
                
                # Choose tangent direction to help escape
                if np.dot(tangent, robot_vel) < 0:
                    tangent = -tangent
                
                vortex_magnitude = self.adaptive_params['vortex_strength'] * \
                                  track.confidence / (distance + 0.1)
                vortex_force = tangent * vortex_magnitude
                safety_gradient += vortex_force * self.config.vortex_persistence
        
        # 2. Detect if stuck and add exploration force
        self.is_stuck = self.stuck_detector.update(robot_pos, robot_vel, 0)
        
        if self.is_stuck:
            exploration_force = self._generate_exploration_force(
                robot_vel, desired_vel, safety_gradient
            )
            safety_gradient += exploration_force
            self.escape_mode = True
        else:
            self.escape_mode = False
        
        # 3. Adapt parameters based on current state
        self._adapt_parameters(safety_gradient, robot_vel, max_repulsion)
        
        # 4. Calculate danger level
        self.danger_level = min(1.0, np.linalg.norm(safety_gradient) / 10.0)
        
        # Record for analysis
        self.gradient_history.append(safety_gradient.copy())
        self.danger_history.append(self.danger_level)
        
        self.current_safety_gradient = safety_gradient.copy()
        
        return safety_gradient
    
    def _generate_exploration_force(self, 
                                    robot_vel: np.ndarray,
                                    desired_vel: np.ndarray,
                                    current_gradient: np.ndarray) -> np.ndarray:
        """
        Generate exploration force to escape local minimum
        Multiple strategies combined
        
        Args:
            robot_vel: Current velocity
            desired_vel: Desired velocity from task layer
            current_gradient: Current safety gradient
        
        Returns:
            Exploration force
        """
        exploration_force = np.zeros(2)
        
        # Strategy 1: Random perturbation (30%)
        random_force = np.random.randn(2)
        random_force = random_force / (np.linalg.norm(random_force) + 1e-6) * \
                      self.adaptive_params['exploration_force_magnitude'] * 0.3
        exploration_force += random_force
        
        # Strategy 2: Perpendicular to current velocity (40%)
        if np.linalg.norm(robot_vel) > 0.05:
            perpendicular = np.array([-robot_vel[1], robot_vel[0]])
            perpendicular = perpendicular / (np.linalg.norm(perpendicular) + 1e-6)
            perp_force = perpendicular * self.adaptive_params['exploration_force_magnitude'] * 0.4
            exploration_force += perp_force
        
        # Strategy 3: Towards desired direction (30%)
        if np.linalg.norm(desired_vel) > 0.01:
            desired_direction = desired_vel / (np.linalg.norm(desired_vel) + 1e-6)
            desired_force = desired_direction * self.adaptive_params['exploration_force_magnitude'] * 0.3
            exploration_force += desired_force
        
        return exploration_force
    
    def _adapt_parameters(self, gradient: np.ndarray, 
                         robot_vel: np.ndarray,
                         max_repulsion: float):
        """
        Adapt control parameters based on current situation
        
        Args:
            gradient: Current safety gradient
            robot_vel: Current velocity
            max_repulsion: Maximum repulsion magnitude
        """
        gradient_magnitude = np.linalg.norm(gradient)
        velocity_magnitude = np.linalg.norm(robot_vel)
        
        # If stuck, increase attraction and reduce repulsion
        if self.is_stuck:
            self.adaptive_params['repel_strength'] *= 0.95
            self.adaptive_params['vortex_strength'] *= 1.05
        
        # If very close to obstacles, increase repulsion
        elif max_repulsion > 5.0:
            self.adaptive_params['repel_strength'] *= 1.02
        
        # If moving smoothly, gradually restore defaults
        else:
            self.adaptive_params['repel_strength'] *= 0.98
            self.adaptive_params['vortex_strength'] *= 0.98
        
        # Clamp parameters
        self.adaptive_params['repel_strength'] = np.clip(
            self.adaptive_params['repel_strength'], 2.0, 10.0
        )
        self.adaptive_params['vortex_strength'] = np.clip(
            self.adaptive_params['vortex_strength'], 1.0, 5.0
        )
        
        # Record adjustment
        self.param_adjustment_history.append({
            'repel_strength': self.adaptive_params['repel_strength'],
            'vortex_strength': self.adaptive_params['vortex_strength'],
            'gradient_magnitude': gradient_magnitude,
            'is_stuck': self.is_stuck
        })
    
    def blend_velocities(self, desired_vel: np.ndarray, 
                        safety_gradient: np.ndarray,
                        danger_level: float) -> Tuple[np.ndarray, bool]:
        """
        Intelligently blend desired velocity with safety gradient
        
        Args:
            desired_vel: Desired velocity from task layer
            safety_gradient: Safety gradient from instinct layer
            danger_level: Current danger level (0-1)
        
        Returns:
            (final_velocity, override_flag)
        """
        override_flag = False
        
        # If danger level is high, prioritize safety
        if danger_level > 0.7:
            # Safety takes priority
            final_velocity = desired_vel * 0.3 + safety_gradient * 0.7
            override_flag = True
            self.override_events.append({
                'time': len(self.override_events),
                'danger_level': danger_level,
                'reason': 'high_danger'
            })
        
        elif danger_level > 0.4:
            # Balanced blend
            final_velocity = desired_vel * 0.6 + safety_gradient * 0.4
        
        else:
            # Follow desired velocity mostly
            final_velocity = desired_vel * 0.9 + safety_gradient * 0.1
        
        return final_velocity, override_flag
    
    def get_danger_level(self) -> float:
        """Get current danger level (0-1)"""
        return self.danger_level
    
    def get_obstacle_count(self) -> int:
        """Get number of tracked obstacles"""
        return len(self.obstacle_tracks)
    
    def get_moving_obstacle_count(self) -> int:
        """Get number of moving obstacles"""
        return sum(1 for track in self.obstacle_tracks.values() if track.is_moving)
    
    def get_stats(self) -> Dict:
        """Get statistics about instinct layer"""
        return {
            'total_obstacles': len(self.obstacle_tracks),
            'moving_obstacles': self.get_moving_obstacle_count(),
            'is_stuck': self.is_stuck,
            'escape_mode': self.escape_mode,
            'danger_level': self.danger_level,
            'avg_gradient_magnitude': np.mean([np.linalg.norm(g) for g in self.gradient_history]) 
                                      if self.gradient_history else 0,
            'override_events': len(self.override_events),
            'repel_strength': self.adaptive_params['repel_strength'],
            'vortex_strength': self.adaptive_params['vortex_strength']
        }
    
    def reset(self):
        """Reset instinct layer"""
        self.obstacle_tracks.clear()
        self.stuck_detector.reset()
        self.current_safety_gradient = np.zeros(2)
        self.danger_level = 0.0
        self.is_stuck = False
        self.escape_mode = False
        self.gradient_history.clear()
        self.danger_history.clear()
        self.override_events.clear()
        self.adaptive_params = self.config.__dict__.copy()


# Example usage
if __name__ == "__main__":
    from sensor_simulator import SensorReading
    
    # Create instinct layer
    config = DynamicInstinctConfig(
        repel_strength=5.0,
        vortex_strength=3.0,
        safety_margin=1.0
    )
    instinct = DynamicInstinctLayer(config)
    
    # Simulate
    robot_pos = np.array([0.0, 0.0])
    robot_vel = np.array([0.1, 0.0])
    desired_vel = np.array([0.5, 0.0])
    
    # Create fake sensor readings
    fake_readings = [
        SensorReading(
            pos=np.array([1.0, 0.0]),
            radius=0.3,
            velocity=np.array([0.0, 0.0]),
            confidence=0.8,
            distance=1.0,
            angle=0.0,
            timestamp=0.0
        )
    ]
    
    for step in range(100):
        current_time = step * 0.01
        
        # Update obstacle map
        instinct.update_obstacle_map(fake_readings, current_time)
        
        # Compute safety gradient
        safety_gradient = instinct.compute_dynamic_field(
            robot_pos, robot_vel, desired_vel
        )
        
        # Blend velocities
        final_vel, override = instinct.blend_velocities(
            desired_vel, safety_gradient, instinct.danger_level
        )
        
        # Update position
        robot_pos += final_vel * 0.01
        robot_vel = final_vel
        
        if step % 20 == 0:
            stats = instinct.get_stats()
            print(f"Step {step}: danger={stats['danger_level']:.2f}, "
                  f"obstacles={stats['total_obstacles']}, "
                  f"stuck={stats['is_stuck']}, override={override}")
