import sys
from fly_in.graph.graph import Graph
from fly_in.parsing.map_parser import MapParser


def main() -> None:
    """ Parse a map and print a summary of its grpah."""
    path = sys.argv[1] if len(sys.argv) > 1 else "maps/mapa1.txt"
    zones, connections, nb_drones = MapParser().parse(path)
    graph = Graph(zones, connections)
    print(f"drones: {nb_drones}")
    print(f"start: {graph.start.name} end: {graph.end.name}")
    for zone in zones:
        near = [(o.name, graph.cost(o)) for o, _ in graph.neighbors(zone)]
        print(f"{zone.name} -> {near}")
    print("reachable:", graph.is_reachable())


if __name__ == "__main__":
    main()
