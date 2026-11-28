from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import time
import random
import sys


CELL = 60               
WALL_H = 80             
SPD = 3.5               
TURN = 3.0              
P_RAD = 14              
EYE_H = 35            
HAZARD_DMG = 15         
HAZARD_CD = 1.5         
DIAMOND_BONUS = 100     
WIN_BONUS = 500         
ENEMY_DMG = 20          
ENEMY_CD = 1.0          


MAZE = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
    [1,0,1,0,1,0,1,1,1,0,1,0,1,0,1],
    [1,0,1,0,0,0,0,0,1,0,0,0,1,0,1],
    [1,0,1,1,1,1,0,0,1,1,1,0,1,0,1],
    [1,0,0,0,0,0,1,0,0,0,0,0,0,0,1],
    [1,1,1,0,1,0,1,1,1,1,0,1,1,0,1],
    [1,0,0,0,1,0,0,0,0,0,0,0,1,0,1],
    [1,0,1,1,1,0,1,0,1,1,1,0,1,0,1],
    [1,0,0,0,0,0,1,0,0,0,1,0,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]
ROWS = len(MAZE)
COLS = len(MAZE[0])
COLLISION_OFFSETS = [(-P_RAD, -P_RAD), (-P_RAD, 0), (-P_RAD, P_RAD),
                     (0, -P_RAD), (0, 0), (0, P_RAD),
                     (P_RAD, -P_RAD), (P_RAD, 0), (P_RAD, P_RAD)]

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    
    i = 0
    while i < len(text):
        glutBitmapCharacter(font, ord(text[i]))
        i += 1
        
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


class Particle:
    def __init__(self, x, y, z, color):
        self.x = x
        self.y = y
        self.z = z
        self.life = 1.0
        self.vx = random.uniform(-30, 30)
        self.vy = random.uniform(-30, 30)
        self.vz = random.uniform(20, 80)
        self.color = color
        self.size = random.uniform(2, 6)
    
    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.vz -= 100 * dt
        self.life -= dt * 3
        return self.life > 0
    
    def draw(self):
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glColor4f(*self.color, self.life)
        quad = gluNewQuadric()
        gluSphere(quad, self.size, 4, 4)
        gluDeleteQuadric(quad)
        glPopMatrix()

class ParticleSystem:
    def __init__(self):
        self.particles = []
    
    def spawn(self, x, y, z, color):
        i = 0
        while i < 20:
            self.particles.append(Particle(x, y, z, color))
            i += 1
    
    def update(self, dt):
        new_particles = []
        i = 0
        while i < len(self.particles):
            if self.particles[i].update(dt):
                new_particles.append(self.particles[i])
            i += 1
        self.particles = new_particles
        
    def draw(self):
        i = 0
        while i < len(self.particles):
            self.particles[i].draw()
            i += 1
            
    def reset(self):
        self.particles = []

class Player:
    def __init__(self):
        self.reset()
        self.keys_held = {b'w': False, b's': False, b'a': False, b'd': False}
        
    def reset(self):
        self.px = 1.5 * CELL
        self.py = 1.5 * CELL
        self.pa = 0.0
        self.health = 100
        self.score = 0
        
    def process_movement(self, dt, maze, game_state):
        if game_state.won or game_state.lost or game_state.paused:
            return
            
        move_factor = dt * 60
        move_speed = SPD * move_factor
        turn_speed = TURN * move_factor
        rad = math.radians(self.pa)
        
        dx, dy = 0.0, 0.0
        if self.keys_held[b'w']:
            dx += math.cos(rad) * move_speed
            dy += math.sin(rad) * move_speed
        if self.keys_held[b's']:
            dx -= math.cos(rad) * move_speed
            dy -= math.sin(rad) * move_speed
        
        if self.keys_held[b'a']:
            self.pa += turn_speed
        if self.keys_held[b'd']:
            self.pa -= turn_speed
        
        if dx != 0 or dy != 0:
            if maze.can_move(self.px + dx, self.py + dy):
                self.px += dx
                self.py += dy
            else:
                if maze.can_move(self.px + dx, self.py):
                    self.px += dx
                if maze.can_move(self.px, self.py + dy):
                    self.py += dy

    def dist_to_cell(self, r, c):
        cx = (c + 0.5) * CELL
        cy = (r + 0.5) * CELL
        return math.sqrt((self.px - cx) ** 2 + (self.py - cy) ** 2)

class Enemy:
    def __init__(self, waypoints, speed, color):
        self.waypoints = waypoints
        self.speed = speed * CELL
        self.color = color
        self.reset()
    
    def reset(self):
        self.wp_index = 0
        r, c = self.waypoints[0]
        self.x = (c + 0.5) * CELL
        self.y = (r + 0.5) * CELL
        self.last_hit = 0
        self.spin = random.uniform(0, 360)
    
    def update(self, dt):
        tr, tc = self.waypoints[self.wp_index]
        tx = (tc + 0.5) * CELL
        ty = (tr + 0.5) * CELL
        dx = tx - self.x
        dy = ty - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 5:
            self.wp_index = (self.wp_index + 1) % len(self.waypoints)
        else:
            move = self.speed * dt
            if move > dist:
                move = dist
            self.x += (dx / dist) * move
            self.y += (dy / dist) * move
        self.spin = (self.spin + 180 * dt) % 360

    def draw(self):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0)
        glColor3f(*self.color)
        glTranslatef(0, 0, 18)
        quad = gluNewQuadric()
        gluSphere(quad, 18, 12, 12)
        gluDeleteQuadric(quad)
        glTranslatef(0, 0, 28)
        glColor3f(self.color[0] * 0.3, self.color[1] * 0.3, self.color[2] * 0.3)
        quad = gluNewQuadric()
        gluSphere(quad, 10, 10, 10)
        gluDeleteQuadric(quad)
        glPopMatrix()

class Maze:
    def wall_at(self, wx, wy):
        c = int(wx / CELL)
        r = int(wy / CELL)
        if r < 0 or r >= ROWS or c < 0 or c >= COLS:
            return True
        return MAZE[r][c] == 1

    def can_move(self, nx, ny):
        i = 0
        while i < len(COLLISION_OFFSETS):
            dx, dy = COLLISION_OFFSETS[i]
            if self.wall_at(nx + dx, ny + dy):
                return False
            i += 1
        return True

    def draw_wall_block(self, gx, gy, light_phase):
        hs = CELL / 2.0
        cx, cy = gx + hs, gy + hs
        br, bg, bb = 0.35, 0.28, 0.45
        light = 0.6 + 0.4 * math.sin(light_phase)
        glBegin(GL_QUADS)
        glColor3f(br * 1.4 * light, bg * 1.4 * light, bb * 1.4 * light)
        glVertex3f(cx - hs, cy - hs, WALL_H)
        glVertex3f(cx + hs, cy - hs, WALL_H)
        glVertex3f(cx + hs, cy + hs, WALL_H)
        glVertex3f(cx - hs, cy + hs, WALL_H)
        glColor3f(br * 1.1 * light, bg * 1.1 * light, bb * 1.1 * light)
        glVertex3f(cx - hs, cy + hs, 0)
        glVertex3f(cx + hs, cy + hs, 0)
        glVertex3f(cx + hs, cy + hs, WALL_H)
        glVertex3f(cx - hs, cy + hs, WALL_H)
        glColor3f(br * 0.85 * light, bg * 0.85 * light, bb * 0.85 * light)
        glVertex3f(cx + hs, cy - hs, 0)
        glVertex3f(cx - hs, cy - hs, 0)
        glVertex3f(cx - hs, cy - hs, WALL_H)
        glVertex3f(cx + hs, cy - hs, WALL_H)
        glColor3f(br * 0.95 * light, bg * 0.95 * light, bb * 0.95 * light)
        glVertex3f(cx + hs, cy - hs, 0)
        glVertex3f(cx + hs, cy + hs, 0)
        glVertex3f(cx + hs, cy + hs, WALL_H)
        glVertex3f(cx + hs, cy - hs, WALL_H)
        glColor3f(br * 0.75 * light, bg * 0.75 * light, bb * 0.75 * light)
        glVertex3f(cx - hs, cy + hs, 0)
        glVertex3f(cx - hs, cy - hs, 0)
        glVertex3f(cx - hs, cy - hs, WALL_H)
        glVertex3f(cx - hs, cy + hs, WALL_H)
        glEnd()

    def draw_maze(self, light_phase):
        r = 0
        while r < ROWS:
            c = 0
            while c < COLS:
                if MAZE[r][c] == 1:
                    self.draw_wall_block(c * CELL, r * CELL, light_phase)
                c += 1
            r += 1

    def draw_floor(self, diamond_mgr, hazard_mgr, exit_gate):
        glBegin(GL_QUADS)
        r = 0
        while r < ROWS:
            c = 0
            while c < COLS:
                if MAZE[r][c] == 0:
                    x, y = c * CELL, r * CELL
                    rcol, gcol, bcol = self.get_floor_color(r, c, diamond_mgr, hazard_mgr, exit_gate)
                    glColor3f(rcol, gcol, bcol)
                    glVertex3f(x, y, 0)
                    glVertex3f(x + CELL, y, 0)
                    glVertex3f(x + CELL, y + CELL, 0)
                    glVertex3f(x, y + CELL, 0)
                c += 1
            r += 1
        glEnd()

    def get_floor_color(self, r, c, diamond_mgr, hazard_mgr, exit_gate):
        i = 0
        while i < len(diamond_mgr.positions):
            dr, dc = diamond_mgr.positions[i]
            if dr == r and dc == c and i not in diamond_mgr.collected:
                return 0.08, 0.22, 0.28
            i += 1
            
        j = 0
        while j < len(hazard_mgr.positions):
            hr, hc = hazard_mgr.positions[j]
            if hr == r and hc == c:
                return 0.28, 0.08, 0.08
            j += 1
            
        if r == exit_gate.r and c == exit_gate.c:
            if exit_gate.open:
                return 0.08, 0.28, 0.12
            else:
                return 0.22, 0.08, 0.08
                
        if (r + c) % 2 == 0:
            return 0.16, 0.12, 0.20
        else:
            return 0.11, 0.08, 0.15

    def draw_ceiling(self):
        glColor3f(0.08, 0.05, 0.12)
        glBegin(GL_QUADS)
        r = 0
        while r < ROWS:
            c = 0
            while c < COLS:
                if MAZE[r][c] == 0:
                    x, y = c * CELL, r * CELL
                    glVertex3f(x, y, WALL_H)
                    glVertex3f(x + CELL, y, WALL_H)
                    glVertex3f(x + CELL, y + CELL, WALL_H)
                    glVertex3f(x, y + CELL, WALL_H)
                c += 1
            r += 1
        glEnd()

class DiamondManager:
    def __init__(self):
        self.positions = [(1, 5), (3, 7), (5, 3), (7, 9), (9, 5)]
        self.reset()
        
    def reset(self):
        self.collected = set()
        
    def check_collection(self, player, particles):
        i = 0
        while i < len(self.positions):
            r, c = self.positions[i]
            if i not in self.collected and player.dist_to_cell(r, c) < CELL * 0.6:
                self.collected.add(i)
                player.score += DIAMOND_BONUS
                cx = (c + 0.5) * CELL
                cy = (r + 0.5) * CELL
                particles.spawn(cx, cy, 22, (0.1, 0.85, 0.95))
            i += 1

    def all_collected(self):
        return len(self.collected) == len(self.positions)

    def draw(self, diamond_bob, spin):
        i = 0
        while i < len(self.positions):
            if i not in self.collected:
                r, c = self.positions[i]
                dx, dy = (c + 0.5) * CELL, (r + 0.5) * CELL
                glPushMatrix()
                glTranslatef(dx, dy, 22 + math.sin(diamond_bob) * 5)
                glRotatef(spin, 0, 0, 1)
                glColor3f(0.1, 0.85, 0.95)
                quad = gluNewQuadric()
                gluCylinder(quad, 12, 0, 22, 6, 1)
                gluDeleteQuadric(quad)
                glPushMatrix()
                glRotatef(180, 1, 0, 0)
                glColor3f(0.05, 0.6, 0.75)
                quad = gluNewQuadric()
                gluCylinder(quad, 12, 0, 16, 6, 1)
                gluDeleteQuadric(quad)
                glPopMatrix()
                glPopMatrix()
            i += 1

class HazardManager:
    def __init__(self):
        self.positions = [(2, 9), (4, 6), (6, 3), (8, 7)]
        self.reset()
        
    def reset(self):
        self.last_hit = {}
        
    def check_hazards(self, player, particles, current_time, game_start_time, cheat_heromode, hud):
        if cheat_heromode or (current_time - game_start_time < 3.0):
            return
        i = 0
        while i < len(self.positions):
            r, c = self.positions[i]
            if player.dist_to_cell(r, c) < CELL * 0.5:
                if current_time - self.last_hit.get(i, 0) > HAZARD_CD:
                    player.health -= HAZARD_DMG
                    hud.trigger_damage_flash()
                    self.last_hit[i] = current_time
                    cx = (c + 0.5) * CELL
                    cy = (r + 0.5) * CELL
                    particles.spawn(cx, cy, 15, (0.9, 0.1, 0.1))
            i += 1

    def draw(self):
        i = 0
        while i < len(self.positions):
            r, c = self.positions[i]
            hx, hy = (c + 0.5) * CELL, (r + 0.5) * CELL
            glPushMatrix()
            glTranslatef(hx, hy, 0)
            glColor3f(0.55, 0.05, 0.05)
            quad = gluNewQuadric()
            gluCylinder(quad, 18, 18, 5, 10, 1)
            gluDeleteQuadric(quad)
            glColor3f(0.9, 0.1, 0.1)
            glTranslatef(0, 0, 5)
            quad = gluNewQuadric()
            gluCylinder(quad, 7, 0, 30, 6, 1)
            gluDeleteQuadric(quad)
            glPopMatrix()
            
            ang = 0
            while ang < 360:
                glPushMatrix()
                glTranslatef(hx, hy, 5)
                glRotatef(ang, 0, 0, 1)
                glTranslatef(12, 0, 0)
                glColor3f(0.75, 0.12, 0.08)
                quad = gluNewQuadric()
                gluCylinder(quad, 4, 0, 20, 5, 1)
                gluDeleteQuadric(quad)
                glPopMatrix()
                ang += 72
                
            i += 1

class ExitGate:
    def __init__(self):
        self.r, self.c = 9, 13
        self.reset()
        
    def reset(self):
        self.open = False
        
    def check(self, player, diamonds, particles, game_state):
        if diamonds.all_collected():
            self.open = True
        if self.open and player.dist_to_cell(self.r, self.c) < CELL * 0.6:
            game_state.won = True
            player.score += WIN_BONUS
            ex = (self.c + 0.5) * CELL
            ey = (self.r + 0.5) * CELL
            
            i = 0
            while i < 50:
                particles.spawn(ex, ey, 60, (0.2, 1.0, 0.4))
                i += 1

    def draw(self):
        ex, ey = (self.c + 0.5) * CELL, (self.r + 0.5) * CELL
        glPushMatrix()
        glTranslatef(ex, ey, 0)
        if self.open:
            glColor3f(0.1, 0.75, 0.25)
        else:
            glColor3f(0.65, 0.1, 0.1)
        quad = gluNewQuadric()
        gluCylinder(quad, 14, 14, WALL_H * 0.75, 12, 1)
        gluDeleteQuadric(quad)
        glTranslatef(0, 0, WALL_H * 0.75)
        if self.open:
            glColor3f(0.2, 1.0, 0.4)
        else:
            glColor3f(0.85, 0.15, 0.15)
        quad = gluNewQuadric()
        gluSphere(quad, 12, 10, 10)
        gluDeleteQuadric(quad)
        glPopMatrix()

class Camera:
    def __init__(self):
        self.fovY = 70
        
    def setup(self, player):
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.fovY, 1.25, 1, 1500)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        
        rad = math.radians(player.pa)
        look_x, look_y = player.px + math.cos(rad) * 100, player.py + math.sin(rad) * 100
        gluLookAt(player.px, player.py, EYE_H, look_x, look_y, EYE_H, 0, 0, 1)

class HUD:
    def __init__(self):
        self.damage_flash = 0.0
        
    def trigger_damage_flash(self):
        self.damage_flash = 1.0
        
    def update(self, dt):
        if self.damage_flash > 0:
            self.damage_flash -= dt * 3
            if self.damage_flash < 0:
                self.damage_flash = 0

    def draw_damage_overlay(self):
        if self.damage_flash <= 0:
            return
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(1, 0, 0, self.damage_flash * 0.4)
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(1000, 0)
        glVertex2f(1000, 800)
        glVertex2f(0, 800)
        glEnd()
        glDisable(GL_BLEND)

    def draw_compass(self, player):
        angle = (player.pa % 360 + 360) % 360
        if angle < 45 or angle >= 315:
            d = "E"
        elif angle < 135:
            d = "N"
        elif angle < 225:
            d = "W"
        else:
            d = "S"
        draw_text(900, 770, "Dir: " + d)

    def draw_ui(self, game):
        glDisable(GL_DEPTH_TEST)
        self.draw_compass(game.player)
        
        if game.show_minimap:
            game.minimap.draw(game)
            
        current_y = 770
        draw_text(10, current_y, f"Health: {game.player.health}")
        current_y -= 30
        draw_text(10, current_y, f"Score: {game.player.score}")
        current_y -= 30
        draw_text(10, current_y, f"Diamonds: {len(game.diamonds.collected)}/{len(game.diamonds.positions)}")
        current_y -= 30
        
        if game.exit_gate.open:
            draw_text(10, current_y, "EXIT: UNLOCKED", GLUT_BITMAP_HELVETICA_18)
        else:
            draw_text(10, current_y, "EXIT: LOCKED - Collect all diamonds!", GLUT_BITMAP_HELVETICA_18)
        current_y -= 30
        
        if game.cheat_heromode:
            draw_text(10, current_y, "CHEAT: HERO MODE", GLUT_BITMAP_HELVETICA_18)
            current_y -= 30
        if game.show_minimap:
            draw_text(10, current_y, "CHEAT: LIVE MINIMAP", GLUT_BITMAP_HELVETICA_18)
            current_y -= 30
        if game.cheat_xray:
            draw_text(10, current_y, "CHEAT: X-RAY VISION", GLUT_BITMAP_HELVETICA_18)
            current_y -= 30
            
        if time.time() - game.start_time < 3.0:
            draw_text(400, 200, "SPAWN PROTECTION ACTIVE", GLUT_BITMAP_HELVETICA_18)
        
        draw_text(10, 50, "Controls: W/A/S/D=Move | Arrows=Zoom | P=Pause | R=Restart")
        draw_text(10, 20, "Cheats: M=Minimap | X=X-Ray Vision | H=Unlimited Health")
        
        if game.paused:
            draw_text(400, 400, "PAUSED", GLUT_BITMAP_HELVETICA_18)
            draw_text(360, 370, "Press P to resume", GLUT_BITMAP_HELVETICA_18)
        
        if game.won:
            draw_text(370, 440, "YOU WIN!", GLUT_BITMAP_HELVETICA_18)
            draw_text(320, 410, f"Final Score: {game.player.score}", GLUT_BITMAP_HELVETICA_18)
            draw_text(340, 380, "Press R to play again", GLUT_BITMAP_HELVETICA_18)
        elif game.lost:
            draw_text(360, 440, "GAME OVER!", GLUT_BITMAP_HELVETICA_18)
            draw_text(330, 410, "Press R to try again", GLUT_BITMAP_HELVETICA_18)
        
        glEnable(GL_DEPTH_TEST)

class Minimap:
    def draw(self, game):
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        gluOrtho2D(0, 1000, 0, 800)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        
        scale = 12
        base_x, base_y = 800, 600
        
        glColor3f(0.2, 0.2, 0.2)
        glBegin(GL_QUADS)
        glVertex2f(base_x - 5, base_y - 5)
        glVertex2f(base_x + COLS*scale + 5, base_y - 5)
        glVertex2f(base_x + COLS*scale + 5, base_y + ROWS*scale + 5)
        glVertex2f(base_x - 5, base_y + ROWS*scale + 5)
        glEnd()
        
        r = 0
        while r < ROWS:
            c = 0
            while c < COLS:
                x = base_x + c * scale
                y = base_y + r * scale
                if MAZE[r][c] == 1:
                    glColor3f(0.3, 0.3, 0.3)
                else:
                    glColor3f(0.1, 0.1, 0.1)
                glBegin(GL_QUADS)
                glVertex2f(x, y)
                glVertex2f(x + scale, y)
                glVertex2f(x + scale, y + scale)
                glVertex2f(x, y + scale)
                glEnd()
                c += 1
            r += 1
        
        glColor3f(0.1, 0.85, 0.95)
        glPointSize(5)
        glBegin(GL_POINTS)
        i = 0
        while i < len(game.diamonds.positions):
            if i not in game.diamonds.collected:
                dr, dc = game.diamonds.positions[i]
                glVertex2f(base_x + (dc + 0.5) * scale, base_y + (dr + 0.5) * scale)
            i += 1
        glEnd()
        
        glColor3f(0.9, 0.1, 0.1)
        glBegin(GL_POINTS)
        j = 0
        while j < len(game.hazards.positions):
            hr, hc = game.hazards.positions[j]
            glVertex2f(base_x + (hc + 0.5) * scale, base_y + (hr + 0.5) * scale)
            j += 1
        glEnd()
        
        if game.exit_gate.open:
            glColor3f(0.2, 1.0, 0.4)
        else:
            glColor3f(0.65, 0.1, 0.1)
        glPointSize(8)
        glBegin(GL_POINTS)
        glVertex2f(base_x + (game.exit_gate.c + 0.5) * scale, base_y + (game.exit_gate.r + 0.5) * scale)
        glEnd()
        
        glColor3f(1, 0, 0)
        glPointSize(10)
        glBegin(GL_POINTS)
        glVertex2f(base_x + game.player.px / CELL * scale, base_y + game.player.py / CELL * scale)
        glEnd()
        
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

class Game:
    def __init__(self):
        self.player = Player()
        self.maze = Maze()
        self.diamonds = DiamondManager()
        self.hazards = HazardManager()
        self.exit_gate = ExitGate()
        self.camera = Camera()
        self.particles = ParticleSystem()
        self.minimap = Minimap()
        self.hud = HUD()
        
        self.enemies = [
            Enemy([(1,3), (3,3), (3,1), (1,1)], 1.75, (0.75, 0.2, 0.85)),
            Enemy([(5,9), (5,13), (7,13), (7,11), (5,11)], 1.25, (0.9, 0.5, 0.1)),
            Enemy([(1,7), (3,5), (3,9)], 2.00, (0.85, 0.15, 0.4))
        ]
        
        self.light_phase = 0.0
        self.diamond_bob = 0.0
        self.spin = 0.0
        self.last_time = time.time()
        
        self.fps = 0
        self.fps_timer = 0
        self.fps_count = 0
        
        self.reset()
        
    def reset(self):
        self.player.reset()
        self.diamonds.reset()
        self.hazards.reset()
        self.exit_gate.reset()
        self.particles.reset()
        
        i = 0
        while i < len(self.enemies):
            self.enemies[i].reset()
            i += 1
            
        self.won = False
        self.lost = False
        self.paused = False
        self.show_minimap = True
        self.cheat_heromode = False
        self.cheat_xray = False
        self.start_time = time.time()
        
    def update_fps(self, dt):
        self.fps_count += 1
        self.fps_timer += dt
        if self.fps_timer >= 1.0:
            self.fps = self.fps_count
            self.fps_count = 0
            self.fps_timer = 0
            
    def check_enemies(self, current_time):
        if self.cheat_heromode or (current_time - self.start_time < 3.0):
            return
            
        i = 0
        while i < len(self.enemies):
            e = self.enemies[i]
            dx = self.player.px - e.x
            dy = self.player.py - e.y
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < CELL * 0.5:
                if current_time - e.last_hit > ENEMY_CD:
                    self.player.health -= ENEMY_DMG
                    self.hud.trigger_damage_flash()
                    e.last_hit = current_time
                    self.particles.spawn(e.x, e.y, 25, e.color)
            i += 1
                    
    def check_lose(self):
        if self.player.health <= 0:
            self.player.health = 0
            self.lost = True

    def update(self):
        now = time.time()
        dt = now - self.last_time
        if dt < 0.005:
            return
            
        self.last_time = now
        dt = min(dt, 0.05)
        
        self.light_phase += 0.02
        self.diamond_bob += 0.05
        self.spin = (self.spin + 120.0 * dt) % 360.0
        
        self.player.process_movement(dt, self.maze, self)
        self.particles.update(dt)
        self.update_fps(dt)
        self.hud.update(dt)
        
        if not (self.won or self.lost) and not self.paused:
            i = 0
            while i < len(self.enemies):
                self.enemies[i].update(dt)
                i += 1
                
            self.diamonds.check_collection(self.player, self.particles)
            self.hazards.check_hazards(self.player, self.particles, now, self.start_time, self.cheat_heromode, self.hud)
            self.check_enemies(now)
            self.exit_gate.check(self.player, self.diamonds, self.particles, self)
            self.check_lose()

    def render(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glViewport(0, 0, 1000, 800)
        
        self.camera.setup(self.player)
        self.maze.draw_floor(self.diamonds, self.hazards, self.exit_gate)
        self.maze.draw_ceiling()
        
        if self.cheat_xray:
            glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)
        self.maze.draw_maze(self.light_phase)
        if self.cheat_xray:
            glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)
            
        self.diamonds.draw(self.diamond_bob, self.spin)
        self.hazards.draw()
        
        i = 0
        while i < len(self.enemies):
            self.enemies[i].draw()
            i += 1
            
        self.exit_gate.draw()
        self.particles.draw()
        self.hud.draw_ui(self)
        self.hud.draw_damage_overlay()
        glutSwapBuffers()

    def keyboard(self, key, x, y):
        if key == b'm':
            self.show_minimap = not self.show_minimap
        elif key == b'x':
            self.cheat_xray = not self.cheat_xray
        elif key == b'h':
            self.cheat_heromode = not self.cheat_heromode
        elif key == b'r':
            self.reset()
        elif key == b'p':
            self.paused = not self.paused
        
        if not (self.won or self.lost) and not self.paused:
            if key in self.player.keys_held:
                self.player.keys_held[key] = True

    def keyboard_up(self, key, x, y):
        if key in self.player.keys_held:
            self.player.keys_held[key] = False

    def special_key(self, key, x, y):
        if key == GLUT_KEY_UP and self.camera.fovY > 30:
            self.camera.fovY -= 2
        if key == GLUT_KEY_DOWN and self.camera.fovY < 120:
            self.camera.fovY += 2

    def mouse(self, button, state, x, y):
        pass

    def mouse_motion(self, x, y):
        if not (self.won or self.lost) and not self.paused:
            if x == 500 and y == 400:
                return
            dx = x - 500
            self.player.pa -= dx * 0.15
            glutWarpPointer(500, 400)



game = Game()

def keyboardListener(key, x, y):
    game.keyboard(key, x, y)

def keyboardUpListener(key, x, y):
    game.keyboard_up(key, x, y)

def specialKeyListener(key, x, y):
    game.special_key(key, x, y)

def mouseListener(button, state, x, y):
    game.mouse(button, state, x, y)

def mouseMotionListener(x, y):
    game.mouse_motion(x, y)

def setupCamera():
    game.camera.setup(game.player)

def idle():
    game.update()
    glutPostRedisplay()

def showScreen():
    game.render()

def init_gl():
    glClearColor(0.05, 0.05, 0.1, 1.0)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glutSetCursor(GLUT_CURSOR_NONE)

def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(0, 0)
    wind = glutCreateWindow(b"Crystal Cavern - 3D Maze Game")
    
    init_gl()
    
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutKeyboardUpFunc(keyboardUpListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutPassiveMotionFunc(mouseMotionListener)
    glutIdleFunc(idle)
    
    print("=== Crystal Cavern ===")
    print("Controls:")
    print("  W/S - Move forward/backward")
    print("  A/D - Turn left/right (or Mouse)")
    print("  Arrow Up/Down - Zoom in/out")
    print("  M - Toggle minimap")
    print("  P - Pause game")
    print("  R - Restart game")
    print("======================")
    
    glutMainLoop()

if __name__ == "__main__":
    main()