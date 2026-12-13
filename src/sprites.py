"""Sprite slicing, shadow cleanup, and Mario-style pixelation for the Ninja & Sword Swings."""

from pathlib import Path
import pygame

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
SHEET_MAIN = ASSETS_DIR / "Ninja Sprite Sheet_ Run, Jump, Idle-1.png"
SHEET_CHIBI = ASSETS_DIR / "Chibi Ninja 2D Platformer Sprite Sheet-2.png"
SWORD_DIR = ASSETS_DIR / "SWORD WING"

# Retro pixel-art scale: downsample to ~38px tall, then nearest-neighbor 2x -> ~76px tall
PIXEL_TARGET_HEIGHT = 38
PIXEL_DISPLAY_SCALE = 2
OUTLINE_COLOR = (72, 92, 132, 255)


def _clean_alpha_and_crop(
    surf: pygame.Surface,
    min_alpha: int = 165,
    strip_magenta_shadow: bool = False,
) -> pygame.Surface:
    """Remove faint ground shadow halos (and optional magenta/purple key shadows) and crop tightly."""
    cleaned = surf.copy().convert_alpha()
    w, h = cleaned.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = cleaned.get_at((x, y))
            if a < min_alpha:
                cleaned.set_at((x, y), (0, 0, 0, 0))
            elif strip_magenta_shadow and r > 55 and b > 55 and g < max(r, b) * 0.42:
                cleaned.set_at((x, y), (0, 0, 0, 0))
    bbox = cleaned.get_bounding_rect(min_alpha=min_alpha)
    if bbox.width == 0 or bbox.height == 0:
        return cleaned
    return cleaned.subsurface(bbox).copy()


def _pixelate_mario_style(
    surf: pygame.Surface,
    target_px_h: int = PIXEL_TARGET_HEIGHT,
    scale: int = PIXEL_DISPLAY_SCALE,
    add_outline: bool = True,
) -> pygame.Surface:
    """Downscale to a crisp 16-bit pixel grid, add pixel outline, and nearest-neighbor upscale."""
    w, h = surf.get_size()
    if h <= 0 or w <= 0:
        return surf
    aspect = w / h
    low_h = max(16, target_px_h)
    low_w = max(12, round(low_h * aspect))

    tiny = pygame.transform.smoothscale(surf, (low_w, low_h))

    padded = pygame.Surface((low_w + 2, low_h + 2), pygame.SRCALPHA)
    solid_coords: set[tuple[int, int]] = set()
    for y in range(low_h):
        for x in range(low_w):
            r, g, b, a = tiny.get_at((x, y))
            if a >= 105:
                r = min(255, int(r * 1.12) + 8)
                g = min(255, int(g * 1.12) + 8)
                b = min(255, int(b * 1.12) + 10)
                padded.set_at((x + 1, y + 1), (r, g, b, 255))
                solid_coords.add((x + 1, y + 1))

    if add_outline:
        for sx, sy in solid_coords:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = sx + dx, sy + dy
                if (nx, ny) not in solid_coords:
                    padded.set_at((nx, ny), OUTLINE_COLOR)

    pw, ph = padded.get_size()
    return pygame.transform.scale(padded, (pw * scale, ph * scale))


def _load_sword_swing_frames() -> list[pygame.Surface]:
    """Load, clean, and Mario-pixelate the 5 custom SWORD WING frames at consistent body scale."""
    # Heights tuned per pose so the ninja body stays consistent while katana extends naturally
    target_heights = [37, 43, 39, 41, 52]
    frames: list[pygame.Surface] = []
    for idx in range(1, 6):
        path = SWORD_DIR / f"sword_swing_{idx}.png"
        raw = pygame.image.load(str(path)).convert_alpha()
        # Downscale first before per-pixel magenta strip for instant startup speed
        rw, rh = raw.get_size()
        pre_h = 240
        pre_w = max(60, round(pre_h * (rw / rh)))
        pre = pygame.transform.smoothscale(raw, (pre_w, pre_h))
        cleaned = _clean_alpha_and_crop(pre, min_alpha=120, strip_magenta_shadow=True)
        frames.append(_pixelate_mario_style(cleaned, target_px_h=target_heights[idx - 1], scale=2))
    return frames


def load_ninja_sprites() -> dict[str, dict[str, list[pygame.Surface]]]:
    """
    Returns right-facing and exact-mirrored left-facing pixelated sprite frames:
    {
        "right": {"idle": [...], "run": [...], "jump": [...], "double_jump": [...], "sword": [...]},
        "left":  {"idle": [...], "run": [...], "jump": [...], "double_jump": [...], "sword": [...]},
    }
    """
    sheet1 = pygame.image.load(str(SHEET_MAIN)).convert_alpha()
    sheet2 = pygame.image.load(str(SHEET_CHIBI)).convert_alpha()

    col_w = sheet1.get_width() // 4
    raw_run_a = _clean_alpha_and_crop(sheet1.subsurface((0 * col_w, 0, col_w, 758)), min_alpha=175)
    raw_run_b = _clean_alpha_and_crop(sheet1.subsurface((1 * col_w, 0, col_w, 758)), min_alpha=175)
    raw_jump = _clean_alpha_and_crop(sheet1.subsurface((2 * col_w, 0, col_w, 650)), min_alpha=120)
    raw_idle = _clean_alpha_and_crop(sheet1.subsurface((3 * col_w, 0, col_w, 764)), min_alpha=175)

    bl_panel = sheet2.subsurface((10, 522, 748, 470)).copy().convert_alpha()
    raw_double_jump = _clean_alpha_and_crop(bl_panel, min_alpha=85)

    idle_px = _pixelate_mario_style(raw_idle, target_px_h=38, scale=2)
    run_a_px = _pixelate_mario_style(raw_run_a, target_px_h=36, scale=2)
    run_b_px = _pixelate_mario_style(raw_run_b, target_px_h=36, scale=2)
    jump_px = _pixelate_mario_style(raw_jump, target_px_h=40, scale=2)
    double_jump_px = _pixelate_mario_style(raw_double_jump, target_px_h=42, scale=2)
    sword_frames = _load_sword_swing_frames()

    right_frames = {
        "idle": [idle_px],
        "run": [run_a_px, run_b_px],
        "jump": [jump_px],
        "double_jump": [double_jump_px],
        "sword": sword_frames,
    }

    # Exact reverse (horizontal mirror) for <- movement and left-facing states
    left_frames = {
        state: [pygame.transform.flip(frame, True, False) for frame in frames]
        for state, frames in right_frames.items()
    }

    return {"right": right_frames, "left": left_frames}
