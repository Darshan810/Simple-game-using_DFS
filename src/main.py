"""Main entry point for Shadow DFS — 2D Ninja Hyper Sense & Super Aura."""

import math
import pygame
from settings import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FPS,
    MATCH_DURATION,
    PHASE_EASY_END,
    PHASE_MEDIUM_END,
    HYPER_SENSE_COOLDOWN,
    HYPER_SENSE_SLOWMO,
    SUPER_THUNDER_SLOWMO,
    DFS_STEP_INTERVAL_DEMO,
    DFS_STEP_INTERVAL_FAST,
    DFS_STEP_INTERVAL_AURA,
    THEME_TRANSITION_DURATION,
    TEXT_WHITE,
    TEXT_MUTED,
    ACCENT_CYAN,
    ACCENT_GOLD,
    ACCENT_CRIMSON,
    DFS_BACKTRACK_COLOR,
    ease_in_out_cubic,
    get_theme,
    lerp_color,
)
from world import World
from dfs_sense import DFSSense
from entities import Ninja, Shuriken, SlashEffect, ClusterManager
from vfx import (
    VFXManager,
    CameraController,
    apply_hyper_vision_post_fx,
    apply_impact_frame,
)


def get_difficulty_phase(elapsed: float) -> str:
    if elapsed < PHASE_EASY_END:
        return "EASY"
    if elapsed < PHASE_MEDIUM_END:
        return "MEDIUM"
    return "DIFFICULT"


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Shadow DFS — 2D Ninja Hyper Sense & Super Aura")
        self.is_fullscreen = False
        self.light_mode = False
        self.theme_progress = 0.0
        self.theme_blend = 0.0
        self.display = self._apply_display_mode()
        self.screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)).convert()
        self.clock = pygame.time.Clock()

        self.font_lg = pygame.font.SysFont("consolas", 30, bold=True)
        self.font_md = pygame.font.SysFont("consolas", 18, bold=True)
        self.font_sm = pygame.font.SysFont("consolas", 14, bold=True)
        self.font_xs = pygame.font.SysFont("consolas", 12, bold=True)
        self._hud_poly_cache: dict[tuple[int, int, tuple[int, ...], tuple[int, ...], int, int], pygame.Surface] = {}

        # Bottom & utility interactive HUD rects (matching sleek angled-pill layout)
        self.find_btn_rect = pygame.Rect(42, SCREEN_HEIGHT - 56, 232, 36)
        self.speed_btn_rect = pygame.Rect(22, SCREEN_HEIGHT - 92, 184, 28)
        self.aura_btn_rect = pygame.Rect(284, SCREEN_HEIGHT - 56, 170, 36)
        self.thunder_btn_rect = pygame.Rect(284, SCREEN_HEIGHT - 92, 170, 28)
        self.theme_btn_rect = pygame.Rect(948, SCREEN_HEIGHT - 92, 148, 28)
        self.fullscreen_btn_rect = pygame.Rect(1104, SCREEN_HEIGHT - 92, 156, 28)
        self.reset()

    def _apply_display_mode(self) -> pygame.Surface:
        if self.is_fullscreen:
            return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        return pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.RESIZABLE)

    def _present_rect(self) -> pygame.Rect:
        dw, dh = self.display.get_size()
        scale = min(dw / SCREEN_WIDTH, dh / SCREEN_HEIGHT)
        pw = max(1, int(SCREEN_WIDTH * scale))
        ph = max(1, int(SCREEN_HEIGHT * scale))
        return pygame.Rect((dw - pw) // 2, (dh - ph) // 2, pw, ph)

    def _window_to_canvas_pos(self, pos: tuple[int, int]) -> tuple[int, int]:
        rect = self._present_rect()
        cx = int((pos[0] - rect.x) * (SCREEN_WIDTH / rect.width))
        cy = int((pos[1] - rect.y) * (SCREEN_HEIGHT / rect.height))
        return cx, cy

    def toggle_fullscreen(self) -> None:
        self.is_fullscreen = not self.is_fullscreen
        self.display = self._apply_display_mode()
        mode_label = "FULLSCREEN" if self.is_fullscreen else "WINDOWED"
        self._show_banner(f"DISPLAY MODE :: {mode_label}", 1.4)

    def toggle_theme(self) -> None:
        self.light_mode = not self.light_mode
        theme_label = "LIGHT MODE" if self.light_mode else "DARK MODE"
        self._show_banner(f"THEME :: {theme_label}", 1.4)

    def reset(self) -> None:
        self.world = World()
        self.vfx = VFXManager()
        self.camera = CameraController()
        self.dfs = DFSSense(self.world, self.vfx)

        self.player = Ninja(180.0, float(self.world.ground_y))
        self.clusters = ClusterManager(self.world)
        self.clusters.spawn_clusters("EASY", self.player.x)

        self.player_shurikens: list[Shuriken] = []
        self.enemy_shurikens: list[Shuriken] = []
        self.slashes: list[SlashEffect] = []

        self.elapsed = 0.0
        self.score = 0
        self.kills = 0
        self.game_over = False
        self.pulse_time = 0.0

        # Hyper Sense state: "IDLE" | "LEAPING" | "SCANNING" | "LOCKED"
        self.sense_state = "IDLE"
        self.hyper_wave_radius = 0.0
        self.banner_text = ""
        self.banner_timer = 0.0
        self.banner_color: tuple[int, ...] | None = None

    def _show_banner(
        self,
        text: str,
        duration: float = 2.0,
        color: tuple[int, ...] | None = None,
    ) -> None:
        self.banner_text = text
        self.banner_timer = duration
        self.banner_color = color

    def trigger_hyper_sense(self) -> None:
        if self.game_over:
            return
        if self.sense_state == "LOCKED" and self.dfs.target_pos is not None:
            # Find targeted enemy, teleport with thunder trail, and instantly kill target!
            target_enemy = self.clusters.find_target_enemy(
                self.dfs.target_cluster_id, self.dfs.target_enemy_name
            )
            if target_enemy is None:
                self.dfs.stop()
                self.sense_state = "IDLE"
                self.hyper_wave_radius = 0.0
                self._show_banner(
                    "TARGET ALREADY ELIMINATED",
                    duration=1.4,
                    color=DFS_BACKTRACK_COLOR,
                )
                return

            tx, ty = target_enemy.x, target_enemy.y
            self.player.teleport_to(tx, ty, self.vfx)
            self.camera.add_shake(0.55)

            tname = target_enemy.name
            self.vfx.spawn_super_lightning(
                tx, max(0.0, ty - 260), tx, ty - 22, trigger_impact=False
            )
            self._on_enemy_killed(target_enemy, bonus=60)
            self._show_banner(f"TELEPORT EXECUTION :: {tname} KILLED!")

            self.dfs.stop()
            self.sense_state = "IDLE"
            self.hyper_wave_radius = 0.0
            self.player.hyper_cooldown = HYPER_SENSE_COOLDOWN
            return

        if self.sense_state != "IDLE" or self.player.hyper_cooldown > 0:
            return

        perch = self.world.nearest_highest_perch(self.player.x, self.player.y)
        self.player.start_perch_leap(perch.x, perch.y)
        self.sense_state = "LEAPING"
        self.hyper_wave_radius = 10.0
        self.camera.add_shake(0.28)

    def trigger_super_aura(self) -> None:
        if self.game_over:
            return
        if self.player.activate_super_aura():
            self.camera.add_shake(0.45)
            self.vfx.spawn_thunder_trail(
                self.player.x,
                max(0.0, self.player.y - 320),
                self.player.x,
                self.player.y - 30,
                color=(255, 225, 95),
                life=0.32,
                jitter=18.0,
                width=4,
                sparks=10,
            )
            self._show_banner("SUPER AURA UNLEASHED! [F] FOR DFS THUNDER", 2.2)

    def trigger_super_thunder(self) -> None:
        """Runs instant DFS in FAST mode or Super Slow-Mo live DFS in DEMO mode, then strikes."""
        if self.game_over or not self.player.is_super_aura:
            return
        if self.player.super_thunder_cooldown > 0 or self.sense_state != "IDLE":
            return

        targets = self.clusters.get_cluster_targets(self.player.x, self.player.y)
        if not targets:
            self._show_banner("DFS THUNDER :: NO TARGETS FOUND", 1.4, color=DFS_BACKTRACK_COLOR)
            return

        if not self.dfs.demo_speed:
            found = self.dfs.find_nearest_via_dfs(self.player.x, self.player.y, targets)
            if found is None:
                self._show_banner("DFS THUNDER :: NO REACHABLE TARGET", 1.4, color=DFS_BACKTRACK_COLOR)
                return
            cid, tx, ty, ename = found
            self._strike_super_thunder_target(cid, (tx, ty), ename)
            return

        self.sense_state = "AURA_SCANNING"
        self.hyper_wave_radius = 10.0
        self.camera.add_shake(0.32)
        self.dfs.start(self.player.x, self.player.y, targets)
        self._show_banner("SUPER SLOW MODE :: DFS THUNDER SEARCH...", 1.6)

    def _strike_super_thunder_target(
        self,
        cid: int | None,
        target_pos: tuple[float, float] | None,
        ename: str | None,
    ) -> None:
        """Fires Super Lightning + impact frame + slight zoom-out onto the DFS-locked target."""
        if target_pos is None or cid is None:
            return

        target_enemy = self.clusters.find_target_enemy(cid, ename)
        tx, ty = (target_enemy.x, target_enemy.y) if target_enemy else target_pos

        self.player.super_thunder_cooldown = 1.15
        self.player.facing = 1 if tx >= self.player.x else -1

        self.camera.trigger_thunder_zoom()
        ox, oy = self.player.center
        self.vfx.spawn_super_lightning(ox, oy, tx, ty - 24, trigger_impact=True)

        if target_enemy is not None:
            self._on_enemy_killed(target_enemy, bonus=100)
        for enemy in self.clusters.enemies[:]:
            if enemy.cluster_id == cid and math.hypot(enemy.x - tx, enemy.y - ty) <= 90:
                enemy.hp = 0
                self._on_enemy_killed(enemy, bonus=50)

        self._show_banner(f"DFS SUPER THUNDER :: {ename or 'TARGET'} OBLITERATED!")

    def _execute_super_thunder(self) -> None:
        """Complete animated AURA_SCANNING DFS and strike the locked target."""
        cid = self.dfs.target_cluster_id
        ename = self.dfs.target_enemy_name
        target_pos = self.dfs.target_pos
        self.dfs.stop()
        self.sense_state = "IDLE"
        self.hyper_wave_radius = 0.0
        self._strike_super_thunder_target(cid, target_pos, ename)

    def perform_slash(self) -> None:
        if self.game_over or self.player.slash_cooldown > 0 or self.player.is_leaping_to_perch:
            return
        self.player.slash_cooldown = 0.25
        self.player.start_sword_swing()
        cx, cy = self.player.center
        self.slashes.append(
            SlashEffect(cx + self.player.facing * 28, cy, self.player.facing, self.player.is_super_aura)
        )

        hitbox = pygame.Rect(
            int(cx + (0 if self.player.facing > 0 else -92)),
            int(cy - 48),
            92,
            96,
        )
        dmg = 999 if self.player.is_super_aura else 2
        for enemy in self.clusters.enemies[:]:
            if hitbox.colliderect(enemy.rect):
                enemy.hp -= dmg
                enemy.hit_flash = 0.14
                enemy.vx = self.player.facing * 200
                if enemy.hp <= 0:
                    self._on_enemy_killed(enemy)

    def perform_shuriken(self) -> None:
        if self.game_over or self.player.shuriken_cooldown > 0 or self.player.is_leaping_to_perch:
            return
        self.player.shuriken_cooldown = 0.26
        cx, cy = self.player.center
        dmg = 999 if self.player.is_super_aura else 1
        self.player_shurikens.append(
            Shuriken(cx + self.player.facing * 18, cy - 6, self.player.facing * 780.0, 0.0, True, damage=dmg)
        )

    def _on_enemy_killed(self, enemy, bonus: int = 0) -> None:
        if enemy in self.clusters.enemies:
            self.clusters.enemies.remove(enemy)
            self.kills += 1
            pts = 100 if enemy.difficulty == "EASY" else (180 if enemy.difficulty == "MEDIUM" else 280)
            self.score += pts + bonus

    def update(self, raw_dt: float) -> None:
        self.pulse_time += raw_dt
        self.banner_timer = max(0.0, self.banner_timer - raw_dt)

        target_theme = 1.0 if self.light_mode else 0.0
        if self.theme_progress != target_theme:
            step = raw_dt / THEME_TRANSITION_DURATION
            if self.theme_progress < target_theme:
                self.theme_progress = min(target_theme, self.theme_progress + step)
            else:
                self.theme_progress = max(target_theme, self.theme_progress - step)
            self.theme_blend = ease_in_out_cubic(self.theme_progress)

        if self.game_over:
            return

        # Freeze briefly on manga impact frame for extra punch
        if self.vfx.impact_timer > 0:
            self.vfx.update(raw_dt)
            self.camera.update(raw_dt, self.player.x, self.player.y, self.sense_state)
            return

        if self.sense_state == "AURA_SCANNING":
            world_dt = raw_dt * SUPER_THUNDER_SLOWMO
        elif self.sense_state in ("SCANNING", "LOCKED"):
            world_dt = raw_dt * HYPER_SENSE_SLOWMO
        else:
            world_dt = raw_dt

        self.elapsed += world_dt
        self.world.update_scenery(world_dt)
        if self.elapsed >= MATCH_DURATION or self.player.hp <= 0:
            self.elapsed = min(self.elapsed, MATCH_DURATION)
            self.game_over = True
            self.dfs.stop()
            return

        if self.sense_state in ("LEAPING", "SCANNING", "LOCKED", "AURA_SCANNING"):
            self.hyper_wave_radius += raw_dt * 1650.0
            if self.sense_state in ("SCANNING", "AURA_SCANNING"):
                self.camera.add_shake(raw_dt * 0.45)

        difficulty = get_difficulty_phase(self.elapsed)
        keys = pygame.key.get_pressed()
        self.player.handle_movement(keys, world_dt)

        landed_on_perch = self.player.update(
            raw_dt if self.sense_state == "LEAPING" else world_dt,
            self.world,
            self.vfx,
        )
        if landed_on_perch and self.sense_state == "LEAPING":
            self.sense_state = "SCANNING"
            self.camera.add_shake(0.38)
            targets = self.clusters.get_cluster_targets(self.player.x, self.player.y)
            self.dfs.start(self.player.x, self.player.y, targets)

        if self.sense_state == "SCANNING":
            interval = DFS_STEP_INTERVAL_DEMO if self.dfs.demo_speed else DFS_STEP_INTERVAL_FAST
            self.dfs.update(raw_dt, interval)
            if self.dfs.finished:
                if self.dfs.target_pos is not None:
                    self.sense_state = "LOCKED"
                else:
                    self.sense_state = "IDLE"
                    self.dfs.stop()
                    self._show_banner("HYPER SENSE :: NO TARGETS FOUND", 1.5, color=DFS_BACKTRACK_COLOR)
        elif self.sense_state == "AURA_SCANNING":
            self.dfs.update(raw_dt, DFS_STEP_INTERVAL_AURA)
            if self.dfs.finished:
                self._execute_super_thunder()

        self.clusters.update(world_dt, difficulty, self.player.x)
        for enemy in self.clusters.enemies:
            enemy.update(world_dt, self.world, self.player, self.enemy_shurikens)
            if self.player.invuln_timer <= 0 and enemy.rect.colliderect(self.player.rect):
                self.player.hp -= 12
                self.player.invuln_timer = 0.7

        for sh in self.player_shurikens[:]:
            sh.update(world_dt)
            if sh.life <= 0:
                self.player_shurikens.remove(sh)
                continue
            for enemy in self.clusters.enemies[:]:
                if enemy.rect.collidepoint(sh.x, sh.y):
                    enemy.hp -= sh.damage
                    enemy.hit_flash = 0.1
                    if sh in self.player_shurikens:
                        self.player_shurikens.remove(sh)
                    if enemy.hp <= 0:
                        self._on_enemy_killed(enemy)
                    break

        for sh in self.enemy_shurikens[:]:
            sh.update(world_dt)
            if sh.life <= 0:
                self.enemy_shurikens.remove(sh)
                continue
            if self.player.invuln_timer <= 0 and self.player.rect.collidepoint(sh.x, sh.y):
                self.player.hp -= sh.damage
                self.player.invuln_timer = 0.5
                self.enemy_shurikens.remove(sh)

        for sl in self.slashes[:]:
            sl.update(raw_dt)
            if sl.timer <= 0:
                self.slashes.remove(sl)

        self.vfx.update(raw_dt)
        self.camera.update(raw_dt, self.player.x, self.player.y, self.sense_state)

    def _draw_chamfer_panel(
        self,
        rect: pygame.Rect,
        fill_col: tuple[int, ...],
        border_col: tuple[int, ...],
        cut: int = 10,
        border_w: int = 2,
    ) -> None:
        fill_rgba = fill_col if len(fill_col) == 4 else (*fill_col, 220)
        b_rgba = border_col if len(border_col) == 4 else (*border_col, 255)
        use_cache = self.theme_blend <= 0.0 or self.theme_blend >= 1.0
        key = (rect.width, rect.height, fill_rgba, b_rgba, cut, border_w)
        surf = self._hud_poly_cache.get(key) if use_cache else None
        if surf is None:
            w, h = rect.width, rect.height
            c = min(cut, w // 3, h // 2)
            pts = [
                (c, 0),
                (w - c - 1, 0),
                (w - 1, c),
                (w - 1, h - c - 1),
                (w - c - 1, h - 1),
                (c, h - 1),
                (0, h - c - 1),
                (0, c),
            ]
            surf = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.polygon(surf, fill_rgba, pts)
            pygame.draw.polygon(surf, b_rgba, pts, border_w)
            if use_cache:
                self._hud_poly_cache[key] = surf
        self.screen.blit(surf, rect.topleft)

    def _draw_shuriken_badge(self, cx: int, cy: int, border_col: tuple[int, ...], blend: float) -> None:
        bg_col = lerp_color((14, 18, 32), (242, 246, 255), blend)
        blade_col = lerp_color((235, 242, 255), (42, 52, 78), blend)
        pygame.draw.circle(self.screen, bg_col, (cx, cy), 19)
        pygame.draw.circle(self.screen, border_col, (cx, cy), 19, 2)
        pts = [
            (cx, cy - 14), (cx + 4, cy - 4),
            (cx + 14, cy), (cx + 4, cy + 4),
            (cx, cy + 14), (cx - 4, cy + 4),
            (cx - 14, cy), (cx - 4, cy - 4),
        ]
        pygame.draw.polygon(self.screen, blade_col, pts)
        pygame.draw.circle(self.screen, bg_col, (cx, cy), 3)

    def _draw_skull_icon(self, cx: int, cy: int, col: tuple[int, ...]) -> None:
        pygame.draw.circle(self.screen, col, (cx, cy - 2), 6)
        pygame.draw.rect(self.screen, col, (cx - 4, cy + 2, 8, 4), border_radius=1)
        eye_col = lerp_color((14, 18, 32), (248, 250, 255), self.theme_blend)
        pygame.draw.circle(self.screen, eye_col, (cx - 2, cy - 2), 1)
        pygame.draw.circle(self.screen, eye_col, (cx + 2, cy - 2), 1)

    def _draw_stopwatch_icon(self, cx: int, cy: int, col: tuple[int, ...]) -> None:
        pygame.draw.circle(self.screen, col, (cx, cy + 1), 10, 2)
        pygame.draw.line(self.screen, col, (cx - 3, cy - 11), (cx + 3, cy - 11), 2)
        pygame.draw.line(self.screen, col, (cx, cy - 11), (cx, cy - 9), 2)
        pygame.draw.line(self.screen, col, (cx, cy + 1), (cx, cy - 4), 2)
        pygame.draw.line(self.screen, col, (cx, cy + 1), (cx + 4, cy + 3), 2)

    def _draw_radar_badge(self, cx: int, cy: int, border_col: tuple[int, ...], ring_col: tuple[int, ...], blend: float) -> None:
        bg_col = lerp_color((14, 18, 32), (242, 246, 255), blend)
        pygame.draw.circle(self.screen, bg_col, (cx, cy), 20)
        pygame.draw.circle(self.screen, border_col, (cx, cy), 20, 2)
        pygame.draw.circle(self.screen, ring_col, (cx, cy), 13, 1)
        pygame.draw.circle(self.screen, ring_col, (cx, cy), 6, 1)
        pygame.draw.circle(self.screen, ring_col, (cx, cy), 2)
        pygame.draw.line(self.screen, ring_col, (cx - 15, cy), (cx + 15, cy), 1)
        pygame.draw.line(self.screen, ring_col, (cx, cy - 15), (cx, cy + 15), 1)

    def _draw_keycap(
        self,
        x: int,
        cy: int,
        key_txt: str,
        label_txt: str,
        border_col: tuple[int, ...],
        text_col: tuple[int, ...],
        muted_col: tuple[int, ...],
    ) -> int:
        k_surf = self.font_xs.render(key_txt, True, text_col)
        kw = k_surf.get_width() + 10
        kh = 20
        k_rect = pygame.Rect(x, cy - kh // 2, kw, kh)
        pygame.draw.rect(self.screen, border_col, k_rect, 1, border_radius=4)
        self.screen.blit(k_surf, k_surf.get_rect(center=k_rect.center))
        l_surf = self.font_xs.render(label_txt, True, muted_col)
        self.screen.blit(l_surf, (x + kw + 4, cy - l_surf.get_height() // 2))
        return x + kw + 4 + l_surf.get_width() + 12

    def draw_hud(self) -> None:
        blend = self.theme_blend
        theme = get_theme(self.light_mode, blend=blend)
        text_primary = theme["text_primary"]
        text_muted = theme["text_muted"]
        accent_cyan = theme["accent_cyan"]
        accent_gold = theme["accent_gold"]
        accent_crimson = theme["accent_crimson"]

        remaining = max(0.0, MATCH_DURATION - self.elapsed)
        mins = int(remaining // 60)
        secs = int(remaining % 60)
        phase = get_difficulty_phase(self.elapsed)
        phase_col = (75, 225, 130) if phase == "EASY" else (accent_gold if phase == "MEDIUM" else accent_crimson)

        # --- TOP-LEFT: Score pill (with shuriken badge), Kills pill (with skull), & compact HP bar ---
        score_rect = pygame.Rect(34, 16, 168, 34)
        self._draw_chamfer_panel(score_rect, theme["panel_bg"], theme["panel_border"], cut=10, border_w=2)
        self._draw_shuriken_badge(36, 33, theme["panel_border"], blend)
        sc_lbl = self.font_sm.render(f"SCORE: {self.score}", True, text_primary)
        self.screen.blit(sc_lbl, (62, 33 - sc_lbl.get_height() // 2))

        kills_rect = pygame.Rect(214, 16, 174, 34)
        self._draw_chamfer_panel(kills_rect, theme["panel_bg"], theme["panel_border"], cut=10, border_w=2)
        self._draw_skull_icon(234, 33, text_primary)
        kl_lbl = self.font_sm.render(f"KILLS: {self.kills}", True, text_primary)
        self.screen.blit(kl_lbl, (250, 33 - kl_lbl.get_height() // 2))

        # Sleek HP bar tucked below Score/Kills
        hp_rect = pygame.Rect(22, 56, 366, 12)
        self._draw_chamfer_panel(hp_rect, theme["hp_bg"], theme["panel_border"], cut=4, border_w=1)
        hp_ratio = max(0.0, self.player.hp / self.player.max_hp)
        hp_w = max(0, int(360 * hp_ratio))
        if hp_w > 0:
            hp_col = theme["hp_fill"] if hp_ratio > 0.35 else accent_crimson
            pygame.draw.rect(self.screen, hp_col, (25, 59, hp_w, 6), border_radius=2)

        # --- TOP-CENTER: Floating Stopwatch + Countdown ---
        time_str = f"{mins:02d}:{secs:02d}"
        t_surf = self.font_lg.render(time_str, True, text_primary)
        total_w = 28 + t_surf.get_width()
        tx = SCREEN_WIDTH // 2 - total_w // 2
        if blend < 1.0:
            sh_surf = self.font_lg.render(time_str, True, (8, 10, 18))
            sh_surf.set_alpha(int(round(255 * (1.0 - blend))))
            self.screen.blit(sh_surf, (tx + 30, 19))
        self._draw_stopwatch_icon(tx + 11, 32, text_primary)
        self.screen.blit(t_surf, (tx + 28, 17))

        # --- TOP-RIGHT: Difficulty pill ---
        diff_rect = pygame.Rect(SCREEN_WIDTH - 252, 16, 232, 34)
        self._draw_chamfer_panel(diff_rect, theme["panel_bg"], theme["panel_border"], cut=10, border_w=2)
        d_pre = self.font_sm.render("DIFFICULTY:", True, text_muted)
        d_val = self.font_sm.render(phase, True, phase_col)
        dw = d_pre.get_width() + 8 + d_val.get_width()
        dx = diff_rect.centerx - dw // 2
        dy = diff_rect.centery - d_pre.get_height() // 2
        self.screen.blit(d_pre, (dx, dy))
        self.screen.blit(d_val, (dx + d_pre.get_width() + 8, dy))

        # --- PRESERVED INFORMATION TAB: Live DFS Stack Trace + Color Legend ---
        if self.dfs.active:
            dfs_box = pygame.Rect(18, 76, 460, 134)
            self._draw_chamfer_panel(dfs_box, theme["panel_bg"], accent_cyan, cut=10, border_w=2)

            stack_str = self.dfs.get_stack_display()
            hdr_txt = "SUPER AURA :: DFS THUNDER SEARCH" if self.sense_state == "AURA_SCANNING" else "HYPER VISION :: DFS LIVE TRACE"
            hdr_col = accent_gold if self.sense_state == "AURA_SCANNING" else accent_cyan
            lines = [
                (hdr_txt, hdr_col),
                (f"Action:  {self.dfs.last_action}", text_primary),
                (f"Stack:   [{stack_str}]", accent_gold),
                (f"Visited: {len(self.dfs.visited)}/{len(self.world.nodes)}   Backtracked: {len(self.dfs.backtracked)}", theme["dfs_backtrack"]),
                (f"Clusters: {len(self.dfs.discovered_clusters)}   Steps: {self.dfs.steps_taken}", text_muted),
            ]
            for i, (txt, col) in enumerate(lines):
                self.screen.blit(self.font_sm.render(txt, True, col), (30, 86 + i * 22))
            self.dfs.draw_legend(
                self.screen,
                self.font_sm,
                18,
                216,
                light_mode=self.light_mode,
                theme_blend=blend,
            )

        # --- ACTION BANNER TOAST (below top-center timer) ---
        if self.banner_timer > 0 and self.banner_text:
            b_col = self.banner_color if self.banner_color is not None else accent_gold
            b_surf = self.font_md.render(self.banner_text, True, b_col)
            b_rect = b_surf.get_rect(center=(SCREEN_WIDTH // 2, 74))
            pill_rect = pygame.Rect(b_rect.x - 18, b_rect.y - 6, b_rect.width + 36, b_rect.height + 12)
            self._draw_chamfer_panel(pill_rect, theme["panel_bg"], accent_cyan, cut=8, border_w=1)
            self.screen.blit(b_surf, b_rect)

        # --- BOTTOM-LEFT: Hyper Sense (with radar badge), Super Aura, DFS Speed & Thunder ---
        if self.sense_state == "LOCKED":
            btn_fill = (165, 25, 55, 235)
            btn_border = accent_crimson
            btn_label = "TELEPORT + KILL! [E]"
        elif self.sense_state in ("LEAPING", "SCANNING"):
            btn_fill = (24, 64, 98, 230)
            btn_border = accent_cyan
            btn_label = "DFS SCANNING..."
        elif self.player.hyper_cooldown > 0:
            btn_fill = (*theme["btn_cd"], 220)
            btn_border = theme["panel_border"]
            btn_label = f"SENSE ({self.player.hyper_cooldown:.1f}s)"
        else:
            btn_fill = theme["panel_bg"]
            btn_border = accent_cyan
            btn_label = "HYPER SENSE [E]"

        self._draw_chamfer_panel(self.find_btn_rect, btn_fill, btn_border, cut=10, border_w=2)
        self._draw_radar_badge(
            self.find_btn_rect.x + 2,
            self.find_btn_rect.centery,
            btn_border,
            accent_cyan,
            blend,
        )
        lbl = self.font_sm.render(btn_label, True, text_primary if btn_fill == theme["panel_bg"] else TEXT_WHITE)
        self.screen.blit(lbl, (self.find_btn_rect.x + 30, self.find_btn_rect.centery - lbl.get_height() // 2))

        # DFS Speed pill above Hyper Sense
        spd_txt = "DFS SPEED: DEMO [T]" if self.dfs.demo_speed else "DFS SPEED: FAST [T]"
        self._draw_chamfer_panel(self.speed_btn_rect, theme["panel_bg"], theme["btn_border"], cut=7, border_w=1)
        s_lbl = self.font_xs.render(spd_txt, True, text_muted)
        self.screen.blit(s_lbl, s_lbl.get_rect(center=self.speed_btn_rect.center))

        # Super Aura pill beside Hyper Sense
        if self.player.is_super_aura:
            aura_fill = (168, 108, 12, 235)
            aura_border = ACCENT_GOLD
            aura_lbl = f"AURA: {self.player.super_aura_timer:.1f}s"
            aura_txt_col = TEXT_WHITE
        elif self.player.super_aura_cooldown > 0:
            aura_fill = (*theme["btn_cd"], 220)
            aura_border = theme["panel_border"]
            aura_lbl = f"AURA ({self.player.super_aura_cooldown:.1f}s)"
            aura_txt_col = TEXT_WHITE
        else:
            aura_fill = theme["panel_bg"]
            aura_border = (165, 90, 235)
            aura_lbl = "SUPER AURA [Q]"
            aura_txt_col = text_primary

        self._draw_chamfer_panel(self.aura_btn_rect, aura_fill, aura_border, cut=10, border_w=2)
        albl = self.font_sm.render(aura_lbl, True, aura_txt_col)
        self.screen.blit(albl, albl.get_rect(center=self.aura_btn_rect.center))

        if self.player.is_super_aura:
            t_ready = self.player.super_thunder_cooldown <= 0
            t_fill = (24, 110, 158, 235) if t_ready else (*theme["btn_cd"], 220)
            t_txt = "DFS THUNDER [F]" if t_ready else f"THUNDER ({self.player.super_thunder_cooldown:.1f}s)"
            self._draw_chamfer_panel(self.thunder_btn_rect, t_fill, accent_cyan, cut=7, border_w=2)
            tlbl = self.font_xs.render(t_txt, True, TEXT_WHITE)
            self.screen.blit(tlbl, tlbl.get_rect(center=self.thunder_btn_rect.center))

        # --- BOTTOM-CENTER: Sleek Chamfered Minimap ---
        mm_w, mm_h = 336, 40
        mm_x, mm_y = 468, SCREEN_HEIGHT - 58
        mm_rect = pygame.Rect(mm_x, mm_y, mm_w, mm_h)
        self._draw_chamfer_panel(mm_rect, theme["panel_bg"], theme["panel_border"], cut=7, border_w=1)
        self.world.draw_minimap_platforms(
            self.screen,
            mm_x,
            mm_y,
            mm_w,
            mm_h,
            light_mode=self.light_mode,
            theme_blend=blend,
        )

        px = mm_x + int((self.player.x / self.world.width) * mm_w)
        py = mm_y + int((self.player.y / self.world.height) * mm_h)
        pygame.draw.circle(self.screen, accent_cyan, (px, py), 4)
        for _, (cx, cy) in self.clusters.get_active_cluster_centers().items():
            ex = mm_x + int((cx / self.world.width) * mm_w)
            ey = mm_y + int((cy / self.world.height) * mm_h)
            pygame.draw.circle(self.screen, accent_crimson, (ex, ey), 5)

        # --- BOTTOM-RIGHT: Theme/Fullscreen toggles + Keycap Controls Pill ---
        th_txt = "DARK MODE [L]" if self.light_mode else "LIGHT MODE [L]"
        th_border = lerp_color(theme["btn_border"], accent_cyan, blend)
        th_text_col = lerp_color(text_muted, text_primary, blend)
        self._draw_chamfer_panel(
            self.theme_btn_rect,
            theme["panel_bg"],
            th_border,
            cut=7,
            border_w=1,
        )
        th_lbl = self.font_xs.render(th_txt, True, th_text_col)
        self.screen.blit(th_lbl, th_lbl.get_rect(center=self.theme_btn_rect.center))

        fs_txt = "WINDOWED [F11]" if self.is_fullscreen else "FULLSCREEN [F11]"
        self._draw_chamfer_panel(
            self.fullscreen_btn_rect,
            theme["panel_bg"],
            accent_cyan if self.is_fullscreen else theme["btn_border"],
            cut=7,
            border_w=1,
        )
        fs_lbl = self.font_xs.render(fs_txt, True, text_primary if self.is_fullscreen else text_muted)
        self.screen.blit(fs_lbl, fs_lbl.get_rect(center=self.fullscreen_btn_rect.center))

        ctrl_rect = pygame.Rect(818, SCREEN_HEIGHT - 56, 442, 36)
        self._draw_chamfer_panel(ctrl_rect, theme["panel_bg"], theme["panel_border"], cut=10, border_w=2)
        kx = ctrl_rect.x + 18
        kcy = ctrl_rect.centery
        kx = self._draw_keycap(kx, kcy, "A/D", "MOVE", theme["panel_border"], text_primary, text_muted)
        kx = self._draw_keycap(kx, kcy, "SPACE", "JUMP", theme["panel_border"], text_primary, text_muted)
        kx = self._draw_keycap(kx, kcy, "X/J", "SLASH", theme["panel_border"], text_primary, text_muted)
        self._draw_keycap(kx, kcy, "K", "SHURIKEN", theme["panel_border"], text_primary, text_muted)

    def draw_game_over(self) -> None:
        theme = get_theme(self.light_mode, blend=self.theme_blend)
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill(theme["game_over_bg"])
        self.screen.blit(overlay, (0, 0))

        title = "TIME UP! HUNT COMPLETE" if self.player.hp > 0 else "FALLEN IN BATTLE"
        t_surf = self.font_lg.render(title, True, theme["accent_gold"] if self.player.hp > 0 else theme["accent_crimson"])
        s_surf = self.font_md.render(f"Final Score: {self.score}   |   Enemies Hunted: {self.kills}", True, theme["text_primary"])
        r_surf = self.font_md.render("Press [R] to Play Again  or  [ESC] to Quit", True, theme["accent_cyan"])

        self.screen.blit(t_surf, t_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50)))
        self.screen.blit(s_surf, s_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))
        self.screen.blit(r_surf, r_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 55)))

    def draw(self) -> None:
        cam_x, cam_y, view_w, view_h = self.camera.get_viewport()
        vw = max(1, int(math.ceil(view_w)))
        vh = max(1, int(math.ceil(view_h)))
        world_view = pygame.Surface((vw, vh))

        self.world.draw_background(
            world_view,
            cam_x,
            cam_y,
            self.elapsed,
            light_mode=self.light_mode,
            theme_blend=self.theme_blend,
        )
        self.world.draw_platforms(
            world_view,
            cam_x,
            cam_y,
            light_mode=self.light_mode,
            theme_blend=self.theme_blend,
        )

        for enemy in self.clusters.enemies:
            enemy.draw(world_view, cam_x, cam_y)
        for sh in self.player_shurikens:
            sh.draw(world_view, cam_x, cam_y)
        for sh in self.enemy_shurikens:
            sh.draw(world_view, cam_x, cam_y)
        for sl in self.slashes:
            sl.draw(world_view, cam_x, cam_y)

        self.vfx.draw(world_view, cam_x, cam_y)
        self.player.draw(world_view, cam_x, cam_y)

        # Scale zoomed world onto screen (nearest-neighbor keeps Mario pixel sprites crisp!)
        pygame.transform.scale(world_view, (SCREEN_WIDTH, SCREEN_HEIGHT), self.screen)

        # Post-FX: Hyper Vision / Super Slow DFS radial dull wave + subtle RGB split
        if self.sense_state in ("LEAPING", "SCANNING", "LOCKED", "AURA_SCANNING"):
            px_s, py_s = self.camera.world_to_screen(self.player.x, self.player.y - 34, cam_x, cam_y)
            rgb_shift = 2 if self.sense_state in ("SCANNING", "LOCKED", "AURA_SCANNING") else 1
            apply_hyper_vision_post_fx(self.screen, px_s, py_s, self.hyper_wave_radius, rgb_split_px=rgb_shift)

        # Draw DFS graph crisp & vivid above post-FX so nodes/lines never get washed out
        self.dfs.draw_graph_overlay(
            self.screen,
            cam_x,
            cam_y,
            self.pulse_time,
            light_mode=self.light_mode,
            zoom=self.camera.zoom,
            theme_blend=self.theme_blend,
        )

        # Post-FX: Manga impact frame on Super Aura Thunder hit
        if self.vfx.impact_timer > 0:
            apply_impact_frame(self.screen)

        self.draw_hud()
        if self.game_over:
            self.draw_game_over()

        if self.display.get_size() == (SCREEN_WIDTH, SCREEN_HEIGHT):
            self.display.blit(self.screen, (0, 0))
        else:
            rect = self._present_rect()
            self.display.fill(get_theme(self.light_mode, blend=self.theme_blend)["letterbox_bg"])
            self.display.blit(pygame.transform.scale(self.screen, rect.size), rect.topleft)

        pygame.display.flip()

    def run(self) -> None:
        running = True
        while running:
            raw_dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_r and self.game_over:
                        self.reset()
                    elif event.key in (pygame.K_w, pygame.K_SPACE, pygame.K_UP):
                        self.player.jump()
                    elif event.key == pygame.K_e:
                        self.trigger_hyper_sense()
                    elif event.key == pygame.K_t:
                        self.dfs.demo_speed = not self.dfs.demo_speed
                    elif event.key == pygame.K_q:
                        self.trigger_super_aura()
                    elif event.key == pygame.K_f:
                        self.trigger_super_thunder()
                    elif event.key in (pygame.K_j, pygame.K_x):
                        self.perform_slash()
                    elif event.key == pygame.K_k:
                        self.perform_shuriken()
                    elif event.key == pygame.K_l:
                        self.toggle_theme()
                    elif event.key == pygame.K_F11 or (
                        event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and (event.mod & pygame.KMOD_ALT)
                    ):
                        self.toggle_fullscreen()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    pos = self._window_to_canvas_pos(event.pos)
                    if event.button == 1:
                        if self.find_btn_rect.collidepoint(pos):
                            self.trigger_hyper_sense()
                        elif self.speed_btn_rect.collidepoint(pos):
                            self.dfs.demo_speed = not self.dfs.demo_speed
                        elif self.aura_btn_rect.collidepoint(pos):
                            self.trigger_super_aura()
                        elif self.player.is_super_aura and self.thunder_btn_rect.collidepoint(pos):
                            self.trigger_super_thunder()
                        elif self.theme_btn_rect.collidepoint(pos):
                            self.toggle_theme()
                        elif self.fullscreen_btn_rect.collidepoint(pos):
                            self.toggle_fullscreen()
                        else:
                            self.perform_slash()
                    elif event.button == 3:
                        self.perform_shuriken()

            self.update(raw_dt)
            self.draw()

        pygame.quit()


if __name__ == "__main__":
    Game().run()
