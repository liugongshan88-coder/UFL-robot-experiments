"""
Dynamic Environment Simulator
Simulates real-world uncertainty with dynamic obstacles, noise, and events
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
import json


@dataclass
class Obstacle:
    """Represents an obstacle in the environment"""
    pos: np.ndarray
    radius: float
    velocity: Optional[np.ndarray] = None
    obstacle_type: str = 'static'  # 'static', 'moving', 'dynamic'
    confidence: float = 1.0
    obstacle_id: int = -1
    
    def update(self, dt: float, boundary: Tuple[float, float, float, float]):
        """Update obstacle position if moving"""
        if self.velocity is not None and np.linalg.norm(self.velocity) > 0:
            self.pos = self.pos + self.velocity * dt
            
            # Boundary reflection
            min_x, max_x, min_y, max_y = boundary
            if self.pos[0] < min_x or self.pos[0] > max_x:
                self.velocity[0] *= -1
                self.pos[0] = np.clip(self.pos[0], min_x, max_x)
            if self.pos[1] < min_y or self.pos[1] > max_y:
                self.velocity[1] *= -1
                self.pos[1] = np.clip(self.pos[1], min_y, max_y)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization"""
        return {
            'pos': self.pos.tolist(),
            'radius': self.radius,
            'velocity': self.velocity.tolist() if self.velocity is not None else None,
            'type': self.obstacle_type,
            'confidence': self.confidence,
            'id': self.obstacle_id
        }


class DynamicEnvironment:
    """
    Dynamic environment simulator with realistic uncertainty
    
    Features:
    - Static and moving obstacles
    - Random obstacle generation
    - Boundary handling
    - Event-based obstacle creation
    """
    
    def __init__(self, width: float = 10.0, height: float = 10.0, 
                 random_obstacle_prob: float = 0.01):
        """
        Initialize environment
        
        Args:
            width: Environment width (meters)
            height: Environment height (meters)
            random_obstacle_prob: Probability of random obstacle generation per step
        """
        self.width = width
        self.height = height
        self.boundary = (-width/2, width/2, -height/2, height/2)
        
        self.obstacles: List[Obstacle] = []
        self.time = 0.0
        self.dt = 0.01
        self.step_count = 0
        
        self.random_obstacle_prob = random_obstacle_prob
        self.next_obstacle_id = 0
        
        # Event tracking
        self.events: List[Dict] = []
        self.scheduled_events: List[Dict] = []
    
    def add_static_obstacle(self, pos: np.ndarray, radius: float) -> int:
        """Add a static obstacle"""
        obs = Obstacle(
            pos=np.array(pos, dtype=float),
            radius=radius,
            velocity=None,
            obstacle_type='static',
            obstacle_id=self.next_obstacle_id
        )
        self.obstacles.append(obs)
        self.next_obstacle_id += 1
        return obs.obstacle_id
    
    def add_moving_obstacle(self, pos: np.ndarray, radius: float, 
                           velocity: np.ndarray) -> int:
        """Add a moving obstacle"""
        obs = Obstacle(
            pos=np.array(pos, dtype=float),
            radius=radius,
            velocity=np.array(velocity, dtype=float),
            obstacle_type='moving',
            obstacle_id=self.next_obstacle_id
        )
        self.obstacles.append(obs)
        self.next_obstacle_id += 1
        return obs.obstacle_id
    
    def schedule_event(self, event_type: str, time: float, **kwargs):
        """
        Schedule an event to occur at a specific time
        
        Event types:
        - 'appear': Obstacle suddenly appears
        - 'disappear': Obstacle disappears
        - 'velocity_change': Obstacle changes velocity
        """
        event = {
            'type': event_type,
            'time': time,
            'executed': False,
            **kwargs
        }
        self.scheduled_events.append(event)
    
    def _process_scheduled_events(self):
        """Process events scheduled for current time"""
        for event in self.scheduled_events:
            if event['executed']:
                continue
            
            if abs(self.time - event['time']) < self.dt / 2:
                event['executed'] = True
                
                if event['type'] == 'appear':
                    obs_id = self.add_moving_obstacle(
                        event['pos'],
                        event['radius'],
                        event.get('velocity', np.zeros(2))
                    )
                    self.events.append({
                        'type': 'appear',
                        'time': self.time,
                        'obstacle_id': obs_id,
                        'pos': event['pos']
                    })
                
                elif event['type'] == 'disappear':
                    obs_id = event['obstacle_id']
                    self.obstacles = [o for o in self.obstacles if o.obstacle_id != obs_id]
                    self.events.append({
                        'type': 'disappear',
                        'time': self.time,
                        'obstacle_id': obs_id
                    })
                
                elif event['type'] == 'velocity_change':
                    for obs in self.obstacles:
                        if obs.obstacle_id == event['obstacle_id']:
                            obs.velocity = np.array(event['new_velocity'])
                            break
    
    def _generate_random_obstacle(self):
        """Generate a random obstacle"""
        pos = np.random.uniform(
            [self.boundary[0], self.boundary[2]],
            [self.boundary[1], self.boundary[3]]
        )
        radius = np.random.uniform(0.2, 0.5)
        
        # 50% chance of moving
        if np.random.random() < 0.5:
            velocity = np.random.uniform(-0.5, 0.5, 2)
        else:
            velocity = None
        
        obs = Obstacle(
            pos=pos,
            radius=radius,
            velocity=velocity,
            obstacle_type='moving' if velocity is not None else 'static',
            obstacle_id=self.next_obstacle_id
        )
        self.obstacles.append(obs)
        self.next_obstacle_id += 1
    
    def update(self, dt: float, robot_position: Optional[np.ndarray] = None):
        """
        Update environment state
        
        Args:
            dt: Time step
            robot_position: Current robot position (for event triggering)
        """
        self.dt = dt
        self.time += dt
        self.step_count += 1
        
        # Process scheduled events
        self._process_scheduled_events()
        
        # Update obstacle positions
        for obs in self.obstacles:
            obs.update(dt, self.boundary)
        
        # Random obstacle generation (1% chance per step)
        if np.random.random() < self.random_obstacle_prob:
            self._generate_random_obstacle()
    
    def get_obstacles(self) -> List[Obstacle]:
        """Get list of all obstacles"""
        return self.obstacles.copy()
    
    def get_obstacle_at_id(self, obstacle_id: int) -> Optional[Obstacle]:
        """Get specific obstacle by ID"""
        for obs in self.obstacles:
            if obs.obstacle_id == obstacle_id:
                return obs
        return None
    
    def remove_obstacle(self, obstacle_id: int) -> bool:
        """Remove obstacle by ID"""
        initial_len = len(self.obstacles)
        self.obstacles = [o for o in self.obstacles if o.obstacle_id != obstacle_id]
        return len(self.obstacles) < initial_len
    
    def get_state(self) -> Dict:
        """Get complete environment state"""
        return {
            'time': self.time,
            'step_count': self.step_count,
            'obstacles': [obs.to_dict() for obs in self.obstacles],
            'events': self.events.copy()
        }
    
    def reset(self):
        """Reset environment"""
        self.obstacles = []
        self.time = 0.0
        self.step_count = 0
        self.events = []
        self.scheduled_events = []
        self.next_obstacle_id = 0
    
    def save_state(self, filepath: str):
        """Save environment state to file"""
        state = self.get_state()
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
    
    def load_state(self, filepath: str):
        """Load environment state from file"""
        with open(filepath, 'r') as f:
            state = json.load(f)
        
        self.reset()
        self.time = state['time']
        self.step_count = state['step_count']
        
        for obs_dict in state['obstacles']:
            obs = Obstacle(
                pos=np.array(obs_dict['pos']),
                radius=obs_dict['radius'],
                velocity=np.array(obs_dict['velocity']) if obs_dict['velocity'] else None,
                obstacle_type=obs_dict['type'],
                confidence=obs_dict['confidence'],
                obstacle_id=obs_dict['id']
            )
            self.obstacles.append(obs)
            self.next_obstacle_id = max(self.next_obstacle_id, obs.obstacle_id + 1)


# Example usage
if __name__ == "__main__":
    # Create environment
    env = DynamicEnvironment(width=10.0, height=10.0)
    
    # Add static obstacles
    env.add_static_obstacle([0, 0], 0.5)
    env.add_static_obstacle([2, 1], 0.3)
    
    # Add moving obstacle
    env.add_moving_obstacle([0, 2], 0.4, [0.5, 0.0])
    
    # Schedule an event
    env.schedule_event('appear', time=2.0, pos=[1, 1], radius=0.3, velocity=[0, 0])
    
    # Simulate
    for step in range(100):
        env.update(dt=0.01)
        if step % 10 == 0:
            print(f"Step {step}: {len(env.obstacles)} obstacles, time={env.time:.2f}s")
    
    print("\nFinal state:")
    print(f"Total obstacles: {len(env.obstacles)}")
    print(f"Total events: {len(env.events)}")
