from heapq import heappush, heappop
from fly_in.graph.graph import Graph


class Pathfinder:
    """ Find paths through the drone network."""

    def __init__(self, graph: Graph) -> None:
        """ Store the graph used for pathfinding."""
        self.graph = graph

    def dijkstra(self) -> list[str]:
        """ Find the lowest-cost path from start to end"""
        start = self.graph.start.name
        end = self.graph.end.name

        distances: dict[str, float] = {
            name: float("inf")
            for name in self.graph.zones
        }

        previous: dict[str, str] = {}
        queue: list[tuple[int, str]] = []

        distances[start] = 0
        heappush(queue, (0, start))

        while queue:
            current_cost, current_name = heappop(queue)
            if current_cost > distances[current_name]:
                continue
            if current_name == end:
                break
            current_zone = self.graph.zones[current_name]

            for neighbor, _ in self.graph.neighbors(current_zone):
                new_cost = current_cost + self.graph.cost(neighbor)

                if new_cost < distances[neighbor.name]:
                    distances[neighbor.name] = new_cost
                    previous[neighbor.name] = current_name
                    heappush(queue, (new_cost, neighbor.name))

        if distances[end] == float("inf"):
            return []

        path: list[str] = []
        current = end

        while current != start:
            path.append(current)
            current = previous[current]

        path.append(start)
        path.reverse()

        return path
    