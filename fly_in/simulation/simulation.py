from fly_in.graph.graph import Graph
from fly_in.models import Drone, ZoneRol


class Simulation:
    """Manage drone movements through the network"""

    def __init__(
            self, 
            graph: Graph,
            drones: list[Drone]
    ) -> None:
        """Initialize the simulation state."""
        self.graph = graph
        self.drones = drones
        self.turn = 0

    @property
    def finished(self) -> bool:
        """Return whether all drones have reached the destination."""
        return all(drone.finished for drone in self.drones)

    def step(self) -> None:
        """Execute one simulation turn."""
        if self.finished:
            return

        self.turn += 1

        for drone in self.drones:
            if not drone.finished:
                drone.path_index += 1

    def get_occupancy(self) -> dict[str, int]:
        """Return the current occupancy of each zone."""
        occupancy: dict[str, int] = {
            name: 0 for name in self.graph.zones
        }

        for drone in self.drones:
            occupancy[drone.current_zone] += 1

        return occupancy