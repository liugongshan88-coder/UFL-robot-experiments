# UFL Dynamic Potential Field Robot Control Experiments

A comprehensive experimental framework for testing dynamic potential field-based robot navigation in uncertain environments.

## Overview

This project implements and validates the **three-layer control architecture** for robot navigation:

1. **Dynamic Instinct Layer** - Real-time potential field updates and safety control
2. **Adaptive Skill Layer** - Parameter adaptation based on environment complexity
3. **Task Management Layer** - High-level task planning and goal management

## Key Features

- ✅ **Dynamic Obstacle Handling** - Real-time obstacle detection and avoidance
- ✅ **Realistic Sensor Simulation** - Limited FOV, range, noise, and update rates
- ✅ **Local Minimum Escape** - Vortex field + exploration force strategies
- ✅ **Parameter Adaptation** - Automatic parameter adjustment based on environment
- ✅ **Comprehensive Evaluation** - 6 performance metrics + baseline comparison

## Project Structure

```
UFL-robot-experiments/
├── src/
│   ├── environment_simulator.py      # Dynamic environment simulation
│   ├── sensor_simulator.py           # Realistic sensor model
│   ├── dynamic_instinct_layer.py     # Core dynamic potential field
│   ├── adaptive_skill_layer.py       # Adaptive control parameters
│   ├── task_manager.py               # Task management layer
│   ├── three_layer_robot.py          # Integrated robot controller
│   └── utils.py                      # Utility functions
├── experiments/
│   ├── scenario_loader.py            # Scenario configuration
│   ├── main_experiment.py            # Main experiment runner
│   ├── baseline_methods.py           # Baseline implementations
│   └── scenarios/
│       ├── surprise_obstacle.yaml
│       ├── moving_maze.yaml
│       └── local_minimum_trap.yaml
├── tests/
│   ├── test_environment.py
│   ├── test_sensor.py
│   └── test_control.py
├── results/                          # Experiment results
├── visualizations/                   # Generated plots and videos
└── README.md
```

## Installation

```bash
# Clone repository
git clone https://github.com/liugongshan88-coder/UFL-robot-experiments.git
cd UFL-robot-experiments

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or venv\Scripts\activate  # Windows

# Install dependencies
pip install numpy scipy matplotlib pygame pyyaml
```

## Quick Start

```bash
# Run a single scenario
python experiments/main_experiment.py --scenario surprise_obstacle --visualize

# Run all scenarios
python experiments/main_experiment.py --scenario all

# Run with specific parameters
python experiments/main_experiment.py --scenario moving_maze --max_steps 5000 --dt 0.01

# Generate comparison report
python experiments/generate_report.py --format html
```

## Experimental Scenarios

### Scenario 1: Surprise Obstacle
Tests real-time reaction to suddenly appearing obstacles.

### Scenario 2: Moving Maze
Tests navigation through periodically moving obstacles.

### Scenario 3: Local Minimum Trap
Tests escape capability from local minima (U-shaped trap).

## Success Criteria

- **H1**: Dynamic method > 85% success rate (vs static < 60%) → 30% improvement
- **H2**: Local minimum escape rate > 90%
- **H3**: Adaptive parameters reduce safety violations by > 30%

## Performance Metrics

1. **Task Completion** - Success rate, completion time
2. **Safety** - Minimum obstacle distance, safety violations
3. **Efficiency** - Path length, optimality ratio
4. **Smoothness** - Jerk, velocity direction changes
5. **Adaptability** - Adaptation speed, parameter changes
6. **Comparison** - Improvement over baseline methods

## Timeline

| Week | Task | Deliverable |
|------|------|-------------|
| 1 | Framework setup | Basic environment + sensor simulation |
| 2 | Dynamic layer | Real-time potential field updates |
| 3 | Scenario testing | All three scenarios passing |
| 4 | Evaluation | Baseline comparison + report |
| 5 | Paper writing | Research paper draft |

## References

- Khatib, O. (1986). "Real-time obstacle avoidance for manipulators and mobile robots"
- Bar-Shalom, Y., Li, X. R., & Kirubarajan, T. (2001). "Estimation with Applications to Tracking and Navigation"

## Author

Gongshan Liu (liugongshan88@gmail.com)

## License

MIT License
