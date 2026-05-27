import time, math, sys
from OpenGL.GL   import *
from OpenGL.GLU  import *
from OpenGL.GLUT import *

TILE       = 40
COLS       = 15
ROWS       = 13
WIN_W      = COLS * TILE
WIN_H      = ROWS * TILE
MOVE_DELAY = 0.15
BOMB_FUSE  = 3.0
EXPL_DUR   = 0.35
EXPL_RANGE = 1
EMPTY, WALL, SOFT = 0, 1, 2

MAP = [
    "WWWWWWWWWWWWWWW",
    "W....S.S.S..SSW",
    "W.W.W.W.W.W.W.W",
    "WSSS.SSS.SSS..W",
    "W.W.W.W.W.W.WSW",
    "W.S.SSS.SSS.S.W",
    "WSW.W.W.W.W.W.W",
    "WSSS.SSS.SSS.SW",
    "W.W.W.W.W.W.W.W",
    "W.SSSSS.SSSS.SW",
    "W.WSW.W.W.W.W.W",
    "WS..SS.S.S...EW",
    "WWWWWWWWWWWWWWW",
]
EXIT_POS = (13, 11)

def parse_map():
    t = {'W': WALL, 'S': SOFT}
    return [[t.get(c, EMPTY) for c in row] for row in MAP]

def new_game():
    return {
        "grid": parse_map(),
        "px": 1, "py": 1,
        "alive": True, "won": False,
        "move_t": 0.0,
        "bombs": [],      
        "explosions": [],  
        "up":False,"down":False,"left":False,"right":False,
        "keys": set(),
    }

G = new_game()

def blocked(c, r):
    if c < 0 or c >= COLS or r < 0 or r >= ROWS:
        return True
    return G["grid"][r][c] != EMPTY

def bomb_here(c, r):
    return any(b["gx"]==c and b["gy"]==r for b in G["bombs"])

def blast_cells(gx, gy):
    cells = [(gx, gy)]
    for dc, dr in [(1,0),(-1,0),(0,1),(0,-1)]:
        for s in range(1, EXPL_RANGE+1):
            c, r = gx+dc*s, gy+dr*s
            if c<0 or c>=COLS or r<0 or r>=ROWS: break
            t = G["grid"][r][c]
            if t == WALL: break
            cells.append((c, r))
            if t == SOFT: break
    return cells

def update():
    if not G["alive"] or G["won"]:
        return
    now = time.time()

    if now - G["move_t"] >= MOVE_DELAY:
        dx = -1 if (G["left"]  or ord('a') in G["keys"]) else \
              1 if (G["right"] or ord('d') in G["keys"]) else 0
        dy = -1 if (G["up"]    or ord('w') in G["keys"]) else \
              1 if (G["down"]  or ord('s') in G["keys"]) else 0
        if dx: dy = 0
        nx, ny = G["px"]+dx, G["py"]+dy
        if (dx or dy) and not blocked(nx, ny) and not bomb_here(nx, ny):
            G["px"], G["py"] = nx, ny
            G["move_t"] = now

    next_bombs = []
    for b in G["bombs"]:
        if now - b["t"] >= BOMB_FUSE:
            cells = blast_cells(b["gx"], b["gy"])
            G["explosions"].append({"cells": cells, "t": now})
            for c, r in cells:
                if G["grid"][r][c] == SOFT:
                    G["grid"][r][c] = EMPTY
        else:
            next_bombs.append(b)
    G["bombs"] = next_bombs

    G["explosions"] = [e for e in G["explosions"]
                       if now - e["t"] < EXPL_DUR]

    for e in G["explosions"]:
        if (G["px"], G["py"]) in e["cells"]:
            G["alive"] = False;
            return

    if (G["px"], G["py"]) == EXIT_POS:
        G["won"] = True

def quad(x, y, w, h, r, g, b, a=1.0):
    glColor4f(r, g, b, a)
    glBegin(GL_QUADS)
    glVertex2f(x,   y);  
    glVertex2f(x+w, y)
    glVertex2f(x+w, y+h);
    glVertex2f(x,   y+h)
    glEnd()

def circle(cx, cy, rad, r, g, b, a=1.0, n=16):
    glColor4f(r, g, b, a)
    glBegin(GL_TRIANGLE_FAN)
    glVertex2f(cx, cy)
    for i in range(n+1):
        a2 = 2*math.pi*i/n
        glVertex2f(cx+math.cos(a2)*rad, cy+math.sin(a2)*rad)
    glEnd()

def T(c, r):
    return c*TILE, r*TILE

def draw_text(text, x, y):
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

def render():
    glClear(GL_COLOR_BUFFER_BIT)
    glLoadIdentity()
    now = time.time()

    for r in range(ROWS):
        for c in range(COLS):
            x, y = T(c, r)
            t = G["grid"][r][c]

            if (c, r) == EXIT_POS:
                quad(x, y, TILE, TILE, 0.0, 0.80, 0.20)
                continue

            if t == WALL:
                quad(x, y, TILE, TILE, 0.28, 0.28, 0.32)
                quad(x+1, y+1, TILE-2, 2,  0.48, 0.48, 0.53)
                quad(x+1, y+1, 2, TILE-2,  0.48, 0.48, 0.53)
            elif t == SOFT:
                quad(x, y, TILE, TILE, 0.78, 0.50, 0.13)
                quad(x+3, y+3, TILE-6, TILE-6, 0.92, 0.67, 0.26)
                m = TILE//2
                quad(x+3, y+m-1, TILE-6, 2, 0.58, 0.33, 0.07)
                quad(x+m-1, y+3, 2, TILE-6, 0.58, 0.33, 0.07)
            else:
                shade = 0.34 if (c+r)%2==0 else 0.37
                quad(x, y, TILE, TILE, 0.20, shade, 0.18)


    for e in G["explosions"]:
        a = 1.0 - (now - e["t"]) / EXPL_DUR
        for c, r in e["cells"]:
            x, y = T(c, r)
            quad(x+2,  y+2,  TILE-4,  TILE-4,  1.0, 0.45, 0.0, a)
            quad(x+10, y+10, TILE-20, TILE-20, 1.0, 0.95, 0.4, a)

    for b in G["bombs"]:
        x, y   = T(b["gx"], b["gy"])
        ratio  = (now - b["t"]) / BOMB_FUSE
        cx, cy = x+TILE//2, y+TILE//2
        circle(cx, cy, 12, 0.10, 0.10, 0.10)
        circle(cx-3, cy-3, 4, 0.40, 0.40, 0.42)
        if int(now * (3 + ratio*8)) % 2 == 0:
            circle(cx+7, cy-13, 4, 1.0, 0.85, 0.0)

    if G["alive"]:
        x, y = T(G["px"], G["py"])
        cx   = x+TILE//2
        quad(x+9, y+16, TILE-18, TILE-20, 0.20, 0.50, 0.95)
        circle(cx, y+12, 10, 0.95, 0.78, 0.55)
        circle(cx-4, y+10, 2, 0.1, 0.1, 0.1)
        circle(cx+4, y+10, 2, 0.1, 0.1, 0.1)

    if not G["alive"]:
        quad(0, 0, WIN_W, WIN_H, 0.7, 0.0, 0.0, 0.60)
        glColor3f(1.0, 1.0, 1.0)
        draw_text("YOU LOSE!", WIN_W//2 - 60, WIN_H//2 - 10)
        draw_text("Press R to Restart", WIN_W//2 - 80, WIN_H//2 + 20)

    if G["won"]:
        quad(0, 0, WIN_W, WIN_H, 0.0, 0.7, 0.0, 0.60)
        glColor3f(1.0, 1.0, 1.0)
        draw_text("YOU WIN!", WIN_W//2 - 55, WIN_H//2 - 10)
        draw_text("Press R to Restart", WIN_W//2 - 80, WIN_H//2 + 20)

    glutSwapBuffers()


def key_down(key, x, y):
    G["keys"].add(ord(key) if isinstance(key, bytes) else key)
    if key == b' ' and G["alive"] and not G["won"]:
        if not bomb_here(G["px"], G["py"]) and len(G["bombs"]) < 3:
            G["bombs"].append({"gx":G["px"],"gy":G["py"],"t":time.time()})
    if key in (b'r', b'R') and (not G["alive"] or G["won"]):
        G.update(new_game())
    if key == b'\x1b':
        sys.exit(0)

def key_up(key, x, y):
    G["keys"].discard(ord(key) if isinstance(key, bytes) else key)

def spec_down(key, x, y):
    if key==GLUT_KEY_UP:    G["up"]=True
    if key==GLUT_KEY_DOWN:  G["down"]=True
    if key==GLUT_KEY_LEFT:  G["left"]=True
    if key==GLUT_KEY_RIGHT: G["right"]=True

def spec_up(key, x, y):
    if key==GLUT_KEY_UP:    G["up"]=False
    if key==GLUT_KEY_DOWN:  G["down"]=False
    if key==GLUT_KEY_LEFT:  G["left"]=False
    if key==GLUT_KEY_RIGHT: G["right"]=False

def tick(v):
    update();
    glutPostRedisplay();
    glutTimerFunc(16, tick, 0)

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB)
    glutInitWindowSize(WIN_W, WIN_H)
    glutCreateWindow(b"Bomberman | WASD/Arrows=Move  Space=Bomb  R=Restart  ESC=Quit")
    glClearColor(0.10, 0.10, 0.10, 1.0)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDisable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, WIN_H, 0)
    glMatrixMode(GL_MODELVIEW);  
    glLoadIdentity()
    glutDisplayFunc(render)
    glutKeyboardFunc(key_down);
    glutKeyboardUpFunc(key_up)
    glutSpecialFunc(spec_down);
    glutSpecialUpFunc(spec_up)
    glutTimerFunc(16, tick, 0)
    print("Reach the GREEN EXIT to win!")
    glutMainLoop()

if __name__ == "__main__":
    main()