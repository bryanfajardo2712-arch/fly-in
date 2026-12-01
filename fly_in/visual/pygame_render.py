import math
import pathlib

import pygame

from fly_in.graph.graph import Graph
from fly_in.models import Zone, ZoneRol, ZoneType
from fly_in.visual.map_pixel_convert import MapLayout

WIDTH, HEIGHT = 1440, 900
FPS = 60
BACKGROUND = (30, 30, 30)
LINK_COLOR = (120, 120, 140)
ZONE_COLOR = (200, 200, 200)
BLOCKED_COLOR = (70, 40, 40)
DEFAULT_RING = (150, 150, 160)
ZONE_RADIUS = 70
RING_WIDTH = 5
DRONE_SIZE = 45


class DroneSprite:
    """Drone image that moves across the screen."""

    def __init__(self, image: pygame.Surface, x: float, y: float,
                 speed: float) -> None:
        """Store the image, the position and the speed (pixels/second)."""
        self.image = image
        self.x = x
        self.y = y
        self.speed = speed

    def update(self, dt: float) -> None:
        """Move the drone for dt seconds and wrap at the right edge."""
        self.x += self.speed * dt
        if self.x > WIDTH:
            self.x = -self.image.get_width()

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the drone on the screen."""
        screen.blit(self.image, (round(self.x), round(self.y)))


def make_fallback_drone() -> pygame.Surface:
    """Draw a small original quadcopter, used when the image is missing."""
    surf = pygame.Surface((60, 60), pygame.SRCALPHA)
    pygame.draw.circle(surf, (240, 200, 40), (30, 30), 14)
    for dx in (-22, 22):
        for y in (14, 46):
            pygame.draw.line(surf, (200, 200, 200), (30, 30),
                             (30 + dx, y), 3)
            pygame.draw.circle(surf, (120, 160, 255), (30 + dx, y), 7)
    return surf


def load_image(path: str, diameter: int) -> pygame.Surface:
    """Load a drone image scaled to diameter, or a fallback surface."""
    try:
        image = pygame.image.load(path).convert_alpha()
    except (FileNotFoundError, pygame.error):
        image = make_fallback_drone()
    return pygame.transform.smoothscale(image, (diameter, diameter))


def load_zone_image(path: pathlib.Path,
                    diameter: int) -> pygame.Surface | None:
    """Load a zone icon scaled to diameter, or None if unavailable."""
    try:
        image = pygame.image.load(str(path)).convert_alpha()
    except (FileNotFoundError, pygame.error):
        return None
    return pygame.transform.smoothscale(image, (diameter, diameter))


def load_background(path: pathlib.Path, width: int,
                    height: int) -> pygame.Surface | None:
    """ load and scale a background image, or return none on failure"""
    try:
        image = pygame.image.load(str(path)).convert()
    except (FileNotFoundError, pygame.error):
        return None
    return pygame.transform.smoothscale(image, (width, height))


def load_zone_images(assets_dir: pathlib.Path,
                     diameter: int) -> dict[str, pygame.Surface]:
    """Load the zone sprites by key, skipping the missing files."""
    sources = {
        "start_hub": assets_dir / "start_hub.png",
        "end_hub": assets_dir / "end_hub.png",
        "normal": assets_dir / "zone_normal.png",
        "restricted": assets_dir / "restricted.png",
        "priority": assets_dir / "priority.png",
        "blocked": assets_dir / "blocked.png",
    }
    sprites: dict[str, pygame.Surface] = {}
    for key, path in sources.items():
        image = load_zone_image(path, diameter)
        if image is not None:
            sprites[key] = image
    return sprites


def zone_key(zone: Zone) -> str:
    """Return the sprite key of a zone."""
    if zone.role == ZoneRol.START_HUB:
        return "start_hub"
    if zone.role == ZoneRol.END_HUB:
        return "end_hub"
    return zone.zone_type.value


def resolve_color(name: str | None) -> tuple[int, int, int]:
    """Turn a map color name into RGB, with a default for unknown names."""
    if name is None:
        return DEFAULT_RING
    try:
        color = pygame.Color(name)
    except ValueError:
        return DEFAULT_RING
    return (color.r, color.g, color.b)


def spread(center: tuple[int, int], count: int,
           step: int) -> list[tuple[float, float]]:
    """Return count points in a centered grid, step pixels apart."""
    cols = math.ceil(math.sqrt(count))
    rows = math.ceil(count / cols)
    points: list[tuple[float, float]] = []
    for index in range(count):
        row, col = divmod(index, cols)
        x = center[0] + (col - (cols - 1) / 2) * step
        y = center[1] + (row - (rows - 1) / 2) * step
        points.append((x, y))
    return points


class DroneDemo:
    """Window that shows the map and the drones."""

    def __init__(self, graph: Graph, nb_drones: int) -> None:
        """Open the window and prepare the map, the images and the drones."""
        pygame.init()
        pygame.display.set_caption("Fly-in")
        self.width, self.height = WIDTH, HEIGHT
        self.fullscreen = False
        self.screen = pygame.display.set_mode((self.width, self.height),
                                              pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.graph = graph

        # These values never change, so they are computed only once.
        self.layout = MapLayout(list(graph.zones.values()),
                                self.width, self.height)
        self.positions = self.layout.positions()
        zones = graph.zones.values()
        self.zone_keys = {z.name: zone_key(z) for z in zones}
        self.zone_colors = {z.name: resolve_color(z.color) for z in zones}

        assets_dir = pathlib.Path(__file__).parent / "imagenes"
        self.bg_source = self._load_raw_background(assets_dir / "fondo.png")
        self.bg_image = self._scale_background(
                                               self.bg_source,
                                               self.width, self.height)
        self.zone_images = load_zone_images(assets_dir, ZONE_RADIUS * 2)
        drone_image = load_image(str(assets_dir / "minion.png"), DRONE_SIZE)

        # One sprite per drone, all spread around the start zone.
        center = self.positions[graph.start.name]
        half = DRONE_SIZE / 2
        self.drones = [
            DroneSprite(drone_image, x - half, y - half, 0.0)
            for x, y in spread(center, nb_drones, DRONE_SIZE + 4)
        ]
        self.running = True

    def _load_raw_background(self, path: pathlib.Path
                             ) -> pygame.Surface | None:
        """Load background image without scaling yet."""
        try:
            return pygame.image.load(str(path)).convert()
        except (FileNotFoundError, pygame.error):
            return None

    def _scale_background(
        self, source: pygame.Surface | None, width: int, height: int
    ) -> pygame.Surface | None:
        """Scale background surface to current viewport size."""
        if source is None:
            return None
        return pygame.transform.smoothscale(
            source, (max(1, width), max(1, height))
        )

    def _resize(self, new_w: int, new_h: int) -> None:
        """Recompute layout positions, drones, and scaled background."""
        old_w, old_h = max(1, self.width), max(1, self.height)
        self.width, self.height = max(640, new_w), max(480, new_h)
        if not self.fullscreen:
            self.screen = pygame.display.set_mode(
                (self.width, self.height), pygame.RESIZABLE
            )

        self.layout = MapLayout(
            list(self.graph.zones.values()), self.width, self.height
        )
        self.positions = self.layout.positions()
        self.bg_image = self._scale_background(
            self.bg_source, self.width, self.height
        )

        sx = self.width / old_w
        sy = self.height / old_h
        for drone in self.drones:
            drone.x *= sx
            drone.y *= sy

    def _toggle_fullscreen(self) -> None:
        """Toggle between resizable window and fullscreen mode."""
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            info = pygame.display.Info()
            self.screen = pygame.display.set_mode(
                (info.current_w, info.current_h), pygame.FULLSCREEN
            )
            self._resize(info.current_w, info.current_h)
        else:
            self.screen = pygame.display.set_mode(
                (WIDTH, HEIGHT), pygame.RESIZABLE
            )
            self._resize(WIDTH, HEIGHT)

    def handle_events(self) -> None:
        """React to window close, resize, fullscreen toggle, or Escape."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_F11:
                    self._toggle_fullscreen()
            elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self._resize(event.w, event.h)

    def update(self, dt: float) -> None:
        """Move every drone."""
        for drone in self.drones:
            drone.update(dt)

    def draw_zone(self, zone: Zone, center: tuple[int, int]) -> None:
        """Draw a color ring, then the zone image or a fallback circle."""
        pygame.draw.circle(self.screen, self.zone_colors[zone.name],
                           center, ZONE_RADIUS + RING_WIDTH, RING_WIDTH)
        sprite = self.zone_images.get(self.zone_keys[zone.name])
        if sprite is not None:
            self.screen.blit(sprite, sprite.get_rect(center=center))
            return
        blocked = zone.zone_type == ZoneType.BLOCKED
        fill = BLOCKED_COLOR if blocked else ZONE_COLOR
        pygame.draw.circle(self.screen, fill, center, ZONE_RADIUS)

    def draw(self) -> None:
        """Draw links, zones and drones, in that order."""
        if self.bg_image is not None:
            self.screen.blit(self.bg_image, (0, 0))
        else:
            self.screen.fill(BACKGROUND)
        for conn in self.graph.connections:
            pygame.draw.line(self.screen, LINK_COLOR,
                             self.positions[conn.zone_a.name],
                             self.positions[conn.zone_b.name], 3)
        for zone in self.graph.zones.values():
            self.draw_zone(zone, self.positions[zone.name])
        for drone in self.drones:
            drone.draw(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        """Run the main loop until the window is closed."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()
