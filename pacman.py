import math
import random
import sys

import pygame

FPS, T, TOP, BOT = 60, 28, 56, 44
MAZE = [
    "#####################",
    "#.........#.........#",
    "#o##.####.#.####.##o#",
    "#...................#",
    "#.##.#.#######.#.##.#",
    "#....#....#....#....#",
    "####.####.#.####.####",
    "####.#.........#.####",
    "####.#.###-###.#.####",
    "TTTT. .#GGGGG#. .TTTT",
    "####.#.#######.#.####",
    "####.#.........#.####",
    "####.#.###.###.#.####",
    "#...................#",
    "#.##.####.#.####.##.#",
    "#o.#......P......#.o#",
    "##.#.#.#######.#.#.##",
    "#....#....#....#....#",
    "#.#######.#.#######.#",
    "#...................#",
    "#####################",
]
COLS, ROWS = len(MAZE[0]), len(MAZE)
W, H = COLS * T, TOP + ROWS * T + BOT
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
YELLOW = (255, 230, 60)
RED = (255, 70, 70)
GREEN = (130, 255, 90)
UP, DOWN, LEFT, RIGHT, STOP = (0, -1), (0, 1), (-1, 0), (1, 0), (0, 0)
KEYS = {pygame.K_UP: UP, pygame.K_DOWN: DOWN, pygame.K_LEFT: LEFT, pygame.K_RIGHT: RIGHT}
ANGLE = {RIGHT: 0, DOWN: 90, LEFT: 180, UP: 270}
P_SPEED = 2.6
G_SPEED = 2.4
SCARED_SPEED = 1.4
TUNNEL_SPEED = 1.2
EYES_SPEED = 5.0
HOUSE_SPEED = 1.2
MODES = [
    ("scatter", 420),
    ("chase", 1200),
    ("scatter", 420),
    ("chase", 1200),
    ("scatter", 300),
    ("chase", None),
]
GHOSTS = [
    ("Blaze", (230, 45, 60), "chaser", (COLS - 2, -2), 0),
    ("Shade", (175, 95, 255), "ambusher", (1, -2), 60),
    ("Echo", (40, 210, 185), "flanker", (COLS - 1, ROWS + 1), 240),
    ("Dusty", (245, 190, 45), "shy", (0, ROWS + 1), 420),
]


def back(d):
    return (-d[0], -d[1])


def center(c, r):
    return (c * T + T / 2, r * T + T / 2)


def draw_muncher(s, x, y, rad, face, mouth):
    a0 = ANGLE[face] + mouth
    pts = [(x, y)]
    for i in range(31):
        a = math.radians(a0 + (360 - 2 * mouth) * i / 30)
        pts.append((x + rad * math.cos(a), y + rad * math.sin(a)))
    pygame.draw.polygon(s, GREEN, pts)


class Maze:
    def __init__(self):
        for r, line in enumerate(MAZE):
            if "P" in line:
                self.start = (line.index("P"), r)
            if "-" in line:
                self.exit = (line.index("-"), r - 1)
                self.house = (line.index("-"), r + 1)
        self.reset()

    def reset(self):
        self.grid = [list(l.replace("P", " ")) for l in MAZE]
        self.dots = sum(l.count(".") + l.count("o") for l in MAZE)

    def tile(self, c, r):
        if r < 0 or r >= ROWS:
            return "#"
        return self.grid[r][c % COLS]

    def wall(self, c, r):
        return self.tile(c, r) in "#-"

    def eat(self, c, r):
        t = self.tile(c, r)
        if t in ".o":
            self.grid[r][c % COLS] = " "
            self.dots -= 1
        return t

    def draw(self, s, pellets, flash):
        for r in range(ROWS):
            for c in range(COLS):
                t = self.grid[r][c]
                x = c * T
                y = TOP + r * T
                if t == "#":
                    pygame.draw.rect(s, (25, 12, 70), (x, y, T, T))
                    for dc, dr, a, b in [
                        (0, -1, (x, y), (x + T, y)),
                        (0, 1, (x, y + T - 2), (x + T, y + T - 2)),
                        (-1, 0, (x, y), (x, y + T)),
                        (1, 0, (x + T - 2, y), (x + T - 2, y + T)),
                    ]:
                        if self.tile(c + dc, r + dr) != "#":
                            edge = WHITE if flash else (130, 100, 255)
                            pygame.draw.line(s, edge, a, b, 2)
                elif t == "-":
                    pygame.draw.rect(s, (255, 170, 210), (x, y + T / 2 - 2, T, 4))
                elif t == ".":
                    pygame.draw.circle(s, (255, 225, 190), (x + T / 2, y + T / 2), 3)
                elif t == "o" and pellets:
                    pygame.draw.circle(s, (255, 225, 190), (x + T / 2, y + T / 2), 8)


class Mover:
    def __init__(self, maze, start):
        self.maze = maze
        self.start = start
        self.reset()

    def reset(self):
        self.x, self.y = center(*self.start)
        self.dir = STOP

    def tile(self):
        return int(self.x // T), int(self.y // T)

    def open(self, d):
        c, r = self.tile()
        return not self.maze.wall(c + d[0], r + d[1])

    def move(self, dist):
        while dist > 1e-4:
            ox = (self.x - T / 2) % T
            oy = (self.y - T / 2) % T
            if min(ox, T - ox) + min(oy, T - oy) < 0.01:
                self.turn()
                gap = T
            else:
                off = ox if self.dir[0] else oy
                if sum(self.dir) > 0:
                    gap = T - off
                else:
                    gap = off
            if self.dir == STOP:
                return
            step = min(dist, gap)
            self.x += self.dir[0] * step
            self.y += self.dir[1] * step
            dist -= step
            if step == gap:
                col = round((self.x - T / 2) / T)
                row = round((self.y - T / 2) / T)
                self.x, self.y = center(col, row)
            self.x %= W


class Muncher(Mover):
    def reset(self):
        super().reset()
        self.want = STOP
        self.face = LEFT
        self.anim = 0

    def steer(self, d):
        self.want = d
        if d == back(self.dir):
            self.dir = d

    def turn(self):
        if self.want != STOP and self.open(self.want):
            self.dir = self.want
        elif not self.open(self.dir):
            self.dir = STOP

    def update(self, speed):
        self.move(speed)
        if self.dir != STOP:
            self.face = self.dir
            self.anim += 1

    def draw(self, s, dying=None):
        if dying is not None:
            face = UP
            mouth = 5 + dying * 174
        else:
            face = self.face
            mouth = 2 + 43 * abs(math.sin(self.anim * 0.25))
        draw_muncher(s, self.x, self.y + TOP, T * 0.45, face, mouth)


class Ghost(Mover):
    def __init__(self, maze, start, name, color, kind, corner, delay):
        self.name = name
        self.color = color
        self.kind = kind
        self.corner = corner
        self.delay = delay
        self.anim = 0
        super().__init__(maze, start)

    def reset(self):
        super().reset()
        self.scared = False
        self.timer = self.delay
        self.target = self.corner
        if self.delay == 0:
            self.state = "active"
            self.dir = LEFT
        else:
            self.state = "house"
            self.dir = STOP

    def frighten(self):
        if self.state in ("active", "house", "leaving"):
            self.scared = True
            if self.state == "active":
                self.dir = back(self.dir)

    def aim(self, g):
        if self.state == "eaten":
            return self.maze.exit
        if g.mode() == "scatter":
            return self.corner
        pc, pr = g.player.tile()
        fx, fy = g.player.face
        c, r = self.tile()
        if self.kind == "chaser":
            return pc, pr
        if self.kind == "ambusher":
            return pc + 4 * fx, pr + 4 * fy
        if self.kind == "flanker":
            bc, br = g.ghosts[0].tile()
            return 2 * (pc + 2 * fx) - bc, 2 * (pr + 2 * fy) - br
        if math.hypot(pc - c, pr - r) > 8:
            return pc, pr
        return self.corner

    def turn(self):
        c, r = self.tile()
        if self.state == "eaten" and (c, r) == self.maze.exit:
            self.state = "entering"
            self.dir = STOP
            return
        opts = []
        for d in (UP, LEFT, DOWN, RIGHT):
            if d != back(self.dir) and self.open(d):
                opts.append(d)
        if not opts:
            opts = [back(self.dir)]
        if self.scared:
            self.dir = random.choice(opts)
            return
        tx, ty = self.target
        best = None
        for d in opts:
            dist = (c + d[0] - tx) ** 2 + (r + d[1] - ty) ** 2
            if best is None or dist < best:
                best = dist
                self.dir = d

    def walk(self, tx, ty, sp):
        if abs(self.x - tx) > 0.01:
            self.dir = RIGHT if tx > self.x else LEFT
            self.x += max(-sp, min(sp, tx - self.x))
            return False
        if abs(self.y - ty) > 0.01:
            self.dir = DOWN if ty > self.y else UP
            self.y += max(-sp, min(sp, ty - self.y))
            return False
        return True

    def update(self, g):
        self.anim += 1
        ex, ey = center(*self.maze.exit)
        hx, hy = center(*self.maze.house)
        if self.state == "house":
            self.timer -= 1
            if self.timer <= 0:
                self.state = "leaving"
        elif self.state == "leaving":
            if abs(self.x - hx) > 0.01:
                self.walk(hx, self.y, HOUSE_SPEED)
            elif self.walk(ex, ey, HOUSE_SPEED):
                self.state = "active"
                self.dir = LEFT
        elif self.state == "entering":
            if self.walk(hx, hy, HOUSE_SPEED * 2):
                self.state = "leaving"
        else:
            self.target = self.aim(g)
            m = g.speedup()
            if self.state == "eaten":
                speed = EYES_SPEED
            elif self.maze.tile(*self.tile()) == "T":
                speed = TUNNEL_SPEED * m
            elif self.scared:
                speed = SCARED_SPEED * m
            else:
                speed = G_SPEED * m
            self.move(speed)

    def draw(self, s, flash=False, x=None, y=None):
        if x is None:
            x = self.x
            y = self.y + TOP
            if self.state == "house":
                y += math.sin(self.anim * 0.15) * 3
        k = T * 0.46
        if self.state not in ("eaten", "entering"):
            if not self.scared:
                col = self.color
            elif flash:
                col = (235, 235, 255)
            else:
                col = (40, 50, 210)
            pygame.draw.circle(s, col, (x, y - k * 0.15), k)
            pygame.draw.rect(s, col, (x - k, y - k * 0.15, 2 * k, k * 0.9))
            wig = k * 0.17 if (self.anim // 8) % 2 else -k * 0.17
            for i in range(3):
                l = x - k + i * k * 2 / 3
                pygame.draw.polygon(
                    s,
                    col,
                    [
                        (l, y + k * 0.74),
                        (l + k / 3 + wig, y + k * 1.1),
                        (l + k * 2 / 3, y + k * 0.74),
                    ],
                )
            if self.scared:
                face = RED if flash else (255, 190, 190)
                for sd in (-1, 1):
                    pygame.draw.circle(s, face, (x + sd * k * 0.35, y - k * 0.3), k * 0.14)
                pygame.draw.lines(
                    s,
                    face,
                    False,
                    [
                        (x - k * 0.6 + i * k * 0.24, y + k * (0.37 if i % 2 else 0.19))
                        for i in range(6)
                    ],
                    2,
                )
                return
        lx, ly = self.dir if self.dir != STOP else LEFT
        for sd in (-1, 1):
            pygame.draw.circle(s, WHITE, (x + sd * k * 0.38, y - k * 0.25), k * 0.28)
            pygame.draw.circle(
                s,
                (30, 30, 150),
                (x + sd * k * 0.38 + lx * k * 0.13, y - k * 0.25 + ly * k * 0.13),
                k * 0.14,
            )


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        pygame.display.set_caption("Maze Muncher")
        self.fonts = [pygame.font.Font(None, n) for n in (64, 36, 24)]
        self.maze = Maze()
        self.player = Muncher(self.maze, self.maze.start)
        hc, hr = self.maze.house
        starts = [self.maze.exit, (hc, hr), (hc - 1, hr), (hc + 1, hr)]
        self.ghosts = []
        for start, settings in zip(starts, GHOSTS):
            self.ghosts.append(Ghost(self.maze, start, *settings))
        self.state = "start"
        self.paused = False
        self.frame = 0
        self.score = 0
        self.high = 0
        self.lives = 3
        self.level = 1

    def new_game(self):
        self.score = 0
        self.lives = 3
        self.level = 1
        self.maze.reset()
        self.reset()

    def reset(self):
        self.player.reset()
        for g in self.ghosts:
            g.reset()
        self.mode_i = 0
        self.mode_t = 0
        self.scared_t = 0
        self.combo = 0
        self.popups = []
        self.state = "ready"
        self.timer = 120

    def speedup(self):
        return min(1 + (self.level - 1) * 0.07, 1.4)

    def mode(self):
        return MODES[self.mode_i][0]

    def add(self, p):
        self.score += p
        self.high = max(self.high, self.score)

    def run(self):
        while self.events():
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()

    def events(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return False
            if e.type != pygame.KEYDOWN:
                continue
            if self.state in ("start", "game_over") and e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.new_game()
            elif e.key == pygame.K_p and self.state not in ("start", "game_over"):
                self.paused = not self.paused
            elif e.key in KEYS and self.state in ("ready", "playing"):
                self.player.steer(KEYS[e.key])
        return True

    def update(self):
        self.frame += 1
        if self.paused or self.state in ("start", "game_over"):
            return
        self.popups = [(t, x, y, n - 1) for t, x, y, n in self.popups if n > 1]
        if self.state == "playing":
            self.play()
            return
        self.timer -= 1
        if self.timer > 0:
            return
        if self.state in ("ready", "pause"):
            self.state = "playing"
        elif self.state == "dying":
            self.lives -= 1
            if self.lives == 0:
                self.state = "game_over"
            else:
                self.reset()
        elif self.state == "level_done":
            self.level += 1
            self.maze.reset()
            self.reset()

    def play(self):
        self.player.update(P_SPEED * self.speedup())
        t = self.maze.eat(*self.player.tile())
        if t == ".":
            self.add(10)
        elif t == "o":
            self.add(50)
            self.combo = 0
            self.scared_t = max(360 - (self.level - 1) * 30, 120)
            for g in self.ghosts:
                g.frighten()
        if self.maze.dots == 0:
            self.state = "level_done"
            self.timer = 120
            return
        if self.scared_t > 0:
            self.scared_t -= 1
            if self.scared_t == 0:
                for g in self.ghosts:
                    g.scared = False
        elif MODES[self.mode_i][1]:
            self.mode_t += 1
            if self.mode_t >= MODES[self.mode_i][1]:
                self.mode_i += 1
                self.mode_t = 0
                for g in self.ghosts:
                    if g.state == "active":
                        g.dir = back(g.dir)
        for g in self.ghosts:
            g.update(self)
        for g in self.ghosts:
            if g.state != "active":
                continue
            if math.hypot(self.player.x - g.x, self.player.y - g.y) < T * 0.6:
                if g.scared:
                    p = [200, 400, 800, 1600][min(self.combo, 3)]
                    self.combo += 1
                    self.add(p)
                    g.state = "eaten"
                    g.scared = False
                    self.popups.append((str(p), g.x, g.y + TOP, 60))
                    self.state = "pause"
                    self.timer = 30
                else:
                    self.state = "dying"
                    self.timer = 90
                return

    def text(self, msg, f, col, pos, box=False):
        img = self.fonts[f].render(msg, True, col)
        rect = img.get_rect(center=pos)
        if box:
            pygame.draw.rect(self.screen, BLACK, rect.inflate(16, 8))
        self.screen.blit(img, rect)

    def draw(self):
        s = self.screen
        blink = (self.frame // 30) % 2 == 0
        s.fill(BLACK)
        if self.state == "start":
            self.text("MAZE MUNCHER", 0, GREEN, (W / 2, 90))
            draw_muncher(s, W / 2, 160, 22, RIGHT, 2 + 43 * abs(math.sin(self.frame * 0.25)))
            info = {
                "chaser": "chases you directly",
                "ambusher": "tries to cut you off",
                "flanker": "traps you with Blaze",
                "shy": "gets shy up close",
            }
            for i, g in enumerate(self.ghosts):
                g.draw(s, x=120, y=240 + i * 52)
                self.text(g.name, 1, g.color, (220, 240 + i * 52))
                self.text(info[g.kind], 2, WHITE, (390, 240 + i * 52))
            self.text("Arrow keys: move    P: pause    Esc: quit", 2, WHITE, (W / 2, 500))
            if blink:
                self.text("Press ENTER to start", 1, YELLOW, (W / 2, 570))
        else:
            pellets = self.state != "playing" or (self.frame // 20) % 2 == 0
            walls_flash = self.state == "level_done" and (self.timer // 12) % 2 == 0
            self.maze.draw(s, pellets, walls_flash)
            if self.state not in ("dying", "level_done"):
                ghost_flash = 0 < self.scared_t < 120 and (self.scared_t // 10) % 2 == 0
                for g in self.ghosts:
                    g.draw(s, ghost_flash)
            if self.state == "dying":
                self.player.draw(s, 1 - self.timer / 90)
            else:
                self.player.draw(s)
            for msg, x, y, _ in self.popups:
                self.text(msg, 2, (120, 230, 255), (x, y))
            self.text("SCORE", 2, WHITE, (70, 16))
            self.text(str(self.score), 1, WHITE, (70, 40))
            self.text("HIGH SCORE", 2, WHITE, (W / 2, 16))
            self.text(str(self.high), 1, WHITE, (W / 2, 40))
            for i in range(self.lives):
                draw_muncher(s, 24 + i * 30, H - BOT / 2, 11, RIGHT, 30)
            self.text(f"LEVEL {self.level}", 2, WHITE, (W - 60, H - BOT / 2))
            my = TOP + center(0, self.maze.house[1] + 2)[1]
            if self.paused:
                self.text("PAUSED", 1, YELLOW, (W / 2, my), True)
            elif self.state == "ready":
                self.text("READY!", 1, YELLOW, (W / 2, my), True)
            elif self.state == "game_over":
                self.text("GAME OVER", 1, RED, (W / 2, my), True)
                if blink:
                    self.text("Press ENTER to play again", 2, WHITE, (W / 2, my + 56), True)
        pygame.display.flip()


if __name__ == "__main__":
    Game().run()
