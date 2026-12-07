# Maze Muncher - a simple maze-chase game made with Pygame
# Install: pip install pygame
# Run:     python pacman.py
# Keys:    arrow keys = move, Enter = start, Esc = quit

import math
import random
import pygame

# ---------------- settings ----------------
TILE = 28          # size of one maze square in pixels
TOP = 40           # space above the maze for the score
BOTTOM = 30        # space below the maze for the level
FPS = 60

# The maze. # = wall, . = dot, o = power pellet, - = ghost house door,
# space = empty path. Row 9 has no wall at the edges: that is the tunnel.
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

PLAYER_START = (10, 15)   # (column, row)
HOUSE_EXIT = (10, 7)      # the square just outside the ghost house door
HOUSE_INSIDE = (10, 9)    # the middle of the ghost house

# Colours (red, green, blue)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
WALL_COLOR = (60, 40, 200)
DOOR_COLOR = (255, 170, 210)
DOT_COLOR = (255, 225, 190)
PLAYER_COLOR = (130, 255, 90)
SCARED_COLOR = (40, 50, 210)
YELLOW = (255, 230, 60)
RED = (255, 70, 70)

# Directions as (change in column, change in row)
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)
STOP = (0, 0)

# Speed = how many frames it takes to move one square (smaller = faster)
PLAYER_DELAY = 8
GHOST_DELAY = 9
SCARED_DELAY = 14
EYES_DELAY = 4

SCARED_TIME = 6 * FPS     # ghosts stay blue for 6 seconds
SCATTER_TIME = 7 * FPS    # ghosts scatter for 7 seconds...
CHASE_TIME = 20 * FPS     # ...then chase for 20 seconds, and repeat


def opposite(direction):
    return (-direction[0], -direction[1])


def to_pixels(col, row):
    # Turn a maze square (column, row) into the pixel at its centre
    x = col * TILE + TILE // 2
    y = TOP + row * TILE + TILE // 2
    return x, y


# ---------------- the maze ----------------
class Maze:
    def __init__(self):
        self.reset()

    def reset(self):
        # Copy the maze into lists so dots can be removed when eaten
        self.grid = [list(row) for row in MAZE]
        self.dots_left = sum(row.count(".") + row.count("o") for row in MAZE)

    def is_wall(self, col, row, can_use_door=False):
        if row < 0 or row >= ROWS:
            return True
        col = col % COLS   # going off one side brings you to the other (tunnel)
        tile = self.grid[row][col]
        if tile == "-":
            return not can_use_door   # only ghosts going in/out may use the door
        return tile == "#"

    def eat(self, col, row):
        # Remove the dot on this square and return what it was
        tile = self.grid[row][col]
        if tile == "." or tile == "o":
            self.grid[row][col] = " "
            self.dots_left -= 1
        return tile

    def draw(self, screen):
        for row in range(ROWS):
            for col in range(COLS):
                tile = self.grid[row][col]
                x, y = to_pixels(col, row)
                if tile == "#":
                    pygame.draw.rect(screen, WALL_COLOR, (x - TILE // 2, y - TILE // 2, TILE, TILE))
                elif tile == "-":
                    pygame.draw.rect(screen, DOOR_COLOR, (x - TILE // 2, y - 2, TILE, 4))
                elif tile == ".":
                    pygame.draw.circle(screen, DOT_COLOR, (x, y), 3)
                elif tile == "o":
                    pygame.draw.circle(screen, DOT_COLOR, (x, y), 8)


# ---------------- things that move ----------------
class Character:
    # Shared code for the player and the ghosts.
    # They live on maze squares and step one square every few frames.
    def __init__(self, start, delay):
        self.start = start
        self.delay = delay
        self.reset()

    def reset(self):
        self.col, self.row = self.start
        self.prev_col, self.prev_row = self.start   # the square we came from
        self.direction = STOP
        self.timer = 0

    def step(self):
        # Move one square in the current direction
        self.prev_col, self.prev_row = self.col, self.row
        self.col = (self.col + self.direction[0]) % COLS
        self.row = self.row + self.direction[1]

    def ready_to_step(self):
        # Count frames; return True when it is time to take the next step
        self.timer += 1
        if self.timer >= self.delay:
            self.timer = 0
            return True
        return False

    def pixel_position(self):
        # Slide smoothly from the previous square to the current one
        progress = self.timer / self.delay
        if abs(self.col - self.prev_col) > 1:   # just went through the tunnel: don't slide
            progress = 1
        col = self.prev_col + (self.col - self.prev_col) * progress
        row = self.prev_row + (self.row - self.prev_row) * progress
        return to_pixels(col, row)


class Player(Character):
    def reset(self):
        super().reset()
        self.next_direction = STOP   # the arrow key pressed last (remembered until we can turn)
        self.facing = LEFT
        self.animation = 0

    def update(self, maze):
        self.animation += 1
        if not self.ready_to_step():
            return
        # Turn if the remembered direction is open
        dx, dy = self.next_direction
        if not maze.is_wall(self.col + dx, self.row + dy):
            self.direction = self.next_direction
        # Move forward if not blocked by a wall
        dx, dy = self.direction
        if self.direction != STOP and not maze.is_wall(self.col + dx, self.row + dy):
            self.step()
            self.facing = self.direction
        else:
            self.prev_col, self.prev_row = self.col, self.row   # standing still

    def draw(self, screen, size=1.0):
        x, y = self.pixel_position()
        radius = TILE // 2 - 1
        pygame.draw.circle(screen, PLAYER_COLOR, (x, y), radius * size)
        # The mouth is a black triangle that opens and closes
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
        self.corner = corner   # where it goes in scatter mode
        self.wait = wait       # frames to wait in the house at the start
        super().__init__(start, GHOST_DELAY)

    def reset(self):
        super().reset()
        self.scared = False
        self.wait_timer = self.wait
        if self.wait == 0:
            self.state = "normal"     # out in the maze
        else:
            self.state = "waiting"    # sitting in the ghost house

    def get_target(self, game):
        # Each ghost picks a different square to head for
        if self.state == "eyes":
            return HOUSE_INSIDE
        if self.state == "leaving":
            return HOUSE_EXIT
        if game.mode == "scatter":
            return self.corner

        player = game.player
        if self.name == "Blaze":     # chases you directly
            return (player.col, player.row)
        if self.name == "Shade":     # aims 4 squares in front of you
            return (player.col + player.facing[0] * 4, player.row + player.facing[1] * 4)
        if self.name == "Echo":      # aims near you, but a bit randomly
            return (player.col + random.randint(-4, 4), player.row + random.randint(-4, 4))
        # Dusty: chases you when far away, runs to its corner when close
        distance = abs(player.col - self.col) + abs(player.row - self.row)
        if distance > 8:
            return (player.col, player.row)
        return self.corner

    def choose_direction(self, game):
        # Look at every direction that is not a wall and not backwards
        can_use_door = self.state in ("leaving", "eyes")
        options = []
        for direction in [UP, LEFT, DOWN, RIGHT]:
            if direction == opposite(self.direction):
                continue
            if game.maze.is_wall(self.col + direction[0], self.row + direction[1], can_use_door):
                continue
            options.append(direction)
        if not options:                      # dead end: turn around
            options = [opposite(self.direction)]

        if self.scared:                      # scared ghosts move randomly
            return random.choice(options)

        # Otherwise pick the direction that gets closest to the target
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

        # Pick the speed for this state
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

        # Check if the ghost reached the house door or the inside of the house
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
            pygame.draw.circle(screen, color, (x, y - 2), r)            # head
            pygame.draw.rect(screen, color, (x - r, y - 2, r * 2, r))   # body
        # Eyes (eaten ghosts are only eyes)
        dx, dy = self.direction
        for side in (-5, 5):
            pygame.draw.circle(screen, WHITE, (x + side, y - 4), 4)
            pygame.draw.circle(screen, BLACK, (x + side + dx * 2, y - 4 + dy * 2), 2)


# ---------------- the game ----------------
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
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
        self.high_score = 0
        self.state = "start"

    def new_game(self):
        self.score = 0
        self.lives = 3
        self.level = 1
        self.maze.reset()
        self.reset_positions()

    def reset_positions(self):
        # Used after losing a life and at the start of each level
        self.player.reset()
        self.player.delay = max(PLAYER_DELAY - self.level + 1, 4)   # faster each level
        for ghost in self.ghosts:
            ghost.reset()
        self.mode = "scatter"
        self.mode_timer = 0
        self.scared_timer = 0
        self.ghosts_eaten = 0
        self.state = "ready"
        self.state_timer = 2 * FPS   # show "READY!" for 2 seconds

    # ----- the game loop: input -> update -> draw, 60 times a second -----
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
        if self.state in ("start", "game_over"):
            return
        if self.state != "playing":
            # "ready", "dying" and "level_won" just wait for their timer
            self.state_timer -= 1
            if self.state_timer > 0:
                return
            if self.state == "ready":
                self.state = "playing"
            elif self.state == "dying":
                self.lives -= 1
                if self.lives == 0:
                    self.state = "game_over"
                else:
                    self.reset_positions()
            elif self.state == "level_won":
                self.level += 1
                self.maze.reset()
                self.reset_positions()
            return

        # Move the player and eat what is on its square
        self.player.update(self.maze)
        eaten = self.maze.eat(self.player.col, self.player.row)
        if eaten == ".":
            self.add_score(10)
        elif eaten == "o":
            self.add_score(50)
            self.scare_ghosts()

        if self.maze.dots_left == 0:
            self.state = "level_won"
            self.state_timer = 2 * FPS
            return

        self.update_ghost_mode()
        for ghost in self.ghosts:
            ghost.update(self)
        self.check_collisions()

    def add_score(self, points):
        self.score += points
        if self.score > self.high_score:
            self.high_score = self.score

    def scare_ghosts(self):
        self.scared_timer = SCARED_TIME
        self.ghosts_eaten = 0
        for ghost in self.ghosts:
            if ghost.state == "normal":
                ghost.scared = True
                ghost.direction = opposite(ghost.direction)   # turn around

    def update_ghost_mode(self):
        if self.scared_timer > 0:
            self.scared_timer -= 1
            if self.scared_timer == 0:
                for ghost in self.ghosts:
                    ghost.scared = False
            return
        # Switch between scatter and chase on a timer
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
            # They touch if they are on the same square, or if they just swapped squares
            same_square = (ghost.col, ghost.row) == (p.col, p.row)
            swapped = ((ghost.col, ghost.row) == (p.prev_col, p.prev_row)
                       and (p.col, p.row) == (ghost.prev_col, ghost.prev_row))
            if not (same_square or swapped):
                continue
            if ghost.scared:
                # Eat the ghost: 200, 400, 800, 1600
                self.add_score(200 * 2 ** self.ghosts_eaten)
                self.ghosts_eaten += 1
                ghost.scared = False
                ghost.state = "eyes"
            else:
                self.state = "dying"
                self.state_timer = 90
                return

    # ----- drawing -----
    def write(self, text, font, color, x, y):
        image = font.render(text, True, color)
        rect = image.get_rect(center=(x, y))
        pygame.draw.rect(self.screen, BLACK, rect.inflate(10, 6))   # black box so text is readable
        self.screen.blit(image, rect)

    def draw(self):
        self.screen.fill(BLACK)

        if self.state == "start":
            self.write("MAZE MUNCHER", self.big_font, PLAYER_COLOR, WIDTH // 2, HEIGHT // 3)
            self.write("Arrow keys to move", self.font, WHITE, WIDTH // 2, HEIGHT // 2)
            self.write("Press ENTER to start", self.font, YELLOW, WIDTH // 2, HEIGHT // 2 + 50)
            pygame.display.flip()
            return

        self.maze.draw(self.screen)

        if self.state == "dying":
            self.player.draw(self.screen, size=self.state_timer / 90)   # shrink away
        else:
            self.player.draw(self.screen)
            flashing = self.scared_timer < 2 * FPS and (self.scared_timer // 10) % 2 == 0
            for ghost in self.ghosts:
                ghost.draw(self.screen, flashing)

        # Score bar
        self.write(f"SCORE {self.score}", self.font, WHITE, 90, TOP // 2)
        self.write(f"HIGH {self.high_score}", self.font, WHITE, WIDTH // 2, TOP // 2)
        self.write(f"LIVES {self.lives}", self.font, WHITE, WIDTH - 70, TOP // 2)
        self.write(f"LEVEL {self.level}", self.font, WHITE, WIDTH // 2, HEIGHT - BOTTOM // 2)

        # Messages in the middle of the maze
        x, y = to_pixels(10, 11)
        if self.state == "ready":
            self.write("READY!", self.font, YELLOW, x, y)
        elif self.state == "level_won":
            self.write("LEVEL CLEAR!", self.font, YELLOW, x, y)
        elif self.state == "game_over":
            self.write("GAME OVER", self.font, RED, x, y)
            self.write("Press ENTER to play again", self.font, WHITE, x, y + 112)

        pygame.display.flip()


if __name__ == "__main__":
    Game().run()
