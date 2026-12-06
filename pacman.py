"""
=============================================================================
  MAZE MUNCHER  -  a maze-chase arcade game written in Python with Pygame
=============================================================================

WHAT THIS PROGRAM DOES
    You steer a hungry, round "Muncher" around a maze. Your job is to eat
    every dot in the maze while four ghosts hunt you down:

      * Small dots ............ +10 points
      * Power pellets ......... +50 points, and for a few seconds the ghosts
                                turn blue, slow down and can be eaten
      * Eating blue ghosts .... 200, then 400, 800 and 1600 points
                                (the more you eat in a row, the more they give)

    Eaten ghosts turn into a pair of floating eyes, fly back to the ghost
    house in the middle of the maze, and then come back out as normal ghosts.

    You have 3 lives. Touching a normal ghost costs a life. When every dot is
    eaten you clear the level, and the next level is a little bit faster.

    Each ghost has its own personality (see the Ghost class):
      Blaze (red)    - chases you directly
      Shade (violet) - tries to cut you off by aiming ahead of you
      Echo  (teal)   - works together with Blaze to trap you from the side
      Dusty (gold)   - chases you when far away, gets shy when close

    The ghosts take turns between "Scatter" mode (each one wanders to its own
    corner), "Chase" mode (each one hunts you in its own way) and
    "Frightened" mode (after you eat a power pellet).

HOW TO INSTALL PYGAME
    Open a terminal / command prompt and type:

        pip install pygame

    (On some computers the command is "pip3" or "python -m pip".)

HOW TO RUN
    In the folder that contains this file, type:

        python pacman.py

CONTROLS
    Arrow keys ......... move (you can press a direction early: the Muncher
                         remembers it and turns as soon as the path is open)
    Enter or Space ..... start the game / play again after Game Over
    P .................. pause / un-pause
    Esc ................ quit

HOW THE CODE IS ORGANISED (read from top to bottom)
    1. Settings (constants): screen size, colours, speeds, timings, the maze.
    2. Small helper functions (opposite direction, drawing the Muncher shape).
    3. class Maze      - stores the grid, answers "is this a wall?", draws it.
    4. class Character - shared movement code for anything that walks the maze.
    5. class Muncher   - the player (inherits from Character).
    6. class Ghost     - one enemy (inherits from Character); 4 are created.
    7. class Game      - the game loop, scoring, lives, levels and screens.
    8. main()          - creates a Game and runs it.

THE MOST IMPORTANT IDEA: THE GAME LOOP
    Every game is one big loop that runs 60 times per second. Each pass
    through the loop (one "frame") does three things in order:

        1. INPUT  - read the keyboard / window events
        2. UPDATE - move everything, check collisions, add points
        3. DRAW   - paint the new picture on the screen

    Because this happens 60 times a second, small movements each frame look
    like smooth motion to our eyes - exactly like the pages of a flip-book.
    See Game.run() for the actual loop.
=============================================================================
"""

import math      # sin(), cos(), hypot() for animation and distances
import random    # frightened ghosts pick random directions
import sys       # sys.exit() to close the program cleanly

import pygame    # the library that gives us a window, drawing and keyboard


# =============================================================================
#  1. SETTINGS  (change these numbers to change how the game looks and feels)
# =============================================================================

# ---- Frame rate --------------------------------------------------------------
FPS = 60                     # frames per second; all timings below use frames

# ---- The maze ----------------------------------------------------------------
# The maze is a list of strings. Every character is one square "tile":
#
#   '#'  wall                     '-'  ghost-house door (only ghosts pass it)
#   '.'  small dot (10 points)    'G'  inside of the ghost house
#   'o'  power pellet (50 pts)    'P'  where the Muncher starts
#   ' '  empty path               'T'  tunnel (empty path; ghosts slow down)
#
# Row 9 has tunnel tiles at both ends with no wall at the edge of the screen,
# so walking off the left side brings you back on the right side.
MAZE_LAYOUT = [
    "#####################",  # row 0
    "#.........#.........#",  # row 1
    "#o##.####.#.####.##o#",  # row 2
    "#...................#",  # row 3
    "#.##.#.#######.#.##.#",  # row 4
    "#....#....#....#....#",  # row 5
    "####.####.#.####.####",  # row 6
    "####.#.........#.####",  # row 7
    "####.#.###-###.#.####",  # row 8   ('-' is the ghost-house door)
    "TTTT. .#GGGGG#. .TTTT",  # row 9   (tunnel row + ghost house)
    "####.#.#######.#.####",  # row 10
    "####.#.........#.####",  # row 11
    "####.#.###.###.#.####",  # row 12
    "#...................#",  # row 13
    "#.##.####.#.####.##.#",  # row 14
    "#o.#......P......#.o#",  # row 15  ('P' is the Muncher's start)
    "##.#.#.#######.#.#.##",  # row 16
    "#....#....#....#....#",  # row 17
    "#.#######.#.#######.#",  # row 18
    "#...................#",  # row 19
    "#####################",  # row 20
]

# Names for the tile characters, so the code says WALL instead of '#'.
WALL = "#"
DOT = "."
POWER_PELLET = "o"
EMPTY = " "
TUNNEL = "T"
DOOR = "-"
HOUSE = "G"
PLAYER_START = "P"

# ---- Sizes -------------------------------------------------------------------
TILE_SIZE = 28                         # width/height of one tile in pixels
MAZE_COLS = len(MAZE_LAYOUT[0])        # number of columns (21)
MAZE_ROWS = len(MAZE_LAYOUT)           # number of rows (21)
HUD_TOP_HEIGHT = 56                    # space above the maze for the score
HUD_BOTTOM_HEIGHT = 44                 # space below the maze for lives/level
SCREEN_WIDTH = MAZE_COLS * TILE_SIZE   # the window is exactly as wide as the maze
SCREEN_HEIGHT = HUD_TOP_HEIGHT + MAZE_ROWS * TILE_SIZE + HUD_BOTTOM_HEIGHT

# ---- Colours (Red, Green, Blue), each from 0 to 255 -------------------------
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
WALL_FILL_COLOR = (25, 12, 70)          # inside colour of wall tiles
WALL_EDGE_COLOR = (130, 100, 255)       # bright outline along the corridors
WALL_FLASH_COLOR = (255, 255, 255)      # walls flash this colour on level clear
DOOR_COLOR = (255, 170, 210)
DOT_COLOR = (255, 225, 190)
PLAYER_COLOR = (130, 255, 90)           # the Muncher is lime green
PLAYER_EYE_COLOR = (20, 40, 20)
TEXT_COLOR = (230, 230, 230)
READY_COLOR = (255, 230, 60)
GAME_OVER_COLOR = (255, 70, 70)
TITLE_COLOR = (130, 255, 90)
BLAZE_COLOR = (230, 45, 60)             # red
SHADE_COLOR = (175, 95, 255)            # violet
ECHO_COLOR = (40, 210, 185)             # teal
DUSTY_COLOR = (245, 190, 45)            # gold
FRIGHTENED_COLOR = (40, 50, 210)        # dark blue body when frightened
FRIGHTENED_FLASH_COLOR = (235, 235, 255)  # flashes white when time runs out
FRIGHTENED_FACE_COLOR = (255, 190, 190)
EYE_WHITE_COLOR = (255, 255, 255)
PUPIL_COLOR = (30, 30, 150)
POPUP_COLOR = (120, 230, 255)           # the "200" text when a ghost is eaten

# ---- Directions ---------------------------------------------------------------
# A direction is a (dx, dy) pair: how much the column and row change per step.
# Remember: on a computer screen, y grows DOWNWARD, so UP is y = -1.
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)
STOP = (0, 0)

# When two directions are equally good, ghosts prefer them in this order.
GHOST_DIRECTION_ORDER = [UP, LEFT, DOWN, RIGHT]

# Angle (in degrees) each direction points to on screen. Used to aim the
# Muncher's mouth. 0 = right, 90 = down (because y grows downward), etc.
DIRECTION_ANGLES = {RIGHT: 0, DOWN: 90, LEFT: 180, UP: 270}

# Which keyboard key means which direction.
KEY_TO_DIRECTION = {
    pygame.K_UP: UP,
    pygame.K_DOWN: DOWN,
    pygame.K_LEFT: LEFT,
    pygame.K_RIGHT: RIGHT,
}

# ---- Speeds (pixels moved per frame) -----------------------------------------
# Example: 2.6 pixels per frame * 60 frames = 156 pixels/second = ~5.6 tiles/s.
PLAYER_SPEED = 2.6
GHOST_SPEED = 2.4                  # a bit slower than you, so you can escape
GHOST_FRIGHTENED_SPEED = 1.4       # blue ghosts are slow
GHOST_TUNNEL_SPEED = 1.2           # ghosts crawl through the tunnel
GHOST_EYES_SPEED = 5.0             # eaten ghosts (eyes) rush home fast
GHOST_HOUSE_SPEED = 1.2            # speed when walking in/out of the house
LEVEL_SPEED_INCREASE = 0.07        # each level is 7% faster ...
MAX_SPEED_MULTIPLIER = 1.4         # ... but never more than 40% faster

# ---- Timings (in frames; 60 frames = 1 second) -------------------------------
READY_TIME = 2 * FPS               # how long "READY!" is shown
DEATH_TIME = int(1.5 * FPS)        # length of the losing-a-life animation
LEVEL_COMPLETE_TIME = 2 * FPS      # walls flash for this long after a level
GHOST_EAT_PAUSE = int(0.5 * FPS)   # tiny freeze when you eat a ghost
POPUP_TIME = FPS                   # how long the "+200" text stays visible
FRIGHTENED_TIME = 6 * FPS          # how long ghosts stay blue on level 1
FRIGHTENED_TIME_DECREASE = FPS // 2  # ... half a second less each level
FRIGHTENED_TIME_MIN = 2 * FPS      # ... but never less than 2 seconds
FRIGHTENED_FLASH_TIME = 2 * FPS    # ghosts flash during the last 2 seconds

# Ghosts switch between scatter and chase on this schedule.
# Each entry is (mode name, how many frames it lasts). None means "forever".
MODE_SCHEDULE = [
    ("scatter", 7 * FPS),
    ("chase", 20 * FPS),
    ("scatter", 7 * FPS),
    ("chase", 20 * FPS),
    ("scatter", 5 * FPS),
    ("chase", None),
]

# ---- Animation ---------------------------------------------------------------
MOUTH_MAX_ANGLE = 45               # half-angle of the mouth when fully open
MOUTH_SPEED = 0.25                 # how fast the mouth opens and closes
PLAYER_RADIUS = TILE_SIZE * 0.45   # size of the Muncher
GHOST_RADIUS = TILE_SIZE * 0.46    # size of a ghost

# ---- Scoring and rules -------------------------------------------------------
STARTING_LIVES = 3
DOT_POINTS = 10
POWER_PELLET_POINTS = 50
GHOST_POINTS = [200, 400, 800, 1600]   # 1st, 2nd, 3rd, 4th ghost in a row

# The Muncher and a ghost "touch" when their centres are closer than this.
COLLISION_DISTANCE = TILE_SIZE * 0.6

# ---- Ghost personalities -----------------------------------------------------
CHASER = "chaser"      # goes straight for you
AMBUSHER = "ambusher"  # aims a few tiles in front of you
FLANKER = "flanker"    # uses Blaze's position to come at you from the side
SHY = "shy"            # chases from far away, retreats when close

AMBUSH_TILES_AHEAD = 4     # how far in front of you the ambusher aims
FLANK_TILES_AHEAD = 2      # the flanker's pivot point in front of you
SHY_DISTANCE = 8           # the shy ghost retreats when closer than this

# One line per ghost: name, colour, personality, scatter corner, release delay.
# Scatter corners are tiles OUTSIDE the maze; a ghost can never reach them,
# so in scatter mode it circles around the corner of the maze nearest to it.
# The release delay is how many frames a ghost waits in the house.
GHOST_SETTINGS = [
    ("Blaze", BLAZE_COLOR, CHASER, (MAZE_COLS - 2, -2), 0),
    ("Shade", SHADE_COLOR, AMBUSHER, (1, -2), 1 * FPS),
    ("Echo", ECHO_COLOR, FLANKER, (MAZE_COLS - 1, MAZE_ROWS + 1), 4 * FPS),
    ("Dusty", DUSTY_COLOR, SHY, (0, MAZE_ROWS + 1), 7 * FPS),
]

# Ghost states (what a ghost is currently doing).
IN_HOUSE = "in_house"   # waiting inside the ghost house
LEAVING = "leaving"     # walking out through the door
ACTIVE = "active"       # roaming the maze (scatter, chase or frightened)
EATEN = "eaten"         # just eyes, flying back to the house
ENTERING = "entering"   # eyes walking down into the house

# Game states (which "screen" the game is on).
START_SCREEN = "start"
READY = "ready"
PLAYING = "playing"
GHOST_EATEN_PAUSE = "ghost_eaten_pause"
DYING = "dying"
LEVEL_COMPLETE = "level_complete"
GAME_OVER = "game_over"


# =============================================================================
#  2. HELPER FUNCTIONS
# =============================================================================

def opposite(direction):
    """Return the direction that points the other way.

    Parameters:
        direction (tuple): a direction such as LEFT, which is (-1, 0).

    Returns:
        tuple: the reversed direction, e.g. RIGHT for LEFT. STOP stays STOP.
    """
    # Flipping the sign of both numbers turns left into right, up into down.
    return (-direction[0], -direction[1])


def draw_muncher_shape(surface, center_x, center_y, radius, facing, mouth_angle):
    """Draw the Muncher (a circle with a wedge-shaped mouth cut out of it).

    The mouth is drawn by building a polygon: we start at the centre of the
    circle, then walk around the edge of the circle, but skip the part where
    the mouth is. Joining all those points gives a "pie with a slice missing".

    Parameters:
        surface (pygame.Surface): where to draw.
        center_x, center_y (float): centre of the Muncher on screen, in pixels.
        radius (float): size of the Muncher in pixels.
        facing (tuple): direction the mouth points (UP, DOWN, LEFT or RIGHT).
        mouth_angle (float): half the opening of the mouth in degrees
                             (0 = closed, 45 = wide open).

    Returns:
        None
    """
    # Find which way the mouth should point, e.g. 180 degrees for LEFT.
    facing_angle = DIRECTION_ANGLES.get(facing, 0)

    if mouth_angle < 2:
        # A closed mouth is simply a full circle.
        pygame.draw.circle(surface, PLAYER_COLOR, (center_x, center_y), radius)
    else:
        # Start the polygon at the centre: this is the tip of the "missing slice".
        points = [(center_x, center_y)]
        # The visible part of the body goes from (facing + mouth) all the way
        # round to (facing + 360 - mouth). We sample 30 points along that arc.
        steps = 30
        visible_arc = 360 - 2 * mouth_angle
        for i in range(steps + 1):
            angle = math.radians(facing_angle + mouth_angle + visible_arc * i / steps)
            # cos/sin turn an angle into an (x, y) point on a circle.
            points.append((center_x + radius * math.cos(angle),
                           center_y + radius * math.sin(angle)))
        pygame.draw.polygon(surface, PLAYER_COLOR, points)

    # A small eye makes it clear which way the Muncher is looking.
    # For left/right it sits above the centre; for up/down it sits to the side.
    fx, fy = facing
    if fy == 0:
        eye = (center_x + fx * radius * 0.15, center_y - radius * 0.5)
    else:
        eye = (center_x - radius * 0.5, center_y + fy * radius * 0.15)
    pygame.draw.circle(surface, PLAYER_EYE_COLOR, eye, max(2, radius * 0.13))


# =============================================================================
#  3. THE MAZE
# =============================================================================

class Maze:
    """The maze: a grid of tiles that knows where walls and dots are.

    HOW GRID POSITIONS BECOME PIXEL POSITIONS
        The maze is a grid of (column, row) tiles. Each tile is TILE_SIZE
        pixels wide and tall. So the top-left corner of tile (col, row) is at
        pixel (col * TILE_SIZE, row * TILE_SIZE), and its CENTRE is half a tile
        further: (col * TILE_SIZE + TILE_SIZE / 2, row * TILE_SIZE + TILE_SIZE / 2).

        Going the other way, dividing a pixel position by TILE_SIZE (and
        rounding down) tells you which tile that pixel is in.

        The characters store their positions in "maze pixels" where (0, 0) is
        the top-left corner of the maze. When drawing, we add HUD_TOP_HEIGHT to
        the y value, because the maze is drawn below the score bar.
    """

    def __init__(self, layout):
        """Create the maze from a list of strings.

        Parameters:
            layout (list of str): the maze design (see MAZE_LAYOUT).

        Returns:
            None
        """
        self.layout = layout                 # the original design (never changed)
        self.rows = len(layout)
        self.cols = len(layout[0])
        self.width = self.cols * TILE_SIZE   # maze size in pixels
        self.height = self.rows * TILE_SIZE

        # Search the layout once for special tiles so we know where things are.
        self.player_start = (1, 1)
        self.door_tile = (self.cols // 2, self.rows // 2)
        for row, line in enumerate(layout):
            for col, char in enumerate(line):
                if char == PLAYER_START:
                    self.player_start = (col, row)
                elif char == DOOR:
                    self.door_tile = (col, row)

        # The tile just above the door is where ghosts step out into the maze,
        # and the tile just below the door is the middle of the ghost house.
        door_col, door_row = self.door_tile
        self.ghost_exit_tile = (door_col, door_row - 1)
        self.ghost_house_tile = (door_col, door_row + 1)

        self.grid = []        # the current state of the maze (dots disappear)
        self.dots_left = 0
        self.reset()

    def reset(self):
        """Put all the dots and power pellets back (used at the start of each level).

        Returns:
            None
        """
        # Strings can't be changed in Python, so we copy each row into a list
        # of characters. That way we can replace a '.' with ' ' when it's eaten.
        self.grid = [list(line) for line in self.layout]
        # The 'P' marker is only a start position: it's really an empty path.
        col, row = self.player_start
        self.grid[row][col] = EMPTY
        # Count the dots so we know when the level is finished.
        self.dots_left = sum(line.count(DOT) + line.count(POWER_PELLET)
                             for line in self.grid)

    def get_tile(self, col, row):
        """Return the character stored at a tile.

        Parameters:
            col, row (int): the tile's column and row.

        Returns:
            str: the tile character. Rows outside the maze count as walls.
        """
        # Above or below the maze there is nothing, so treat it as solid wall.
        if row < 0 or row >= self.rows:
            return WALL
        # For columns we "wrap around" with % (remainder). Column -1 becomes the
        # last column. This is what makes the left/right tunnel work.
        return self.grid[row][col % self.cols]

    def is_wall(self, col, row):
        """Check whether a character may NOT walk onto this tile.

        WALL COLLISION DETECTION
            Characters never check pixels against walls. Instead, every time a
            character reaches the exact centre of a tile, it asks this function
            about the NEXT tile in the direction it wants to go. If that tile
            is a wall, it simply doesn't go that way. Because movement only
            changes direction at tile centres, nothing can ever end up inside
            a wall. This is much simpler than pixel-by-pixel collision tests.

        Parameters:
            col, row (int): the tile to check.

        Returns:
            bool: True for walls and for the ghost-house door. (Ghosts get
            through the door with special code, see Ghost.update.)
        """
        return self.get_tile(col, row) in (WALL, DOOR)

    def is_tunnel(self, col, row):
        """Check whether a tile is part of the side tunnel (ghosts go slow there).

        Parameters:
            col, row (int): the tile to check.

        Returns:
            bool: True if the tile is a tunnel tile.
        """
        return self.get_tile(col, row) == TUNNEL

    def tile_center(self, col, row):
        """Convert a tile position into the pixel position of its centre.

        Parameters:
            col, row (int): the tile.

        Returns:
            tuple: (x, y) of the tile's centre in maze pixels.
        """
        return (col * TILE_SIZE + TILE_SIZE / 2,
                row * TILE_SIZE + TILE_SIZE / 2)

    def pixel_to_tile(self, x, y):
        """Convert a pixel position into the tile that contains it.

        Parameters:
            x, y (float): position in maze pixels.

        Returns:
            tuple: (col, row) of the tile.
        """
        # "//" divides and rounds down, so pixels 0..27 are in tile 0,
        # pixels 28..55 are in tile 1, and so on.
        return (int(x // TILE_SIZE), int(y // TILE_SIZE))

    def eat(self, col, row):
        """Remove a dot or power pellet from a tile, if there is one.

        Parameters:
            col, row (int): the tile the Muncher is standing on.

        Returns:
            str or None: DOT or POWER_PELLET if something was eaten,
            otherwise None.
        """
        tile = self.get_tile(col, row)
        if tile in (DOT, POWER_PELLET):
            self.grid[row][col % self.cols] = EMPTY   # the dot is gone
            self.dots_left -= 1
            return tile
        return None

    def draw(self, surface, pellets_visible, flash):
        """Draw the walls, door, dots and power pellets.

        Parameters:
            surface (pygame.Surface): where to draw.
            pellets_visible (bool): power pellets blink; False hides them.
            flash (bool): True draws the walls white (level-complete effect).

        Returns:
            None
        """
        edge_color = WALL_FLASH_COLOR if flash else WALL_EDGE_COLOR

        for row in range(self.rows):
            for col in range(self.cols):
                tile = self.grid[row][col]
                # Pixel position of the tile's top-left corner on the screen.
                # The maze starts HUD_TOP_HEIGHT pixels below the top of the window.
                x = col * TILE_SIZE
                y = HUD_TOP_HEIGHT + row * TILE_SIZE
                cx = x + TILE_SIZE / 2    # centre of the tile
                cy = y + TILE_SIZE / 2

                if tile == WALL:
                    # Fill the wall square with a dark colour...
                    pygame.draw.rect(surface, WALL_FILL_COLOR,
                                     (x, y, TILE_SIZE, TILE_SIZE))
                    # ...then draw a bright line on every side that touches a
                    # corridor. Neighbouring wall tiles get no line between
                    # them, so the walls look like solid blocks with outlines.
                    right, bottom = x + TILE_SIZE - 2, y + TILE_SIZE - 2
                    if self.get_tile(col, row - 1) != WALL:   # open above
                        pygame.draw.line(surface, edge_color, (x, y + 1), (right + 1, y + 1), 2)
                    if self.get_tile(col, row + 1) != WALL:   # open below
                        pygame.draw.line(surface, edge_color, (x, bottom), (right + 1, bottom), 2)
                    if self.get_tile(col - 1, row) != WALL:   # open to the left
                        pygame.draw.line(surface, edge_color, (x + 1, y), (x + 1, bottom + 1), 2)
                    if self.get_tile(col + 1, row) != WALL:   # open to the right
                        pygame.draw.line(surface, edge_color, (right, y), (right, bottom + 1), 2)
                elif tile == DOOR:
                    # The door is a thin horizontal bar in the middle of its tile.
                    pygame.draw.rect(surface, DOOR_COLOR, (x, cy - 2, TILE_SIZE, 4))
                elif tile == DOT:
                    pygame.draw.circle(surface, DOT_COLOR, (cx, cy), 3)
                elif tile == POWER_PELLET and pellets_visible:
                    pygame.draw.circle(surface, DOT_COLOR, (cx, cy), 8)


# =============================================================================
#  4. CHARACTER  (shared movement code for the Muncher and the ghosts)
# =============================================================================

class Character:
    """Something that walks along the maze corridors, tile by tile.

    The Muncher and the ghosts both inherit from this class, so the tricky
    movement code is written only once.

    HOW SMOOTH, TILE-ALIGNED MOVEMENT WORKS
        A character's position is stored in pixels (x, y), so it can glide
        smoothly a few pixels per frame. But it is only allowed to CHANGE
        direction when it is exactly at the centre of a tile. At that moment
        it calls on_tile_center(), where the Muncher or ghost decides which
        way to go next (and whether that way is blocked by a wall).

        Between two tile centres the character just keeps going straight.
        This keeps everyone perfectly lined up with the corridors.
    """

    def __init__(self, maze, start_tile):
        """Create a character on a starting tile.

        Parameters:
            maze (Maze): the maze to walk in.
            start_tile (tuple): (col, row) where the character begins.

        Returns:
            None
        """
        self.maze = maze
        self.start_tile = start_tile
        self.x = 0.0
        self.y = 0.0
        self.direction = STOP
        self.reset()

    def reset(self):
        """Move back to the starting tile and stand still.

        Returns:
            None
        """
        self.x, self.y = self.maze.tile_center(*self.start_tile)
        self.direction = STOP

    def tile(self):
        """Return the (col, row) of the tile this character's centre is in.

        Returns:
            tuple: (col, row)
        """
        return self.maze.pixel_to_tile(self.x, self.y)

    def can_move(self, direction):
        """Check whether the tile next to us in a direction is free.

        Parameters:
            direction (tuple): the direction to test.

        Returns:
            bool: True if there is no wall that way.
        """
        col, row = self.tile()
        return not self.maze.is_wall(col + direction[0], row + direction[1])

    def _offset_from_center(self, value):
        """How far a coordinate is past the most recent tile centre.

        Parameters:
            value (float): an x or y position in pixels.

        Returns:
            float: a number from 0 up to (but not including) TILE_SIZE.
        """
        # Tile centres are at TILE/2, TILE/2 + TILE, ... so after subtracting
        # TILE/2, the remainder (%) tells us how far past a centre we are.
        return (value - TILE_SIZE / 2) % TILE_SIZE

    def at_tile_center(self):
        """Check whether we are (almost exactly) on the centre of a tile.

        Returns:
            bool: True when standing on a tile centre.
        """
        # Floating-point maths can leave tiny errors like 13.9999999,
        # so "very close" (within 0.01 pixel) counts as "on the centre".
        def near(offset):
            return offset < 0.01 or offset > TILE_SIZE - 0.01
        return (near(self._offset_from_center(self.x)) and
                near(self._offset_from_center(self.y)))

    def snap_to_center(self):
        """Move exactly onto the nearest tile centre (removes rounding errors).

        Returns:
            None
        """
        col = round((self.x - TILE_SIZE / 2) / TILE_SIZE)
        row = round((self.y - TILE_SIZE / 2) / TILE_SIZE)
        self.x, self.y = self.maze.tile_center(col, row)

    def distance_to_next_center(self):
        """How many pixels until we reach the next tile centre ahead of us.

        Returns:
            float: distance in pixels along our current direction.
        """
        dx, dy = self.direction
        if dx != 0:
            offset = self._offset_from_center(self.x)
            # Moving right, the next centre is (TILE - offset) away;
            # moving left, we have to go back by "offset" pixels.
            return TILE_SIZE - offset if dx > 0 else offset
        offset = self._offset_from_center(self.y)
        return TILE_SIZE - offset if dy > 0 else offset

    def wrap_around_tunnel(self):
        """Teleport to the other side of the maze after leaving through a tunnel.

        Returns:
            None
        """
        # If we walked off the left edge, appear on the right, and vice versa.
        # Because the maze width is a whole number of tiles, the character
        # stays perfectly lined up with the tile centres.
        if self.x < 0:
            self.x += self.maze.width
        elif self.x >= self.maze.width:
            self.x -= self.maze.width

    def move(self, distance):
        """Move forward by a number of pixels, turning only at tile centres.

        The speed may not divide evenly into a tile (e.g. 2.6 pixels per frame
        and 28-pixel tiles), so we might pass a tile centre in the middle of a
        frame. To never "skip over" a centre, we move in pieces: first up to
        the next centre, stop there and make a decision, then use up the rest
        of the distance.

        Parameters:
            distance (float): how many pixels to move this frame.

        Returns:
            None
        """
        while distance > 0.0001:
            if self.at_tile_center():
                self.snap_to_center()
                self.on_tile_center()          # let the subclass choose a way
                if self.direction == STOP:     # blocked: stay on this centre
                    return
                step_limit = TILE_SIZE         # the next centre is a full tile away
            else:
                if self.direction == STOP:
                    return
                step_limit = self.distance_to_next_center()

            # Move either the whole remaining distance or just up to the
            # next centre, whichever is shorter.
            step = min(distance, step_limit)
            self.x += self.direction[0] * step
            self.y += self.direction[1] * step
            distance -= step

            if step == step_limit:
                self.snap_to_center()          # arrived exactly on a centre
            self.wrap_around_tunnel()

    def on_tile_center(self):
        """Choose a direction when standing on a tile centre.

        Subclasses (Muncher, Ghost) replace this with their own logic.

        Returns:
            None
        """
        pass


# =============================================================================
#  5. THE PLAYER  (the "Muncher")
# =============================================================================

class Muncher(Character):
    """The player-controlled character that eats dots.

    It remembers the last arrow key pressed (next_direction). This is the
    "buffered turn": if you press UP before reaching a corridor that goes up,
    the Muncher keeps going straight and turns automatically the moment it
    reaches a tile where UP is open.
    """

    def __init__(self, maze):
        """Create the Muncher on the maze's 'P' tile.

        Parameters:
            maze (Maze): the maze to walk in.

        Returns:
            None
        """
        self.next_direction = STOP
        self.facing = LEFT
        self.anim_frame = 0
        super().__init__(maze, maze.player_start)

    def reset(self):
        """Return to the start position, standing still and facing left.

        Returns:
            None
        """
        super().reset()
        self.next_direction = STOP   # forget any key pressed before
        self.facing = LEFT
        self.anim_frame = 0

    def set_next_direction(self, direction):
        """Remember the direction the player wants to go (from an arrow key).

        Parameters:
            direction (tuple): UP, DOWN, LEFT or RIGHT.

        Returns:
            None
        """
        self.next_direction = direction
        # Turning around is always safe (we came from there), so we allow it
        # instantly, even between two tiles. This makes the controls feel snappy.
        if direction == opposite(self.direction):
            self.direction = direction

    def on_tile_center(self):
        """Decide where to go when we reach a tile centre.

        Returns:
            None
        """
        if self.next_direction != STOP and self.can_move(self.next_direction):
            # The buffered turn is possible now, so take it.
            self.direction = self.next_direction
        elif self.direction != STOP and not self.can_move(self.direction):
            # We can't turn and we're facing a wall: stop here.
            self.direction = STOP
        # Otherwise: keep going straight in the same direction.

    def update(self, speed):
        """Move the Muncher for one frame and advance its mouth animation.

        Parameters:
            speed (float): pixels to move this frame.

        Returns:
            None
        """
        self.move(speed)
        if self.direction != STOP:
            self.facing = self.direction   # mouth points where we're going
            self.anim_frame += 1           # mouth only moves while walking

    def draw(self, surface, death_progress=None):
        """Draw the Muncher with an opening-and-closing mouth.

        Parameters:
            surface (pygame.Surface): where to draw.
            death_progress (float or None): None while alive. While dying, a
                number from 0 to 1 that opens the mouth wider and wider until
                the Muncher disappears.

        Returns:
            None
        """
        if death_progress is not None:
            # Open the mouth from 0 to almost 180 degrees: the Muncher "folds away".
            mouth = 5 + death_progress * 174
            facing = UP
        else:
            # abs(sin(...)) goes 0 -> 1 -> 0 -> 1 smoothly, which opens and
            # closes the mouth like chewing.
            mouth = MOUTH_MAX_ANGLE * abs(math.sin(self.anim_frame * MOUTH_SPEED))
            facing = self.facing
        # Convert maze pixels into screen pixels by adding the HUD height.
        draw_muncher_shape(surface, self.x, self.y + HUD_TOP_HEIGHT,
                           PLAYER_RADIUS, facing, mouth)


# =============================================================================
#  6. THE GHOSTS
# =============================================================================

class Ghost(Character):
    """One enemy ghost. Four of these are created, each with a personality.

    HOW A GHOST CHOOSES ITS DIRECTION
        Ghosts don't plan a whole path. Instead, at every tile centre they:
          1. List the directions they could take: not into a wall, and NOT
             backwards (ghosts never turn around by themselves).
          2. Look at the tile they would step onto for each direction.
          3. Pick the one whose tile is closest (in a straight line) to their
             TARGET tile. Ties are broken in the order UP, LEFT, DOWN, RIGHT.

        This simple "greedy" rule looks surprisingly clever. The only thing
        that makes the ghosts different is HOW THEY CHOOSE THEIR TARGET:

          Scatter mode: target = the ghost's own corner (outside the maze).
          Chase mode:
            Blaze (CHASER)   target = the Muncher's tile.
            Shade (AMBUSHER) target = 4 tiles in front of the Muncher, so it
                             tries to get ahead of you and cut you off.
            Echo  (FLANKER)  take the point 2 tiles in front of the Muncher,
                             draw an arrow from Blaze to that point, then
                             double the arrow. Echo ends up on the opposite
                             side of you from Blaze, so the two trap you.
            Dusty (SHY)      if more than 8 tiles away: target = the Muncher.
                             If closer: target = its scatter corner (runs away).
          Frightened mode: no target - pick a random allowed direction.
          Eaten (eyes):    target = the tile just outside the ghost-house door.
    """

    def __init__(self, maze, name, color, personality, scatter_target,
                 release_delay, start_tile, starts_in_house):
        """Create a ghost.

        Parameters:
            maze (Maze): the maze to walk in.
            name (str): the ghost's name (shown on the start screen).
            color (tuple): its body colour (R, G, B).
            personality (str): CHASER, AMBUSHER, FLANKER or SHY.
            scatter_target (tuple): the (col, row) corner it heads to in scatter mode.
            release_delay (int): frames to wait in the house before leaving.
            start_tile (tuple): where the ghost starts.
            starts_in_house (bool): True if it starts inside the ghost house.

        Returns:
            None
        """
        self.name = name
        self.color = color
        self.personality = personality
        self.scatter_target = scatter_target
        self.release_delay = release_delay
        self.starts_in_house = starts_in_house
        self.state = IN_HOUSE
        self.frightened = False
        self.release_timer = 0
        self.target = scatter_target
        self.anim_frame = 0
        self.bob = 0.0       # small up/down wobble while waiting in the house
        super().__init__(maze, start_tile)

    def reset(self):
        """Put the ghost back at its start (after a lost life or new level).

        Returns:
            None
        """
        super().reset()
        self.frightened = False
        self.release_timer = self.release_delay
        self.target = self.scatter_target
        self.bob = 0.0
        if self.starts_in_house:
            self.state = IN_HOUSE
        else:
            self.state = ACTIVE
            self.direction = LEFT

    # ---- Reactions to game events ----------------------------------------------

    def start_fright(self):
        """Turn blue because the Muncher ate a power pellet.

        Returns:
            None
        """
        # Eyes that are already flying home are not affected.
        if self.state in (ACTIVE, IN_HOUSE, LEAVING):
            self.frightened = True
            if self.state == ACTIVE:
                # Turning around is the player's signal that ghosts are now scared.
                self.direction = opposite(self.direction)

    def reverse(self):
        """Turn around (happens when the game switches between scatter and chase).

        Returns:
            None
        """
        if self.state == ACTIVE and not self.frightened:
            self.direction = opposite(self.direction)

    def get_eaten(self):
        """Become a pair of eyes that flies back to the ghost house.

        Returns:
            None
        """
        self.state = EATEN
        self.frightened = False

    # ---- Choosing a target --------------------------------------------------------

    def choose_target(self, game):
        """Work out which tile this ghost is trying to reach right now.

        Parameters:
            game (Game): gives access to the Muncher, the other ghosts and
                         the current mode (scatter or chase).

        Returns:
            tuple: (col, row) target tile. It may be outside the maze -
            that's fine, it only needs to be a point to measure distance to.
        """
        if self.state == EATEN:
            return self.maze.ghost_exit_tile          # fly home
        if game.ghost_mode() == "scatter":
            return self.scatter_target                # go to own corner

        player = game.player
        player_col, player_row = player.tile()
        face_x, face_y = player.facing                # where the Muncher is looking

        if self.personality == CHASER:
            # Straight at the Muncher.
            return (player_col, player_row)

        if self.personality == AMBUSHER:
            # A few tiles ahead of the Muncher, to cut it off.
            return (player_col + face_x * AMBUSH_TILES_AHEAD,
                    player_row + face_y * AMBUSH_TILES_AHEAD)

        if self.personality == FLANKER:
            # Pivot point a little in front of the Muncher...
            pivot_col = player_col + face_x * FLANK_TILES_AHEAD
            pivot_row = player_row + face_y * FLANK_TILES_AHEAD
            # ...then go as far past the pivot as Blaze is before it.
            blaze_col, blaze_row = game.ghosts[0].tile()
            return (pivot_col + (pivot_col - blaze_col),
                    pivot_row + (pivot_row - blaze_row))

        # SHY: measure the straight-line distance to the Muncher (Pythagoras).
        my_col, my_row = self.tile()
        distance = math.hypot(player_col - my_col, player_row - my_row)
        if distance > SHY_DISTANCE:
            return (player_col, player_row)           # far away: chase
        return self.scatter_target                    # too close: retreat

    def on_tile_center(self):
        """Pick a direction at a tile centre (see the class docstring).

        Returns:
            None
        """
        col, row = self.tile()

        # Eyes that reached the door start walking down into the house.
        if self.state == EATEN and (col, row) == self.maze.ghost_exit_tile:
            self.state = ENTERING
            self.direction = STOP
            return

        # Step 1: collect allowed directions (no walls, no turning back).
        options = []
        for direction in GHOST_DIRECTION_ORDER:
            if direction == opposite(self.direction):
                continue
            if self.maze.is_wall(col + direction[0], row + direction[1]):
                continue
            options.append(direction)
        # In a dead end the only way out is back, so allow it then.
        if not options:
            options = [opposite(self.direction)]

        # Frightened ghosts wander randomly.
        if self.frightened:
            self.direction = random.choice(options)
            return

        # Steps 2 + 3: pick the direction whose next tile is closest to the target.
        def distance_to_target(direction):
            next_col = col + direction[0]
            next_row = row + direction[1]
            # Squared distance: no need for a square root just to compare sizes.
            return (next_col - self.target[0]) ** 2 + (next_row - self.target[1]) ** 2

        # min() returns the FIRST best option, so the order of
        # GHOST_DIRECTION_ORDER (up, left, down, right) breaks ties.
        self.direction = min(options, key=distance_to_target)

    # ---- Moving -----------------------------------------------------------------

    def current_speed(self, game):
        """Return how many pixels this ghost moves this frame.

        Parameters:
            game (Game): used for the level's speed multiplier.

        Returns:
            float: speed in pixels per frame.
        """
        if self.state == EATEN:
            return GHOST_EYES_SPEED
        multiplier = game.speed_multiplier()
        col, row = self.tile()
        if self.maze.is_tunnel(col, row):
            return GHOST_TUNNEL_SPEED * multiplier
        if self.frightened:
            return GHOST_FRIGHTENED_SPEED * multiplier
        return GHOST_SPEED * multiplier

    def move_towards(self, target_x, target_y, speed):
        """Walk straight to a pixel position, first sideways, then up/down.

        Used only inside the ghost house, where normal maze rules don't apply
        (ghosts walk through the door this way).

        Parameters:
            target_x, target_y (float): where to go, in maze pixels.
            speed (float): pixels per frame.

        Returns:
            bool: True once the ghost has arrived.
        """
        if abs(self.x - target_x) > 0.01:
            step = min(speed, abs(target_x - self.x))
            self.direction = RIGHT if target_x > self.x else LEFT
            self.x += step if target_x > self.x else -step
            return False
        if abs(self.y - target_y) > 0.01:
            step = min(speed, abs(target_y - self.y))
            self.direction = DOWN if target_y > self.y else UP
            self.y += step if target_y > self.y else -step
            return False
        self.x, self.y = target_x, target_y   # remove any tiny rounding error
        return True

    def update(self, game):
        """Update the ghost for one frame, depending on its state.

        Parameters:
            game (Game): the running game (for targets and speeds).

        Returns:
            None
        """
        self.anim_frame += 1
        exit_x, exit_y = self.maze.tile_center(*self.maze.ghost_exit_tile)
        house_x, house_y = self.maze.tile_center(*self.maze.ghost_house_tile)

        if self.state == IN_HOUSE:
            # Bob gently up and down while waiting for our turn to leave.
            self.bob = math.sin(self.anim_frame * 0.15) * 3
            self.release_timer -= 1
            if self.release_timer <= 0:
                self.state = LEAVING

        elif self.state == LEAVING:
            self.bob = 0
            # Walk to the middle of the house, then up through the door.
            if abs(self.x - house_x) > 0.01:
                self.move_towards(house_x, self.y, GHOST_HOUSE_SPEED)
            elif self.move_towards(exit_x, exit_y, GHOST_HOUSE_SPEED):
                self.state = ACTIVE        # we're out! join the hunt
                self.direction = LEFT

        elif self.state == ENTERING:
            # Eyes walk down through the door into the house...
            if self.move_towards(house_x, house_y, GHOST_HOUSE_SPEED * 2):
                self.state = LEAVING       # ...and the ghost comes straight back out

        else:
            # ACTIVE or EATEN: normal maze movement using the target system.
            self.target = self.choose_target(game)
            self.move(self.current_speed(game))

    # ---- Drawing -------------------------------------------------------------------

    def draw(self, surface, flashing):
        """Draw the ghost at its current position.

        Parameters:
            surface (pygame.Surface): where to draw.
            flashing (bool): True during the "fright is ending" white flash.

        Returns:
            None
        """
        # Convert maze pixels to screen pixels (the maze sits under the HUD).
        self.draw_at(surface, self.x, self.y + HUD_TOP_HEIGHT + self.bob, flashing)

    def draw_at(self, surface, sx, sy, flashing=False):
        """Draw the ghost shape at any screen position (also used on the title screen).

        The body is a circle (the round head) on top of a rectangle, with
        three small triangles at the bottom for the wavy "skirt".

        Parameters:
            surface (pygame.Surface): where to draw.
            sx, sy (float): centre of the ghost on screen.
            flashing (bool): True to draw a frightened ghost in its flash colour.

        Returns:
            None
        """
        r = GHOST_RADIUS
        look_x, look_y = self.direction if self.direction != STOP else LEFT

        if self.state not in (EATEN, ENTERING):
            if self.frightened:
                color = FRIGHTENED_FLASH_COLOR if flashing else FRIGHTENED_COLOR
            else:
                color = self.color
            head_y = sy - r * 0.15
            pygame.draw.circle(surface, color, (sx, head_y), r)               # head
            pygame.draw.rect(surface, color, (sx - r, head_y, 2 * r, r * 0.9))  # body
            # The skirt: 3 triangles. Their tips shift left/right every
            # 8 frames, which makes the ghost look like it's floating.
            bottom = head_y + r * 0.9
            width = 2 * r / 3
            wiggle = width * 0.25 if (self.anim_frame // 8) % 2 else -width * 0.25
            for i in range(3):
                left = sx - r + i * width
                pygame.draw.polygon(surface, color, [
                    (left, bottom - 1),
                    (left + width / 2 + wiggle, bottom + r * 0.35),
                    (left + width, bottom - 1),
                ])

            if self.frightened:
                # Scared face: two small eyes and a zig-zag mouth.
                face = FRIGHTENED_FACE_COLOR if not flashing else (200, 40, 40)
                pygame.draw.circle(surface, face, (sx - r * 0.35, sy - r * 0.3), r * 0.14)
                pygame.draw.circle(surface, face, (sx + r * 0.35, sy - r * 0.3), r * 0.14)
                zigzag = [(sx - r * 0.6 + i * r * 0.24, sy + r * 0.25 + (r * 0.12 if i % 2 else -r * 0.06))
                          for i in range(6)]
                pygame.draw.lines(surface, face, False, zigzag, 2)
                return

        # Normal eyes (also all that is left of an eaten ghost):
        # white eyeballs, with pupils shifted towards the movement direction.
        for side in (-1, 1):
            eye_x = sx + side * r * 0.38
            eye_y = sy - r * 0.25
            pygame.draw.circle(surface, EYE_WHITE_COLOR, (eye_x, eye_y), r * 0.28)
            pygame.draw.circle(surface, PUPIL_COLOR,
                               (eye_x + look_x * r * 0.13, eye_y + look_y * r * 0.13),
                               r * 0.14)


# =============================================================================
#  7. THE GAME  (ties everything together and runs the game loop)
# =============================================================================

class Game:
    """Owns the window, the maze, the Muncher and the ghosts, and runs the loop.

    The game is always in one "state" (START_SCREEN, READY, PLAYING, DYING,
    LEVEL_COMPLETE, GAME_OVER, ...). The state decides what update() does and
    what draw() shows. Switching states is how we move between screens.
    """

    def __init__(self):
        """Start Pygame, open the window and create all game objects.

        Returns:
            None
        """
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Maze Muncher")
        self.clock = pygame.time.Clock()   # keeps the game at a steady 60 FPS

        # Font(None, size) uses Pygame's built-in font, so no font file is needed.
        self.font_big = pygame.font.Font(None, 64)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)

        self.maze = Maze(MAZE_LAYOUT)
        self.player = Muncher(self.maze)
        self.ghosts = self.create_ghosts()

        self.high_score = 0      # kept while the program is running
        self.score = 0
        self.lives = STARTING_LIVES
        self.level = 1

        self.state = START_SCREEN
        self.state_timer = 0     # counts down frames for timed states
        self.paused = False
        self.frame_count = 0     # total frames drawn (used for blinking)

        self.mode_index = 0      # position in MODE_SCHEDULE
        self.mode_timer = 0      # frames spent in the current mode
        self.fright_timer = 0    # frames of frightened mode left
        self.ghosts_eaten_in_fright = 0
        self.popups = []         # floating score texts like "400"

    def create_ghosts(self):
        """Create the four ghosts from GHOST_SETTINGS.

        The first ghost (Blaze) starts just outside the door; the other three
        start side by side inside the ghost house.

        Returns:
            list of Ghost: the four ghosts, Blaze first.
        """
        house_col, house_row = self.maze.ghost_house_tile
        start_tiles = [
            self.maze.ghost_exit_tile,        # Blaze: outside the door
            (house_col, house_row),           # Shade: middle of the house
            (house_col - 1, house_row),       # Echo: left side of the house
            (house_col + 1, house_row),       # Dusty: right side of the house
        ]
        ghosts = []
        for i, (name, color, personality, corner, delay) in enumerate(GHOST_SETTINGS):
            ghosts.append(Ghost(self.maze, name, color, personality, corner,
                                delay, start_tiles[i], starts_in_house=(i != 0)))
        return ghosts

    # ---- Starting, resetting and helpers ------------------------------------------

    def new_game(self):
        """Start a brand new game: score 0, full lives, level 1, all dots back.

        Returns:
            None
        """
        self.score = 0
        self.lives = STARTING_LIVES
        self.level = 1
        self.maze.reset()
        self.reset_positions()

    def reset_positions(self):
        """Put everyone back at their start and show "READY!".

        Used at the start of a game, after losing a life, and on a new level.
        The dots are NOT reset here (you keep your progress after dying).

        Returns:
            None
        """
        self.player.reset()
        for ghost in self.ghosts:
            ghost.reset()
        self.mode_index = 0
        self.mode_timer = 0
        self.fright_timer = 0
        self.ghosts_eaten_in_fright = 0
        self.popups = []
        self.state = READY
        self.state_timer = READY_TIME

    def speed_multiplier(self):
        """How much faster everything moves on the current level.

        Returns:
            float: 1.0 on level 1, a bit more on each later level (capped).
        """
        return min(1 + (self.level - 1) * LEVEL_SPEED_INCREASE, MAX_SPEED_MULTIPLIER)

    def fright_duration(self):
        """How long ghosts stay frightened on the current level.

        Returns:
            int: number of frames (shorter on higher levels).
        """
        return max(FRIGHTENED_TIME - (self.level - 1) * FRIGHTENED_TIME_DECREASE,
                   FRIGHTENED_TIME_MIN)

    def ghost_mode(self):
        """The current scatter/chase mode from the schedule.

        Returns:
            str: "scatter" or "chase".
        """
        return MODE_SCHEDULE[self.mode_index][0]

    def add_score(self, points):
        """Add points and update the high score if it was beaten.

        Parameters:
            points (int): points to add.

        Returns:
            None
        """
        self.score += points
        self.high_score = max(self.high_score, self.score)

    # ---- The game loop ----------------------------------------------------------------

    def run(self):
        """THE GAME LOOP. Runs until the window is closed.

        Every pass through this loop is one frame:
            1. INPUT  - handle_events() reads keys and the close button.
            2. UPDATE - update() moves things and applies the game rules.
            3. DRAW   - draw() paints the whole picture again from scratch.
        Then clock.tick(FPS) waits just long enough so that the loop runs
        60 times per second - no faster on a fast computer.

        Returns:
            None
        """
        running = True
        while running:
            running = self.handle_events()   # 1. INPUT
            self.update()                    # 2. UPDATE
            self.draw()                      # 3. DRAW
            self.clock.tick(FPS)             # wait to keep a steady 60 FPS
        pygame.quit()

    def handle_events(self):
        """Read all keyboard and window events since the last frame.

        Returns:
            bool: False if the player wants to quit, True to keep running.
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:          # the window's X button
                return False
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_ESCAPE:
                return False

            start_keys = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER)
            if self.state in (START_SCREEN, GAME_OVER) and event.key in start_keys:
                self.new_game()
            elif event.key == pygame.K_p and self.state not in (START_SCREEN, GAME_OVER):
                self.paused = not self.paused
            elif event.key in KEY_TO_DIRECTION and self.state in (READY, PLAYING):
                # We only REMEMBER the wish here. The Muncher turns when it can
                # (see Muncher.on_tile_center) - this is the turn buffer.
                self.player.set_next_direction(KEY_TO_DIRECTION[event.key])
        return True

    # ---- UPDATE --------------------------------------------------------------------------

    def update(self):
        """Advance the game by one frame, depending on the current state.

        Returns:
            None
        """
        self.frame_count += 1
        if self.paused:
            return

        # Floating score texts fade out after a while, whatever the state.
        for popup in self.popups:
            popup["timer"] -= 1
        self.popups = [p for p in self.popups if p["timer"] > 0]

        if self.state == READY:
            self.state_timer -= 1
            if self.state_timer <= 0:
                self.state = PLAYING

        elif self.state == PLAYING:
            self.update_playing()

        elif self.state == GHOST_EATEN_PAUSE:
            # A short freeze so the player can see the points they earned.
            self.state_timer -= 1
            if self.state_timer <= 0:
                self.state = PLAYING

        elif self.state == DYING:
            self.state_timer -= 1
            if self.state_timer <= 0:
                self.lives -= 1
                if self.lives <= 0:
                    self.state = GAME_OVER
                else:
                    self.reset_positions()   # keep the dots, try again

        elif self.state == LEVEL_COMPLETE:
            self.state_timer -= 1
            if self.state_timer <= 0:
                self.level += 1              # faster next time (speed_multiplier)
                self.maze.reset()            # all dots come back
                self.reset_positions()

    def update_playing(self):
        """One frame of actual gameplay: move, eat, update ghosts, check hits.

        Returns:
            None
        """
        self.player.update(PLAYER_SPEED * self.speed_multiplier())
        self.check_eating()
        if self.state != PLAYING:            # the last dot was just eaten
            return

        self.update_ghost_mode()
        for ghost in self.ghosts:
            ghost.update(self)
        self.check_ghost_collisions()

    def check_eating(self):
        """Eat whatever is on the Muncher's tile and react to it.

        Returns:
            None
        """
        col, row = self.player.tile()
        eaten = self.maze.eat(col, row)
        if eaten == DOT:
            self.add_score(DOT_POINTS)
        elif eaten == POWER_PELLET:
            self.add_score(POWER_PELLET_POINTS)
            self.start_fright()

        if self.maze.dots_left == 0:
            self.state = LEVEL_COMPLETE
            self.state_timer = LEVEL_COMPLETE_TIME

    def start_fright(self):
        """Make all ghosts frightened (called after eating a power pellet).

        Returns:
            None
        """
        self.fright_timer = self.fright_duration()
        self.ghosts_eaten_in_fright = 0      # the 200/400/800/1600 chain restarts
        for ghost in self.ghosts:
            ghost.start_fright()

    def update_ghost_mode(self):
        """Count down frightened mode, or step through the scatter/chase schedule.

        Returns:
            None
        """
        if self.fright_timer > 0:
            # While ghosts are frightened, the scatter/chase clock is paused.
            self.fright_timer -= 1
            if self.fright_timer == 0:
                for ghost in self.ghosts:
                    ghost.frightened = False
            return

        duration = MODE_SCHEDULE[self.mode_index][1]
        if duration is None:                 # the last mode lasts forever
            return
        self.mode_timer += 1
        if self.mode_timer >= duration:
            self.mode_index += 1
            self.mode_timer = 0
            # Ghosts turn around whenever the mode changes - a hint to the player.
            for ghost in self.ghosts:
                ghost.reverse()

    def check_ghost_collisions(self):
        """Check if the Muncher touches a ghost, and handle the result.

        MUNCHER-GHOST COLLISION DETECTION
            We measure the straight-line distance between the centre of the
            Muncher and the centre of each ghost with math.hypot (Pythagoras:
            sqrt(dx*dx + dy*dy)). If it is smaller than COLLISION_DISTANCE,
            they are touching. Using the distance between centres (instead of
            "same tile") means they must really overlap on screen, which looks
            fair to the player.

        Returns:
            None
        """
        for ghost in self.ghosts:
            if ghost.state != ACTIVE:        # ghosts in the house or eyes are harmless
                continue
            distance = math.hypot(self.player.x - ghost.x, self.player.y - ghost.y)
            if distance >= COLLISION_DISTANCE:
                continue

            if ghost.frightened:
                # Eat the ghost: 200, 400, 800, 1600 for each one in a row.
                points = GHOST_POINTS[min(self.ghosts_eaten_in_fright, len(GHOST_POINTS) - 1)]
                self.ghosts_eaten_in_fright += 1
                self.add_score(points)
                ghost.get_eaten()
                self.popups.append({"text": str(points), "x": ghost.x,
                                    "y": ghost.y, "timer": POPUP_TIME})
                self.state = GHOST_EATEN_PAUSE
                self.state_timer = GHOST_EAT_PAUSE
                return
            # A normal ghost caught the Muncher.
            self.state = DYING
            self.state_timer = DEATH_TIME
            return

    # ---- DRAW --------------------------------------------------------------------------

    def draw_text(self, text, font, color, center, background=False):
        """Draw a line of text centred on a point.

        Parameters:
            text (str): what to write.
            font (pygame.font.Font): which font/size to use.
            color (tuple): text colour.
            center (tuple): (x, y) screen position of the text's centre.
            background (bool): True puts a black box behind the text so it
                stays readable on top of the maze.

        Returns:
            None
        """
        image = font.render(text, True, color)   # True = smooth edges
        rect = image.get_rect(center=center)
        if background:
            # inflate() makes a copy of the rectangle that is a bit bigger.
            pygame.draw.rect(self.screen, BLACK, rect.inflate(16, 8))
        self.screen.blit(image, rect)            # "blit" = copy onto the screen

    def draw(self):
        """Draw the whole screen for this frame, then show it.

        Returns:
            None
        """
        self.screen.fill(BLACK)   # wipe last frame's picture

        if self.state == START_SCREEN:
            self.draw_start_screen()
        else:
            self.draw_playfield()
            self.draw_hud()
            self.draw_messages()

        # Everything was drawn on a hidden buffer; flip() shows it all at once,
        # which prevents flickering.
        pygame.display.flip()

    def draw_playfield(self):
        """Draw the maze, the ghosts, the Muncher and score popups.

        Returns:
            None
        """
        # Power pellets blink while playing (visible 20 frames, hidden 20 frames).
        pellets_visible = self.state != PLAYING or (self.frame_count // 20) % 2 == 0
        # On level complete, flip the wall colour every 12 frames.
        flash = self.state == LEVEL_COMPLETE and (self.state_timer // 12) % 2 == 0
        self.maze.draw(self.screen, pellets_visible, flash)

        # Ghosts disappear during the death animation and the level-clear flash.
        if self.state not in (DYING, LEVEL_COMPLETE):
            # In the last seconds of fright, ghosts flash every 10 frames.
            flashing = (0 < self.fright_timer < FRIGHTENED_FLASH_TIME and
                        (self.fright_timer // 10) % 2 == 0)
            for ghost in self.ghosts:
                ghost.draw(self.screen, flashing)

        if self.state == DYING:
            progress = 1 - self.state_timer / DEATH_TIME   # goes from 0 to 1
            self.player.draw(self.screen, death_progress=progress)
        else:
            self.player.draw(self.screen)

        for popup in self.popups:
            self.draw_text(popup["text"], self.font_small, POPUP_COLOR,
                           (popup["x"], popup["y"] + HUD_TOP_HEIGHT))

    def draw_hud(self):
        """Draw the score, high score, lives and level (the "heads-up display").

        Returns:
            None
        """
        # Top bar: score on the left, high score in the middle.
        self.draw_text("SCORE", self.font_small, TEXT_COLOR, (70, 16))
        self.draw_text(str(self.score), self.font_medium, TEXT_COLOR, (70, 40))
        self.draw_text("HIGH SCORE", self.font_small, TEXT_COLOR, (SCREEN_WIDTH // 2, 16))
        self.draw_text(str(self.high_score), self.font_medium, TEXT_COLOR,
                       (SCREEN_WIDTH // 2, 40))

        # Bottom bar: one small Muncher icon per life, and the level number.
        bar_y = HUD_TOP_HEIGHT + self.maze.height + HUD_BOTTOM_HEIGHT // 2
        for i in range(self.lives):
            draw_muncher_shape(self.screen, 24 + i * 30, bar_y, TILE_SIZE * 0.38,
                               RIGHT, MOUTH_MAX_ANGLE * 0.7)
        self.draw_text(f"LEVEL {self.level}", self.font_small, TEXT_COLOR,
                       (SCREEN_WIDTH - 60, bar_y))

    def draw_messages(self):
        """Draw "READY!", "GAME OVER" or "PAUSED" over the maze when needed.

        Returns:
            None
        """
        # Text goes on row 11, the open corridor just below the ghost house.
        _, message_y = self.maze.tile_center(0, self.maze.ghost_house_tile[1] + 2)
        message_y += HUD_TOP_HEIGHT

        if self.state == READY:
            self.draw_text("READY!", self.font_medium, READY_COLOR,
                           (SCREEN_WIDTH // 2, message_y), background=True)
        elif self.state == GAME_OVER:
            self.draw_text("GAME OVER", self.font_medium, GAME_OVER_COLOR,
                           (SCREEN_WIDTH // 2, message_y), background=True)
            # Blink the hint: shown for 30 frames, hidden for 30 frames.
            if (self.frame_count // 30) % 2 == 0:
                self.draw_text("Press ENTER to play again", self.font_small,
                               TEXT_COLOR, (SCREEN_WIDTH // 2, message_y + 56),
                               background=True)
        if self.paused:
            self.draw_text("PAUSED", self.font_medium, READY_COLOR,
                           (SCREEN_WIDTH // 2, message_y), background=True)

    def draw_start_screen(self):
        """Draw the title screen: name, the ghost line-up, controls.

        Returns:
            None
        """
        center_x = SCREEN_WIDTH // 2
        self.draw_text("MAZE MUNCHER", self.font_big, TITLE_COLOR, (center_x, 90))

        # A chomping Muncher under the title.
        mouth = MOUTH_MAX_ANGLE * abs(math.sin(self.frame_count * MOUTH_SPEED))
        draw_muncher_shape(self.screen, center_x, 160, TILE_SIZE * 0.8, RIGHT, mouth)

        # Show each ghost with its name and a description of its behaviour.
        descriptions = {
            CHASER: "chases you directly",
            AMBUSHER: "tries to cut you off",
            FLANKER: "traps you with Blaze",
            SHY: "gets shy up close",
        }
        for i, ghost in enumerate(self.ghosts):
            y = 240 + i * 52
            ghost.draw_at(self.screen, 120, y)
            self.draw_text(ghost.name, self.font_medium, ghost.color, (220, y))
            self.draw_text(descriptions[ghost.personality], self.font_small,
                           TEXT_COLOR, (390, y))

        self.draw_text(".  10 pts      o  50 pts      ghost  200-1600",
                       self.font_small, DOT_COLOR, (center_x, 470))
        self.draw_text("Arrow keys: move    P: pause    Esc: quit",
                       self.font_small, TEXT_COLOR, (center_x, 510))
        if (self.frame_count // 30) % 2 == 0:
            self.draw_text("Press ENTER to start", self.font_medium, READY_COLOR,
                           (center_x, 580))
        if self.high_score > 0:
            self.draw_text(f"High score: {self.high_score}", self.font_small,
                           TEXT_COLOR, (center_x, 630))


# =============================================================================
#  8. START THE PROGRAM
# =============================================================================

def main():
    """Create the game and run it until the player quits.

    Returns:
        None
    """
    game = Game()
    game.run()
    sys.exit()


# This line means: only start the game when this file is run directly
# (python pacman.py), not when another file imports it.
if __name__ == "__main__":
    main()
