"""
Realistic Sensor Simulator
Simulates real-world sensor limitations: FOV, range, noise, update rate
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from .environment_simulator import Obstacle


@dataclass
class SensorReading:
    """Represents a single sensor reading"""
    pos: np.ndarray
    radius: float
    velocity: Optional[np.ndarray]
    confidence: float
    distance: float
    angle: float
    timestamp: float
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'pos': self.pos.tolist(),
            'radius': self.radius,
            'velocity': self.velocity.tolist() if self.velocity is not None else None,
            'confidence': self.confidence,
            'distance': self.distance,
            'angle': self.angle,
            'timestamp': self.timestamp
        }


class RealisticSensor:
    """
    Realistic sensor model with:
    - Limited field of view (FOV)
    - Limited detection range
    - Update rate limitation
    - Position and radius noise
    - Velocity estimation noise
    - Confidence estimation
    """
    
    def __init__(self, fov_degrees: float = 120, 
                 detection_range: float = 3.0,
                 update_rate_hz: float = 10,
                 position_noise_std: float = 0.1,
                 radius_noise_std: float = 0.05,
                 velocity_noise_std: float = 0.05):
        """
        Initialize sensor
        
        Args:
            fov_degrees: Field of view in degrees
            detection_range: Maximum detection range in meters
            update_rate_hz: Sensor update frequency in Hz
            position_noise_std: Standard deviation of position noise
            radius_noise_std: Standard deviation of radius noise
            velocity_noise_std: Standard deviation of velocity noise
        """
        self.fov = np.radians(fov_degrees)
        self.range = detection_range
        self.update_rate = update_rate_hz
        self.update_period = 1.0 / update_rate_hz
        
        self.position_noise_std = position_noise_std
        self.radius_noise_std = radius_noise_std
        self.velocity_noise_std = velocity_noise_std
        
        self.last_update_time = -self.update_period
        self.last_scan_result: List[SensorReading] = []
        self.robot_position = np.zeros(2)
        self.robot_heading = 0.0
        
        # For velocity estimation
        self.previous_detections: Dict[int, Dict] = {}
    
    def set_robot_state(self, position: np.ndarray, heading: float = 0.0):
        """Set robot position and heading"""
        self.robot_position = np.array(position, dtype=float)
        self.robot_heading = heading
    
    def scan(self, obstacles: List[Obstacle], current_time: float) -> List[SensorReading]:
        """
        Perform a sensor scan
        
        Args:
            obstacles: List of obstacles in environment
            current_time: Current simulation time
        
        Returns:
            List of sensor readings (empty if update period not elapsed)
        """
        # Check update rate
        if current_time - self.last_update_time < self.update_period:
            return self.last_scan_result
        
        self.last_update_time = current_time
        readings: List[SensorReading] = []
        
        for obs in obstacles:
            # 1. Distance check
            diff = obs.pos - self.robot_position
            distance = np.linalg.norm(diff)
            
            if distance > self.range or distance < 0.01:
                continue
            
            # 2. FOV check
            angle_to_obs = np.arctan2(diff[1], diff[0])
            relative_angle = self._normalize_angle(angle_to_obs - self.robot_heading)
            
            if abs(relative_angle) > self.fov / 2:
                continue
            
            # 3. Add noise to position
            noisy_pos = obs.pos + np.random.randn(2) * self.position_noise_std
            
            # 4. Add noise to radius
            noisy_radius = obs.radius * (1 + np.random.randn() * self.radius_noise_std)
            noisy_radius = max(0.05, noisy_radius)  # Minimum radius
            
            # 5. Estimate velocity with noise
            estimated_velocity = None
            if obs.velocity is not None:
                estimated_velocity = obs.velocity + np.random.randn(2) * self.velocity_noise_std
            
            # 6. Calculate confidence based on distance
            # Closer objects have higher confidence
            confidence = min(1.0, 2.0 / (distance + 0.5))
            
            # Create reading
            reading = SensorReading(
                pos=noisy_pos,
                radius=noisy_radius,
                velocity=estimated_velocity,
                confidence=confidence,
                distance=distance,
                angle=relative_angle,
                timestamp=current_time
            )
            readings.append(reading)
        
        self.last_scan_result = readings
        self._update_velocity_estimates(readings, current_time)
        
        return readings
    
    def _normalize_angle(self, angle: float) -> float:
        """Normalize angle to [-pi, pi]"""
        while angle > np.pi:
            angle -= 2 * np.pi
        while angle < -np.pi:
            angle += 2 * np.pi
        return angle
    
    def _update_velocity_estimates(self, readings: List[SensorReading], current_time: float):
        """Update velocity estimates based on position history"""
        # This is a simplified velocity estimation
        # In a real system, this would use Kalman filtering
        
        for i, reading in enumerate(readings):
            # Find closest previous detection
            closest_prev = None
            min_distance = float('inf')
            
            for prev_id, prev_data in self.previous_detections.items():
                prev_pos = prev_data['pos']
                dist = np.linalg.norm(reading.pos - prev_pos)
                
                if dist < min_distance and dist < 0.5:  # Association threshold
                    min_distance = dist
                    closest_prev = prev_data
            
            if closest_prev is not None:
                dt = current_time - closest_prev['time']
                if dt > 0:
                    estimated_vel = (reading.pos - closest_prev['pos']) / dt
                    reading.velocity = estimated_vel
            
            # Store current reading for next iteration
            self.previous_detections[i] = {
                'pos': reading.pos.copy(),
                'time': current_time
            }
    
    def get_detection_stats(self) -> Dict:
        """Get statistics about current detections"""
        if not self.last_scan_result:
            return {
                'num_detections': 0,
                'avg_distance': 0,
                'avg_confidence': 0,
                'moving_obstacles': 0
            }
        
        readings = self.last_scan_result
        distances = [r.distance for r in readings]
        confidences = [r.confidence for r in readings]
        moving = sum(1 for r in readings if r.velocity is not None)
        
        return {
            'num_detections': len(readings),
            'avg_distance': np.mean(distances) if distances else 0,
            'min_distance': np.min(distances) if distances else 0,
            'max_distance': np.max(distances) if distances else 0,
            'avg_confidence': np.mean(confidences) if confidences else 0,
            'moving_obstacles': moving,
            'static_obstacles': len(readings) - moving
        }
    
    def get_fov_visualization(self) -> Dict:
        """Get FOV visualization data"""
        fov_angles = np.linspace(
            self.robot_heading - self.fov/2,
            self.robot_heading + self.fov/2,
            50
        )
        
        fov_arc = []
        for angle in fov_angles:
            x = self.robot_position[0] + self.range * np.cos(angle)
            y = self.robot_position[1] + self.range * np.sin(angle)
            fov_arc.append([x, y])
        
        return {
            'robot_pos': self.robot_position.tolist(),
            'fov_arc': fov_arc,
            'range': self.range,
            'fov_degrees': np.degrees(self.fov)
        }


class SensorArray:
    """
    Array of multiple sensors (e.g., LiDAR + Camera)
    """
    
    def __init__(self, sensors: List[RealisticSensor]):
        """
        Initialize sensor array
        
        Args:
            sensors: List of sensor objects
        """
        self.sensors = sensors
    
    def set_robot_state(self, position: np.ndarray, heading: float = 0.0):
        """Set robot state for all sensors"""
        for sensor in self.sensors:
            sensor.set_robot_state(position, heading)
    
    def scan_all(self, obstacles: List[Obstacle], current_time: float) -> List[SensorReading]:
        """
        Perform scan with all sensors and fuse results
        
        Args:
            obstacles: List of obstacles
            current_time: Current time
        
        Returns:
            Fused sensor readings
        """
        all_readings = []
        
        for sensor in self.sensors:
            readings = sensor.scan(obstacles, current_time)
            all_readings.extend(readings)
        
        # Simple fusion: remove duplicates (same obstacle detected by multiple sensors)
        fused_readings = self._fuse_readings(all_readings)
        
        return fused_readings
    
    def _fuse_readings(self, readings: List[SensorReading]) -> List[SensorReading]:
        """
        Fuse readings from multiple sensors
        Simple approach: average readings of same obstacle
        """
        if not readings:
            return []
        
        # Group readings by proximity
        groups = []
        used = set()
        
        for i, reading in enumerate(readings):
            if i in used:
                continue
            
            group = [reading]
            used.add(i)
            
            for j, other in enumerate(readings[i+1:], start=i+1):
                if j in used:
                    continue
                
                # If readings are close, they're probably the same obstacle
                if np.linalg.norm(reading.pos - other.pos) < 0.3:
                    group.append(other)
                    used.add(j)
            
            groups.append(group)
        
        # Average each group
        fused = []
        for group in groups:
            avg_pos = np.mean([r.pos for r in group], axis=0)
            avg_radius = np.mean([r.radius for r in group])
            avg_confidence = np.mean([r.confidence for r in group])
            avg_distance = np.mean([r.distance for r in group])
            avg_angle = np.mean([r.angle for r in group])
            
            # Velocity: use first non-None velocity
            velocity = None
            for r in group:
                if r.velocity is not None:
                    velocity = r.velocity
                    break
            
            fused_reading = SensorReading(
                pos=avg_pos,
                radius=avg_radius,
                velocity=velocity,
                confidence=avg_confidence,
                distance=avg_distance,
                angle=avg_angle,
                timestamp=group[0].timestamp
            )
            fused.append(fused_reading)
        
        return fused


# Example usage
if __name__ == "__main__":
    from environment_simulator import DynamicEnvironment
    
    # Create environment
    env = DynamicEnvironment()
    env.add_static_obstacle([1, 1], 0.5)
    env.add_moving_obstacle([0, 2], 0.3, [0.5, 0])
    
    # Create sensor
    sensor = RealisticSensor(fov_degrees=120, detection_range=3.0, update_rate_hz=10)
    sensor.set_robot_state([0, 0], heading=0)
    
    # Simulate
    for step in range(100):
        env.update(0.01)
        readings = sensor.scan(env.get_obstacles(), env.time)
        
        if step % 10 == 0:
            stats = sensor.get_detection_stats()
            print(f"Step {step}: {stats['num_detections']} detections, "
                  f"avg_dist={stats['avg_distance']:.2f}m, "
                  f"avg_conf={stats['avg_confidence']:.2f}")
