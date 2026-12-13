"""Ninja player, custom sword animation, Super Aura, Enemy AI, and 1-2 Cluster Spawner."""

from dataclasses import dataclass
import math
import random
import pygame
from world import World
from sprites import load_ninja_sprites
from vfx import VFXManager
from settings import (
    GRAVITY,
    PLAYER_SPEED,
    PLAYER_JUMP_VEL,
    PLAYER_MAX_FALL,
    SLASH_COLOR,
    SHURIKEN_COLOR,
    ENEMY_EASY,
    ENEMY_MEDIUM,
    ENEMY_DIFFICULT,
)

ENEMY_TITLES = {
    "EASY": ["Shadow Genin", "Mist Scout", "Bamboo Stalker", "Ash Bandit"],
    "MEDIUM": ["Viper Chunin", "Iron Ronin", "Night Blade", "Storm Striker"],
    "DIFFICULT": ["Crimson Oni", "Phantom Kage", "Blood Shogun", "Void Assassin"],
}


@dataclass
class Shuriken:
    x: float
    y: float
    vx: float
    vy: float
    from_player: bool = True
    life: float = 1.6
    damage: int = 1
    angle: float = 0.0

    def update(self, dt: float) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        self.angle += 18.0 * dt

    def draw(self, surface: pygame.Surface, camera_x: float, camera_y: float) -> None:
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        col = (255, 230, 110) if (self.from_player and self.damage >= 999) else (SHURIKEN_COLOR if self.from_player else (255, 120, 120))
        for i in range(4):
            a = self.angle + i * (math.pi / 2)
            px = sx + int(math.cos(a) * 8)
            py = sy + int(math.sin(a) * 8)
            pygame.draw.line(surface, col, (sx, sy), (px, py), 2)
        pygame.draw.circle(surface, (30, 35, 50), (sx, sy), 3)


@dataclass
class SlashEffect:
    x: float
    y: float
    facing: int
    super_aura: bool = False
    timer: float = 0.18
    duration: float = 0.18

    def update(self, dt: float) -> None:
        self.timer -= dt

    def draw(self, surface: pygame.Surface, camera_x: float, camera_y: float) -> None:
        if self.timer <= 0:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        rect = pygame.Rect(sx - 50, sy - 44, 100, 88)
        start_a = -0.8 if self.facing > 0 else math.pi - 0.8
        end_a = 0.9 if self.facing > 0 else math.pi + 0.9
        col = (255, 225, 95) if self.super_aura else SLASH_COLOR
        pygame.draw.arc(surface, col, rect, start_a, end_a, 6 if self.super_aura else 4)


class Ninja:
    """Player ninja with Mario-style pixel animation, 5-frame sword swing, Hyper Sense, & Super Aura."""

    def __init__(self, x: float, y: float) -> None:
        self.w = 34
        self.h = 64
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.jumps_left = 2
        self.used_double_jump = False
        self.anim_timer = 0.0

        self.sprites = load_ninja_sprites()

        self.hp = 100
        self.max_hp = 100
        self.invuln_timer = 0.0

        self.slash_cooldown = 0.0
        self.shuriken_cooldown = 0.0
        self.hyper_cooldown = 0.0

        # Custom 5-frame sword swing timer
        self.sword_anim_timer = 0.0
        self.sword_anim_duration = 0.25

        # Super Aura mode (one-shot kills + DFS-targeted Super Lightning Thunder)
        self.super_aura_timer = 0.0
        self.super_aura_cooldown = 0.0
        self.super_thunder_cooldown = 0.0

        # Hyper Sense leap-to-perch & teleport state
        self.is_leaping_to_perch = False
        self.perch_target: tuple[float, float] | None = None
        self.teleport_trail: list[tuple[float, float, float, pygame.Surface]] = []
        self._leap_trail_cd = 0.0

    @property
    def is_super_aura(self) -> bool:
        return self.super_aura_timer > 0.0

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), self.w, self.h)

    @property
    def center(self) -> tuple[float, float]:
        return (self.x, self.y - self.h / 2)

    def activate_super_aura(self) -> bool:
        if self.is_super_aura or self.super_aura_cooldown > 0:
            return False
        self.super_aura_timer = 10.0
        self.super_aura_cooldown = 14.0
        self.super_thunder_cooldown = 0.0
        return True

    def start_sword_swing(self) -> None:
        self.sword_anim_timer = self.sword_anim_duration

    def _current_sprite(self) -> tuple[pygame.Surface, int, int]:
        """Return (sprite_surface, x_offset, y_bob_offset) for the active ninja state."""
        direction = "right" if self.facing >= 0 else "left"
        bank = self.sprites[direction]

        if self.sword_anim_timer > 0:
            progress = 1.0 - (self.sword_anim_timer / self.sword_anim_duration)
            idx = min(4, max(0, int(progress * 5)))
            spr = bank["sword"][idx]
            # Anchor body in place while katana extends forward
            reach_shift = int(self.facing * max(0, (spr.get_width() - 56) * 0.34))
            return spr, reach_shift, 0

        if self.is_leaping_to_perch or (not self.on_ground and self.used_double_jump):
            return bank["double_jump"][0], 0, 0
        if not self.on_ground:
            return bank["jump"][0], 0, 0
        if abs(self.vx) > 5.0:
            step = int(self.anim_timer / 0.105) % 4
            frame = bank["run"][0 if step < 2 else 1]
            bob = -2 if step % 2 == 1 else 0
            return frame, 0, bob
        return bank["idle"][0], 0, 0

    def start_perch_leap(self, perch_x: float, perch_y: float) -> None:
        self.is_leaping_to_perch = True
        self.perch_target = (perch_x, perch_y)
        self.facing = 1 if perch_x >= self.x else -1
        self.vx = 0.0
        self.vy = 0.0
        self._leap_trail_cd = 0.0

    def teleport_to(self, tx: float, ty: float, vfx: VFXManager | None = None) -> None:
        """Teleport directly to target with afterimage trail AND crackling thunder trail."""
        ox, oy = self.x, self.y - 28
        direction = "right" if tx >= self.x else "left"
        trail_sprite = self.sprites[direction]["double_jump"][0]
        steps = 9
        for i in range(steps):
            t = i / steps
            ax = self.x + (tx - self.x) * t
            ay = self.y + (ty - self.y) * t
            self.teleport_trail.append((ax, ay, 0.38 - t * 0.15, trail_sprite))

        if vfx is not None:
            vfx.spawn_thunder_trail(ox, oy, tx, ty - 28, color=(0, 240, 255), life=0.36, jitter=22.0, width=4, sparks=12)
            vfx.spawn_thunder_trail(ox, oy - 8, tx, ty - 20, color=(255, 255, 255), life=0.25, jitter=14.0, width=2, sparks=6)

        self.facing = 1 if tx >= self.x else -1
        self.x = tx
        self.y = ty - 6
        self.vx = 0.0
        self.vy = -100.0
        self.jumps_left = 2
        self.used_double_jump = False
        self.invuln_timer = 0.55

    def handle_movement(self, keys: pygame.key.ScancodeWrapper, dt: float) -> None:
        if self.is_leaping_to_perch:
            return
        move = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move -= 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move += 1.0
        spd = PLAYER_SPEED * (1.22 if self.is_super_aura else 1.0)
        self.vx = move * spd
        if move != 0:
            self.facing = 1 if move > 0 else -1

    def jump(self) -> None:
        if self.is_leaping_to_perch:
            return
        if self.jumps_left > 0:
            if self.jumps_left == 1:
                self.used_double_jump = True
            self.vy = PLAYER_JUMP_VEL
            self.on_ground = False
            self.jumps_left -= 1

    def update(self, dt: float, world: World, vfx: VFXManager | None = None) -> bool:
        """Returns True on the frame the ninja lands on his Hyper Sense perch."""
        self.slash_cooldown = max(0.0, self.slash_cooldown - dt)
        self.shuriken_cooldown = max(0.0, self.shuriken_cooldown - dt)
        self.hyper_cooldown = max(0.0, self.hyper_cooldown - dt)
        self.invuln_timer = max(0.0, self.invuln_timer - dt)
        self.sword_anim_timer = max(0.0, self.sword_anim_timer - dt)
        self.super_thunder_cooldown = max(0.0, self.super_thunder_cooldown - dt)

        if self.super_aura_timer > 0:
            self.super_aura_timer = max(0.0, self.super_aura_timer - dt)
            if vfx is not None and random.random() < 0.35:
                ax = self.x + random.uniform(-22, 22)
                ay = self.y - random.uniform(8, 66)
                vfx.spawn_thunder_trail(
                    ax,
                    ay,
                    ax + random.uniform(-16, 16),
                    ay - random.uniform(12, 28),
                    color=random.choice([(255, 225, 95), (90, 240, 255)]),
                    life=0.14,
                    jitter=6.0,
                    width=2,
                    sparks=1,
                )
        else:
            self.super_aura_cooldown = max(0.0, self.super_aura_cooldown - dt)

        if self.on_ground and abs(self.vx) > 5.0:
            self.anim_timer += dt
        else:
            self.anim_timer = 0.0

        self.teleport_trail = [
            (ax, ay, t - dt, spr) for (ax, ay, t, spr) in self.teleport_trail if t - dt > 0
        ]

        # Fast acrobatic dash to highest perch with thunder & afterimage trails
        if self.is_leaping_to_perch and self.perch_target is not None:
            px, py = self.perch_target
            prev_x, prev_y = self.x, self.y - 28
            dx = px - self.x
            dy = py - self.y
            dist = math.hypot(dx, dy)
            speed = 1350.0
            step_dist = speed * dt
            direction = "right" if self.facing >= 0 else "left"
            leap_spr = self.sprites[direction]["double_jump"][0]

            if dist <= max(18.0, step_dist):
                self.x = px
                self.y = py
                self.vx = 0.0
                self.vy = 0.0
                self.is_leaping_to_perch = False
                self.on_ground = True
                self.jumps_left = 2
                self.used_double_jump = False
                if vfx is not None:
                    vfx.spawn_thunder_trail(prev_x, prev_y, self.x, self.y - 28, color=(0, 240, 255), life=0.28, jitter=14.0, width=3, sparks=6)
                return True

            self.x += (dx / dist) * step_dist
            self.y += (dy / dist) * step_dist
            self.teleport_trail.append((self.x, self.y, 0.22, leap_spr))
            self._leap_trail_cd -= dt
            if vfx is not None and self._leap_trail_cd <= 0:
                self._leap_trail_cd = 0.035
                vfx.spawn_thunder_trail(prev_x, prev_y, self.x, self.y - 28, color=(0, 235, 255), life=0.22, jitter=12.0, width=3, sparks=3)
            return False

        # Standard platformer physics
        self.vy = min(PLAYER_MAX_FALL, self.vy + GRAVITY * dt)
        self.x = max(20.0, min(world.width - 20.0, self.x + self.vx * dt))

        prev_bottom = self.y
        self.y += self.vy * dt
        self.on_ground = False

        if self.vy >= 0:
            for plat in world.platforms:
                r = plat.rect
                if self.x + self.w * 0.4 > r.left and self.x - self.w * 0.4 < r.right:
                    if prev_bottom <= r.top + 6 and self.y >= r.top:
                        self.y = float(r.top)
                        self.vy = 0.0
                        self.on_ground = True
                        self.jumps_left = 2
                        self.used_double_jump = False
                        break

        return False

    def draw(self, surface: pygame.Surface, camera_x: float, camera_y: float) -> None:
        # Super Aura electric golden-cyan glow behind ninja
        if self.is_super_aura:
            cx = int(self.x - camera_x)
            cy = int(self.y - 36 - camera_y)
            pulse = 36 + int(6 * math.sin(self.super_aura_timer * 14))
            pygame.draw.circle(surface, (255, 215, 70), (cx, cy), pulse, 2)
            pygame.draw.circle(surface, (0, 235, 255), (cx, cy), pulse - 8, 2)

        # Teleport / leap sprite afterimages
        for ax, ay, life, spr in self.teleport_trail:
            ghost = spr.copy()
            ghost.fill((0, 220, 255, 255), special_flags=pygame.BLEND_RGBA_MULT)
            ghost.set_alpha(int(max(40, min(190, life * 500))))
            gx = int(ax - ghost.get_width() // 2 - camera_x)
            gy = int(ay - ghost.get_height() - camera_y)
            surface.blit(ghost, (gx, gy))

        sprite, x_off, bob = self._current_sprite()
        if self.invuln_timer > 0 and int(self.invuln_timer * 20) % 2 == 0:
            sprite = sprite.copy()
            sprite.set_alpha(150)

        sx = int(self.x - sprite.get_width() // 2 + x_off - camera_x)
        sy = int(self.y - sprite.get_height() + bob - camera_y)
        surface.blit(sprite, (sx, sy))


class Enemy:
    """Named enemy ninja whose HP and AI intelligence scale across Easy / Medium / Difficult."""

    def __init__(self, x: float, y: float, cluster_id: int, difficulty: str, enemy_num: int = 1) -> None:
        self.w = 28
        self.h = 44
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.cluster_id = cluster_id
        self.difficulty = difficulty
        self.home_x = x
        self.facing = random.choice([-1, 1])

        base_title = random.choice(ENEMY_TITLES.get(difficulty, ENEMY_TITLES["EASY"]))
        self.name = f"{base_title} #{enemy_num}"

        if difficulty == "EASY":
            self.max_hp = 2
            self.speed = 95.0
            self.aggro_range = 240.0
            self.can_shoot = False
            self.color = ENEMY_EASY
        elif difficulty == "MEDIUM":
            self.max_hp = 4
            self.speed = 155.0
            self.aggro_range = 360.0
            self.can_shoot = True
            self.color = ENEMY_MEDIUM
        else:
            self.max_hp = 6
            self.speed = 215.0
            self.aggro_range = 520.0
            self.can_shoot = True
            self.color = ENEMY_DIFFICULT

        self.hp = self.max_hp
        self.patrol_dir = random.choice([-1, 1])
        self.shoot_cd = random.uniform(1.0, 2.2)
        self.hit_flash = 0.0

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), self.w, self.h)

    def update(
        self,
        dt: float,
        world: World,
        player: Ninja,
        enemy_projectiles: list[Shuriken],
    ) -> None:
        self.hit_flash = max(0.0, self.hit_flash - dt)
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)

        if dist <= self.aggro_range:
            self.facing = 1 if dx >= 0 else -1
            if self.difficulty == "DIFFICULT" and abs(dx) > 45:
                self.vx = self.facing * self.speed
            elif self.difficulty == "MEDIUM":
                if abs(dx) > 170:
                    self.vx = self.facing * self.speed
                elif abs(dx) < 95:
                    self.vx = -self.facing * (self.speed * 0.7)
                else:
                    self.vx = 0.0
            else:
                self.vx = self.facing * (self.speed * 0.75)

            if self.can_shoot:
                self.shoot_cd -= dt
                if self.shoot_cd <= 0 and dist > 75:
                    self.shoot_cd = 2.1 if self.difficulty == "MEDIUM" else 1.35
                    spd = 360.0 if self.difficulty == "MEDIUM" else 460.0
                    nx, ny = dx / max(1.0, dist), dy / max(1.0, dist)
                    enemy_projectiles.append(
                        Shuriken(self.x, self.y - 24, nx * spd, ny * spd, from_player=False, damage=10)
                    )
        else:
            if abs(self.x - self.home_x) > 85:
                self.patrol_dir = -1 if self.x > self.home_x else 1
            self.vx = self.patrol_dir * (self.speed * 0.55)
            self.facing = self.patrol_dir

        self.vy = min(PLAYER_MAX_FALL, self.vy + GRAVITY * dt)
        self.x = max(30.0, min(world.width - 30.0, self.x + self.vx * dt))
        prev_bottom = self.y
        self.y += self.vy * dt

        if self.vy >= 0:
            for plat in world.platforms:
                r = plat.rect
                if self.x + self.w * 0.4 > r.left and self.x - self.w * 0.4 < r.right:
                    if prev_bottom <= r.top + 6 and self.y >= r.top:
                        self.y = float(r.top)
                        self.vy = 0.0
                        break

    def draw(self, surface: pygame.Surface, camera_x: float, camera_y: float) -> None:
        r = self.rect
        sx = int(r.x - camera_x)
        sy = int(r.y - camera_y)
        col = (255, 255, 255) if self.hit_flash > 0 else self.color
        pygame.draw.rect(surface, col, (sx, sy, self.w, self.h), border_radius=5)
        eye_x = sx + (16 if self.facing > 0 else 6)
        pygame.draw.rect(surface, (255, 240, 120), (eye_x, sy + 8, 6, 3))

        bar_w = 30
        bx = sx + self.w // 2 - bar_w // 2
        by = sy - 9
        pygame.draw.rect(surface, (30, 30, 45), (bx, by, bar_w, 4))
        fill_w = int(bar_w * max(0.0, self.hp / self.max_hp))
        pygame.draw.rect(surface, (255, 80, 100), (bx, by, fill_w, 4))


class ClusterManager:
    """Spawns named enemies randomly in 1 or 2 clusters across the wide 2D map."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.enemies: list[Enemy] = []
        self._next_cluster_id = 1
        self._next_enemy_num = 1
        self.respawn_timer = 0.0

    def spawn_clusters(self, difficulty: str, player_x: float) -> None:
        num_clusters = random.choice([1, 2])
        candidates = [z for z in self.world.spawn_zones if abs(z[0] - player_x) > 350]
        if len(candidates) < num_clusters:
            candidates = list(self.world.spawn_zones)
        chosen = random.sample(candidates, num_clusters)

        enemies_per_cluster = 3 if difficulty == "EASY" else (4 if difficulty == "MEDIUM" else 5)
        for zx, zy in chosen:
            cid = self._next_cluster_id
            self._next_cluster_id += 1
            for i in range(enemies_per_cluster):
                offset = (i - enemies_per_cluster / 2) * 42 + random.uniform(-10, 10)
                ex = max(50.0, min(self.world.width - 50.0, zx + offset))
                self.enemies.append(Enemy(ex, float(zy), cid, difficulty, self._next_enemy_num))
                self._next_enemy_num += 1

    def get_active_cluster_centers(self) -> dict[int, tuple[float, float]]:
        groups: dict[int, list[Enemy]] = {}
        for e in self.enemies:
            groups.setdefault(e.cluster_id, []).append(e)
        centers: dict[int, tuple[float, float]] = {}
        for cid, members in groups.items():
            cx = sum(m.x for m in members) / len(members)
            cy = sum(m.y for m in members) / len(members)
            centers[cid] = (cx, cy)
        return centers

    def get_cluster_targets(self, origin_x: float, origin_y: float) -> dict[int, tuple[float, float, str]]:
        """For each active cluster, return the closest living enemy (x, y, name)."""
        groups: dict[int, list[Enemy]] = {}
        for e in self.enemies:
            groups.setdefault(e.cluster_id, []).append(e)
        targets: dict[int, tuple[float, float, str]] = {}
        for cid, members in groups.items():
            nearest = min(members, key=lambda m: math.hypot(m.x - origin_x, m.y - origin_y))
            targets[cid] = (nearest.x, nearest.y, nearest.name)
        return targets

    def find_target_enemy(self, cluster_id: int | None, enemy_name: str | None) -> Enemy | None:
        if enemy_name:
            for e in self.enemies:
                if e.name == enemy_name:
                    return e
        if cluster_id is not None:
            for e in self.enemies:
                if e.cluster_id == cluster_id:
                    return e
        return None

    def update(self, dt: float, difficulty: str, player_x: float) -> None:
        if not self.enemies:
            self.respawn_timer += dt
            if self.respawn_timer >= 0.8:
                self.respawn_timer = 0.0
                self.spawn_clusters(difficulty, player_x)
