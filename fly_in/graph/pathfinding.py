from collections import deque
from heapq import heappop, heappush

from fly_in.graph.graph import Graph
from fly_in.models import Connection, ZoneType


class Pathfinder:
    """ Find paths through the drone network."""

    def __init__(self, graph: Graph) -> None:
        """ Store the graph used for pathfinding."""
        self.graph = graph

    def dijkstra(self, excluded_links: set[str] | None = None) -> list[str]:
        """ Find the lowest-cost path from start to end"""
        if excluded_links is None:
            excluded_links = set()

        start = self.graph.start.name
        end = self.graph.end.name

        distances: dict[str, tuple[float, int]] = {
            name: (float("inf"), 0)
            for name in self.graph.zones
        }

        queue: list[tuple[int, int, str]] = []
        previous: dict[str, str] = {}

        distances[start] = (0, 0)
        heappush(queue, (0, 0, start))

        while queue:
            current_cost, current_priority, current_name = heappop(queue)
            if (current_cost, current_priority) > distances[current_name]:
                continue
            if current_name == end:
                break
            current_zone = self.graph.zones[current_name]

            for neighbor, connection in self.graph.neighbors(current_zone):
                if connection.name in excluded_links:
                    continue

                new_cost = current_cost + self.graph.cost(neighbor)

                new_priority = current_priority
                if neighbor.zone_type == ZoneType.PRIORITY:
                    new_priority -= 1

                new_distance = (new_cost, new_priority)

                if new_distance < distances[neighbor.name]:
                    distances[neighbor.name] = new_distance
                    previous[neighbor.name] = current_name
                    heappush(queue, (new_cost, new_priority, neighbor.name))

        if distances[end][0] == float("inf"):
            return []

        path: list[str] = []
        current = end

        while current != start:
            path.append(current)
            current = previous[current]

        path.append(start)
        path.reverse()

        return path

    def get_path_connections(self, path: list[str]) -> list[Connection]:
        """Return the connections used by a path."""
        connections: list[Connection] = []

        for a, b in zip(path, path[1:]):
            zone = self.graph.zones[a]

            for neighbor, connection in self.graph.neighbors(zone):
                if neighbor.name == b:
                    connections.append(connection)
                    break

        return connections

    def find_paths(self, max_paths: int = 20, max_searches: int = 200) -> list[list[str]]:
        """Find the shortest path and alternative routes."""
        paths: list[list[str]] = []

        queue: deque[frozenset[str]] = deque([frozenset()])
        seen: set[frozenset[str]] = {frozenset()}
        searches = 0

        while queue and len(paths) < max_paths and searches < max_searches:
            excluded = queue.popleft()
            searches += 1

            path = self.dijkstra(set(excluded))

            if not path:
                continue

            if path not in paths:
                paths.append(path)

            for connection in self.get_path_connections(path):
                new_exclude = excluded | {connection.name}

                if new_exclude not in seen:
                    seen.add(new_exclude)
        
                    queue.append(new_exclude)
        paths.sort(key=self.path_cost)
        return paths

    def path_cost(self, path: list[str]) -> int:
        """Return the total number of turns required by a path."""
        return sum(
            self.graph.cost(self.graph.zones[name])
            for name in path[1:]
        )