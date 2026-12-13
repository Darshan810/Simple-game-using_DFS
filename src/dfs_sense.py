"""Step-by-step Depth-First Search (DFS) Hyper Sense engine with thunder trails & target naming."""

import math
import pygame
from world import World, MapNode
from vfx import VFXManager
from settings import (
    DFS_EDGE_IDLE,
    DFS_NODE_IDLE,
    DFS_STACK_COLOR,
    DFS_VISITED_COLOR,
    DFS_BACKTRACK_COLOR,
    DFS_TARGET_COLOR,
    get_theme,
)


class DFSSense:
    """
    Runs an explicit stack-based DFS over the world's connected MapNode graph.
    Emits subtle thunder trails on node traversal, discovers reachable enemy clusters,
    and locks onto the nearest targeted enemy by name.
    """

    def __init__(self, world: World, vfx: VFXManager | None = None) -> None:
        self.world = world
        self.vfx = vfx
        self.active = False
        self.finished = False
        self.demo_speed = True

        self.start_node_id: str | None = None
        self.stack: list[tuple[str, int, bool]] = []
        self.visited: set[str] = set()
        self.backtracked: set[str] = set()
        self.traversed_edges: list[tuple[str, str, str]] = []
        self.steps_taken: int = 0
        self.last_action: str = "IDLE"

        # Discovered clusters: cid -> (node_id, tx, ty, dist, enemy_name)
        self.discovered_clusters: dict[int, tuple[str, float, float, float, str]] = {}
        self.target_cluster_id: int | None = None
        self.target_pos: tuple[float, float] | None = None
        self.target_node_id: str | None = None
        self.target_enemy_name: str | None = None

        self._step_timer = 0.0
        self._origin_pos: tuple[float, float] = (0.0, 0.0)
        self._cluster_nodes: dict[str, list[tuple[int, float, float, str]]] = {}

    def start(
        self,
        origin_x: float,
        origin_y: float,
        cluster_targets: dict[int, tuple[float, float, str]],
    ) -> None:
        """Initialize a fresh DFS traversal from the ninja's perch node."""
        self.active = True
        self.finished = False
        self._origin_pos = (origin_x, origin_y)
        start_node = self.world.nearest_node(origin_x, origin_y)
        self.start_node_id = start_node.node_id

        self.stack = [(start_node.node_id, 0, False)]
        self.visited = {start_node.node_id}
        self.backtracked = set()
        self.traversed_edges = []
        self.steps_taken = 1
        self.last_action = f"PUSH {start_node.node_id}"
        self.discovered_clusters = {}
        self.target_cluster_id = None
        self.target_pos = None
        self.target_node_id = None
        self.target_enemy_name = None
        self._step_timer = 0.0

        self._cluster_nodes = {}
        for cid, (cx, cy, ename) in cluster_targets.items():
            node = self.world.nearest_node(cx, cy)
            self._cluster_nodes.setdefault(node.node_id, []).append((cid, cx, cy, ename))

        self._check_node_for_clusters(start_node.node_id)

    def _check_node_for_clusters(self, node_id: str) -> None:
        if node_id not in self._cluster_nodes:
            return
        ox, oy = self._origin_pos
        for cid, cx, cy, ename in self._cluster_nodes[node_id]:
            dist = math.hypot(cx - ox, cy - oy)
            self.discovered_clusters[cid] = (node_id, cx, cy, dist, ename)
            self.last_action = f"FOUND {ename} @ {node_id}"

    def _emit_edge_thunder(self, a_id: str, b_id: str, is_backtrack: bool) -> None:
        if self.vfx is None:
            return
        a = self.world.nodes[a_id]
        b = self.world.nodes[b_id]
        col = DFS_BACKTRACK_COLOR if is_backtrack else DFS_STACK_COLOR
        self.vfx.spawn_thunder_trail(
            a.x,
            a.y,
            b.x,
            b.y,
            color=col,
            life=0.22,
            jitter=11.0,
            width=2,
            sparks=2,
        )

    def step(self) -> None:
        """Advance DFS by exactly one push or backtrack pop."""
        if not self.active or self.finished:
            return

        if not self.stack:
            self._finalize()
            return

        curr_id, idx, branched = self.stack[-1]
        curr_node: MapNode = self.world.nodes[curr_id]

        while idx < len(curr_node.neighbors):
            nxt_id = curr_node.neighbors[idx]
            idx += 1
            if nxt_id not in self.visited:
                self.stack[-1] = (curr_id, idx, True)
                self.visited.add(nxt_id)
                self.stack.append((nxt_id, 0, False))
                self.traversed_edges.append((curr_id, nxt_id, "forward"))
                self._emit_edge_thunder(curr_id, nxt_id, is_backtrack=False)
                self.steps_taken += 1
                self.last_action = f"PUSH {curr_id} -> {nxt_id}"
                self._check_node_for_clusters(nxt_id)
                return
            self.stack[-1] = (curr_id, idx, branched)

        self.stack.pop()
        if not branched:
            self.backtracked.add(curr_id)
        self.steps_taken += 1
        if self.stack:
            parent_id = self.stack[-1][0]
            self.traversed_edges.append((curr_id, parent_id, "backtrack"))
            self._emit_edge_thunder(curr_id, parent_id, is_backtrack=True)
            self.last_action = f"POP {curr_id} (backtrack)"
        else:
            self.last_action = f"POP {curr_id} (complete)"
            self._finalize()

    def _finalize(self) -> None:
        self.finished = True
        if self.discovered_clusters:
            best_cid = min(
                self.discovered_clusters.keys(),
                key=lambda cid: self.discovered_clusters[cid][3],
            )
            node_id, cx, cy, _, ename = self.discovered_clusters[best_cid]
            self.target_cluster_id = best_cid
            self.target_node_id = node_id
            self.target_pos = (cx, cy)
            self.target_enemy_name = ename
            self.last_action = f"LOCKED {ename} ({node_id})"
        else:
            self.last_action = "NO TARGETS FOUND"

    def find_nearest_via_dfs(
        self,
        origin_x: float,
        origin_y: float,
        cluster_targets: dict[int, tuple[float, float, str]],
    ) -> tuple[int, float, float, str] | None:
        """
        Instant DFS traversal used by Super Aura Thunder: explores connected map nodes
        to discover all reachable clusters, emits faint DFS thunder traces, and returns
        (cluster_id, target_x, target_y, enemy_name) for the nearest discovered cluster.
        """
        if not cluster_targets:
            return None

        start_node = self.world.nearest_node(origin_x, origin_y)
        cluster_nodes: dict[str, list[tuple[int, float, float, str]]] = {}
        for cid, (cx, cy, ename) in cluster_targets.items():
            node = self.world.nearest_node(cx, cy)
            cluster_nodes.setdefault(node.node_id, []).append((cid, cx, cy, ename))

        visited: set[str] = {start_node.node_id}
        stack: list[str] = [start_node.node_id]
        discovered: dict[int, tuple[float, float, float, str]] = {}

        while stack:
            curr_id = stack.pop()
            if curr_id in cluster_nodes:
                for cid, cx, cy, ename in cluster_nodes[curr_id]:
                    dist = math.hypot(cx - origin_x, cy - origin_y)
                    discovered[cid] = (cx, cy, dist, ename)

            curr_node = self.world.nodes[curr_id]
            for nb_id in reversed(curr_node.neighbors):
                if nb_id not in visited:
                    visited.add(nb_id)
                    stack.append(nb_id)
                    if self.vfx is not None:
                        nb = self.world.nodes[nb_id]
                        self.vfx.spawn_thunder_trail(
                            curr_node.x,
                            curr_node.y,
                            nb.x,
                            nb.y,
                            color=(255, 225, 95),
                            life=0.18,
                            jitter=8.0,
                            width=2,
                            sparks=1,
                        )

        if not discovered:
            return None
        best_cid = min(discovered.keys(), key=lambda c: discovered[c][2])
        tx, ty, _, ename = discovered[best_cid]
        return (best_cid, tx, ty, ename)

    def update(self, dt: float, step_interval: float) -> None:
        if not self.active or self.finished:
            return
        self._step_timer += dt
        while self._step_timer >= step_interval and not self.finished:
            self._step_timer -= step_interval
            self.step()

    def stop(self) -> None:
        self.active = False
        self.finished = False

    def get_stack_ids(self) -> list[str]:
        return [nid for nid, _, _ in self.stack]

    def get_stack_display(self) -> str:
        """Shows active DFS stack, or targeted enemy name instead of EMPTY once locked."""
        ids = self.get_stack_ids()
        if ids:
            return " -> ".join(ids[-6:])
        if self.target_enemy_name:
            return f"TARGET: {self.target_enemy_name}"
        return "SCAN COMPLETE"

    def draw_graph_overlay(
        self,
        surface: pygame.Surface,
        camera_x: float,
        camera_y: float,
        pulse_time: float,
        light_mode: bool = False,
        zoom: float = 1.0,
    ) -> None:
        """Render the DFS graph, active stack, backtracked paths, and target lock-on."""
        if not self.active:
            return

        if light_mode:
            theme = get_theme(True)
            edge_idle = theme["dfs_edge_idle"]
            node_idle = theme["dfs_node_idle"]
            stack_col = theme["dfs_stack"]
            visited_col = theme["dfs_visited"]
            backtrack_col = theme["dfs_backtrack"]
            target_col = theme["dfs_target"]
        else:
            edge_idle = DFS_EDGE_IDLE
            node_idle = DFS_NODE_IDLE
            stack_col = DFS_STACK_COLOR
            visited_col = DFS_VISITED_COLOR
            backtrack_col = DFS_BACKTRACK_COLOR
            target_col = DFS_TARGET_COLOR

        def to_px(wx: float, wy: float) -> tuple[int, int]:
            return int((wx - camera_x) * zoom), int((wy - camera_y) * zoom)

        drawn_pairs: set[tuple[str, str]] = set()
        for nid, node in self.world.nodes.items():
            for nb_id in node.neighbors:
                pair = tuple(sorted((nid, nb_id)))
                if pair in drawn_pairs:
                    continue
                drawn_pairs.add(pair)
                nb = self.world.nodes[nb_id]
                pygame.draw.line(surface, edge_idle, to_px(node.x, node.y), to_px(nb.x, nb.y), 2)

        for a_id, b_id, state in self.traversed_edges:
            a = self.world.nodes[a_id]
            b = self.world.nodes[b_id]
            col = backtrack_col if state == "backtrack" else visited_col
            pygame.draw.line(surface, col, to_px(a.x, a.y), to_px(b.x, b.y), 3)

        stack_ids = self.get_stack_ids()
        for i in range(len(stack_ids) - 1):
            a = self.world.nodes[stack_ids[i]]
            b = self.world.nodes[stack_ids[i + 1]]
            pygame.draw.line(surface, stack_col, to_px(a.x, a.y), to_px(b.x, b.y), 5)

        stack_set = set(stack_ids)
        outline_col = (20, 24, 38) if not light_mode else (250, 252, 255)
        for nid, node in self.world.nodes.items():
            sx, sy = to_px(node.x, node.y)
            if nid == self.target_node_id:
                radius = 13 + int(3 * math.sin(pulse_time * 10))
                pygame.draw.circle(surface, target_col, (sx, sy), radius)
                pygame.draw.circle(surface, (255, 255, 255), (sx, sy), radius, 2)
            elif nid in stack_set:
                pygame.draw.circle(surface, stack_col, (sx, sy), 9)
                pygame.draw.circle(surface, (255, 255, 255), (sx, sy), 9, 1)
            elif nid in self.backtracked:
                pygame.draw.circle(surface, backtrack_col, (sx, sy), 7)
                pygame.draw.circle(surface, outline_col, (sx, sy), 7, 1)
            elif nid in self.visited:
                pygame.draw.circle(surface, visited_col, (sx, sy), 7)
                pygame.draw.circle(surface, outline_col, (sx, sy), 7, 1)
            else:
                pygame.draw.circle(surface, node_idle, (sx, sy), 7)
                pygame.draw.circle(surface, (255, 220, 225), (sx, sy), 7, 1)

        if self.target_pos is not None:
            tx, ty = to_px(self.target_pos[0], self.target_pos[1] - 28)
            r = 26 + int(5 * math.sin(pulse_time * 8))
            pygame.draw.circle(surface, target_col, (tx, ty), r, 3)
            pygame.draw.line(surface, target_col, (tx - r - 8, ty), (tx + r + 8, ty), 2)
            pygame.draw.line(surface, target_col, (tx, ty - r - 8), (tx, ty + r + 8), 2)

    def draw_legend(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        x: int,
        y: int,
        light_mode: bool = False,
    ) -> None:
        """Draw a compact DFS graph color legend below the live trace panel."""
        if not self.active:
            return
        theme = get_theme(light_mode)
        box_w, box_h = 460, 30
        box = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        box.fill(theme["panel_bg"])
        surface.blit(box, (x, y))
        pygame.draw.rect(surface, theme["panel_border"], (x, y, box_w, box_h), 1, border_radius=6)

        if light_mode:
            items = [
                ("Stack", theme["dfs_stack"]),
                ("Visited", theme["dfs_visited"]),
                ("Backtrack", theme["dfs_backtrack"]),
                ("Target", theme["dfs_target"]),
                ("Idle", theme["dfs_node_idle"]),
            ]
        else:
            items = [
                ("Stack", DFS_STACK_COLOR),
                ("Visited", DFS_VISITED_COLOR),
                ("Backtrack", DFS_BACKTRACK_COLOR),
                ("Target", DFS_TARGET_COLOR),
                ("Idle", DFS_NODE_IDLE),
            ]

        cx = x + 12
        cy = y + box_h // 2
        for label, col in items:
            if label == "Target":
                pygame.draw.circle(surface, col, (cx + 5, cy), 6)
                pygame.draw.circle(surface, (255, 255, 255), (cx + 5, cy), 6, 1)
            else:
                pygame.draw.circle(surface, col, (cx + 5, cy), 5)
            txt = font.render(label, True, theme["text_muted"])
            surface.blit(txt, (cx + 14, cy - txt.get_height() // 2))
            cx += 14 + txt.get_width() + 14
