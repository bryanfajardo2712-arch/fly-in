import sys

from fly_in.graph.graph import Graph
from fly_in.parsing.map_parser import MapParser
from fly_in.visual.pygame_render import DroneDemo


def main() -> None:
    """Parse a map and show it in a window."""
    path = sys.argv[1] if len(sys.argv) > 1 else "maps/mapa1.txt"
    zones, connections, nb_drones = MapParser().parse(path)
    DroneDemo(Graph(zones, connections), nb_drones).run()


if __name__ == "__main__":
    main()