import pathlib
import sys

import pygame
from fly_in.graph.graph import Graph
from fly_in.parsing.map_parser import MapParser
from fly_in.visual.map_pixel_convert import MapLayout
# A direct invocation sets sys.path to this file's directory, not the repo root.
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))



WIDTH, HEIGHT = 3800, 2500
FPS = 60
SPEED = 200.0
BACKGROUND = (30, 30, 30)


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


class DroneDemo:
    """Window that shows a few drones moving."""

    def __init__(self) -> None:
        """Open the window and create the drones."""
        pygame.init()
        pygame.display.set_caption("Fly-in")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        map_path = PROJECT_ROOT / "maps" / "mapa1.txt"
        zones, connections, _ = MapParser().parse(str(map_path))
        self.graph = Graph(zones, connections)

        image_path = pathlib.Path(__file__).parent / "imagenes" / "minion.png"
        image = load_image(str(image_path))
        self.drones = [
            DroneSprit(image, 0, 30, SPEED),
            DroneSprit(image, 0, 200, SPEED / 2),
        ]
        self.running = True

    def handle_events(self) -> None:
        """React to the window being closed."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

    def update(self, dt: float) -> None:
        """Move every drone."""
        for drone in self.drones:
            drone.update(dt)

    def draw(self) -> None:
        """Draw the background and every drone."""
        self.screen.fill(BACKGROUND)
        for drone in self.drones:
            drone.draw(self.screen)
        pos = MapLayout(list(self.graph.zones.values()), WIDTH, HEIGHT).positions()
        for conn in self.graph.connections:
            pygame.draw.line(self.screen, (120, 120, 140),
                             pos[conn.zone_a.name], pos[conn.zone_b.name], 3)
        for zone in self.graph.zones.values():
            pygame.draw.circle(self.screen, (200, 200, 200),
                               pos[zone.name], 18)
        pygame.display.flip()

    def run(self) -> None:
        """Run the main loop until the window is closed."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    DroneDemo().run()
