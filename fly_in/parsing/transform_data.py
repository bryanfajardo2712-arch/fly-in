from typing import Any
from lark import Token, Transformer
from fly_in.models import Zone, ZoneRol, ZoneType, read_max_drones
from fly_in.models import Connection


class HubTransformer(Transformer[Token, Zone]):
    """Turn the parse tree of a zone line into a Zone object."""
    def pair(self, items: list[Token]) -> tuple[str, str]:
        """Return a (key, value) pair from a 'key=value' metadata item."""
        return (str(items[0]), str(items[1]))

    def metadata(self, items: list[tuple[str, str]]) -> dict[str, str]:
        """Group all the (key, value) pairs into a dictionary."""
        return dict(items)

    def start(self, items: list[Any]) -> Zone:
        """Build a Zone from the role, name, coordinates and metadata."""
        role = ZoneRol(str(items[0]))
        name = str(items[1])
        x = int(items[2])
        y = int(items[3])
        meta: dict[str, str] = items[4] if len(items) > 4 else {}

        zone_type = ZoneType.NORMAL
        color: str | None = None
        max_drones = 1

        for key, value in meta.items():
            if key == "zone":
                try:
                    zone_type = ZoneType(value)
                except ValueError:
                    raise ValueError(f"invalid zone type: '{value}'")
            elif key == "color":
                color = value
            elif key == "max_drones":
                parsed_drones = read_max_drones(value)
                # start_hub and end_hub have no capacity limit,
                # so their max_drones is read but not applied.
                if role == ZoneRol.HUB:
                    max_drones = parsed_drones
            else:
                raise ValueError(f"Unknown attribute: '{key}'")

        return Zone(
            name=name,
            x=x,
            y=y,
            zone_type=zone_type,
            color=color,
            role=role,
            max_drones=max_drones,
        )


class ConnectionTransformer(Transformer[Token, Connection]):
    """Turn the parse tree of a connection line into a Connection."""
    def __init__(self, zones_by_name: dict[str, Zone]) -> None:
        super().__init__()
        self.zones_by_name = zones_by_name

    def zone(self, items: list[Token]) -> tuple[str, str]:
        """Return the names of the two connected zones."""
        return (str(items[0]), str(items[1]))

    def metadata(self, items: list[Token]) -> int:
        """Return max_link_capacity, which must be a positive integer."""
        capacity = int(items[0])
        if capacity <= 0:
            raise ValueError(f"'max_link_capacity' must be"
                             f" positive: '{capacity}'")
        return capacity

    def start(self, items: list[Any]) -> Connection:
        """Build a Connection between two zones defined before."""
        name_a, name_b = items[1]
        max_link_capacity: int = items[2] if len(items) > 2 else 1

        if name_a not in self.zones_by_name:
            raise ValueError(f"unknown zone in connection: '{name_a}'")
        if name_b not in self.zones_by_name:
            raise ValueError(f"unknown zone in connection: '{name_b}'")

        return Connection(
            zone_a=self.zones_by_name[name_a],
            zone_b=self.zones_by_name[name_b],
            max_link_capacity=max_link_capacity
        )


class NbDronesTransformer(Transformer[Token, int]):
    """Turn the 'nb_drones' line into a positive integer."""
    def start(self, items: list[Token]) -> int:
        """Return the number of drones, which must be positive."""
        nb_drones = int(items[-1])
        if nb_drones <= 0:
            raise ValueError(f"'nb_drones' must be a "
                             f"positive number: '{nb_drones}'")
        return nb_drones
