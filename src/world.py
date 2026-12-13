"""Wide 2D world layout, platforms, Moonlit Sakura Castle parallax mix, and DFS graph."""

from dataclasses import dataclass, field
from pathlib import Path
import math
import random
import pygame
from settings import (
    WORLD_WIDTH,
    WORLD_HEIGHT,
    GROUND_Y,
    PLATFORM_COLOR,
    PLATFORM_TRIM,
    PERCH_COLOR,
    PERCH_TRIM,
    GROUND_COLOR,
    BG_TOP,
    BG_BOTTOM,
    get_theme,
    lerp_color,
)

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
MAP_BG_PATH = ASSETS_DIR / "Moonlit Ninja Castle_ Sakura Night.png"
LIGHT_MAP_BG_PATH = ASSETS_DIR / "Sunlit Sakura Castle Valley.png"


@dataclass
class Platform:
    rect: pygame.Rect
    is_perch: bool = False
    label: str = ""


@dataclass
class MapNode:
    """Graph node used by Hyper Sense DFS traversal across the wide 2D world."""

    node_id: str
    x: float
    y: float
    zone: str
    is_perch: bool = False
    neighbors: list[str] = field(default_factory=list)


class World:
    """Manages platforms, blended Moonlit Sakura Castle parallax backdrop, and DFS graph."""

    def __init__(self) -> None:
        self.width = WORLD_WIDTH
        self.height = WORLD_HEIGHT
        self.ground_y = GROUND_Y
        self.platforms: list[Platform] = []
        self.nodes: dict[str, MapNode] = {}
        self.spawn_zones: list[tuple[float, float]] = []
        self._bg_buildings: list[tuple[int, int, int, int, tuple[int, int, int]]] = []
        self._sakura_petals: list[list[float]] = []  # [x, y, vx, vy, size]

        self._bg_tile: pygame.Surface | None = None
        self._bg_tile_flip: pygame.Surface | None = None
        self._bg_tile_light: pygame.Surface | None = None
        self._bg_tile_light_flip: pygame.Surface | None = None
        self._bg_tile_w: int = 1600
        self._bg_tile_h: int = 900
        self._sky_cache: dict[tuple[int, int, bool], pygame.Surface] = {}
        self._veil_cache: dict[tuple[int, int, str, bool], pygame.Surface] = {}
        self._ground_cache: dict[tuple[int, int, bool], pygame.Surface] = {}
        self._plat_cache: dict[tuple[str, bool], pygame.Surface] = {}
        self._transition_veil_surf: pygame.Surface | None = None
        self._transition_ground_surf: pygame.Surface | None = None

        self._build_platforms()
        self._build_graph()
        self._build_scenery()
        self._load_map_backdrop()

    def _load_map_backdrop(self) -> None:
        if not MAP_BG_PATH.exists():
            return
        raw = pygame.image.load(str(MAP_BG_PATH)).convert()
        rw, rh = raw.get_size()
        # Scale so the artwork spans a tall panoramic height (~940px) matching GROUND_Y cleanly
        target_h = 940
        target_w = max(800, round(target_h * (rw / rh)))
        scaled = pygame.transform.smoothscale(raw, (target_w, target_h))

        # Slight atmospheric darkening so neon DFS lines, ninja, and platforms pop cleanly
        dark_tile = scaled.copy()
        veil = pygame.Surface((target_w, target_h), pygame.SRCALPHA)
        veil.fill((10, 12, 24, 72))
        dark_tile.blit(veil, (0, 0))

        # Sunlit Sakura Castle Valley artwork for Light Mode (fallback to lifted night tile if missing)
        if LIGHT_MAP_BG_PATH.exists():
            light_raw = pygame.image.load(str(LIGHT_MAP_BG_PATH)).convert()
            light_tile = pygame.transform.smoothscale(light_raw, (target_w, target_h))
        else:
            light_tile = scaled.copy()
            lift = pygame.Surface((target_w, target_h))
            lift.fill((72, 78, 92))
            light_tile.blit(lift, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            day_veil = pygame.Surface((target_w, target_h), pygame.SRCALPHA)
            day_veil.fill((244, 240, 250, 120))
            light_tile.blit(day_veil, (0, 0))

        self._bg_tile = dark_tile
        self._bg_tile_flip = pygame.transform.flip(dark_tile, True, False)
        self._bg_tile_light = light_tile
        self._bg_tile_light_flip = pygame.transform.flip(light_tile, True, False)
        self._bg_tile_w = target_w
        self._bg_tile_h = target_h

    def _build_platforms(self) -> None:
        # Main ground (deep enough to look clean when fully zoomed out during Hyper Vision)
        self.platforms.append(
            Platform(pygame.Rect(-600, self.ground_y, self.width + 1200, 1400), False, "Ground")
        )

        # Wide 2D multi-tier rooftops, bridges, and tall pagoda perches
        layout = [
            # Sector 1 (West Village)
            (140, 640, 240, 22, False, "W-Roof-1"),
            (460, 540, 220, 22, False, "W-Roof-2"),
            (250, 390, 170, 22, True, "W-Spire"),
            (760, 630, 260, 22, False, "W-Bridge"),

            # Sector 2 (Bamboo & Watchtower)
            (1080, 490, 210, 22, False, "Tower-Mid"),
            (1130, 310, 160, 22, True, "Watch-Peak"),
            (1380, 620, 250, 22, False, "Courtyard"),

            # Sector 3 (Central Temple)
            (1710, 510, 240, 22, False, "Temple-Eave"),
            (1770, 270, 180, 22, True, "Temple-Peak"),
            (2040, 620, 260, 22, False, "Bridge-East"),

            # Sector 4 (Market & Shrine)
            (2370, 500, 220, 22, False, "Market-Roof"),
            (2440, 330, 170, 22, True, "Shrine-Peak"),
            (2680, 630, 260, 22, False, "East-Gate"),

            # Sector 5 (Far East Cliff)
            (3010, 520, 230, 22, False, "Cliff-Ledge"),
            (3120, 320, 180, 22, True, "Dragon-Peak"),
            (3320, 640, 220, 22, False, "Far-Outpost"),
        ]
        for x, y, w, h, is_perch, label in layout:
            self.platforms.append(Platform(pygame.Rect(x, y, w, h), is_perch, label))

        self.spawn_zones = [
            (260, self.ground_y),
            (580, self.ground_y),
            (890, 630),
            (1200, self.ground_y),
            (1500, 620),
            (1830, self.ground_y),
            (2170, 620),
            (2480, self.ground_y),
            (2810, 630),
            (3120, self.ground_y),
            (3420, 640),
        ]

    def _build_graph(self) -> None:
        node_specs = [
            ("G0", 140, self.ground_y - 24, "West Ground", False),
            ("W1", 260, 616, "W-Roof-1", False),
            ("P1", 335, 366, "W-Spire", True),
            ("W2", 570, 516, "W-Roof-2", False),
            ("G1", 620, self.ground_y - 24, "West Plaza", False),
            ("W3", 890, 606, "W-Bridge", False),
            ("G2", 1180, self.ground_y - 24, "Tower Base", False),
            ("T1", 1185, 466, "Tower-Mid", False),
            ("P2", 1210, 286, "Watch-Peak", True),
            ("C1", 1505, 596, "Courtyard", False),
            ("G3", 1780, self.ground_y - 24, "Temple Gate", False),
            ("T2", 1830, 486, "Temple-Eave", False),
            ("P3", 1860, 246, "Temple-Peak", True),
            ("B1", 2170, 596, "Bridge-East", False),
            ("G4", 2460, self.ground_y - 24, "Market Ground", False),
            ("M1", 2480, 476, "Market-Roof", False),
            ("P4", 2525, 306, "Shrine-Peak", True),
            ("E1", 2810, 606, "East-Gate", False),
            ("G5", 3080, self.ground_y - 24, "Cliff Base", False),
            ("C2", 3125, 496, "Cliff-Ledge", False),
            ("P5", 3210, 296, "Dragon-Peak", True),
            ("E2", 3430, 616, "Far-Outpost", False),
        ]
        for nid, x, y, zone, is_perch in node_specs:
            self.nodes[nid] = MapNode(nid, float(x), float(y), zone, is_perch)

        edges = [
            ("G0", "W1"), ("G0", "G1"),
            ("W1", "P1"), ("W1", "W2"),
            ("P1", "W2"),
            ("W2", "G1"), ("W2", "W3"),
            ("G1", "W3"), ("G1", "G2"),
            ("W3", "T1"), ("W3", "G2"),
            ("G2", "T1"), ("G2", "C1"),
            ("T1", "P2"), ("T1", "C1"),
            ("P2", "T2"),
            ("C1", "G3"), ("C1", "T2"),
            ("G3", "T2"), ("G3", "B1"),
            ("T2", "P3"), ("T2", "B1"),
            ("P3", "P4"),
            ("B1", "G4"), ("B1", "M1"),
            ("G4", "M1"), ("G4", "E1"),
            ("M1", "P4"), ("M1", "E1"),
            ("E1", "G5"), ("E1", "C2"),
            ("G5", "C2"), ("G5", "E2"),
            ("C2", "P5"), ("C2", "E2"),
        ]
        for a, b in edges:
            self.nodes[a].neighbors.append(b)
            self.nodes[b].neighbors.append(a)

    def _build_scenery(self) -> None:
        x = 0
        i = 0
        while x < self.width:
            w = 90 + (i * 37) % 110
            h = 150 + (i * 73) % 260
            shade = 16 + (i % 3) * 5
            self._bg_buildings.append((x, self.ground_y - h, w, h, (shade, shade + 4, shade + 18)))
            x += w + 25 + (i % 4) * 15
            i += 1

        # Ambient sakura petals drifting across the moonlit world
        for _ in range(42):
            self._sakura_petals.append([
                random.uniform(0, self.width),
                random.uniform(40, self.ground_y - 30),
                random.uniform(-45, -18),
                random.uniform(14, 34),
                float(random.choice([3, 4, 5])),
            ])

    def update_scenery(self, dt: float) -> None:
        for p in self._sakura_petals:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            if p[0] < 0:
                p[0] += self.width
            if p[1] > self.ground_y:
                p[1] = random.uniform(0, 120)
                p[0] = random.uniform(0, self.width)

    def nearest_node(self, x: float, y: float) -> MapNode:
        return min(self.nodes.values(), key=lambda n: math.hypot(n.x - x, n.y - y))

    def nearest_highest_perch(self, x: float, y: float) -> MapNode:
        perches = [n for n in self.nodes.values() if n.is_perch]
        if not perches:
            return self.nearest_node(x, y)
        return min(perches, key=lambda n: abs(n.x - x) * 0.65 + n.y * 0.5)

    def _get_sky_surface(self, w: int, h: int, light_mode: bool) -> pygame.Surface:
        key = (w, h, light_mode)
        cached = self._sky_cache.get(key)
        if cached is not None:
            return cached

        if light_mode:
            theme = get_theme(True)
            bg_top = theme["bg_top"]
            bg_bottom = theme["bg_bottom"]
        else:
            bg_top = BG_TOP
            bg_bottom = BG_BOTTOM

        surf = pygame.Surface((w, h))
        for row in range(0, h, 10):
            t = row / max(1, h)
            r = int(bg_top[0] + (bg_bottom[0] - bg_top[0]) * t)
            g = int(bg_top[1] + (bg_bottom[1] - bg_top[1]) * t)
            b = int(bg_top[2] + (bg_bottom[2] - bg_top[2]) * t)
            pygame.draw.rect(surf, (r, g, b), (0, row, w, 10))
        self._sky_cache[key] = surf
        return surf

    def _get_phase_veil(self, w: int, h: int, phase_key: str, light_mode: bool) -> pygame.Surface:
        key = (w, h, phase_key, light_mode)
        cached = self._veil_cache.get(key)
        if cached is not None:
            return cached

        veil = pygame.Surface((w, h), pygame.SRCALPHA)
        if phase_key == "DIFFICULT":
            veil.fill((165, 38, 62, 34) if light_mode else (120, 18, 42, 46))
        else:
            veil.fill((195, 130, 55, 22) if light_mode else (95, 55, 18, 28))
        self._veil_cache[key] = veil
        return veil

    def _draw_phase_veil(self, surface: pygame.Surface, w: int, h: int, phase_key: str, blend: float) -> None:
        if blend <= 0.0:
            surface.blit(self._get_phase_veil(w, h, phase_key, False), (0, 0))
            return
        if blend >= 1.0:
            surface.blit(self._get_phase_veil(w, h, phase_key, True), (0, 0))
            return
        if self._transition_veil_surf is None or self._transition_veil_surf.get_size() != (w, h):
            self._transition_veil_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        if phase_key == "DIFFICULT":
            col = lerp_color((120, 18, 42, 46), (165, 38, 62, 34), blend)
        else:
            col = lerp_color((95, 55, 18, 28), (195, 130, 55, 22), blend)
        self._transition_veil_surf.fill(col)
        surface.blit(self._transition_veil_surf, (0, 0))

    def draw_background(
        self,
        surface: pygame.Surface,
        camera_x: float,
        camera_y: float,
        elapsed: float,
        light_mode: bool = False,
        theme_blend: float | None = None,
    ) -> None:
        w, h = surface.get_size()
        blend = (1.0 if light_mode else 0.0) if theme_blend is None else max(0.0, min(1.0, theme_blend))

        if blend <= 0.0:
            surface.blit(self._get_sky_surface(w, h, False), (0, 0))
        elif blend >= 1.0:
            surface.blit(self._get_sky_surface(w, h, True), (0, 0))
        else:
            surface.blit(self._get_sky_surface(w, h, False), (0, 0))
            light_sky = self._get_sky_surface(w, h, True)
            light_sky.set_alpha(int(round(blend * 255)))
            surface.blit(light_sky, (0, 0))
            light_sky.set_alpha(None)

        # Mix Moonlit Ninja Castle (Dark) & Sunlit Sakura Castle Valley (Light) with smooth crossfade
        if self._bg_tile is not None and self._bg_tile_flip is not None and self._bg_tile_light is not None and self._bg_tile_light_flip is not None:
            tw = self._bg_tile_w
            parallax_x = camera_x * 0.55
            parallax_y = camera_y * 0.72
            # Align stone terrace near GROUND_Y
            draw_y = int(40 - parallax_y)
            start_idx = math.floor(parallax_x / tw) - 1
            end_idx = math.ceil((parallax_x + w) / tw) + 1

            if blend <= 0.0 or blend >= 1.0:
                tile_a = self._bg_tile_light if blend >= 1.0 else self._bg_tile
                tile_b = self._bg_tile_light_flip if blend >= 1.0 else self._bg_tile_flip
                for idx in range(start_idx, end_idx + 1):
                    tile = tile_a if (idx % 2 == 0) else tile_b
                    draw_x = int(idx * tw - parallax_x)
                    surface.blit(tile, (draw_x, draw_y))
            else:
                alpha = int(round(blend * 255))
                self._bg_tile_light.set_alpha(alpha)
                self._bg_tile_light_flip.set_alpha(alpha)
                for idx in range(start_idx, end_idx + 1):
                    even = idx % 2 == 0
                    draw_x = int(idx * tw - parallax_x)
                    dark_tile = self._bg_tile if even else self._bg_tile_flip
                    light_tile = self._bg_tile_light if even else self._bg_tile_light_flip
                    surface.blit(dark_tile, (draw_x, draw_y))
                    surface.blit(light_tile, (draw_x, draw_y))
                self._bg_tile_light.set_alpha(None)
                self._bg_tile_light_flip.set_alpha(None)
        else:
            # Fallback silhouette skyline
            for bx, by, bw, bh, col in self._bg_buildings:
                sx = int(bx - camera_x * 0.45)
                sy = int(by - camera_y * 0.6)
                if sx + bw < -50 or sx > w + 50:
                    continue
                draw_col = lerp_color(col, (186, 198, 224), blend)
                pygame.draw.rect(surface, draw_col, (sx, sy, bw, bh))

        # Difficulty phase atmospheric tint (Medium = warm dusk, Difficult = Blood Moon)
        if elapsed >= 120.0:
            self._draw_phase_veil(surface, w, h, "DIFFICULT", blend)
        elif elapsed >= 60.0:
            self._draw_phase_veil(surface, w, h, "MEDIUM", blend)

        # Gently drifting sakura petals
        petal_col = lerp_color((245, 165, 215), (232, 115, 168), blend)
        for px, py, _, _, sz in self._sakura_petals:
            sx = int(px - camera_x * 0.85)
            sy = int(py - camera_y * 0.85)
            if 0 <= sx <= w and 0 <= sy <= h:
                pygame.draw.ellipse(surface, petal_col, (sx, sy, int(sz + 2), int(sz)))

    def _build_platform_surface(self, plat: Platform, fill: tuple[int, ...], trim: tuple[int, ...], alpha: int) -> pygame.Surface:
        plat_surf = pygame.Surface((plat.rect.width, plat.rect.height), pygame.SRCALPHA)
        pygame.draw.rect(plat_surf, (*fill[:3], alpha), (0, 0, plat.rect.width, plat.rect.height), border_radius=5)
        pygame.draw.rect(plat_surf, (*trim[:3], 255), (0, 0, plat.rect.width, plat.rect.height), 2, border_radius=5)
        return plat_surf

    def _get_platform_surface(self, plat: Platform, blend: float, theme: dict[str, tuple[int, ...]]) -> pygame.Surface:
        if blend <= 0.0 or blend >= 1.0:
            is_light = blend >= 1.0
            key = (plat.label, is_light)
            cached = self._plat_cache.get(key)
            if cached is not None:
                return cached
            fill = theme["perch"] if plat.is_perch else theme["platform"]
            trim = theme["perch_trim"] if plat.is_perch else theme["platform_trim"]
            alpha = 238 if is_light else 225
            plat_surf = self._build_platform_surface(plat, fill, trim, alpha)
            self._plat_cache[key] = plat_surf
            return plat_surf

        fill = theme["perch"] if plat.is_perch else theme["platform"]
        trim = theme["perch_trim"] if plat.is_perch else theme["platform_trim"]
        alpha = int(round(225 + (238 - 225) * blend))
        return self._build_platform_surface(plat, fill, trim, alpha)

    def draw_platforms(
        self,
        surface: pygame.Surface,
        camera_x: float,
        camera_y: float,
        light_mode: bool = False,
        theme_blend: float | None = None,
    ) -> None:
        w, h = surface.get_size()
        view_rect = pygame.Rect(0, 0, w, h)
        blend = (1.0 if light_mode else 0.0) if theme_blend is None else max(0.0, min(1.0, theme_blend))
        theme = get_theme(light_mode, blend=blend)
        ground_col = theme["ground"]
        ground_alpha = int(round(175 + (195 - 175) * blend))

        for plat in self.platforms:
            rx = int(plat.rect.x - camera_x)
            ry = int(plat.rect.y - camera_y)
            if rx + plat.rect.width < -40 or rx > w + 40:
                continue
            if plat.label == "Ground":
                # Clip Ground fill to visible viewport instead of allocating a 4800x1400 surface per frame
                vis = pygame.Rect(rx, ry, plat.rect.width, plat.rect.height).clip(view_rect)
                if vis.width > 0 and vis.height > 0:
                    if blend <= 0.0 or blend >= 1.0:
                        is_light = blend >= 1.0
                        gkey = (w, h, is_light)
                        ground_surf = self._ground_cache.get(gkey)
                        if ground_surf is None:
                            ground_surf = pygame.Surface((w, h), pygame.SRCALPHA)
                            ground_surf.fill((*ground_col[:3], ground_alpha))
                            self._ground_cache[gkey] = ground_surf
                    else:
                        if self._transition_ground_surf is None or self._transition_ground_surf.get_size() != (w, h):
                            self._transition_ground_surf = pygame.Surface((w, h), pygame.SRCALPHA)
                        self._transition_ground_surf.fill((*ground_col[:3], ground_alpha))
                        ground_surf = self._transition_ground_surf
                    surface.blit(ground_surf, vis.topleft, area=pygame.Rect(0, 0, vis.width, vis.height))
                if -4 <= ry <= h + 4:
                    x1 = max(0, rx)
                    x2 = min(w, rx + plat.rect.width)
                    if x2 > x1:
                        pygame.draw.line(surface, theme["ground_trim"], (x1, ry), (x2, ry), 3)
            else:
                surface.blit(self._get_platform_surface(plat, blend, theme), (rx, ry))

    def draw_minimap_platforms(
        self,
        surface: pygame.Surface,
        mm_x: int,
        mm_y: int,
        mm_w: int,
        mm_h: int,
        light_mode: bool = False,
        theme_blend: float | None = None,
    ) -> None:
        """Render scaled platforms, perches, and ground strip inside the HUD minimap."""
        blend = (1.0 if light_mode else 0.0) if theme_blend is None else max(0.0, min(1.0, theme_blend))
        light_theme = get_theme(True)
        ground_col = lerp_color(GROUND_COLOR, light_theme["ground_trim"], blend)
        plat_col = lerp_color(PLATFORM_TRIM, light_theme["platform_trim"], blend)
        perch_col = lerp_color(PERCH_TRIM, light_theme["perch_trim"], blend)

        gy = mm_y + int((self.ground_y / self.height) * mm_h)
        pygame.draw.rect(surface, ground_col, (mm_x + 1, gy, mm_w - 2, max(2, mm_y + mm_h - gy - 1)))

        for plat in self.platforms:
            if plat.label == "Ground":
                continue
            px = mm_x + int((plat.rect.x / self.width) * mm_w)
            py = mm_y + int((plat.rect.y / self.height) * mm_h)
            pw = max(3, int((plat.rect.width / self.width) * mm_w))
            col = perch_col if plat.is_perch else plat_col
            pygame.draw.rect(surface, col, (px, py, pw, 2))
