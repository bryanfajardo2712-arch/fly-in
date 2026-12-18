from fly_in.graph.graph import Graph
from fly_in.models import Connection, Drone, ZoneRol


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
        self.planned_moves: dict[int, str] = {}

    @property
    def finished(self) -> bool:
        """Return whether all drones have reached the destination."""
        return all(drone.finished for drone in self.drones)


    def get_occupancy(self) -> dict[str, int]:
        """Return the current occupancy of each zone."""
        occupancy: dict[str, int] = {
            name: 0 for name in self.graph.zones
        }

        for drone in self.drones:
            if not drone.in_transit:
                occupancy[drone.current_zone] += 1

        return occupancy

    def can_enter(
            self,
            zone_name: str,
            occupancy: dict[str, int],
            reservation: dict[str, int]
    ) -> bool:
        """ return whether a zone has available capacity."""
        zone = self.graph.zones[zone_name]

        if zone.role in (ZoneRol.START_HUB, ZoneRol.END_HUB):
            return True

        return (occupancy[zone_name] + reservation[zone_name] 
        < zone.max_drones)

    def can_cross(
    self,
    connection: Connection,
    link_usage: dict[str, int]
) -> bool:
        """Return whether a connection has available capacity."""
        return (
            link_usage[connection.name]
            < connection.max_link_capacity
    )

    def step(self) -> None:
        """Execute one simulation turn."""
        if self.finished:
            return

        self.turn += 1
        moved: set[int] = set()

        link_usage: dict[str, int] = {
            connection.name: 0
            for connection in self.graph.connections
        }

        # Phase 1: Execute committed departures.
        for drone in self.drones:
            if drone.id not in self.planned_moves:
                continue

            target = self.planned_moves[drone.id]

            connection = self.graph.get_connection(
                drone.current_zone, target
            )

            self.start_movement(drone)
            link_usage[connection.name] += 1
            moved.add(drone.id)

        self.planned_moves.clear()

        # Phase 2: Complete movements in transit.
        for drone in self.drones:
            if drone.in_transit and drone.id not in moved:
                self.advance_transit(drone)
                moved.add(drone.id)

        occupancy = self.get_occupancy()
        reservations = self.get_reservation()

        # Phase 3: Start new movements.
        ordered_drones = sorted(
            self.drones,
            key=lambda drone: drone.path_index,
            reverse=True
        )

        for drone in ordered_drones:
            if drone.finished or drone.id in moved:
                continue

            current = drone.current_zone
            target = drone.next_zone

            if target is None:
                continue

            connection = self.graph.get_connection(
                current, target
            )

            if not self.can_cross(connection, link_usage):
                continue

            cost = self.graph.cost(self.graph.zones[target])

            if cost == 2:
                allowed = self.can_start_restricted(target)
            else:
                allowed = self.can_enter(
                    target, occupancy, reservations
                )

            if not allowed:
                continue

            occupancy[current] -= 1
            link_usage[connection.name] += 1

            self.start_movement(drone)

            if drone.in_transit:
                reservations[target] += 1
            else:
                occupancy[target] += 1

    def start_movement(self, drone: Drone) -> None:
        """Start a movement towards the next zone."""
        target = drone.next_zone

        if target is None:
            return

        zone = self.graph.zones[target]
        cost = self.graph.cost(zone)

        if cost == 1:
            drone.path_index += 1
        else:
            drone.remaining_turns = cost - 1

    def advance_transit(self, drone: Drone) -> None:
        """Advance a drone that is already in transit."""
        if not drone.in_transit:
            return

        drone.remaining_turns -= 1

        if drone.remaining_turns == 0:
            drone.path_index += 1

    def get_reservation(self) -> dict[str, int]:
        """Return reserved capacity for drones in transit."""
        reservations: dict[str, int] = {
            name: 0 for name in self.graph.zones
        }

        for drone in self.drones:
            target = drone.next_zone

            if drone.in_transit and target is not None:
                reservations[target] += 1

        return reservations

    def get_zone_drones(self, zone_name: str) -> list[Drone]:
        """Return drones physically present in a zone."""
        return [
            drone
            for drone in self.drones
            if not drone.in_transit
            and drone.current_zone == zone_name
        ]

    def get_planned_link_usage(self) -> dict[str, int]:
        """Return connection usage for committed movements."""
        usage: dict[str, int] = {
            connection.name: 0
            for connection in self.graph.connections
        }

        for drone in self.drones:
            if drone.id not in self.planned_moves:
                continue

            target = self.planned_moves[drone.id]

            connection = self.graph.get_connection(
                drone.current_zone, target
            )

            usage[connection.name] += 1

        return usage

    def can_start_restricted(self, target: str) -> bool:
        """Guarantee space for a restricted movement."""
        return self.ensure_future_space(target, set())

    def get_future_occupancy(self) -> dict[str, int]:
        """Calculate zone occupancy for the next turn."""
        occupancy = self.get_occupancy()
        reservations = self.get_reservation()

        for name in occupancy:
            occupancy[name] += reservations[name]

        for drone in self.drones:
            if drone.id not in self.planned_moves:
                continue

            target = self.planned_moves[drone.id]

            occupancy[drone.current_zone] -= 1
            occupancy[target] += 1

        return occupancy

    def has_future_space(self, zone_name: str) -> bool:
        """Check available capacity for the next turn."""
        zone = self.graph.zones[zone_name]

        if zone.role in (ZoneRol.START_HUB, ZoneRol.END_HUB):
            return True

        occupancy = self.get_future_occupancy()

        return occupancy[zone_name] < zone.max_drones

    def ensure_future_space(
    self,
    zone_name: str,
    visiting: set[str]
        ) -> bool:
        """Try to guarantee space in a zone for the next turn."""

        if self.has_future_space(zone_name):
            return True

        if zone_name in visiting:
            return False

        visiting = visiting | {zone_name}

        for drone in self.get_zone_drones(zone_name):

            if drone.id in self.planned_moves:
                continue

            target = drone.next_zone

            if target is None:
                continue

            if self.graph.cost(self.graph.zones[target]) != 1:
                continue

            connection = self.graph.get_connection(
                zone_name, target
            )

            backup = self.planned_moves.copy()

            if self.ensure_future_space(target, visiting):

                usage = self.get_planned_link_usage()

                if self.can_cross(connection, usage):
                    self.planned_moves[drone.id] = target
                    return True

            self.planned_moves = backup

        return False

    def get_state(self) -> tuple[
        tuple[tuple[int, int, int], ...],
        tuple[tuple[int, str], ...]
    ]:
        """Return a snapshot of the simulation state."""
        drones = tuple(
            (
                drone.id,
                drone.path_index,
                drone.remaining_turns
            )
            for drone in self.drones
        )

        planned = tuple(sorted(self.planned_moves.items()))

        return drones, planned

    def run(self) -> int:
        """Run the simulation until completion or deadlock."""
        while not self.finished:
            before = self.get_state()

            self.step()

            after = self.get_state()

            if before == after and not self.finished:
                raise RuntimeError(
                    f"Deadlock detected at turn {self.turn}"
                )

        return self.turn