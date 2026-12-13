# Shadow DFS — 2D Ninja Hyper Sense & Super Aura

A wide-2D ninja action-platformer built in **Python** and **`pygame-ce`** to demonstrate the **Depth-First Search (DFS)** algorithm as a playable, visual combat mechanic.

Instead of keeping DFS hidden behind the scenes, your ninja's signature abilities—**Hyper Vision (`E`)** and **Super Aura DFS Thunder (`Q` → `F`)**—slow down time, zoom out across the entire `3600×900` moonlit castle map, and animate every `PUSH` and `POP (backtrack)` step of DFS in real time before locking onto the nearest enemy cluster.

---

## Screenshots

| Combat & Custom Sword Swing | Hyper Vision — Live DFS Trace |
| :---: | :---: |
| ![Combat](screenshots/01_combat_dark.png) | ![Hyper Vision Scanning](screenshots/02_hyper_vision_scanning.png) |

| Hyper Vision — Target Locked (`[E]`) | Super Aura — DFS Thunder Strike (`[Q] → [F]`) |
| :---: | :---: |
| ![Hyper Vision Locked](screenshots/03_hyper_vision_locked.png) | ![Super Thunder Strike](screenshots/04_super_thunder_strike.png) |

| Light Mode — Sunlit Sakura Castle Valley (`[L]`) |
| :---: |
| ![Light Mode](screenshots/05_light_mode.png) |

---

## Quick Start

### Prerequisites
- Python **3.10+** (tested on **Python 3.14.5**)
- `pygame-ce` **2.5.0+**

### Download & Play (Windows — Easiest)
1. Click the green **`<> Code`** button on GitHub → **`Download ZIP`**.
2. Right-click the downloaded `.zip` → **`Extract All...`**.
3. Open the extracted folder and double-click **`play.bat`** *(automatically runs `setup.bat` on first launch to install `pygame-ce` and starts the game)*.

### Developer Run (Git / Terminal)
```bash
pip install -r requirements.txt
python src/main.py
```
*(Or double-click `setup.bat` for dependency setup only.)*

---

## Controls & Gameplay Loop

| Key / Input | Action |
| :--- | :--- |
| `A` / `D` or `←` / `→` | Run left / right (exact mirrored Mario-style pixel walk cycle) |
| `W` / `Space` / `↑` | Jump & Double Jump (double jump triggers wind-burst stance) |
| `X` / `J` or `Left Click` | 5-frame custom katana sword swing |
| `K` or `Right Click` | Throw shuriken |
| `E` or **HYPER SENSE** button | Leap to nearest high perch → trigger **Hyper Vision DFS** → press `E` again to **Teleport + Instant Kill** target |
| `T` or **DFS SPEED** button | Toggle DFS animation speed between `DEMO` (educational trace) and `FAST` |
| `Q` or **SUPER AURA** button | Activate 10s **Super Aura** (one-shot sword/shuriken damage + unlocks DFS Thunder) |
| `F` or **DFS THUNDER** button | Enter **Super Slow Mode (`0.04x`)** → run live DFS search → strike target with **Super Lightning + Impact Frame** |
| `L` or **LIGHT MODE** button | Toggle between **Dark Mode** (night) and **Light Mode** (sakura daylight) |
| `F11` / `Alt+Enter` or **FULLSCREEN** button | Toggle fullscreen / windowed mode |
| `R` / `ESC` | Restart on Game Over / Quit |

### 3-Minute Escalation Timer
Enemies spawn randomly in **1 or 2 clusters** across the map and scale over the 180-second match:
- **`0:00 – 1:00` `[EASY]`**: 2 HP, 3 enemies per cluster, basic patrol & short aggro.
- **`1:00 – 2:00` `[MEDIUM]`**: 4 HP, 4 enemies per cluster, spacing AI + enemy shurikens.
- **`2:00 – 3:00` `[DIFFICULT]`**: 6 HP, 5 enemies per cluster, Blood-Moon tint, aggressive flanking & rapid fire.

---

## Project Structure & Resources Used

### Source Modules (`src/`)
- `src/main.py` — 60 FPS game loop, slow-motion scaling, state machine (`IDLE`, `LEAPING`, `SCANNING`, `LOCKED`, `AURA_SCANNING`), HUD, and post-FX orchestration.
- `src/dfs_sense.py` — Core explicit-stack **DFS engine**, edge thunder-trail emission, target lock-on, and graph overlay renderer.
- `src/world.py` — `3600×900` multi-tier platform layout, parallax **Moonlit Ninja Castle** backdrop mixer, drifting sakura petals, and **22-node DFS graph**.
- `src/entities.py` — `Ninja` physics/animations/Super Aura, named `Enemy` AI, `Shuriken`/`SlashEffect`, and `ClusterManager` (1–2 cluster spawner).
- `src/sprites.py` — Runtime sprite slicer, shadow/magenta-key cleaner, and 16-bit Mario-style pixelation pipeline (`36–42px` grid → 1px silhouette outline → `2x` nearest-neighbor scale).
- `src/vfx.py` — Procedural jagged thunder trails, multi-branch Super Lightning, `CameraController` (zoom & damped shake), radial desaturated Hyper Vision wave + subtle RGB split, and manga B&W impact frames.
- `src/settings.py` — Physics, timer phases, slow-motion multipliers, and palette constants.

### Visual Assets (`assets/`) & Libraries
- **Engine:** `pygame-ce` (Pygame Community Edition)
- **Ninja Idle / Run / Single Jump Sheet:** `assets/Ninja Sprite Sheet_ Run, Jump, Idle-1.png`
- **Double Jump / Hyper Vision Stance:** `assets/Chibi Ninja 2D Platformer Sprite Sheet-2.png` (bottom-left wind-burst panel)
- **Custom 5-Frame Sword Swing:** `assets/SWORD WING/sword_swing_1.png` through `sword_swing_5.png`
- **World Backdrops:** `assets/Moonlit Ninja Castle_ Sakura Night.png` (Dark Mode) & `assets/Sunlit Sakura Castle Valley.png` (Light Mode, with 0.5s cubic-eased transition)

---

## Code Used Only for the DFS Algorithm

If you are inspecting or grading **only the Depth-First Search (DFS) implementation**, these are the exact files and functions responsible for it (all other files handle rendering, sprites, physics, and VFX):

| Component | File | Exact Symbols / Lines | Role |
| :--- | :--- | :--- | :--- |
| **Core DFS Engine** | `src/dfs_sense.py` | `DFSSense` (lines `18–374`) | Explicit-stack iterative DFS (`start`, `step`, `_finalize`), instant `FAST`-mode search (`find_nearest_via_dfs`), live step pacing (`update`), stack HUD text (`get_stack_display`), graph overlay (`draw_graph_overlay`), and color legend (`draw_legend`) |
| **DFS Graph Topology** | `src/world.py` | `MapNode`, `World._build_graph` (lines `157–208`), `World.nearest_node` & `World.nearest_highest_perch` (lines `241–248`) | Defines the 22-node undirected adjacency list and maps world positions to graph nodes |
| **Cluster Target Lookup** | `src/entities.py` | `ClusterManager.get_cluster_targets` (lines `503–512`) | Supplies living enemy cluster `(x, y, name)` targets to DFS |
| **DFS Ability Triggers** | `src/main.py` | `Game.trigger_hyper_sense`, `Game.trigger_super_thunder`, `Game._strike_super_thunder_target`, `Game._execute_super_thunder` (lines `133–260`), `Game.update` (lines `350–375`) | Starts DFS on perch landing (`E`) or Super Aura Thunder (`F` — animated in `DEMO`, instant `find_nearest_via_dfs` in `FAST`) and executes the DFS-locked target |

---

## How Depth-First Search (DFS) Is Used in This Game

### Why DFS + Distance Comparison?
Pure **DFS** explores deeply down one branch of a graph until it hits a dead end, then **backtracks**—it does **not** inherently guarantee the shortest path to a goal. To keep the algorithm **100% authentic** while still finding the **nearest** enemy cluster:

1. **Graph Representation:** The `3600×900` map is modeled as an undirected graph of **22 `MapNode`s** (`G0`–`G5`, rooftops, bridges, and high spires `P1`–`P5`) in `src/world.py`.
2. **Cluster Mapping:** Active enemy clusters are mapped to their nearest `MapNode` (`_cluster_nodes`).
3. **Explicit Iterative DFS:** Instead of recursion (which finishes in one frame and cannot be animated), `DFSSense` uses an explicit call stack `[(node_id, next_neighbor_idx)]`. Each `step()` performs **either one `PUSH` (dive deeper) or one `POP` (backtrack)**, emitting cyan/amber thunder trails and updating the live HUD.
4. **Nearest-Cluster Selection:** Every time DFS visits a node containing a cluster, it records the cluster and its Euclidean distance from the ninja. Once DFS finishes traversing all reachable nodes, `_finalize()` picks the discovered cluster with the **minimum distance** as the teleport or Super Lightning target.

---

## Exact DFS Code Reference (Labeled by Role & Location)

Below is **every piece of code responsible for DFS** across the codebase, labeled with where it lives and why it is written that way.

---

### [DFS #1] Map Graph Nodes & Adjacency List
- **Used for:** Building the connected 22-node traversal graph across ground sectors, rooftops, and aerial perch links.
- **File:** `src/world.py` (`World._build_graph`, lines `157–208`; `World.nearest_node` & `World.nearest_highest_perch`, lines `241–248`)

```python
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
```

```python
    def nearest_node(self, x: float, y: float) -> MapNode:
        return min(self.nodes.values(), key=lambda n: math.hypot(n.x - x, n.y - y))

    def nearest_highest_perch(self, x: float, y: float) -> MapNode:
        perches = [n for n in self.nodes.values() if n.is_perch]
        if not perches:
            return self.nearest_node(x, y)
        return min(perches, key=lambda n: abs(n.x - x) * 0.65 + n.y * 0.5)
```

**Why:** Separating the map into an adjacency-list graph lets DFS traverse meaningful ninja routes (including high-altitude spire links `P2 -> T2` and `P3 -> P4`), while `nearest_node()` anchors both the player and enemy clusters onto graph nodes.

---

### [DFS #2] Search Initialization & Cluster-to-Node Mapping
- **Used for:** Starting a live DFS trace when the ninja reaches a high perch (`Hyper Vision [E]`) or triggers **Super Aura Thunder (`F`)**.
- **File:** `src/dfs_sense.py` (`DFSSense.start` & `DFSSense._check_node_for_clusters`, lines `51–91`)

```python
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

        self.stack = [(start_node.node_id, 0)]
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
```

**Why:** Storing `(node_id, next_neighbor_index)` on `self.stack` simulates a recursive DFS frame without blocking the 60 FPS game loop, and immediately checks whether the starting node already holds an enemy cluster.

---

### [DFS #3] Core Step-by-Step DFS Engine (Push & Backtrack Pop)
- **Used for:** Advancing DFS one node/backtrack per tick during **Hyper Vision (`SCANNING`)** and **Super Aura Thunder (`AURA_SCANNING`)**.
- **File:** `src/dfs_sense.py` (`DFSSense.step`, lines `111–147`)

```python
    def step(self) -> None:
        """Advance DFS by exactly one push or backtrack pop."""
        if not self.active or self.finished:
            return

        if not self.stack:
            self._finalize()
            return

        curr_id, idx = self.stack[-1]
        curr_node: MapNode = self.world.nodes[curr_id]

        while idx < len(curr_node.neighbors):
            nxt_id = curr_node.neighbors[idx]
            idx += 1
            self.stack[-1] = (curr_id, idx)
            if nxt_id not in self.visited:
                self.visited.add(nxt_id)
                self.stack.append((nxt_id, 0))
                self.traversed_edges.append((curr_id, nxt_id, "forward"))
                self._emit_edge_thunder(curr_id, nxt_id, is_backtrack=False)
                self.steps_taken += 1
                self.last_action = f"PUSH {curr_id} -> {nxt_id}"
                self._check_node_for_clusters(nxt_id)
                return

        self.stack.pop()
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
```

**Why:** This is the heart of the algorithm. On every call, DFS looks at the top of `self.stack` (`curr_id, idx`):
- If an unvisited neighbor `nxt_id` exists, it marks it visited, pushes `(nxt_id, 0)` onto the stack, records a `"forward"` edge (cyan thunder trail), checks for enemy clusters, and returns so the frame can render.
- When all neighbors of `curr_id` are visited (a dead end), it **pops** `curr_id`, adds it to `self.backtracked`, records a `"backtrack"` edge (amber thunder trail), and rewinds to `parent_id`.

---

### [DFS #4] Nearest-Cluster Lock-On & Target Name Display
- **Used for:** Selecting the closest discovered cluster once DFS finishes and displaying the targeted enemy's name in the DFS Stack HUD.
- **File:** `src/dfs_sense.py` (`DFSSense._finalize` & `DFSSense.get_stack_display`, lines `149–163`, `236–243`)

```python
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
```

```python
    def get_stack_display(self) -> str:
        """Shows active DFS stack, or targeted enemy name instead of EMPTY once locked."""
        ids = self.get_stack_ids()
        if ids:
            return " -> ".join(ids[-6:])
        if self.target_enemy_name:
            return f"TARGET: {self.target_enemy_name}"
        return "SCAN COMPLETE"
```

**Why:** `discovered_clusters[cid][3]` holds the Euclidean distance from the ninja to each cluster discovered during DFS. Picking `min(...)` solves DFS's non-shortest-path limitation honestly, and `get_stack_display()` replaces `EMPTY` with `TARGET: <Enemy Name>` once the stack finishes unwinding.

---

### [DFS #5] Live Step Scheduler & Graph Visualization Overlay
- **Used for:** Pacing DFS (`DEMO`, `FAST`, or `AURA_SCANNING` interval) and drawing the active stack path, visited nodes, backtracked edges, and crimson target reticle onto the map.
- **File:** `src/dfs_sense.py` (`DFSSense.update`, `DFSSense.draw_graph_overlay`, & `DFSSense.draw_legend`, lines `221–374`; `DFSSense.find_nearest_via_dfs` `FAST`-mode search, lines `165–219`)

```python
    def update(self, dt: float, step_interval: float) -> None:
        if not self.active or self.finished:
            return
        self._step_timer += dt
        while self._step_timer >= step_interval and not self.finished:
            self._step_timer -= step_interval
            self.step()
```

**Why:** Decoupling `step_interval` from frame rate lets the player toggle `[T]` between `DEMO` (`0.085s/step`) and `FAST` (`0.02s/step`), while Super Aura Thunder uses `0.055s/step` in `0.04x` Super Slow Mode during `DEMO` mode and `DFSSense.find_nearest_via_dfs` for instant DFS thunder strikes in `FAST` mode.

---

### [DFS #6] Gameplay Integration: Cluster Target Lookup, Hyper Vision (`E`) & Super Slow-Mo Thunder (`F`)
- **Used for:** Collecting living cluster targets (`src/entities.py`), triggering DFS from the perch in **Hyper Vision** and from the player in **Super Aura Thunder**, and executing the locked enemy (`src/main.py`).
- **Files:** `src/entities.py` (`ClusterManager.get_cluster_targets`, lines `503–512`) and `src/main.py` (`Game.trigger_hyper_sense`, `Game.trigger_super_thunder`, `Game._strike_super_thunder_target`, `Game._execute_super_thunder`, `Game.update`, lines `133–260`, `350–375`)

```python
# src/entities.py — Maps each active enemy cluster to its closest living enemy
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
```

```python
# src/main.py — Hyper Vision perch landing starts DFS; Super Aura [F] starts Super Slow-Mo DFS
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
```

**Why:** Using the exact same `DFSSense` state machine for both **Hyper Vision Teleport Execution** (`SCANNING` → `LOCKED` → `E` to teleport & insta-kill) and **Super Aura DFS Thunder** (`AURA_SCANNING` → `_execute_super_thunder()`) ensures that **both signature abilities are genuinely driven by Depth-First Search**.

---

## License

This project is dedicated to the public domain under **CC0 1.0 Universal** ([LICENSE](LICENSE)) — free for personal and commercial use, modification, and distribution.
