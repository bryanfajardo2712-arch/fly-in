from collections import deque

from fly_in.models import Connection, Zone, ZoneRol, ZoneType


class Graph:
    """Network of zones and the connections between them"""
    def __init__(self, zones: list[Zone],
                 connections: list[Connection]) -> None:
        """Store the zones and build the neighbors of each one."""
        self.connections: list[Connection] = connections
        self.zones: dict[str, Zone] = {z.name: z for z in zones}
        self.adjacency: dict[str, list[tuple[Zone, Connection]]] = {
            z.name: [] for z in zones
        }
        for conn in connections:
            self.adjacency[conn.zone_a.name].append((conn.zone_b, conn))
            self.adjacency[conn.zone_b.name].append((conn.zone_a, conn))

        self.start: Zone = next(z for z in zones
                                if z.role == ZoneRol.START_HUB)
        self.end: Zone = next(z for z in zones
                              if z.role == ZoneRol.END_HUB)

    def neighbors(self, zone: Zone) -> list[tuple[Zone, Connection]]:
        """Return the zones that can be entered from a give zone"""
        return [
            (other, conn)
            for other, conn in self.adjacency[zone.name]
            if other.zone_type != ZoneType.BLOCKED
        ]

    def cost(self, zone: Zone) -> int:
        """Return the number of turns needed to enter a zone"""
        if zone.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1

    def is_reachable(self) -> bool:
        """Return True if the end zone can be reached from the start."""
        seen: set[str] = {self.start.name}
        queue: deque[Zone] = deque([self.start])
        while queue:
            zone = queue.popleft()
            if zone.name == self.end.name:
                return True
            for other, _ in self.neighbors(zone):
                if other.name not in seen:
                    seen.add(other.name)
                    queue.append(other)
        return False
    
    def get_connection(
        self,
        origin: str,
        target: str
        ) -> Connection:
        """Return the connection between two adjacent zones."""
        zone = self.zones[origin]

        for neighbor, connection in self.neighbors(zone):
            if neighbor.name == target:
                return connection

        raise ValueError(
            f"No connection between {origin} and {target}"
        )