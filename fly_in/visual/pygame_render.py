import pathlib
import pygame
from fly_in.graph.graph import Graph
from fly_in.models import ZoneRol
from fly_in.visual.map_pixel_convert import MapLayout


WIDTH, HEIGHT = 1200, 800
FPS = 60
SPEED = 200.0
BACKGROUND = (30, 30, 30)
LINK_COLOR = (120, 120, 140)
ZONE_COLOR = (200, 200, 200)
ZONE_RADIUS = 18


class DroneSprit:
    """Drone image that moves across the screen."""

    def __init__(self, image: pygame.Surface, x: float, y: float,
                 speed: float) -> None:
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


def load_image(path: str) -> pygame.Surface:
    try:
        image = pygame.image.load(path).convert_alpha()
    except (FileNotFoundError, pygame.error):
        image = pygame.Surface((60, 60), pygame.SRCALPHA)
        pygame.draw.circle(image, (240, 200, 40), (30, 30), 30)
        return image

    return pygame.transform.scale(
        image, (max(1, image.get_width() // 2),
                max(1, image.get_height() // 2)))


def load_zone_image(
        path: pathlib.Path, diameter: int
) -> pygame.Surface | None:
    """Load a zone icon scaled to diameter, or None if unavailable."""
    try:
        image = pygame.image.load(str(path)).convert_alpha()
    except (FileNotFoundError, pygame.error):
        return None
    return pygame.transform.smoothscale(image, (diameter, diameter))


def _load_zone_images(
    assets_dir: pathlib.Path, diameter: int
) -> dict[str, pygame.Surface]:
    """Load zone sprites keyed by zone type, skipping missing files."""
    sources = {
        "start_hub": assets_dir / "start_hub.png",
        "normal": assets_dir / "zone_normal.png",
        "restricted": assets_dir / "restricted.png",
        "end_hub": assets_dir / "end_hub.png",
    }
    sprites: dict[str, pygame.Surface] = {}
    for key, path in sources.items():
        img = load_zone_image(path, diameter)
        if img is not None:
            sprites[key] = img
    return sprites


def _resolve_zone_key(zone: object) -> str:
    """Map a Zone instance to a sprite dictionary key."""
    role = getattr(zone, "role", None)
    if role == ZoneRol.START_HUB:
        return "start_hub"
    if role == ZoneRol.END_HUB:
        return "end_hub"

    for attr in ("zone_type", "zone_kind", "type", "kind"):
        raw = getattr(zone, attr, None)
        if raw is None:
            continue
        value = str(getattr(raw, "value", raw)).lower()
        if "start_hub" in value:
            return "start_hub"
        if "restrict" in value:
            return "restricted"
        if "end_hub" in value:
            return "end_hub"
        if "normal" in value:
            return "normal"

    return "normal"


class DroneDemo:
    """Window that shows a few drones moving."""

    def __init__(self, graph: Graph) -> None:
        """Open the window and create the drones."""
        pygame.init()
        pygame.display.set_caption("Fly-in")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.graph = graph

        layout = MapLayout(list(graph.zones.values()), WIDTH, HEIGHT)
        self.position = layout.positions()
        assets_dir = pathlib.Path(__file__).parent / "imagenes"
        drones_img = load_image(str(assets_dir / "minion.png"))
        self.zone_imagen = self.zone_images = _load_zone_images(
                                                                assets_dir,
                                                                ZONE_RADIUS
                                                                * 2)
        self.drones = [
            DroneSprit(drones_img, 0, 30, SPEED),
            DroneSprit(drones_img, 0, 200, SPEED / 2),
        ]
        self.running = True

    def handle_events(self) -> None:
        """React to the window being closed or Escape pressed."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.running = False

    def update(self, dt: float) -> None:
        """Move every drone."""
        for drone in self.drones:
            drone.update(dt)

    def _draw_zone(self, zone: object, center: tuple[int, int]) -> None:
        """Draw the zone image centered, falling back to a circle."""
        key = _resolve_zone_key(zone)
        sprite = self.zone_images.get(key)
        if sprite is not None:
            rect = sprite.get_rect(center=center)
            self.screen.blit(sprite, rect)
        else:
            pygame.draw.circle(self.screen, ZONE_COLOR, center, ZONE_RADIUS)

    def draw(self) -> None:
        """Draw the background and every drone."""
        self.screen.fill(BACKGROUND)
        for conn in self.graph.connections:
            pygame.draw.line(self.screen, LINK_COLOR,
                             self.position[conn.zone_a.name],
                             self.position[conn.zone_b.name], 3)
        for zone in self.graph.zones.values():
            self._draw_zone(zone, self.position[zone.name])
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
