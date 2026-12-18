from fly_in.graph.graph import Graph
from fly_in.graph.pathfinding import Pathfinder
from fly_in.models import Drone
from fly_in.simulation.simulation import Simulation

class Planner:
    """Find efficiente drone distributions."""

    def __init__(self, graph: Graph, nb_drones: int) -> None:
        """Initialize the planer."""
        self.graph = graph
        self.nb_drones = nb_drones
        self.pathfinder = self.pathfinder(graph)
        self.paths = self.pathfinder.find_paths()