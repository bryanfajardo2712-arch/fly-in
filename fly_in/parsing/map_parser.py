import sys
from typing import NoReturn, cast

from lark import Lark
from lark.exceptions import UnexpectedInput, VisitError

from fly_in.models import Connection, Zone, ZoneRol
from fly_in.parsing.grammar import CONNECTION_GRAMMAR, HUB_GRAMMAR, NB_GRAMMAR
from fly_in.parsing.transform_data import (
    ConnectionTransformer,
    HubTransformer,
    NbDronesTransformer,
)


class MapParser:
    """Read a map file and validate it against the subject's rules."""

    def __init__(self) -> None:
        """Build the three Lark parsers and the empty state."""
        self.nb_drones: int | None = None
        self.zones_by_name: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._seen_connections: set[tuple[str, str]] = set()
        self._nb_parser = Lark(NB_GRAMMAR, parser="lalr",
                               transformer=NbDronesTransformer())
        self._hub_parser = Lark(HUB_GRAMMAR, parser="lalr",
                                transformer=HubTransformer())
        self._conn_parser = Lark(
            CONNECTION_GRAMMAR,
            parser="lalr",
            transformer=ConnectionTransformer(self.zones_by_name),
        )

    def parse(self, path: str) -> tuple[list[Zone], list[Connection], int]:
        """Parse a map file.

        Args:
            path: Path of the map file.

        Returns:
            A tuple (zones, connections, nb_drones).

        Raises:
            SystemExit: If the file cannot be read or the map is invalid.
        """
        self._reset()
        for number, line in enumerate(self._read_lines(path), start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            self._parse_line(number, line)
        return self._finish()

    def _reset(self) -> None:
        """Forget any previous map, keeping the shared dictionary."""
        self.nb_drones = None
        self.zones_by_name.clear()
        self.connections.clear()
        self._seen_connections.clear()

    @staticmethod
    def _fail(message: str) -> NoReturn:
        """Print an error message and stop the program."""
        print(message)
        sys.exit(1)

    def _read_lines(self, path: str) -> list[str]:
        """Return the lines of the file, or stop if it cannot be read."""
        try:
            with open(path) as file:
                return file.readlines()
        except OSError as error:
            self._fail(f"Error: cannot read '{path}': {error}")

    def _parse_line(self, number: int, line: str) -> None:
        """Parse one line and report any error with its line number."""
        try:
            self._dispatch(line)
        except UnexpectedInput as error:
            self._fail(f"Line {number}: invalid format\n{error}")
        except VisitError as error:
            self._fail(f"Line {number}: {error.orig_exc}")
        except ValueError as error:
            self._fail(f"Line {number}: {error}")

    def _dispatch(self, line: str) -> None:
        """Send the line to the method that handles its kind."""
        if self.nb_drones is None:
            self._read_nb_drones(line)
        elif line.startswith("nb_drones:"):
            raise ValueError("'nb_drones' is defined more than once")
        elif line.startswith("connection:"):
            self._add_connection(line)
        else:
            self._add_zone(line)

    def _read_nb_drones(self, line: str) -> None:
        """Read the 'nb_drones' line, which must come first."""
        if not line.startswith("nb_drones:"):
            raise ValueError("the first valid line must be 'nb_drones:'")
        self.nb_drones = cast(int, self._nb_parser.parse(line))

    def _add_zone(self, line: str) -> None:
        """Read a zone line and store the zone."""
        zone = cast(Zone, self._hub_parser.parse(line))
        if zone.name in self.zones_by_name:
            raise ValueError(f"duplicate zone: '{zone.name}'")
        self.zones_by_name[zone.name] = zone

    def _add_connection(self, line: str) -> None:
        """Read a connection line and store the connection."""
        connection = cast(Connection, self._conn_parser.parse(line))
        name_a = connection.zone_a.name
        name_b = connection.zone_b.name
        if name_a == name_b:
            raise ValueError(f"self-connection not allowed: "
                             f"'{name_a}-{name_b}'")
        pair = (min(name_a, name_b), max(name_a, name_b))
        if pair in self._seen_connections:
            raise ValueError(f"duplicate connection: "
                             f"'{name_a}-{name_b}'")
        self._seen_connections.add(pair)
        self.connections.append(connection)

    def _finish(self) -> tuple[list[Zone], list[Connection], int]:
        """Check the rules that need the whole file and return the map."""
        nb_drones = self.nb_drones
        if nb_drones is None:
            self._fail("Error: missing mandatory 'nb_drones:' line")

        zones = list(self.zones_by_name.values())
        roles = [zone.role for zone in zones]
        if roles.count(ZoneRol.START_HUB) != 1:
            self._fail("Error: the map needs exactly one 'start_hub'")
        if roles.count(ZoneRol.END_HUB) != 1:
            self._fail("Error: the map needs exactly one 'end_hub'")
        return zones, list(self.connections), nb_drones


if __name__ == "__main__":
    zones, connections, nb_drones = MapParser().parse("mapa1.txt")
    print(zones)
    print(connections)
