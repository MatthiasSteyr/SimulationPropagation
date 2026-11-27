# Supply Chain Disruption Simulation

This project is an Interactive Supply Chain Disruption Simulation designed to model and visualize the effects of disruptions in supply chains. It utilizes various Python libraries to create a dynamic and interactive user experience.

## Project Structure

- **app.py**: Main entry point of the application. Initializes the Dash app and handles user interactions.
- **network_generator.py**: Contains the `NetworkGenerator` class for creating different network topologies using NetworkX.
- **simulation_engine.py**: Defines the `SimulationEngine` class that manages the simulation logic with SimPy.
- **metrics.py**: Exports the `Metrics` class for computing and storing resilience metrics after the simulation.
- **visualization.py**: Contains the `Visualization` class for real-time visualization of the supply chain network using Dash Cytoscape.
- **config.py**: Configuration settings for the application, including default values and constants.
- **requirements.txt**: Lists required Python packages for the project.

## Setup Instructions

1. Clone the repository:
   ```
   git clone <repository-url>
   cd supply-chain-disruption-simulation
   ```

2. Install the required packages:
   ```
   pip install -r requirements.txt
   ```

3. Run the application:
   ```
   python app.py
   ```

## Usage Guidelines

- Upon running the application, users can interact with the simulation through the Dash interface.
- Users can select different network topologies and adjust parameters for the simulation.
- The application visualizes the supply chain network and updates in real-time based on user inputs and simulation state.

## Features

- Interactive simulation of supply chain disruptions.
- Visualization of different network topologies.
- Real-time updates and metrics display.
- Configurable parameters for customized simulations.

## Acknowledgments

This project leverages the following libraries:
- **NetworkX**: For network generation and manipulation.
- **SimPy**: For discrete-event simulation.
- **Dash**: For building the web application interface.
- **Plotly**: For interactive visualizations.
- **Pandas**: For data manipulation and analysis.