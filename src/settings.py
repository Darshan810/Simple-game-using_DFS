"""Configuration constants and color palette for the 2D Ninja DFS Game."""

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

# Wide 2D world dimensions
WORLD_WIDTH = 3600
WORLD_HEIGHT = 900
GROUND_Y = 780

# Physics
GRAVITY = 1750.0
PLAYER_SPEED = 420.0
PLAYER_JUMP_VEL = -690.0
PLAYER_MAX_FALL = 980.0

# Match timer & difficulty phases (3 minutes = 180 seconds)
MATCH_DURATION = 180.0
PHASE_EASY_END = 60.0       # 0:00 - 1:00 elapsed -> Easy
PHASE_MEDIUM_END = 120.0    # 1:00 - 2:00 elapsed -> Medium
                            # 2:00 - 3:00 elapsed -> Difficult

# Hyper Sense / DFS settings
HYPER_SENSE_COOLDOWN = 4.0
HYPER_SENSE_SLOWMO = 0.12
SUPER_THUNDER_SLOWMO = 0.04
DFS_STEP_INTERVAL_DEMO = 0.085
DFS_STEP_INTERVAL_FAST = 0.02
DFS_STEP_INTERVAL_AURA = 0.055
THEME_TRANSITION_DURATION = 0.5

# Palette (Midnight Cyberpunk-Shinobi aesthetic)
BG_TOP = (12, 14, 28)
BG_BOTTOM = (26, 22, 48)
MOON_COLOR = (235, 225, 255)

PLATFORM_COLOR = (36, 40, 62)
PLATFORM_TRIM = (76, 86, 128)
PERCH_COLOR = (58, 42, 78)
PERCH_TRIM = (180, 110, 255)
GROUND_COLOR = (22, 24, 38)

NINJA_BODY = (24, 28, 42)
NINJA_SCARF = (235, 64, 88)
NINJA_EYES = (110, 245, 255)

SLASH_COLOR = (120, 245, 255)
SHURIKEN_COLOR = (220, 235, 255)

# DFS visualization colors
DFS_EDGE_IDLE = (150, 175, 225)      # Contrasting graph lines
DFS_NODE_IDLE = (255, 65, 85)        # Bright red before tracking
DFS_STACK_COLOR = (0, 240, 255)      # Active DFS stack path
DFS_VISITED_COLOR = (75, 185, 255)   # Contrasting explored nodes
DFS_BACKTRACK_COLOR = (255, 170, 55) # Dead-end / popped from stack
DFS_TARGET_COLOR = (255, 35, 65)     # Locked enemy cluster (bright red)

# Enemy colors by difficulty
ENEMY_EASY = (230, 95, 95)
ENEMY_MEDIUM = (245, 150, 55)
ENEMY_DIFFICULT = (210, 60, 235)

UI_BG = (14, 16, 28, 210)
UI_BORDER = (80, 95, 140)
TEXT_WHITE = (240, 244, 255)
TEXT_MUTED = (155, 165, 195)
ACCENT_CYAN = (0, 235, 255)
ACCENT_GOLD = (255, 205, 85)
ACCENT_CRIMSON = (255, 65, 100)

THEMES = {
    "dark": {
        "bg_top": BG_TOP,
        "bg_bottom": BG_BOTTOM,
        "platform": PLATFORM_COLOR,
        "platform_trim": PLATFORM_TRIM,
        "perch": PERCH_COLOR,
        "perch_trim": PERCH_TRIM,
        "ground": GROUND_COLOR,
        "ground_trim": (145, 130, 195),
        "panel_bg": UI_BG,
        "panel_border": UI_BORDER,
        "text_primary": TEXT_WHITE,
        "text_muted": TEXT_MUTED,
        "accent_cyan": ACCENT_CYAN,
        "accent_gold": ACCENT_GOLD,
        "accent_crimson": ACCENT_CRIMSON,
        "hp_bg": (40, 25, 35),
        "hp_fill": (80, 235, 155),
        "btn_idle": (28, 32, 52),
        "btn_border": (90, 110, 155),
        "btn_active": (44, 96, 138),
        "btn_cd": (48, 52, 74),
        "dfs_edge_idle": DFS_EDGE_IDLE,
        "dfs_node_idle": DFS_NODE_IDLE,
        "dfs_stack": DFS_STACK_COLOR,
        "dfs_visited": DFS_VISITED_COLOR,
        "dfs_backtrack": DFS_BACKTRACK_COLOR,
        "dfs_target": DFS_TARGET_COLOR,
        "game_over_bg": (8, 10, 18, 205),
        "letterbox_bg": (6, 8, 16),
    },
    "light": {
        "bg_top": (212, 230, 248),
        "bg_bottom": (246, 226, 238),
        "platform": (236, 240, 250),
        "platform_trim": (110, 128, 172),
        "perch": (243, 230, 255),
        "perch_trim": (142, 72, 215),
        "ground": (218, 224, 238),
        "ground_trim": (102, 114, 158),
        "panel_bg": (248, 250, 255, 228),
        "panel_border": (132, 148, 186),
        "text_primary": (24, 30, 48),
        "text_muted": (82, 94, 125),
        "accent_cyan": (0, 128, 196),
        "accent_gold": (186, 118, 8),
        "accent_crimson": (210, 30, 70),
        "hp_bg": (214, 220, 232),
        "hp_fill": (30, 180, 110),
        "btn_idle": (236, 241, 252),
        "btn_border": (132, 148, 186),
        "btn_active": (195, 225, 250),
        "btn_cd": (150, 158, 178),
        "dfs_edge_idle": (85, 105, 155),
        "dfs_node_idle": (225, 35, 60),
        "dfs_stack": (0, 135, 205),
        "dfs_visited": (35, 125, 215),
        "dfs_backtrack": (220, 105, 15),
        "dfs_target": (225, 15, 50),
        "game_over_bg": (240, 244, 252, 222),
        "letterbox_bg": (224, 230, 242),
    },
}


def ease_in_out_cubic(t: float) -> float:
    """Smooth cubic ease-in-out curve for [0, 1] transition progress."""
    t = max(0.0, min(1.0, t))
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def lerp_color(
    c1: tuple[int, ...],
    c2: tuple[int, ...],
    t: float,
) -> tuple[int, ...]:
    """Linearly interpolate between two RGB or RGBA color tuples."""
    t = max(0.0, min(1.0, t))
    if t <= 0.0:
        return c1
    if t >= 1.0:
        return c2
    if len(c1) == 4 or len(c2) == 4:
        a1 = c1[3] if len(c1) == 4 else 255
        a2 = c2[3] if len(c2) == 4 else 255
        return (
            int(round(c1[0] + (c2[0] - c1[0]) * t)),
            int(round(c1[1] + (c2[1] - c1[1]) * t)),
            int(round(c1[2] + (c2[2] - c1[2]) * t)),
            int(round(a1 + (a2 - a1) * t)),
        )
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def get_theme(light_mode: bool, blend: float | None = None) -> dict[str, tuple[int, ...]]:
    """Return dark, light, or smoothly interpolated theme palette."""
    if blend is None:
        return THEMES["light" if light_mode else "dark"]
    if blend <= 0.0:
        return THEMES["dark"]
    if blend >= 1.0:
        return THEMES["light"]
    dark_theme = THEMES["dark"]
    light_theme = THEMES["light"]
    return {
        key: lerp_color(dark_theme[key], light_theme[key], blend)
        for key in dark_theme
    }
