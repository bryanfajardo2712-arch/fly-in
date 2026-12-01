from fly_in.models import Zone


class MapLayout:
    """Convert zone coordinates into pixel positions inside the window."""

    def __init__(self, zones: list[Zone], width: int, height: int,
                 margin: int = 80, spread_factor: float = 1.0) -> None:
        """Store the zones and the free area of the window."""
        self.zones = zones
        self.width = width
        self.height = height
        self.margin = margin
        self.spread_factor = spread_factor

    def positions(self) -> dict[str, tuple[int, int]]:
        """Return a dictionary: zone name -> (pixel_x, pixel_y)."""
        xs = [zone.x for zone in self.zones]
        ys = [zone.y for zone in self.zones]
        span_x = max(xs) - min(xs)
        span_y = max(ys) - min(ys)
        usable_w = self.width - 2 * self.margin
        usable_h = self.height - 2 * self.margin

        # One scale for both axes, so the map is not stretched.
        ratios = [usable / span
                  for usable, span in ((usable_w, span_x), (usable_h, span_y))
                  if span > 0]
        base_sacle = min(ratios) if ratios else 0.0
        scale = base_sacle * self.spread_factor

        # Center the map in the window.
        offset_x = self.margin + (usable_w - span_x * scale) / 2
        offset_y = self.margin + (usable_h - span_y * scale) / 2

        return {
            zone.name: (
                round(offset_x + (zone.x - min(xs)) * scale),
                round(offset_y + (zone.y - min(ys)) * scale),
            )
            for zone in self.zones
        }
