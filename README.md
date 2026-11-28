# Crystal Cavern — 3D Maze Game

[![Play Now](https://img.shields.io/badge/%E2%96%B6%20PLAY%20NOW-python%20crystal__cavern.py-00b4d8?style=for-the-badge)](./play.bat)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenGL](https://img.shields.io/badge/PyOpenGL-GLUT%20%2F%20GLU-5586A4?style=for-the-badge&logo=opengl&logoColor=white)](https://pyopengl.sourceforge.net/)

A first-person 3D maze exploration and survival game built with **Python**, **PyOpenGL**, **GLUT**, and **GLU**. Navigate a dynamically lit underground cavern, collect all 5 rotating crystal diamonds, dodge patrolling enemies and floor spike traps, and unlock the exit gate to escape!

---

## Quick Play

### Windows (One-Click Launcher)
Double-click **[`play.bat`](./play.bat)** or run from the repository root:

```powershell
python crystal_cavern.py
```

> **Zero-Setup on Windows:** The required `OpenGL/` (PyOpenGL + FreeGLUT DLLs) runtime is bundled directly in this repository.

### Linux / macOS
```bash
pip install -r requirements.txt
python crystal_cavern.py
```

---

## Gameplay Screenshots

| First-Person 3D Maze & Live Minimap (`M`) | X-Ray Vision Mode (`X`) |
| :---: | :---: |
| ![Crystal Cavern 3D Maze](./screenshots/gameplay_maze.png) | ![Crystal Cavern X-Ray Vision](./screenshots/gameplay_xray.png) |
| **Crystal Diamond Pickup** | **Spike Hazard & Red Damage Flash** |
| ![Crystal Diamond](./screenshots/gameplay_diamond.png) | ![Spike Hazard Damage](./screenshots/gameplay_hazard_damage.png) |
| **Hero Mode (`H`) & Exit Gate Unlocked** | **Victory Screen (`YOU WIN!`)** |
| ![Hero Mode and Unlocked Exit](./screenshots/gameplay_hero_exit.png) | ![Victory Screen](./screenshots/gameplay_win.png) |

---

## How the Game Works (Technical Breakdown)

### 1. 3D First-Person Camera (`Camera`)
- Uses `gluPerspective(fovY, 1.25, 1, 1500)` for a `1000 × 800` viewport (`fovY` defaults to `70°`, zoomable between `30°` and `120°`).
- Positions the camera at `(player.px, player.py, EYE_H)` (`EYE_H = 35`) and computes the look-at target `(px + cos(pa) * 100, py + sin(pa) * 100, EYE_H)` using `gluLookAt`.
- Supports **smooth mouse look** via `glutPassiveMotionFunc` (warping the pointer back to `(500, 400)` each frame) as well as keyboard turning (`A`/`D`).

### 2. Grid Maze & 9-Point Sliding Collision (`Maze`)
- The world is defined by an `11 × 15` 2D grid (`MAZE`), where each cell is `CELL = 60` units wide and walls rise to `WALL_H = 80` units.
- **9-Point Bounding Box Collision**: `Maze.can_move(nx, ny)` checks all 9 offsets around the player's radius (`P_RAD = 14`) against `MAZE[r][c] == 1`.
- **Wall Sliding**: If diagonal movement `(dx, dy)` is blocked, `Player.process_movement` independently tests `(px + dx, py)` and `(px, py + dy)` so the player smoothly slides along walls instead of getting stuck.
- **Pulsating Cavern Lighting**: `Maze.draw_wall_block` modulates wall face brightness with `0.6 + 0.4 * sin(light_phase)` and distinct per-face shading for depth perception.
- **Color-Coded Floor Tiles**: Floor tiles automatically tint cyan under uncollected diamonds, dark red under spike traps, and red/green at the exit gate depending on its lock state.

### 3. Collectibles, Hazards & Exit Gate
- **Crystal Diamonds (`DiamondManager`)**: 5 diamonds placed at `(1,5), (3,7), (5,3), (7,9), (9,5)`. Each diamond renders as a double-cone crystal that bobs vertically (`sin(diamond_bob) * 5`) and spins (`120°/sec`). Collecting one awards `+100` points and spawns 20 cyan particles.
- **Spike Hazards (`HazardManager`)**: 4 floor traps with a central spike and 5 radial spikes. Stepping within `0.5 * CELL` deals `15` damage with a `1.5s` cooldown (`HAZARD_CD`) and triggers a red screen flash.
- **Exit Gate (`ExitGate`)**: Located at `(9, 13)`. Remains **LOCKED** (red) until all 5 diamonds are collected, then turns **UNLOCKED** (green). Reaching the open gate awards `+500` bonus points, spawns 50 celebratory green particles, and triggers **YOU WIN!**.

### 4. Patrolling Enemies (`Enemy`)
- Three distinct enemies patrol closed waypoint loops at different speeds:
  - **Purple Enemy**: `1.75 × CELL/s`
  - **Orange Enemy**: `1.25 × CELL/s`
  - **Crimson Enemy**: `2.00 × CELL/s`
- Contact within `0.5 * CELL` deals `20` damage (`ENEMY_DMG`) with a `1.0s` cooldown (`ENEMY_CD`), triggers the red damage flash, and spawns colored particles.

### 5. Particle System (`ParticleSystem` & `Particle`)
- Spawns 3D spherical particles with randomized `(vx, vy, vz)` velocities, gravity (`-100 * dt` on `vz`), and alpha fade-out (`life -= dt * 3`) on diamond pickups, hazard/enemy hits, and victory.

### 6. HUD, Live Minimap & Cheat Modes (`HUD`, `Minimap`)
- **2D Orthographic HUD**: Displays **Health**, **Score**, **Diamonds (`X/5`)**, **EXIT: LOCKED / UNLOCKED**, **Compass Direction (`N/E/S/W`)**, **Spawn Protection** (3-second invulnerability at start), and active cheat indicators.
- **Damage Flash**: Renders a full-screen semi-transparent red quad (`GL_BLEND`) that fades out over `~0.33s` when taking damage.
- **Live Minimap (`M`)**: Top-right overlay showing maze walls, uncollected diamonds (cyan), hazards (red), exit gate (red/green), and the player's real-time position.
- **X-Ray Vision (`X`)**: Switches maze walls to `GL_LINE` wireframe mode so you can see corridors, diamonds, and enemies through walls.
- **Hero Mode (`H`)**: Grants unlimited health / invulnerability against enemies and hazards.

---

## Controls

| Input | Action |
| :--- | :--- |
| `W` / `S` | Move forward / backward |
| `A` / `D` or `Mouse` | Turn left / right |
| `Up` / `Down` Arrows | Zoom FOV in / out (`30°–120°`) |
| `P` | Pause / Resume game |
| `R` | Restart game |
| `M` | Toggle Live Minimap |
| `X` | Toggle X-Ray Vision (wireframe walls) |
| `H` | Toggle Hero Mode (unlimited health) |
