from dataclasses import dataclass
from enum import Enum


class ZoneType(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class ZoneRol(Enum):
    START_HUB = "start_hub"
    HUB = "hub"
    END_HUB = "end_hub"


@dataclass
class Zone:
    name: str
    x: int
    y: int
    zone_type: ZoneType = ZoneType.NORMAL
    color: str | None = None
    max_drones: int = 1
    role: ZoneRol = ZoneRol.HUB


@dataclass
class Connection:
    zone_a: Zone
    zone_b: Zone
    max_link_capacity: int = 1

    @property
    def name(self) -> str:
        """Name of the connection, as writeen in the map file."""
        return f"{self.zone_a.name}-{self.zone_b.name}"


def read_max_drones(drones: str) -> int:
    """Convierte el texto de max_drones en un entero positivo."""
    try:
        num_drones = int(drones)
    except ValueError:
        raise ValueError(f"'max_drones' is not a number: '{drones}'")
    if num_drones <= 0:
        raise ValueError(f"'max_drones' must be a positive number: '{drones}'")
    return num_drones

@dataclass
class Drone:
    """Represent a drone traveling through the network."""
    id: int
    path: list[str]
    path_index: int = 0
    remaining_turns: int = 0

    @property
    def current_zone(self) -> str:
        """Return the last zone reached by the drone."""
        return self.path[self.path_index]

    @property
    def finished(self) -> bool:
        """Return whether the drone has reached its destination. """
        return self.path_index == len(self.path) - 1
            

    @property
    def next_zone(self) -> str | None:
        """Return the next zone in the assigned path."""
        if self.finished:
            return None
        return self.path[self.path_index + 1]

    @property
    def in_transit(self) -> bool:
        """Return wheter the drone is crossing a connection."""
        return self.remaining_turns > 0