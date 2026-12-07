import math
import random
import pygame

TILE = 28
TOP = 40
BOTTOM = 30
FPS = 60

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
    "    . .#     #. .    ",
    "####.#.#######.#.####",
    "####.#.........#.####",
    "####.#.###.###.#.####",
    "#...................#",
    "#.##.####.#.####.##.#",
    "#o.#...... ......#.o#",
    "##.#.#.#######.#.#.##",
    "#....#....#....#....#",
    "#.#######.#.#######.#",
    "#...................#",
    "#####################",
]
ROWS = len(MAZE)
COLS = len(MAZE[0])
WIDTH = COLS * TILE
HEIGHT = TOP + ROWS * TILE + BOTTOM

PLAYER_START = (10, 15)
GEM_SPOT = (10, 13)
HOUSE_EXIT = (10, 7)
HOUSE_INSIDE = (10, 9)

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
WALL_COLORS = [(60, 40, 200), (190, 40, 120), (20, 140, 110), (200, 110, 20)]
DOOR_COLOR = (255, 170, 210)
DOT_COLOR = (255, 225, 190)
PLAYER_COLOR = (130, 255, 90)
SCARED_COLOR = (40, 50, 210)
YELLOW = (255, 230, 60)
RED = (255, 70, 70)

UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)
STOP = (0, 0)

PLAYER_DELAY = 8
DASH_DELAY = 3
DASH_TIME = 90
DASH_COOLDOWN = 8 * FPS
GHOST_DELAY = 9
SCARED_DELAY = 14
EYES_DELAY = 4

SCARED_TIME = 6 * FPS
SCATTER_TIME = 7 * FPS
CHASE_TIME = 20 * FPS


def opposite(direction):
    return (-direction[0], -direction[1])


def to_pixels(col, row):
    x = col * TILE + TILE // 2
    y = TOP + row * TILE + TILE // 2
    return x, y


class Maze:
    def __init__(self):
        self.reset()

    def reset(self):
        self.grid = [list(row) for row in MAZE]
        self.dots_left = sum(row.count(".") + row.count("o") for row in MAZE)

    def is_wall(self, col, row, can_use_door=False):
        if row < 0 or row >= ROWS:
            return True
        col = col % COLS
        tile = self.grid[row][col]
        if tile == "-":
            return not can_use_door
        return tile == "#"

    def eat(self, col, row):
        tile = self.grid[row][col]
        if tile == "." or tile == "o":
            self.grid[row][col] = " "
            self.dots_left -= 1
        return tile

    def draw(self, screen, wall_color):
        for row in range(ROWS):
            for col in range(COLS):
                tile = self.grid[row][col]
                x, y = to_pixels(col, row)
                if tile == "#":
                    pygame.draw.rect(screen, wall_color, (x - TILE // 2, y - TILE // 2, TILE, TILE))
                elif tile == "-":
                    pygame.draw.rect(screen, DOOR_COLOR, (x - TILE // 2, y - 2, TILE, 4))
                elif tile == ".":
                    pygame.draw.circle(screen, DOT_COLOR, (x, y), 3)
                elif tile == "o":
                    pygame.draw.circle(screen, DOT_COLOR, (x, y), 8)


class Character:
    def __init__(self, start, delay):
        self.start = start
        self.delay = delay
        self.reset()

    def reset(self):
        self.col, self.row = self.start
        self.prev_col, self.prev_row = self.start
        self.direction = STOP
        self.timer = 0

    def step(self):
        self.prev_col, self.prev_row = self.col, self.row
        self.col = (self.col + self.direction[0]) % COLS
        self.row = self.row + self.direction[1]

    def ready_to_step(self):
        self.timer += 1
        if self.timer >= self.delay:
            self.timer = 0
            return True
        return False

    def pixel_position(self):
        progress = self.timer / self.delay
        if abs(self.col - self.prev_col) > 1:
            progress = 1
        col = self.prev_col + (self.col - self.prev_col) * progress
        row = self.prev_row + (self.row - self.prev_row) * progress
        return to_pixels(col, row)


class Player(Character):
    def reset(self):
        super().reset()
        self.next_direction = STOP
        self.facing = LEFT
        self.animation = 0
        self.dash_timer = 0
        self.dash_cooldown = 0

    def dash(self):
        if self.dash_cooldown == 0:
            self.dash_timer = DASH_TIME
            self.dash_cooldown = DASH_COOLDOWN

    def update(self, maze):
        self.animation += 1
        self.dash_timer = max(self.dash_timer - 1, 0)
        self.dash_cooldown = max(self.dash_cooldown - 1, 0)
        if self.dash_timer > 0:
            self.delay = DASH_DELAY
        else:
            self.delay = self.base_delay
        if not self.ready_to_step():
            return
        dx, dy = self.next_direction
        if not maze.is_wall(self.col + dx, self.row + dy):
            self.direction = self.next_direction
        dx, dy = self.direction
        if self.direction != STOP and not maze.is_wall(self.col + dx, self.row + dy):
            self.step()
            self.facing = self.direction
        else:
            self.prev_col, self.prev_row = self.col, self.row

    def draw(self, screen, size=1.0):
        x, y = self.pixel_position()
        radius = TILE // 2 - 1
        pygame.draw.circle(screen, PLAYER_COLOR, (x, y), radius * size)
        opening = abs(math.sin(self.animation * 0.2)) * radius
        fx, fy = self.facing
        tip_x = x + fx * radius * 1.2
        tip_y = y + fy * radius * 1.2
        mouth = [(x, y),
                 (tip_x - fy * opening, tip_y - fx * opening),
                 (tip_x + fy * opening, tip_y + fx * opening)]
        pygame.draw.polygon(screen, BLACK, mouth)


class Ghost(Character):
    def __init__(self, name, color, start, corner, wait):
        self.name = name
        self.color = color
        self.corner = corner
        self.wait = wait
        super().__init__(start, GHOST_DELAY)

    def reset(self):
        super().reset()
        self.scared = False
        self.wait_timer = self.wait
        if self.wait == 0:
            self.state = "normal"
        else:
            self.state = "waiting"

    def get_target(self, game):
        if self.state == "eyes":
            return HOUSE_INSIDE
        if self.state == "leaving":
            return HOUSE_EXIT
        if game.mode == "scatter":
            return self.corner

        player = game.player
        if self.name == "Blaze":
            return (player.col, player.row)
        if self.name == "Shade":
            return (player.col + player.facing[0] * 4, player.row + player.facing[1] * 4)
        if self.name == "Echo":
            return (player.col + random.randint(-4, 4), player.row + random.randint(-4, 4))
        distance = abs(player.col - self.col) + abs(player.row - self.row)
        if distance > 8:
            return (player.col, player.row)
        return self.corner

    def choose_direction(self, game):
        can_use_door = self.state in ("leaving", "eyes")
        options = []
        for direction in [UP, LEFT, DOWN, RIGHT]:
            if direction == opposite(self.direction):
                continue
            if game.maze.is_wall(self.col + direction[0], self.row + direction[1], can_use_door):
                continue
            options.append(direction)
        if not options:
            options = [opposite(self.direction)]

        if self.scared:
            return random.choice(options)

        target_col, target_row = self.get_target(game)
        best = options[0]
        best_distance = 9999
        for direction in options:
            col = self.col + direction[0]
            row = self.row + direction[1]
            distance = (col - target_col) ** 2 + (row - target_row) ** 2
            if distance < best_distance:
                best = direction
                best_distance = distance
        return best

    def update(self, game):
        if self.state == "waiting":
            self.wait_timer -= 1
            if self.wait_timer <= 0:
                self.state = "leaving"
            return

        if self.state == "eyes":
            self.delay = EYES_DELAY
        elif self.scared:
            self.delay = SCARED_DELAY
        else:
            self.delay = max(GHOST_DELAY - game.level + 1, 5)

        if not self.ready_to_step():
            return
        self.direction = self.choose_direction(game)
        self.step()

        if self.state == "leaving" and (self.col, self.row) == HOUSE_EXIT:
            self.state = "normal"
        if self.state == "eyes" and (self.col, self.row) == HOUSE_INSIDE:
            self.state = "leaving"
            self.direction = STOP

    def draw(self, screen, flashing):
        x, y = self.pixel_position()
        r = TILE // 2 - 1
        if self.state != "eyes":
            if not self.scared:
                color = self.color
            elif flashing:
                color = WHITE
            else:
                color = SCARED_COLOR
            pygame.draw.circle(screen, color, (x, y - 2), r)
            pygame.draw.rect(screen, color, (x - r, y - 2, r * 2, r - 3))
            wiggle = (pygame.time.get_ticks() // 150) % 2 * 3
            for i in range(3):
                left = x - r + i * r * 2 / 3
                pygame.draw.polygon(screen, color, [(left, y + r - 6), (left + r / 3 + wiggle, y + r), (left + r * 2 / 3, y + r - 6)])
        dx, dy = self.direction
        for side in (-5, 5):
            pygame.draw.circle(screen, WHITE, (x + side, y - 4), 4)
            pygame.draw.circle(screen, BLACK, (x + side + dx * 2, y - 4 + dy * 2), 2)


class Game:
    def __init__(self):
        pygame.init()
        self.window = pygame.display.set_mode((WIDTH, HEIGHT))
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        pygame.display.set_caption("Maze Muncher")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.big_font = pygame.font.Font(None, 64)

        self.maze = Maze()
        self.player = Player(PLAYER_START, PLAYER_DELAY)
        self.ghosts = [
            Ghost("Blaze", (230, 45, 60), HOUSE_EXIT, (COLS, -1), 0),
            Ghost("Shade", (255, 130, 200), (10, 9), (0, -1), 2 * FPS),
            Ghost("Echo", (40, 210, 185), (9, 9), (COLS, ROWS), 5 * FPS),
            Ghost("Dusty", (245, 170, 45), (11, 9), (0, ROWS), 8 * FPS),
        ]
        self.high_score = self.load_high_score()
        self.state = "start"
        self.particles = []
        self.popups = []
        self.shake = 0

    def load_high_score(self):
        try:
            with open("highscore.txt") as file:
                return int(file.read())
        except (OSError, ValueError):
            return 0

    def save_high_score(self):
        with open("highscore.txt", "w") as file:
            file.write(str(self.high_score))

    def new_game(self):
        self.score = 0
        self.lives = 3
        self.level = 1
        self.maze.reset()
        self.reset_positions()

    def reset_positions(self):
        self.player.reset()
        self.player.base_delay = max(PLAYER_DELAY - self.level + 1, 4)
        for ghost in self.ghosts:
            ghost.reset()
        self.mode = "scatter"
        self.mode_timer = 0
        self.scared_timer = 0
        self.ghosts_eaten = 0
        self.gem_timer = 0
        self.state = "ready"
        self.state_timer = 2 * FPS

    def run(self):
        running = True
        while running:
            running = self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_RETURN and self.state in ("start", "game_over"):
                    self.new_game()
                if event.key == pygame.K_SPACE and self.state == "playing":
                    self.player.dash()
                if event.key == pygame.K_UP:
                    self.player.next_direction = UP
                if event.key == pygame.K_DOWN:
                    self.player.next_direction = DOWN
                if event.key == pygame.K_LEFT:
                    self.player.next_direction = LEFT
                if event.key == pygame.K_RIGHT:
                    self.player.next_direction = RIGHT
        return True

    def update(self):
        self.update_effects()
        if self.state in ("start", "game_over"):
            return
        if self.state != "playing":
            self.state_timer -= 1
            if self.state_timer > 0:
                return
            if self.state == "ready":
                self.state = "playing"
            elif self.state == "dying":
                self.lives -= 1
                if self.lives == 0:
                    self.state = "game_over"
                    self.save_high_score()
                else:
                    self.reset_positions()
            elif self.state == "level_won":
                self.level += 1
                self.maze.reset()
                self.reset_positions()
            return

        self.player.update(self.maze)
        x, y = self.player.pixel_position()
        if self.player.dash_timer > 0:
            self.add_particles(x, y, PLAYER_COLOR, 1)
        eaten = self.maze.eat(self.player.col, self.player.row)
        if eaten == ".":
            self.add_score(10)
            if self.maze.dots_left in (130, 60):
                self.gem_timer = 10 * FPS
        elif eaten == "o":
            self.add_score(50)
            self.add_particles(x, y, WHITE, 15)
            self.scare_ghosts()

        if self.gem_timer > 0:
            self.gem_timer -= 1
            if (self.player.col, self.player.row) == GEM_SPOT:
                self.gem_timer = 0
                self.add_score(500 * self.level, x, y)
                self.add_particles(x, y, (90, 220, 255), 30)

        if self.maze.dots_left == 0:
            self.state = "level_won"
            self.state_timer = 2 * FPS
            return

        self.update_ghost_mode()
        for ghost in self.ghosts:
            ghost.update(self)
        self.check_collisions()

    def add_score(self, points, x=None, y=None):
        self.score += points
        if self.score > self.high_score:
            self.high_score = self.score
        if x is not None:
            self.popups.append([str(points), x, y, 60])

    def add_particles(self, x, y, color, amount):
        for i in range(amount):
            speed_x = random.uniform(-3, 3)
            speed_y = random.uniform(-3, 3)
            self.particles.append([x, y, speed_x, speed_y, 30, color])

    def update_effects(self):
        for particle in self.particles:
            particle[0] += particle[2]
            particle[1] += particle[3]
            particle[4] -= 1
        self.particles = [p for p in self.particles if p[4] > 0]
        for popup in self.popups:
            popup[2] -= 0.5
            popup[3] -= 1
        self.popups = [p for p in self.popups if p[3] > 0]
        self.shake = max(self.shake - 1, 0)

    def scare_ghosts(self):
        self.scared_timer = SCARED_TIME
        self.ghosts_eaten = 0
        for ghost in self.ghosts:
            if ghost.state == "normal":
                ghost.scared = True
                ghost.direction = opposite(ghost.direction)

    def update_ghost_mode(self):
        if self.scared_timer > 0:
            self.scared_timer -= 1
            if self.scared_timer == 0:
                for ghost in self.ghosts:
                    ghost.scared = False
            return
        self.mode_timer += 1
        if self.mode_timer % (SCATTER_TIME + CHASE_TIME) < SCATTER_TIME:
            self.mode = "scatter"
        else:
            self.mode = "chase"

    def check_collisions(self):
        p = self.player
        for ghost in self.ghosts:
            if ghost.state != "normal":
                continue
            same_square = (ghost.col, ghost.row) == (p.col, p.row)
            swapped = ((ghost.col, ghost.row) == (p.prev_col, p.prev_row)
                       and (p.col, p.row) == (ghost.prev_col, ghost.prev_row))
            if not (same_square or swapped):
                continue
            x, y = ghost.pixel_position()
            if ghost.scared:
                self.add_score(200 * 2 ** self.ghosts_eaten, x, y)
                self.add_particles(x, y, ghost.color, 20)
                self.ghosts_eaten += 1
                ghost.scared = False
                ghost.state = "eyes"
            else:
                self.state = "dying"
                self.state_timer = 90
                self.shake = 20
                self.add_particles(x, y, PLAYER_COLOR, 30)
                return

    def write(self, text, font, color, x, y):
        image = font.render(text, True, color)
        rect = image.get_rect(center=(x, y))
        pygame.draw.rect(self.screen, BLACK, rect.inflate(10, 6))
        self.screen.blit(image, rect)

    def draw(self):
        self.screen.fill(BLACK)

        if self.state == "start":
            self.write("MAZE MUNCHER", self.big_font, PLAYER_COLOR, WIDTH // 2, HEIGHT // 3)
            self.write("Arrow keys to move, SPACE to dash", self.font, WHITE, WIDTH // 2, HEIGHT // 2)
            self.write("Catch the gem for bonus points!", self.font, (90, 220, 255), WIDTH // 2, HEIGHT // 2 + 40)
            self.write("Press ENTER to start", self.font, YELLOW, WIDTH // 2, HEIGHT // 2 + 100)
            self.write(f"High score: {self.high_score}", self.font, WHITE, WIDTH // 2, HEIGHT // 2 + 150)
            self.show()
            return

        wall_color = WALL_COLORS[(self.level - 1) % len(WALL_COLORS)]
        if self.state == "level_won" and (self.state_timer // 10) % 2 == 0:
            wall_color = WHITE
        self.maze.draw(self.screen, wall_color)

        if self.gem_timer > 0:
            x, y = to_pixels(*GEM_SPOT)
            size = 9 + 2 * math.sin(pygame.time.get_ticks() / 100)
            pygame.draw.polygon(self.screen, (90, 220, 255), [(x, y - size), (x + size, y), (x, y + size), (x - size, y)])

        if self.state == "dying":
            self.player.draw(self.screen, size=self.state_timer / 90)
        else:
            self.player.draw(self.screen)
            flashing = self.scared_timer < 2 * FPS and (self.scared_timer // 10) % 2 == 0
            for ghost in self.ghosts:
                ghost.draw(self.screen, flashing)

        for x, y, speed_x, speed_y, life, color in self.particles:
            pygame.draw.circle(self.screen, color, (x, y), life / 10)
        for text, x, y, life in self.popups:
            self.write(text, self.font, YELLOW, x, y)

        self.write(f"SCORE {self.score}", self.font, WHITE, 90, TOP // 2)
        self.write(f"HIGH {self.high_score}", self.font, WHITE, WIDTH // 2, TOP // 2)
        self.write(f"LIVES {self.lives}", self.font, WHITE, WIDTH - 70, TOP // 2)
        self.write(f"LEVEL {self.level}", self.font, WHITE, 70, HEIGHT - BOTTOM // 2)
        self.draw_dash_bar()

        x, y = to_pixels(10, 11)
        if self.state == "ready":
            self.write("READY!", self.font, YELLOW, x, y)
        elif self.state == "level_won":
            self.write("LEVEL CLEAR!", self.font, YELLOW, x, y)
        elif self.state == "game_over":
            self.write("GAME OVER", self.font, RED, x, y)
            self.write("Press ENTER to play again", self.font, WHITE, x, y + 112)

        self.show()

    def draw_dash_bar(self):
        y = HEIGHT - BOTTOM // 2
        charge = 1 - self.player.dash_cooldown / DASH_COOLDOWN
        pygame.draw.rect(self.screen, WHITE, (WIDTH - 220, y - 8, 200, 16), 2)
        pygame.draw.rect(self.screen, PLAYER_COLOR, (WIDTH - 218, y - 6, 196 * charge, 12))
        self.write("DASH", self.font, WHITE, WIDTH - 260, y)

    def show(self):
        offset_x = random.randint(-self.shake, self.shake)
        offset_y = random.randint(-self.shake, self.shake)
        self.window.fill(BLACK)
        self.window.blit(self.screen, (offset_x, offset_y))
        pygame.display.flip()


if __name__ == "__main__":
    Game().run()
