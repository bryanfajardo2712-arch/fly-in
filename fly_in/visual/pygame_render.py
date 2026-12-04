
import math
import pathlib
import random

import pygame

from fly_in.graph.graph import Graph
from fly_in.models import Zone, ZoneRol, ZoneType
from fly_in.visual.map_pixel_convert import MapLayout

Point = tuple[int, int]
Color = tuple[int, int, int]

WIDTH, HEIGHT = 1440, 900
MIN_WIDTH, MIN_HEIGHT = 640, 480
FPS = 60
TURN_SECONDS = 0.8          # time a drone takes to fly between two zones
BACKGROUND = (30, 30, 30)
LINK_COLOR = (120, 120, 140)
ZONE_COLOR = (200, 200, 200)
BLOCKED_COLOR = (70, 40, 40)
DEFAULT_GLOW = (150, 150, 160)
GLOW_SCALE = 1            # glow radius / zone radius
GLOW_STRENGTH = 0.6       # opacity next to the zone (0 to 1)
GLOW_CURVE = 0.5           # higher = the glow fades out faster
RADIUS_MIN, RADIUS_MAX = 14, 70
RADIUS_RATIO = 0.42         # zone radius / distance to the nearest zone
DRONE_RATIO = 0.64          # drone size / zone radius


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


def load_drone_image(path: pathlib.Path) -> pygame.Surface:
    """Load the drone image, or draw a fallback drone if it is missing."""
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except (FileNotFoundError, pygame.error):
        return make_fallback_drone()


def load_zone_images(assets_dir: pathlib.Path) -> dict[str, pygame.Surface]:
    """Load the zone images by key, skipping the files that do not exist."""
    sources = {
        "start_hub": "start_hub.png",
        "end_hub": "end_hub.png",
        "normal": "zone_normal.png",
        "restricted": "restricted.png",
        "priority": "priority.png",
        "blocked": "blocked.png",
    }
    images: dict[str, pygame.Surface] = {}
    for key, filename in sources.items():
        try:
            image = pygame.image.load(str(assets_dir / filename))
        except (FileNotFoundError, pygame.error):
            continue
        images[key] = image.convert_alpha()
    return images


def load_background(path: pathlib.Path) -> pygame.Surface | None:
    """Load the background image, or return None if it is missing."""
    try:
        return pygame.image.load(str(path)).convert()
    except (FileNotFoundError, pygame.error):
        return None


def scale_to(image: pygame.Surface, width: int,
             height: int) -> pygame.Surface:
    """Return a smooth copy of the image with the given size."""
    return pygame.transform.smoothscale(image, (max(1, width), max(1, height)))


def zone_key(zone: Zone) -> str:
    """Return the image key of a zone."""
    if zone.role == ZoneRol.START_HUB:
        return "start_hub"
    if zone.role == ZoneRol.END_HUB:
        return "end_hub"
    return zone.zone_type.value


def resolve_color(name: str | None) -> Color:
    """Turn a map color name into RGB, with a default for unknown names."""
    if name is None:
        return DEFAULT_GLOW
    try:
        color = pygame.Color(name)
    except ValueError:
        return DEFAULT_GLOW
    return (color.r, color.g, color.b)


def make_glow(color: Color, inner: int, outer: int) -> pygame.Surface:
    """Draw a soft round glow: strong next to the zone, fading to nothing."""
    size = outer * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    # Draw from the outside in: each smaller circle replaces the center
    # with a more opaque color, which builds the gradient.
    for radius in range(outer, 0, -1):
        fade = max(0.0, (radius - inner) / (outer - inner))
        alpha = int(255 * GLOW_STRENGTH * (1 - fade) ** GLOW_CURVE)
        pygame.draw.circle(surf, (*color, alpha), (outer, outer), radius)
    return surf


def zone_radius(positions: dict[str, Point]) -> int:
    """Pick a zone radius that keeps the closest zones from overlapping."""
    points = list(positions.values())
    nearest = math.inf
    for index, first in enumerate(points):
        for second in points[index + 1:]:
            distance = math.dist(first, second)
            if 0 < distance < nearest:
                nearest = distance
    if nearest == math.inf:
        return RADIUS_MAX
    return max(RADIUS_MIN, min(RADIUS_MAX, int(nearest * RADIUS_RATIO)))


def spread(center: Point, count: int,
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


def ease(t: float) -> float:
    """Smooth a 0..1 progress so the movement starts and ends slowly."""
    return t * t * (3 - 2 * t)


class DroneSprite:
    """A drone: it rests in a zone or flies from one zone to another."""

    def __init__(self, zone: str) -> None:
        """Create a drone resting in the given zone."""
        self.origin = zone
        self.target = zone
        self.progress = 1.0

    @property
    def moving(self) -> bool:
        """Return True while the drone is flying between two zones."""
        return self.progress < 1.0

    def move_to(self, zone: str) -> None:
        """Start flying from the current zone to another one."""
        self.origin = self.target
        self.target = zone
        self.progress = 0.0

    def update(self, dt: float) -> None:
        """Advance the flight for dt seconds."""
        if self.moving:
            self.progress = min(1.0, self.progress + dt / TURN_SECONDS)


class DroneDemo:
    """Window that shows the map and the drones."""

    def __init__(self, graph: Graph, nb_drones: int) -> None:
        """Open the window and prepare the map, the images and the drones."""
        pygame.init()
        pygame.display.set_caption("Fly-in")
        self.fullscreen = False
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT),
                                              pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.graph = graph
        zones = graph.zones.values()
        self.zone_keys = {z.name: zone_key(z) for z in zones}
        self.zone_colors = {z.name: resolve_color(z.color) for z in zones}

        assets_dir = pathlib.Path(__file__).parent / "imagenes"
        self.drone_source = load_drone_image(assets_dir / "minion.png")
        self.zone_sources = load_zone_images(assets_dir)
        self.bg_source = load_background(assets_dir / "fondo.png")

        # The drones only know their zone; the pixels are computed on draw.
        self.drones = [DroneSprite(graph.start.name)
                       for _ in range(nb_drones)]
        self.relayout()
        self.running = True

    def relayout(self) -> None:
        """Recompute everything that depends on the window size."""
        self.width, self.height = self.screen.get_size()
        layout = MapLayout(list(self.graph.zones.values()),
                           max(self.width, MIN_WIDTH),
                           max(self.height, MIN_HEIGHT))
        self.positions = layout.positions()
        self.radius = zone_radius(self.positions)
        self.drone_size = max(12, int(self.radius * DRONE_RATIO))
        diameter = self.radius * 2
        self.zone_images = {key: scale_to(image, diameter, diameter)
                            for key, image in self.zone_sources.items()}
        self.drone_image = scale_to(self.drone_source,
                                    self.drone_size, self.drone_size)
        self.build_glows()
        self.bg_image = None
        if self.bg_source is not None:
            self.bg_image = scale_to(self.bg_source,
                                     self.width, self.height)

    def build_glows(self) -> None:
        """Create one glow per color, shared by all the zones of that color."""
        outer = max(self.radius + 2, int(self.radius * GLOW_SCALE))
        by_color: dict[Color, pygame.Surface] = {}
        self.zone_glows: dict[str, pygame.Surface] = {}
        for name, color in self.zone_colors.items():
            if color not in by_color:
                by_color[color] = make_glow(color, self.radius, outer)
            self.zone_glows[name] = by_color[color]

    def toggle_fullscreen(self) -> None:
        """Switch between a resizable window and full screen."""
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            size = pygame.display.get_desktop_sizes()[0]
            self.screen = pygame.display.set_mode(size, pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT),
                                                  pygame.RESIZABLE)
        self.relayout()

    def demo_step(self) -> None:
        """Debug only: send every resting drone to a random neighbor."""
        for drone in self.drones:
            if drone.moving:
                continue
            zone = self.graph.zones[drone.target]
            options = self.graph.neighbors(zone)
            if options:
                drone.move_to(random.choice(options)[0].name)

    def handle_events(self) -> None:
        """React to close, resize, Escape, F11 and the Space key."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif event.key == pygame.K_SPACE:
                    self.demo_step()
            elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self.screen = pygame.display.get_surface()
                self.relayout()

    def update(self, dt: float) -> None:
        """Advance every drone."""
        for drone in self.drones:
            drone.update(dt)

    def draw_glow(self, zone: Zone, center: Point) -> None:
        """Draw the soft colored glow behind a zone."""
        glow = self.zone_glows[zone.name]
        self.screen.blit(glow, glow.get_rect(center=center))

    def draw_zone(self, zone: Zone, center: Point) -> None:
        """Draw the zone image or, if there is none, a fallback circle."""
        sprite = self.zone_images.get(self.zone_keys[zone.name])
        if sprite is not None:
            self.screen.blit(sprite, sprite.get_rect(center=center))
            return
        blocked = zone.zone_type == ZoneType.BLOCKED
        fill = BLOCKED_COLOR if blocked else ZONE_COLOR
        pygame.draw.circle(self.screen, fill, center, self.radius)

    def draw_drone(self, x: float, y: float) -> None:
        """Draw one drone image centered on a point."""
        rect = self.drone_image.get_rect(center=(round(x), round(y)))
        self.screen.blit(self.drone_image, rect)

    def draw_drones(self) -> None:
        """Draw the flying drones and the ones resting in each zone."""
        resting: dict[str, list[DroneSprite]] = {}
        for drone in self.drones:
            if not drone.moving:
                resting.setdefault(drone.target, []).append(drone)
                continue
            ax, ay = self.positions[drone.origin]
            bx, by = self.positions[drone.target]
            t = ease(drone.progress)
            self.draw_drone(ax + (bx - ax) * t, ay + (by - ay) * t)
        for name, group in resting.items():
            points = spread(self.positions[name], len(group),
                            self.drone_size + 4)
            for x, y in points:
                self.draw_drone(x, y)

    def draw(self) -> None:
        """Draw background, links, glows, zones and drones, in that order."""
        if self.bg_image is not None:
            self.screen.blit(self.bg_image, (0, 0))
        else:
            self.screen.fill(BACKGROUND)
        for conn in self.graph.connections:
            pygame.draw.line(self.screen, LINK_COLOR,
                             self.positions[conn.zone_a.name],
                             self.positions[conn.zone_b.name], 3)
        # All the glows first, so no glow covers a neighbor zone.
        for zone in self.graph.zones.values():
            self.draw_glow(zone, self.positions[zone.name])
        for zone in self.graph.zones.values():
            self.draw_zone(zone, self.positions[zone.name])
        self.draw_drones()
        pygame.display.flip()

    def run(self) -> None:
        """Run the main loop until the window is closed."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()