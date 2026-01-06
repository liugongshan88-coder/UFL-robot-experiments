"""
Experimental Scenarios
Three predefined scenarios to test different aspects of the system
"""

import numpy as np


class ScenarioLibrary:
    """Library of experimental scenarios"""
    
    @staticmethod
    def surprise_obstacle():
        """
        Scenario 1: Surprise Obstacle
        Tests real-time reaction to suddenly appearing obstacles
        
        Setup:
        - Robot starts at [-4, -4]
        - Target at [4, 4]
        - Obstacle suddenly appears at [0.5, 0.5] at t=3.0s
        """
        return {
            'name': 'surprise_obstacle',
            'description': 'Test real-time reaction to suddenly appearing obstacles',
            'start_pos': [-4.0, -4.0],
            'target_pos': [4.0, 4.0],
            'start_heading': 0.0,
            'static_obstacles': [
                {'pos': [-1.0, 1.0], 'radius': 0.6},
                {'pos': [2.0, 0.0], 'radius': 0.5}
            ],
            'moving_obstacles': [],
            'events': [
                {
                    'type': 'appear',
                    'time': 3.0,
                    'pos': [0.5, 0.5],
                    'radius': 0.6,
                    'velocity': [0.0, 0.0]
                }
            ],
            'max_steps': 2000,
            'expected_completion_time': 15.0
        }
    
    @staticmethod
    def moving_maze():
        """
        Scenario 2: Moving Maze
        Tests navigation through periodically moving obstacles
        
        Setup:
        - Robot starts at [-4, 0]
        - Target at [4, 0]
        - Three moving obstacles with different motion patterns:
          * Vertical oscillation
          * Horizontal oscillation
          * Diagonal motion
        """
        return {
            'name': 'moving_maze',
            'description': 'Test navigation through moving obstacles',
            'start_pos': [-4.0, 0.0],
            'target_pos': [4.0, 0.0],
            'start_heading': 0.0,
            'static_obstacles': [],
            'moving_obstacles': [
                {
                    'pos': [-2.0, 1.0],
                    'radius': 0.5,
                    'velocity': [0.0, 0.3]  # Vertical oscillation
                },
                {
                    'pos': [0.0, -1.0],
                    'radius': 0.4,
                    'velocity': [0.2, 0.0]  # Horizontal oscillation
                },
                {
                    'pos': [2.0, 0.5],
                    'radius': 0.5,
                    'velocity': [0.15, 0.15]  # Diagonal motion
                }
            ],
            'events': [],
            'max_steps': 2500,
            'expected_completion_time': 20.0
        }
    
    @staticmethod
    def local_minimum_trap():
        """
        Scenario 3: Local Minimum Trap
        Tests escape capability from local minima (U-shaped trap)
        
        Setup:
        - Robot starts at [0, -3]
        - Target at [0, 3]
        - U-shaped trap with:
          * Left obstacle at [-1.5, 0]
          * Right obstacle at [1.5, 0]
          * Top obstacle at [0, 1]
        This creates a local minimum where standard gradient descent fails
        """
        return {
            'name': 'local_minimum_trap',
            'description': 'Test escape from local minimum (U-shaped trap)',
            'start_pos': [0.0, -3.0],
            'target_pos': [0.0, 3.0],
            'start_heading': 0.0,
            'static_obstacles': [
                {
                    'pos': [-1.5, 0.0],
                    'radius': 0.8
                },
                {
                    'pos': [1.5, 0.0],
                    'radius': 0.8
                },
                {
                    'pos': [0.0, 1.0],
                    'radius': 1.0  # Top obstacle forming U-shape
                }
            ],
            'moving_obstacles': [],
            'events': [],
            'max_steps': 3000,
            'expected_completion_time': 25.0
        }
    
    @staticmethod
    def complex_dynamic_environment():
        """
        Scenario 4: Complex Dynamic Environment (Bonus)
        Combines multiple challenges
        """
        return {
            'name': 'complex_dynamic',
            'description': 'Complex environment with static, moving, and appearing obstacles',
            'start_pos': [-4.0, -4.0],
            'target_pos': [4.0, 4.0],
            'start_heading': 0.0,
            'static_obstacles': [
                {'pos': [-1.0, -1.0], 'radius': 0.5},
                {'pos': [1.0, 1.0], 'radius': 0.5},
                {'pos': [-2.0, 2.0], 'radius': 0.4},
                {'pos': [2.0, -2.0], 'radius': 0.4}
            ],
            'moving_obstacles': [
                {'pos': [0.0, 0.0], 'radius': 0.3, 'velocity': [0.3, 0.0]},
                {'pos': [-3.0, 0.0], 'radius': 0.3, 'velocity': [0.0, 0.3]}
            ],
            'events': [
                {'type': 'appear', 'time': 2.0, 'pos': [1.5, 1.5], 'radius': 0.4, 'velocity': [0.0, 0.0]},
                {'type': 'appear', 'time': 5.0, 'pos': [-1.5, -1.5], 'radius': 0.3, 'velocity': [0.2, 0.2]}
            ],
            'max_steps': 3000,
            'expected_completion_time': 30.0
        }
    
    @staticmethod
    def narrow_corridor():
        """
        Scenario 5: Narrow Corridor (Bonus)
        Tests precise navigation through narrow passages
        """
        return {
            'name': 'narrow_corridor',
            'description': 'Navigate through narrow corridors',
            'start_pos': [-4.0, 0.0],
            'target_pos': [4.0, 0.0],
            'start_heading': 0.0,
            'static_obstacles': [
                # Top wall
                {'pos': [-2.0, 1.5], 'radius': 0.3},
                {'pos': [0.0, 1.5], 'radius': 0.3},
                {'pos': [2.0, 1.5], 'radius': 0.3},
                # Bottom wall
                {'pos': [-2.0, -1.5], 'radius': 0.3},
                {'pos': [0.0, -1.5], 'radius': 0.3},
                {'pos': [2.0, -1.5], 'radius': 0.3}
            ],
            'moving_obstacles': [],
            'events': [],
            'max_steps': 2000,
            'expected_completion_time': 12.0
        }
    
    @staticmethod
    def get_scenario(scenario_name: str) -> dict:
        """Get scenario by name"""
        scenarios = {
            'surprise_obstacle': ScenarioLibrary.surprise_obstacle,
            'moving_maze': ScenarioLibrary.moving_maze,
            'local_minimum_trap': ScenarioLibrary.local_minimum_trap,
            'complex_dynamic': ScenarioLibrary.complex_dynamic_environment,
            'narrow_corridor': ScenarioLibrary.narrow_corridor
        }
        
        if scenario_name not in scenarios:
            raise ValueError(f"Unknown scenario: {scenario_name}")
        
        return scenarios[scenario_name]()
    
    @staticmethod
    def list_scenarios() -> list:
        """List all available scenarios"""
        return [
            'surprise_obstacle',
            'moving_maze',
            'local_minimum_trap',
            'complex_dynamic',
            'narrow_corridor'
        ]
    
    @staticmethod
    def get_scenario_description(scenario_name: str) -> str:
        """Get description of scenario"""
        scenario = ScenarioLibrary.get_scenario(scenario_name)
        return scenario['description']


# Example usage
if __name__ == "__main__":
    print("Available Scenarios:")
    print("=" * 50)
    
    for scenario_name in ScenarioLibrary.list_scenarios():
        scenario = ScenarioLibrary.get_scenario(scenario_name)
        print(f"\n{scenario_name.upper()}")
        print(f"Description: {scenario['description']}")
        print(f"Start: {scenario['start_pos']}")
        print(f"Target: {scenario['target_pos']}")
        print(f"Static obstacles: {len(scenario['static_obstacles'])}")
        print(f"Moving obstacles: {len(scenario['moving_obstacles'])}")
        print(f"Events: {len(scenario['events'])}")
