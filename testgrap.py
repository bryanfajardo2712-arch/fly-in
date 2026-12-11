from fly_in.graph.graph import Graph
from fly_in.graph.pathfinding import Pathfinder
from fly_in.models import Drone
from fly_in.parsing.map_parser import MapParser
from fly_in.simulation.simulation import Simulation


def main() -> None:
    zones, connections, nb_drones = MapParser().parse("maps/mapa1.txt")

    graph = Graph(zones, connections)
    pathfinder = Pathfinder(graph)

    path = pathfinder.dijkstra()

    if not path:
        print("No path found.")
        return

    drones = [
        Drone(id=i + 1, path=path)
        for i in range(nb_drones)
    ]

    simulation = Simulation(graph, drones)

    while not simulation.finished:
        simulation.step()

        print(f"Turn {simulation.turn}")

        for drone in simulation.drones:
            print(f"D{drone.id}: {drone.current_zone}")

    print(f"Total turns: {simulation.turn}")


if __name__ == "__main__":
    main()