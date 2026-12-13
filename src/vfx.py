"""VFX engine: jagged thunder trails, Super Lightning, camera zoom/shake, RGB split, & impact frames."""

from dataclasses import dataclass, field
import math
import random
import pygame
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, WORLD_WIDTH, WORLD_HEIGHT


def build_bolt_points(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    segments: int = 8,
    jitter: float = 16.0,
) -> list[tuple[float, float]]:
    """Generate a jagged lightning polyline between (x1, y1) and (x2, y2)."""
    dx = x2 - x1
    dy = y2 - y1
    dist = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / dist, dx / dist  # perpendicular normal

    pts: list[tuple[float, float]] = [(x1, y1)]
    for i in range(1, segments):
        t = i / segments
        envelope = math.sin(t * math.pi)
        offset = random.uniform(-jitter, jitter) * envelope
        pts.append((x1 + dx * t + nx * offset, y1 + dy * t + ny * offset))
    pts.append((x2, y2))
    return pts


@dataclass
class ThunderBolt:
    points: list[tuple[float, float]]
    color: tuple[int, int, int]
    life: float
    max_life: float
    width: int = 3
    branches: list[list[tuple[float, float]]] = field(default_factory=list)


@dataclass
class ShockwaveRing:
    x: float
    y: float
    radius: float
    max_radius: float
    color: tuple[int, int, int]
    life: float
    max_life: float


@dataclass
class SparkParticle:
    x: float
    y: float
    vx: float
    vy: float
    color: tuple[int, int, int]
    life: float
    size: int = 3


class VFXManager:
    """Manages persistent thunder bolts, spark trails, shockwaves, and impact frames."""

    def __init__(self) -> None:
        self.bolts: list[ThunderBolt] = []
        self.rings: list[ShockwaveRing] = []
        self.sparks: list[SparkParticle] = []
        self.impact_timer: float = 0.0

    def clear(self) -> None:
        self.bolts.clear()
        self.rings.clear()
        self.sparks.clear()
        self.impact_timer = 0.0

    def spawn_thunder_trail(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: tuple[int, int, int] = (0, 235, 255),
        life: float = 0.28,
        jitter: float = 14.0,
        width: int = 3,
        sparks: int = 4,
    ) -> None:
        segs = max(4, min(14, int(math.hypot(x2 - x1, y2 - y1) / 32) + 3))
        pts = build_bolt_points(x1, y1, x2, y2, segments=segs, jitter=jitter)
        self.bolts.append(ThunderBolt(pts, color, life, life, width))
        for _ in range(sparks):
            t = random.random()
            sx = x1 + (x2 - x1) * t
            sy = y1 + (y2 - y1) * t
            self.sparks.append(
                SparkParticle(
                    sx,
                    sy,
                    random.uniform(-90, 90),
                    random.uniform(-120, 60),
                    color,
                    random.uniform(0.14, 0.32),
                    random.choice([2, 3]),
                )
            )

    def spawn_super_lightning(
        self,
        origin_x: float,
        origin_y: float,
        target_x: float,
        target_y: float,
        trigger_impact: bool = True,
    ) -> None:
        """Spawn dramatic multi-branch Super Aura lightning from sky & ninja onto target."""
        # Ninja-to-target lance
        lance = build_bolt_points(origin_x, origin_y, target_x, target_y, segments=12, jitter=26.0)
        branches: list[list[tuple[float, float]]] = []
        for idx in range(2, len(lance) - 2, 2):
            bx, by = lance[idx]
            branches.append(
                build_bolt_points(
                    bx,
                    by,
                    bx + random.uniform(-90, 90),
                    by + random.uniform(-70, 70),
                    segments=4,
                    jitter=12.0,
                )
            )
        self.bolts.append(ThunderBolt(lance, (110, 245, 255), 0.38, 0.38, width=5, branches=branches))

        # Sky-to-target thunder pillar
        sky_bolt = build_bolt_points(target_x + random.uniform(-45, 45), max(0.0, target_y - 480), target_x, target_y, segments=10, jitter=24.0)
        sky_branches = [
            build_bolt_points(
                sky_bolt[i][0],
                sky_bolt[i][1],
                sky_bolt[i][0] + random.uniform(-110, 110),
                sky_bolt[i][1] + random.uniform(30, 120),
                segments=4,
                jitter=14.0,
            )
            for i in (3, 6)
        ]
        self.bolts.append(ThunderBolt(sky_bolt, (255, 225, 95), 0.42, 0.42, width=6, branches=sky_branches))

        self.rings.append(ShockwaveRing(target_x, target_y, 10.0, 150.0, (120, 245, 255), 0.32, 0.32))
        self.rings.append(ShockwaveRing(target_x, target_y, 4.0, 95.0, (255, 220, 90), 0.24, 0.24))

        for _ in range(24):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(120, 420)
            col = random.choice([(120, 245, 255), (255, 230, 110), (255, 255, 255)])
            self.sparks.append(
                SparkParticle(
                    target_x,
                    target_y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    col,
                    random.uniform(0.22, 0.45),
                    random.choice([3, 4]),
                )
            )

        if trigger_impact:
            self.impact_timer = 0.065

    def update(self, dt: float) -> None:
        self.impact_timer = max(0.0, self.impact_timer - dt)
        for b in self.bolts[:]:
            b.life -= dt
            if b.life <= 0:
                self.bolts.remove(b)
        for r in self.rings[:]:
            r.life -= dt
            if r.life <= 0:
                self.rings.remove(r)
            else:
                progress = 1.0 - (r.life / r.max_life)
                r.radius = r.max_radius * progress
        for s in self.sparks[:]:
            s.life -= dt
            if s.life <= 0:
                self.sparks.remove(s)
            else:
                s.x += s.vx * dt
                s.y += s.vy * dt
                s.vy += 320.0 * dt

    def draw(self, surface: pygame.Surface, camera_x: float, camera_y: float) -> None:
        for r in self.rings:
            sx = int(r.x - camera_x)
            sy = int(r.y - camera_y)
            w = max(1, int(4 * (r.life / r.max_life)))
            pygame.draw.circle(surface, r.color, (sx, sy), max(2, int(r.radius)), w)

        for b in self.bolts:
            fade = max(0.2, b.life / b.max_life)
            pts = [(int(px - camera_x), int(py - camera_y)) for (px, py) in b.points]
            if len(pts) >= 2:
                pygame.draw.lines(surface, b.color, False, pts, max(1, int(b.width * fade) + 1))
                pygame.draw.lines(surface, (245, 253, 255), False, pts, max(1, int(b.width * 0.5 * fade)))
            for br in b.branches:
                bpts = [(int(px - camera_x), int(py - camera_y)) for (px, py) in br]
                if len(bpts) >= 2:
                    pygame.draw.lines(surface, b.color, False, bpts, 2)

        for s in self.sparks:
            sx = int(s.x - camera_x)
            sy = int(s.y - camera_y)
            pygame.draw.rect(surface, s.color, (sx, sy, s.size, s.size))


class CameraController:
    """Handles smooth zoom (slightly zoomed in normal play, full-map on Hyper Vision peak),
    slight zoom-out on Super Thunder strikes, and subtle natural camera shake.
    """

    NORMAL_ZOOM = 1.18

    def __init__(self) -> None:
        self.zoom = self.NORMAL_ZOOM
        self.target_zoom = self.NORMAL_ZOOM
        self.center_x = 400.0
        self.center_y = 560.0
        self.shake_trauma = 0.0
        self.shake_time = 0.0
        self.thunder_zoom_timer = 0.0

    @property
    def full_map_zoom(self) -> float:
        return min(SCREEN_WIDTH / WORLD_WIDTH, SCREEN_HEIGHT / WORLD_HEIGHT)

    def add_shake(self, amount: float) -> None:
        self.shake_trauma = min(1.0, self.shake_trauma + amount)

    def trigger_thunder_zoom(self) -> None:
        self.thunder_zoom_timer = 0.34
        self.add_shake(0.65)

    def update(self, dt: float, player_x: float, player_y: float, sense_state: str) -> None:
        self.shake_time += dt * 38.0
        self.shake_trauma = max(0.0, self.shake_trauma - dt * 2.2)
        self.thunder_zoom_timer = max(0.0, self.thunder_zoom_timer - dt)

        if sense_state in ("SCANNING", "LOCKED", "AURA_SCANNING"):
            self.target_zoom = self.full_map_zoom
            goal_cx = WORLD_WIDTH * 0.5
            goal_cy = WORLD_HEIGHT * 0.5
            zoom_speed = 5.2 if sense_state == "AURA_SCANNING" else 4.6
        elif self.thunder_zoom_timer > 0:
            self.target_zoom = 0.90
            goal_cx = player_x
            goal_cy = player_y - 70.0
            zoom_speed = 9.0
        else:
            self.target_zoom = self.NORMAL_ZOOM
            goal_cx = player_x
            goal_cy = player_y - 80.0
            zoom_speed = 6.0

        self.zoom += (self.target_zoom - self.zoom) * min(1.0, dt * zoom_speed)

        # Clamp camera center inside world bounds for current zoom
        view_w = SCREEN_WIDTH / self.zoom
        view_h = SCREEN_HEIGHT / self.zoom
        if view_w >= WORLD_WIDTH:
            clamped_cx = WORLD_WIDTH * 0.5
        else:
            clamped_cx = max(view_w * 0.5, min(WORLD_WIDTH - view_w * 0.5, goal_cx))

        if view_h >= WORLD_HEIGHT:
            clamped_cy = WORLD_HEIGHT * 0.5
        else:
            clamped_cy = max(view_h * 0.5, min(WORLD_HEIGHT - view_h * 0.5, goal_cy))

        self.center_x += (clamped_cx - self.center_x) * min(1.0, dt * 8.0)
        self.center_y += (clamped_cy - self.center_y) * min(1.0, dt * 8.0)

    def get_viewport(self) -> tuple[float, float, float, float]:
        """Return (cam_x, cam_y, view_w, view_h) including subtle natural camera shake."""
        view_w = SCREEN_WIDTH / self.zoom
        view_h = SCREEN_HEIGHT / self.zoom

        shake_mag = (self.shake_trauma * self.shake_trauma) * 10.0 / max(0.35, self.zoom)
        ox = (math.sin(self.shake_time * 1.3) * 0.65 + random.uniform(-0.35, 0.35)) * shake_mag
        oy = (math.cos(self.shake_time * 1.7) * 0.65 + random.uniform(-0.35, 0.35)) * shake_mag

        cam_x = self.center_x - view_w * 0.5 + ox
        cam_y = self.center_y - view_h * 0.5 + oy
        return cam_x, cam_y, view_w, view_h

    def world_to_screen(self, wx: float, wy: float, cam_x: float, cam_y: float) -> tuple[int, int]:
        return int((wx - cam_x) * self.zoom), int((wy - cam_y) * self.zoom)


_POST_FX_CACHE: dict[tuple[int, int], tuple[pygame.Surface, pygame.Surface, pygame.Surface, pygame.Surface]] = {}


def _get_post_fx_buffers(w: int, h: int) -> tuple[pygame.Surface, pygame.Surface, pygame.Surface, pygame.Surface]:
    cached = _POST_FX_CACHE.get((w, h))
    if cached is not None:
        return cached
    cool_tint = pygame.Surface((w, h), pygame.SRCALPHA)
    cool_tint.fill((12, 22, 34, 155))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    ghost = pygame.Surface((w, h))
    inv = pygame.Surface((w, h))
    _POST_FX_CACHE[(w, h)] = (cool_tint, mask, ghost, inv)
    return cool_tint, mask, ghost, inv


def apply_hyper_vision_post_fx(
    screen: pygame.Surface,
    origin_sx: int,
    origin_sy: int,
    wave_radius: float,
    rgb_split_px: int = 2,
) -> None:
    """
    1) Spreads a slightly dulled/desaturated color wave outward from the character.
    2) Applies a very subtle RGB chromatic split during Hyper Vision.
    """
    if wave_radius <= 1.0:
        return

    w, h = screen.get_size()
    cool_tint, mask, ghost, _ = _get_post_fx_buffers(w, h)

    # Slightly dulled desaturated version
    dulled_circle = pygame.transform.grayscale(screen).convert_alpha()
    dulled_circle.blit(cool_tint, (0, 0))

    # Circular expanding mask centered on the character
    mask.fill((0, 0, 0, 0))
    pygame.draw.circle(mask, (255, 255, 255, 165), (origin_sx, origin_sy), int(wave_radius))

    # Combine desaturated buffer with circular mask via RGBA_MULT
    dulled_circle.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(dulled_circle, (0, 0))

    # Very subtle RGB split (red left, cyan right)
    if rgb_split_px > 0:
        ghost.blit(screen, (0, 0))
        ghost.fill((40, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
        screen.blit(ghost, (-rgb_split_px, 0), special_flags=pygame.BLEND_RGB_ADD)

        ghost.blit(screen, (0, 0))
        ghost.fill((0, 28, 36), special_flags=pygame.BLEND_RGB_MULT)
        screen.blit(ghost, (rgb_split_px, 0), special_flags=pygame.BLEND_RGB_ADD)

    # Expanding chakra wave rim
    if wave_radius < math.hypot(w, h):
        pygame.draw.circle(screen, (90, 235, 255), (origin_sx, origin_sy), int(wave_radius), 2)


def apply_impact_frame(screen: pygame.Surface) -> None:
    """Manga/anime high-contrast impact frame flash on Super Aura Thunder hits."""
    w, h = screen.get_size()
    _, _, _, inv = _get_post_fx_buffers(w, h)
    bw = pygame.transform.grayscale(screen)
    # Invert brightness cleanly for stark impact flash
    inv.fill((255, 255, 255))
    inv.blit(bw, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    screen.blit(inv, (0, 0))
