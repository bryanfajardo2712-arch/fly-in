from fly_in.parsing.map_parser import MapParser
from fly_in.graph.graph import Graph
from fly_in.graph.pathfinding import Pathfinder


def main() -> None:
    zones, connections, nb_drones = MapParser().parse("maps/mapa1.txt")

    graph = Graph(zones, connections)
    pathfinder = Pathfinder(graph)

    path = pathfinder.dijkstra()

    if not path:
        print("No path found.")
        return

    total_cost = 0

    for name in path[1:]:
        zone = graph.zones[name]
        total_cost += graph.cost(zone)

    print("Path:", path)
    print("Route:", " -> ".join(path))
    print("Total connections:", len(path) - 1)
    print("Total turns:", total_cost)
    print("Total drones:", nb_drones)


if __name__ == "__main__":
    main()