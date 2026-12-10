from fly_in.parsing.map_parser import MapParser
from fly_in.graph.graph import Graph
from fly_in.graph.pathfinding import Pathfinder


def main() -> None:
    zones, connections, nb_drones = MapParser().parse("maps/mapa1.txt")

    graph = Graph(zones, connections)
    pathfinder = Pathfinder(graph)

    path = pathfinder.dijkstra()

    paths = pathfinder.find_paths()

    print(f"Total paths found: {len(paths)}")

    for i, path in enumerate(paths, start=1):
        cost = sum(
            graph.cost(graph.zones[name])
            for name in path[1:]
        )

        print(f"Path {i}: {' -> '.join(path)}")
        print(f"Cost: {cost} turns")


if __name__ == "__main__":
    main()