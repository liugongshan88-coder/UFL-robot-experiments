"""
Adaptive Skill Layer
Computes desired velocity based on task goals and adapts parameters based on environment complexity
"""

import numpy as np
from typing import Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class SkillLayerConfig:
    """Configuration for skill layer"""
    base_kp: float = 1.5  # Base proportional gain
    min_kp: float = 0.5   # Minimum gain (complex environment)
    max_kp: float = 2.0   # Maximum gain (simple environment)
    adaptation_rate: float = 0.1
    max_velocity: float = 1.0
    max_acceleration: float = 0.5


class AdaptiveSkillLayer:
    """
    Adaptive skill layer that:
    - Computes desired velocity towards target
    - Adapts control gains based on environment complexity
    - Respects velocity and acceleration limits
    """
    
    def __init__(self, config: Optional[SkillLayerConfig] = None):
        """
        Initialize skill layer
        
        Args:
            config: Configuration object
        """
        self.config = config or SkillLayerConfig()
        self.current_kp = self.config.base_kp
        self.last_velocity = np.zeros(2)
        self.adaptation_history = []
    
    def compute_command(self, 
                       current_pos: np.ndarray,
                       target_pos: np.ndarray,
                       environmental_complexity: float = 0.5,
                       current_velocity: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Compute desired velocity command
        
        Args:
            current_pos: Current robot position
            target_pos: Target position
            environmental_complexity: Complexity metric (0-1)
                0 = simple (open space)
                1 = complex (many obstacles)
            current_velocity: Current velocity (for acceleration limiting)
        
        Returns:
            Desired velocity command
        """
        if current_velocity is None:
            current_velocity = np.zeros(2)
        
        # 1. Compute error vector
        error = target_pos - current_pos
        distance_to_target = np.linalg.norm(error)
        
        # If very close to target, reduce velocity
        if distance_to_target < 0.1:
            return np.zeros(2)
        
        # Normalize error direction
        direction = error / (distance_to_target + 1e-6)
        
        # 2. Adapt gain based on environment complexity
        self._adapt_gain(environmental_complexity)
        
        # 3. Compute desired velocity
        desired_speed = self.current_kp * distance_to_target
        desired_speed = np.clip(desired_speed, 0, self.config.max_velocity)
        
        desired_velocity = direction * desired_speed
        
        # 4. Apply acceleration limiting
        desired_velocity = self._limit_acceleration(desired_velocity, current_velocity)
        
        # 5. Record for analysis
        self.adaptation_history.append({
            'kp': self.current_kp,
            'complexity': environmental_complexity,
            'desired_velocity': desired_velocity.copy(),
            'distance_to_target': distance_to_target
        })
        
        self.last_velocity = desired_velocity.copy()
        
        return desired_velocity
    
    def _adapt_gain(self, environmental_complexity: float):
        """
        Adapt proportional gain based on environment complexity
        
        Complex environment → Lower gain (more careful)
        Simple environment → Higher gain (more aggressive)
        """
        # Target gain based on complexity
        if environmental_complexity > 0.7:
            # Complex environment: reduce gain
            target_kp = self.config.base_kp * 0.7
        elif environmental_complexity < 0.3:
            # Simple environment: increase gain
            target_kp = self.config.base_kp * 1.3
        else:
            # Medium complexity: use base gain
            target_kp = self.config.base_kp
        
        # Clamp to bounds
        target_kp = np.clip(target_kp, self.config.min_kp, self.config.max_kp)
        
        # Smooth adaptation (exponential moving average)
        self.current_kp = (1 - self.config.adaptation_rate) * self.current_kp + \
                         self.config.adaptation_rate * target_kp
    
    def _limit_acceleration(self, desired_velocity: np.ndarray, 
                           current_velocity: np.ndarray) -> np.ndarray:
        """
        Limit acceleration to ensure smooth motion
        
        Args:
            desired_velocity: Desired velocity
            current_velocity: Current velocity
        
        Returns:
            Limited velocity
        """
        velocity_change = desired_velocity - current_velocity
        velocity_change_magnitude = np.linalg.norm(velocity_change)
        
        if velocity_change_magnitude > self.config.max_acceleration:
            # Scale down the change
            velocity_change = velocity_change / velocity_change_magnitude * self.config.max_acceleration
        
        limited_velocity = current_velocity + velocity_change
        
        # Also limit magnitude
        speed = np.linalg.norm(limited_velocity)
        if speed > self.config.max_velocity:
            limited_velocity = limited_velocity / speed * self.config.max_velocity
        
        return limited_velocity
    
    def estimate_environmental_complexity(self, 
                                         sensor_readings,
                                         distance_to_target: float) -> float:
        """
        Estimate environmental complexity from sensor data
        
        Factors:
        - Number of obstacles
        - Obstacle density
        - Obstacle proximity
        - Distance to target
        
        Args:
            sensor_readings: List of sensor readings
            distance_to_target: Distance to goal
        
        Returns:
            Complexity metric (0-1)
        """
        if not sensor_readings:
            return 0.0
        
        num_obstacles = len(sensor_readings)
        
        # Factor 1: Obstacle count (normalized)
        obstacle_factor = min(1.0, num_obstacles / 10.0)
        
        # Factor 2: Obstacle proximity (average distance)
        distances = [r.distance for r in sensor_readings]
        avg_distance = np.mean(distances) if distances else 5.0
        proximity_factor = 1.0 - np.clip(avg_distance / 3.0, 0, 1)
        
        # Factor 3: Obstacle density (obstacles per unit area around robot)
        close_obstacles = sum(1 for d in distances if d < 1.5)
        density_factor = min(1.0, close_obstacles / 5.0)
        
        # Factor 4: Target distance (far targets = simpler navigation)
        distance_factor = min(1.0, 5.0 / (distance_to_target + 1.0))
        
        # Weighted combination
        complexity = (
            0.3 * obstacle_factor +
            0.3 * proximity_factor +
            0.2 * density_factor +
            0.2 * distance_factor
        )
        
        return np.clip(complexity, 0.0, 1.0)
    
    def reset(self):
        """Reset skill layer state"""
        self.current_kp = self.config.base_kp
        self.last_velocity = np.zeros(2)
        self.adaptation_history = []
    
    def get_adaptation_stats(self) -> Dict:
        """Get statistics about adaptation"""
        if not self.adaptation_history:
            return {
                'avg_kp': self.config.base_kp,
                'min_kp': self.config.base_kp,
                'max_kp': self.config.base_kp,
                'avg_complexity': 0.0
            }
        
        kps = [h['kp'] for h in self.adaptation_history]
        complexities = [h['complexity'] for h in self.adaptation_history]
        
        return {
            'avg_kp': np.mean(kps),
            'min_kp': np.min(kps),
            'max_kp': np.max(kps),
            'avg_complexity': np.mean(complexities),
            'min_complexity': np.min(complexities),
            'max_complexity': np.max(complexities),
            'num_adaptations': len(self.adaptation_history)
        }


class SkillLayerWithLearning(AdaptiveSkillLayer):
    """
    Extended skill layer with learning capability
    Learns optimal parameters from experience
    """
    
    def __init__(self, config: Optional[SkillLayerConfig] = None):
        """Initialize with learning"""
        super().__init__(config)
        self.experience_buffer = []
        self.learned_params = {}
    
    def record_experience(self, 
                         complexity: float,
                         success: bool,
                         path_length: float,
                         time_taken: float):
        """
        Record experience for learning
        
        Args:
            complexity: Environmental complexity
            success: Whether task succeeded
            path_length: Length of path taken
            time_taken: Time to complete task
        """
        self.experience_buffer.append({
            'complexity': complexity,
            'success': success,
            'path_length': path_length,
            'time_taken': time_taken,
            'kp_used': self.current_kp
        })
    
    def learn_from_experience(self):
        """
        Learn optimal parameters from experience buffer
        """
        if len(self.experience_buffer) < 10:
            return  # Need minimum experience
        
        # Group experiences by complexity
        complexity_bins = {}
        for exp in self.experience_buffer:
            complexity_bin = int(exp['complexity'] * 10) / 10.0
            if complexity_bin not in complexity_bins:
                complexity_bins[complexity_bin] = []
            complexity_bins[complexity_bin].append(exp)
        
        # Learn optimal Kp for each complexity level
        for complexity_bin, experiences in complexity_bins.items():
            # Find most successful experiences
            successful = [e for e in experiences if e['success']]
            
            if successful:
                avg_kp = np.mean([e['kp_used'] for e in successful])
                self.learned_params[complexity_bin] = avg_kp
    
    def get_learned_kp(self, complexity: float) -> Optional[float]:
        """Get learned Kp for given complexity"""
        if not self.learned_params:
            return None
        
        # Find closest complexity bin
        closest_bin = min(self.learned_params.keys(), 
                         key=lambda x: abs(x - complexity))
        
        return self.learned_params[closest_bin]


# Example usage
if __name__ == "__main__":
    from sensor_simulator import SensorReading
    
    # Create skill layer
    config = SkillLayerConfig(base_kp=1.5, max_velocity=1.0)
    skill_layer = AdaptiveSkillLayer(config)
    
    # Simulate
    current_pos = np.array([0.0, 0.0])
    target_pos = np.array([5.0, 5.0])
    current_vel = np.zeros(2)
    
    for step in range(100):
        # Simulate varying complexity
        complexity = 0.3 + 0.4 * np.sin(step / 20.0)
        
        # Compute command
        desired_vel = skill_layer.compute_command(
            current_pos, target_pos, complexity, current_vel
        )
        
        # Update position
        current_pos += desired_vel * 0.01
        current_vel = desired_vel
        
        if step % 10 == 0:
            distance = np.linalg.norm(target_pos - current_pos)
            print(f"Step {step}: pos={current_pos}, kp={skill_layer.current_kp:.2f}, "
                  f"complexity={complexity:.2f}, distance={distance:.2f}")
    
    # Print statistics
    stats = skill_layer.get_adaptation_stats()
    print("\nAdaptation Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value:.3f}")
