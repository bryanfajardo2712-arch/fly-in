from fly_in.graph.graph import Graph
from fly_in.graph.pathfinding import Pathfinder
from fly_in.models import Drone
from fly_in.parsing.map_parser import MapParser
from fly_in.simulation.simulation import Simulation


def main() -> None:
    zones, connections, nb_drones = MapParser().parse(
        "maps/mapa1.txt"
    )

    graph = Graph(zones, connections)
    pathfinder = Pathfinder(graph)

    path = pathfinder.dijkstra()

    if not path:
        print("No path found.")
        return

    print(f"Path: {' -> '.join(path)}")
    print(f"Path cost: {pathfinder.path_cost(path)}")
    print(f"Number of drones: {nb_drones}")

    drones = [
        Drone(id=i + 1, path=path)
        for i in range(nb_drones)
    ]

    simulation = Simulation(graph, drones)

    simulation.step()


    while not simulation.finished:
        simulation.step()

        print(f"\nTurn {simulation.turn}")

        for drone in simulation.drones:
            if drone.in_transit:
                print(
                    f"D{drone.id}: "
                    f"{drone.current_zone}-{drone.next_zone}"
                )
            else:
                print(f"D{drone.id}: {drone.current_zone}")

    print(f"\nTotal turns: {simulation.turn}")

if __name__ == "__main__":
    main()