import pygame, random, sys, math, os, json, array, webbrowser

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()
info = pygame.display.Info()
W, H = info.current_w, info.current_h
screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
clock = pygame.time.Clock()

SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snake_save.json")

def load_save():
    d = {
        "apples": 0, "owned": ["classic"], "skin": "classic",
        "custom_colors": [[45,170,65], [150,255,160], [15,70,30]],
        "sound_on": True, "volume": 0.7, "show_names": True,
        "sound_pack": "classic", "ads_on": True
    }
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            d.update(json.load(f))
    except Exception:
        pass
    return d

def save_game():
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(save, f, ensure_ascii=False)
    except Exception:
        pass

save = load_save()

# ---------- Звуки ----------
def make_sound(freq, dur, vol=0.5, wave_type="sine"):
    sr = 44100
    n = int(sr * dur)
    buf = array.array("h")
    for i in range(n):
        t = i / sr
        if wave_type == "sine":
            v = math.sin(2 * math.pi * freq * t)
        elif wave_type == "square":
            v = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
        elif wave_type == "tri":
            v = 2.0 * abs(2.0 * (freq * t - math.floor(freq * t + 0.5))) - 1.0
        else:
            v = 2.0 * (freq * t - math.floor(freq * t + 0.5))
        env = 1.0 - i / n
        buf.append(int(max(-1, min(1, v * env * vol)) * 32767))
    try:
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return None

SOUND_PACKS = {
    "classic": {"click":(600,0.06,0.5,"square"),"eat":(880,0.09,0.6,"sine"),
                "boost":(300,0.12,0.4,"saw"),"death":(140,0.45,0.7,"saw"),
                "buy":(520,0.14,0.6,"sine"),"kill":(420,0.18,0.6,"square")},
    "retro":   {"click":(700,0.05,0.6,"square"),"eat":(1200,0.07,0.7,"square"),
                "boost":(250,0.15,0.5,"square"),"death":(100,0.5,0.8,"square"),
                "buy":(900,0.12,0.7,"square"),"kill":(500,0.2,0.7,"square")},
    "soft":    {"click":(500,0.08,0.35,"sine"),"eat":(700,0.1,0.4,"tri"),
                "boost":(400,0.15,0.3,"sine"),"death":(200,0.5,0.5,"tri"),
                "buy":(600,0.15,0.4,"tri"),"kill":(350,0.2,0.4,"sine")},
}

def build_sounds(pack_name):
    pack = SOUND_PACKS.get(pack_name, SOUND_PACKS["classic"])
    return {k: make_sound(*v) for k, v in pack.items()}

try:
    pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
    SOUNDS = build_sounds(save.get("sound_pack", "classic"))
except Exception:
    SOUNDS = {}

def play_sound(name, vol_mul=1.0):
    if not save.get("sound_on", True):
        return
    snd = SOUNDS.get(name)
    if snd is None:
        return
    try:
        snd.set_volume(max(0.0, min(1.0, save.get("volume", 0.7) * vol_mul)))
        snd.play()
    except Exception:
        pass

# ---------- Реклама (Google Play) ----------
AD_GAMES = [
    {"title": "Snake Master 3D", "subtitle": "Лучшая змейка 2024",
     "color": (80,180,255), "pkg": "com.snakemaster3d.game"},
    {"title": "Blocks Puzzle",   "subtitle": "Головоломка для мозга",
     "color": (255,170,60), "pkg": "com.blockspuzzle.puzzle"},
    {"title": "Space Runner",    "subtitle": "Беги и стреляй!",
     "color": (200,90,255), "pkg": "com.spacerunner.game"},
    {"title": "Farm Tycoon",     "subtitle": "Строй свою ферму",
     "color": (110,220,120), "pkg": "com.farmtycoon.sim"},
]

def open_store(pkg):
    url_market = f"market://details?id={pkg}"
    url_web = f"https://play.google.com/store/apps/details?id={pkg}"
    try:
        opened = webbrowser.open(url_market)
        if not opened:
            webbrowser.open(url_web)
    except Exception:
        try:
            webbrowser.open(url_web)
        except Exception:
            pass

ad_index = 0
banner_visible = False
banner_timer = 0
banner_rect = pygame.Rect(0, H - int(H*0.09), W, int(H*0.09))
banner_close_rect = pygame.Rect(W - int(W*0.08), banner_rect.y + 4, int(W*0.07), int(W*0.07))
banner_open_rect = pygame.Rect(W - int(W*0.30), H - int(H*0.06), int(W*0.28), int(H*0.05))

interstitial_active = False
interstitial_start = 0
interstitial_duration = 3000
interstitial_can_close = False
interstitial_close_rect = None
interstitial_install_rect = None
interstitial_next = "menu"
death_count = 0

ad_active = False
ad_start = 0
ad_duration = 5000
ad_skin_key = None
ad_done = False

# ---------- Скины ----------
SKINS = {
    "classic":  {"name": "Классика",  "type": "free",   "price": 0,   "c": ((60,220,90),  (190,255,200), (15,90,40))},
    "fire":     {"name": "Огненная",  "type": "apples", "price": 30,  "c": ((255,110,40), (255,230,150), (150,25,10))},
    "emerald":  {"name": "Изумрудная","type": "apples", "price": 45,  "c": ((30,220,160), (180,255,230), (5,90,60))},
    "ice":      {"name": "Ледяная",   "type": "apples", "price": 60,  "c": ((100,210,255),(230,250,255), (30,100,170))},
    "shadow":   {"name": "Теневая",   "type": "apples", "price": 80,  "c": ((95,95,130),  (200,200,235), (20,20,40))},
    "neon":     {"name": "Неоновая",  "type": "ads",    "price": 0,   "c": ((255,70,255), (255,190,255), (100,0,100))},
    "gold":     {"name": "Золотая",   "type": "ads",    "price": 0,   "c": ((255,220,60), (255,250,180), (140,100,10))},
    "rainbow":  {"name": "Радужная",  "type": "ads",    "price": 0,   "c": ((255,80,80),  (255,255,150), (100,20,100))},
    "custom":   {"name": "Своя",      "type": "free",   "price": 0,   "c": ((60,220,90),  (190,255,200), (15,90,40))},
}
SKIN_ORDER = list(SKINS.keys())

BASE_SPEED = 240
BOOST_MULT = 2.4
BOTS_COUNT = 5
TARGET_FPS = 40

font = pygame.font.SysFont("arial", max(20, W // 26), bold=True)
small_font = pygame.font.SysFont("arial", max(14, W // 36))
tiny_font = pygame.font.SysFont("arial", max(12, W // 44))
big_font = pygame.font.SysFont("arial", max(38, W // 9), bold=True)
splash_font = pygame.font.SysFont("arial", max(44, W // 8), bold=True)

WORLD = 3200
RADIUS = max(18, W // 30)
SEG_SPACING = RADIUS * 1.15
START_LEN = 16
MAX_LEN = 140

FRUIT_COLORS = [(255,90,90), (255,170,50), (255,240,80), (140,255,110), (255,120,200)]
BOT_NAMES = ["Anaconda", "Cobra", "Viper", "Python", "Mamba"]

def make_fruit(size, color):
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    cx, cy = size//2, size//2
    r = size//2 - 2
    pygame.draw.circle(surf, color, (cx, cy), r)
    bright = (min(255,color[0]+70), min(255,color[1]+70), min(255,color[2]+70))
    pygame.draw.circle(surf, bright, (cx, cy), max(2, r-3))
    pygame.draw.circle(surf, (255,255,255), (cx-r//3, cy-r//3), max(1, r//4))
    return surf

FRUITS = {i: make_fruit(int(RADIUS*0.95), FRUIT_COLORS[i]) for i in range(len(FRUIT_COLORS))}

def rand_pos():
    return (random.uniform(150, WORLD-150), random.uniform(150, WORLD-150))

def wrap_dx(a, b):
    return (a - b + WORLD/2) % WORLD - WORLD/2

_rainbow_cache = {}
def rainbow_colors(idx):
    key = idx % 20
    if key not in _rainbow_cache:
        hue = (key * 18) % 360
        c1 = pygame.Color(0); c1.hsva = (hue, 90, 100, 100)
        c2 = pygame.Color(0); c2.hsva = (hue, 45, 100, 100)
        c3 = pygame.Color(0); c3.hsva = (hue, 95, 60, 100)
        _rainbow_cache[key] = (tuple(c1)[:3], tuple(c2)[:3], tuple(c3)[:3])
    return _rainbow_cache[key]

def current_skin_colors(skin_key, idx=0):
    if skin_key == "custom":
        c = save["custom_colors"]
        return tuple(c[0]), tuple(c[1]), tuple(c[2])
    if skin_key == "rainbow":
        return rainbow_colors(idx)
    return SKINS[skin_key]["c"]

class Snake:
    def __init__(self, pos, angle, skin_key, is_bot=False, length=START_LEN, name="Вы"):
        self.pos = []
        for i in range(length):
            self.pos.append((pos[0] - i*SEG_SPACING*math.cos(angle),
                             pos[1] - i*SEG_SPACING*math.sin(angle)))
        self.angle = angle
        self.skin = skin_key
        self.is_bot = is_bot
        self.len = length
        self.alive = True
        self.base_speed = BASE_SPEED if not is_bot else random.uniform(170, 200)
        self.boosting = False
        self.wiggle = random.uniform(0, 6.28)
        self.name = name
        self.boost_timer = 0
        self.prev_head = self.pos[0]

    def head(self):
        return self.pos[0]

    def move(self, dt, target=None, boost=False):
        if not self.alive:
            return
        self.prev_head = self.pos[0]
        if target is not None:
            desired = math.atan2(target[1]-self.pos[0][1], target[0]-self.pos[0][0])
            da = (desired - self.angle + math.pi) % (2*math.pi) - math.pi
            turn = 7.0 if self.is_bot else 9.0
            self.angle += max(-turn*dt, min(turn*dt, da))
        if self.is_bot:
            self.angle += math.sin(pygame.time.get_ticks()*0.002 + self.wiggle)*0.01
        sp = self.base_speed
        self.boosting = boost or (self.is_bot and self.boost_timer > 0)
        if self.boosting and len(self.pos) > 6:
            sp *= BOOST_MULT
            if random.random() < 0.12:
                self.len = max(6, self.len - 1)
                if len(self.pos) > self.len:
                    self.pos.pop()
        nx = (self.pos[0][0] + math.cos(self.angle) * sp * dt) % WORLD
        ny = (self.pos[0][1] + math.sin(self.angle) * sp * dt) % WORLD
        self.pos.insert(0, (nx, ny))
        while len(self.pos) > self.len:
            self.pos.pop()
        for i in range(1, len(self.pos), 2):
            px, py = self.pos[i-1]
            x, y = self.pos[i]
            dx, dy = x - px, y - py
            d = math.hypot(dx, dy)
            if d > SEG_SPACING:
                k = SEG_SPACING / d
                self.pos[i] = (px + dx*k, py + dy*k)

    def grow(self, amount=1):
        self.len = min(MAX_LEN, self.len + amount)
        for _ in range(amount):
            self.pos.append(self.pos[-1])

    def body_radius(self, i):
        t = i / max(1, len(self.pos)-1)
        return RADIUS * (1.0 - 0.35*t)

particles = []
def add_particles(x, y, color, count=5, speed=100):
    if len(particles) > 40:
        return
    for _ in range(count):
        ang = random.uniform(0, 2*math.pi)
        sp = random.uniform(0.3, 1.0) * speed
        particles.append([x, y, math.cos(ang)*sp, math.sin(ang)*sp,
                          random.uniform(0.2, 0.4), color, random.randint(2, 4)])

def draw_snake(surface, snake, cam_x, cam_y, frac=1.0):
    if not snake.alive:
        return
    raw_pts = []
    for i, (x, y) in enumerate(snake.pos):
        if i == 0:
            px, py = snake.prev_head
            ix = px + wrap_dx(x, px) * frac
            iy = py + wrap_dx(y, py) * frac
        else:
            ix, iy = x, y
        rx = ((ix - cam_x + WORLD/2) % WORLD) - WORLD/2 + W/2
        ry = ((iy - cam_y + WORLD/2) % WORLD) - WORLD/2 + H/2
        raw_pts.append((rx, ry))

    chunks = []
    cur = [raw_pts[0]]
    for p in raw_pts[1:]:
        if abs(p[0]-cur[-1][0]) + abs(p[1]-cur[-1][1]) > RADIUS * 12:
            chunks.append(cur)
            cur = [p]
        else:
            cur.append(p)
    chunks.append(cur)

    for chunk in chunks:
        m = len(chunk)
        if m < 2:
            continue
        for idx in range(m-1, 0, -1):
            rad = max(4, int(RADIUS * (1.0 - 0.3 * idx / max(1, m-1))))
            base, light, dark = current_skin_colors(snake.skin, idx)
            x1, y1 = chunk[idx]
            x2, y2 = chunk[idx-1]
            pygame.draw.line(surface, dark, (x1, y1), (x2, y2), rad*2 + 3)
            pygame.draw.line(surface, base, (x1, y1), (x2, y2), rad*2)
            pygame.draw.circle(surface, base, (x1, y1), rad)
            pygame.draw.line(surface, light, (x1-rad//4, y1-rad//4),
                             (x2-rad//4, y2-rad//4), max(2, rad//2))

    hx, hy = raw_pts[0]
    head_r = int(RADIUS * 1.15)
    base, light, dark = current_skin_colors(snake.skin, 0)
    pygame.draw.circle(surface, dark, (hx, hy), head_r+2)
    pygame.draw.circle(surface, base, (hx, hy), head_r)
    pygame.draw.circle(surface, light, (hx - head_r//3, hy - head_r//3), head_r//3)
    ex = math.cos(snake.angle) * head_r * 0.45
    ey = math.sin(snake.angle) * head_r * 0.45
    px = -math.sin(snake.angle) * head_r * 0.5
    py = math.cos(snake.angle) * head_r * 0.5
    for sgn in (-1, 1):
        gx, gy = hx + ex + px*sgn, hy + ey + py*sgn
        er = max(3, head_r//3)
        pygame.draw.circle(surface, (255,255,255), (gx, gy), er)
        pygame.draw.circle(surface, (15,15,15), (gx, gy), max(2, er//2))
    if save.get("show_names", True):
        nm = small_font.render(snake.name, True, (255,255,255) if not snake.is_bot else (220,220,220))
        surface.blit(nm, (hx-nm.get_width()//2, hy-head_r*2-10))

fruits = []
def spawn_fruit():
    fx, fy = rand_pos()
    kind = random.randrange(len(FRUIT_COLORS))
    fruits.append([fx, fy, kind, RADIUS*0.55])

def ensure_fruits():
    while len(fruits) < 70:
        spawn_fruit()

player = None
bots = []
cam_x = cam_y = WORLD/2
score_apples = 0
death_rank = 0
death_time = 0

def reset_world():
    global fruits, player, bots, cam_x, cam_y, score_apples, death_rank, death_time, particles
    fruits = []
    particles = []
    for _ in range(70):
        spawn_fruit()
    px, py = WORLD/2, WORLD/2
    player = Snake((px, py), 0, save["skin"], is_bot=False, length=START_LEN, name="Вы")
    bots = []
    for i in range(BOTS_COUNT):
        bx, by = rand_pos()
        ang = random.uniform(0, 2*math.pi)
        sk = random.choice([s for s in SKIN_ORDER if s != "custom"])
        blen = random.randint(20, 36)
        bots.append(Snake((bx, by), ang, sk, is_bot=True,
                          length=blen, name=BOT_NAMES[i % len(BOT_NAMES)]))
    cam_x, cam_y = player.pos[0]
    score_apples = 0
    death_rank = 0
    death_time = 0

def drop_fruits_from_body(sn):
    if not sn.pos:
        return
    step = max(1, len(sn.pos) // 10)
    for idx in range(0, len(sn.pos), step):
        ox, oy = sn.pos[idx]
        fx = (ox + random.uniform(-RADIUS*0.6, RADIUS*0.6)) % WORLD
        fy = (oy + random.uniform(-RADIUS*0.6, RADIUS*0.6)) % WORLD
        kind = random.randrange(len(FRUIT_COLORS))
        fruits.append([fx, fy, kind, RADIUS*0.55])

def point_danger(p, all_snakes, ignore=None, radius_mult=2.2):
    for other in all_snakes:
        if other is ignore or not other.alive:
            continue
        for ox, oy in other.pos[::3]:
            dx = wrap_dx(p[0], ox)
            dy = wrap_dx(p[1], oy)
            if dx*dx + dy*dy < (RADIUS * radius_mult)**2:
                return True
    return False

def bot_smart_target(bot, all_snakes):
    nearest = None
    nd = 1e12
    for f in fruits:
        dx = wrap_dx(f[0], bot.pos[0][0])
        dy = wrap_dx(f[1], bot.pos[0][1])
        d = dx*dx + dy*dy
        if d < nd:
            nd = d
            nearest = (f[0], f[1])

    prey = None
    prey_snake = None
    pd = (RADIUS * 9)**2
    for other in all_snakes:
        if other is bot or not other.alive:
            continue
        if len(other.pos) > len(bot.pos) + 4:
            continue
        dx = wrap_dx(other.pos[0][0], bot.pos[0][0])
        dy = wrap_dx(other.pos[0][1], bot.pos[0][1])
        d = dx*dx + dy*dy
        if d < pd:
            pd = d
            prey = other.pos[0]
            prey_snake = other

    danger = False
    for mult in (2.5, 4.0):
        ax = bot.pos[0][0] + math.cos(bot.angle) * RADIUS * mult
        ay = bot.pos[0][1] + math.sin(bot.angle) * RADIUS * mult
        if point_danger((ax, ay), all_snakes, ignore=bot):
            danger = True
            break

    if danger:
        for sign in (1, -1):
            side = bot.angle + sign * math.pi / 2
            tx = bot.pos[0][0] + math.cos(side) * RADIUS * 6
            ty = bot.pos[0][1] + math.sin(side) * RADIUS * 6
            if not point_danger((tx, ty), all_snakes, ignore=bot):
                return (tx, ty), False
        return (bot.pos[0][0] - math.cos(bot.angle)*RADIUS*6,
                bot.pos[0][1] - math.sin(bot.angle)*RADIUS*6), True

    if prey is not None and len(bot.pos) >= 18:
        if prey_snake is not None:
            lead = RADIUS * 2.2
            tx = (prey[0] + math.cos(prey_snake.angle) * lead) % WORLD
            ty = (prey[1] + math.sin(prey_snake.angle) * lead) % WORLD
        else:
            tx, ty = prey
        return (tx, ty), True

    return nearest, False

bg_particles = [[random.uniform(0, W), random.uniform(0, H),
                 random.uniform(-15, 15), random.uniform(-15, 15),
                 random.randint(2, 7), random.choice([(70,150,80),(100,180,110),(50,110,60)])]
                for _ in range(25)]

def draw_menu_bg(surface, t, now):
    for y in range(0, H, 4):
        k = y / H
        col = (int(12 + 24*k), int(34 + 52*k), int(20 + 30*k))
        pygame.draw.line(surface, col, (0, y), (W, y))
    grid = int(RADIUS * 2)
    for gx in range(0, W, grid):
        pygame.draw.line(surface, (30,56,38), (gx, 0), (gx, H), 1)
    for gy in range(0, H, grid):
        pygame.draw.line(surface, (30,56,38), (0, gy), (W, gy), 1)
    for p in bg_particles:
        p[0] = (p[0] + p[2]*t) % W
        p[1] = (p[1] + p[3]*t) % H
        pygame.draw.circle(surface, p[5], (int(p[0]), int(p[1])), p[4])

def draw_banner(surface):
    g = AD_GAMES[ad_index % len(AD_GAMES)]
    y0 = H - int(H*0.09)
    pygame.draw.rect(surface, (18,22,34), (0, y0, W, int(H*0.09)))
    pygame.draw.line(surface, (60,70,100), (0, y0), (W, y0), 2)
    icon = pygame.Rect(int(W*0.03), y0 + int(H*0.012), int(H*0.06), int(H*0.06))
    pygame.draw.rect(surface, g["color"], icon, border_radius=12)
    pygame.draw.circle(surface, (255,255,255), icon.center, int(H*0.02))
    t1 = small_font.render("Реклама · Игры", True, (170,170,190))
    surface.blit(t1, (icon.right + 12, y0 + int(H*0.01)))
    t2 = font.render(g["title"], True, (255,255,255))
    surface.blit(t2, (icon.right + 12, y0 + int(H*0.03)))
    t3 = tiny_font.render(g["subtitle"], True, (200,200,220))
    surface.blit(t3, (icon.right + 12, y0 + int(H*0.065)))
    btn = pygame.Rect(W - int(W*0.30), y0 + int(H*0.02), int(W*0.20), int(H*0.05))
    pygame.draw.rect(surface, (80,150,255), btn, border_radius=12)
    bt = small_font.render("Установить", True, (255,255,255))
    surface.blit(bt, (btn.centerx - bt.get_width()//2, btn.centery - bt.get_height()//2))
    cr = pygame.Rect(W - int(W*0.08), y0 + int(H*0.006), int(W*0.06), int(W*0.06))
    pygame.draw.rect(surface, (50,55,75), cr, border_radius=8)
    ct = font.render("×", True, (255,255,255))
    surface.blit(ct, (cr.centerx - ct.get_width()//2, cr.centery - ct.get_height()//2 - 2))
    return cr

def draw_ad_button(surface):
    r = banner_open_rect
    pygame.draw.rect(surface, (30,36,54), r, border_radius=12)
    pygame.draw.rect(surface, (70,80,120), r, width=2, border_radius=12)
    t = tiny_font.render("Реклама", True, (200,200,220))
    surface.blit(t, (r.centerx - t.get_width()//2, r.centery - t.get_height()//2))

screen_mode = "splash"
splash_start = pygame.time.get_ticks()
SPLASH_DURATION = 1800

bw, bh = int(W*0.7), int(H*0.075)
gap = int(H*0.018)
bx = (W - bw)//2
by0 = int(H*0.30)
menu_buttons = {
    "play": pygame.Rect(bx, by0, bw, bh),
    "shop": pygame.Rect(bx, by0 + bh + gap, bw, bh),
    "settings": pygame.Rect(bx, by0 + 2*(bh + gap), bw, bh),
    "exit": pygame.Rect(bx, by0 + 3*(bh + gap), bw, bh),
}
back_rect = pygame.Rect(W//2 - bw//2, H - bh - int(H*0.12), bw, bh)

LIST_TOP = int(H*0.25)
LIST_BOTTOM = H - bh - int(H*0.11)
LIST_H = LIST_BOTTOM - LIST_TOP
CARD_W = int(W*0.42)
CARD_H = int(H*0.16)
GAPX = int(W*0.04)
GAPY = int(H*0.018)
X0 = W//2 - CARD_W - GAPX//2
skin_card_rects = []
for i in range(len(SKIN_ORDER)):
    col = i % 2
    row = i // 2
    skin_card_rects.append(pygame.Rect(X0 + col*(CARD_W+GAPX), row*(CARD_H+GAPY), CARD_W, CARD_H))
CONTENT_H = ((len(SKIN_ORDER)+1)//2) * (CARD_H + GAPY)
shop_scroll = 0
scroll_dragging = False
scroll_drag_start_y = 0
scroll_drag_start_scroll = 0

scroll_btn_w = int(W*0.15)
scroll_btn_h = int(H*0.055)
scroll_up_rect = pygame.Rect(W - scroll_btn_w - 10, LIST_TOP + 10, scroll_btn_w, scroll_btn_h)
scroll_down_rect = pygame.Rect(W - scroll_btn_w - 10, LIST_BOTTOM - scroll_btn_h - 10, scroll_btn_w, scroll_btn_h)

BOOST_RADIUS = int(W * 0.085)
BOOST_CENTER = [W - BOOST_RADIUS - int(W * 0.03), H - BOOST_RADIUS - int(H * 0.06)]
boost_pressed = False
joy_active = False
joy_start = (0,0)
joy_vec = (0,0)

editing_custom = False
custom_sliders = [pygame.Rect(int(W*0.12), int(H*0.34 + i*H*0.11), int(W*0.76), int(H*0.03)) for i in range(3)]

sound_rect = pygame.Rect(W//2 - int(W*0.35), int(H*0.18), int(W*0.7), int(H*0.055))
names_rect = pygame.Rect(W//2 - int(W*0.35), int(H*0.25), int(W*0.7), int(H*0.055))
pack_rect = pygame.Rect(W//2 - int(W*0.35), int(H*0.32), int(W*0.7), int(H*0.055))
ads_rect = pygame.Rect(W//2 - int(W*0.35), int(H*0.39), int(W*0.7), int(H*0.055))
vol_slider = pygame.Rect(W//2 - int(W*0.35), int(H*0.50), int(W*0.7), int(H*0.03))
reset_rect = pygame.Rect(W//2 - int(W*0.35), int(H*0.58), int(W*0.7), int(H*0.055))

def slider_value(sr, mx):
    return max(0, min(255, int((mx - sr.x) / sr.width * 255)))

running = True
while running:
    dt = min(0.06, clock.tick(TARGET_FPS) / 1000.0)
    now = pygame.time.get_ticks()

    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False

        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                if interstitial_active or ad_active:
                    continue
                if screen_mode == "play":
                    save["apples"] += score_apples
                    save_game()
                    screen_mode = "menu"
                    play_sound("click")
                elif screen_mode in ("shop", "settings"):
                    if editing_custom:
                        editing_custom = False
                    else:
                        screen_mode = "menu"
                        play_sound("click")
                elif screen_mode == "splash":
                    screen_mode = "menu"
                else:
                    running = False
            if screen_mode == "play":
                if e.key == pygame.K_r:
                    save["apples"] += score_apples
                    save_game()
                    reset_world()
                if e.key == pygame.K_SPACE:
                    boost_pressed = True

        if e.type == pygame.KEYUP and e.key == pygame.K_SPACE:
            boost_pressed = False

        if e.type == pygame.MOUSEWHEEL and screen_mode == "shop" and not editing_custom:
            shop_scroll = max(0, min(max(0, CONTENT_H - LIST_H), shop_scroll - e.y * 50))

        if e.type == pygame.MOUSEBUTTONDOWN:
            pos = e.pos
            if e.button == 3:
                boost_pressed = True
            if e.button == 1:
                if interstitial_active:
                    if interstitial_install_rect and interstitial_install_rect.collidepoint(pos):
                        g = AD_GAMES[ad_index % len(AD_GAMES)]
                        open_store(g["pkg"])
                        continue
                    if interstitial_can_close and interstitial_close_rect and interstitial_close_rect.collidepoint(pos):
                        interstitial_active = False
                        screen_mode = interstitial_next
                        if screen_mode == "play":
                            reset_world()
                        play_sound("click")
                    continue
                if ad_active:
                    if ad_done:
                        close_rect = pygame.Rect(W//2 - bw//2, H - bh - int(H*0.05), bw, bh)
                        if close_rect.collidepoint(pos):
                            ad_active = False
                            if ad_skin_key and ad_skin_key not in save["owned"]:
                                save["owned"].append(ad_skin_key)
                                save["skin"] = ad_skin_key
                                save_game()
                                play_sound("buy")
                            ad_skin_key = None
                            screen_mode = "shop"
                    continue

                if banner_visible:
                    if banner_close_rect.collidepoint(pos):
                        banner_visible = False
                        ad_index += 1
                        play_sound("click")
                        continue
                    if (banner_rect.x <= pos[0] <= banner_rect.x + int(W*0.7) and
                            banner_rect.y <= pos[1] <= banner_rect.bottom):
                        g = AD_GAMES[ad_index % len(AD_GAMES)]
                        open_store(g["pkg"])
                        play_sound("click")
                        continue
                elif screen_mode in ("menu", "shop", "settings"):
                    if banner_open_rect.collidepoint(pos):
                        banner_visible = True
                        play_sound("click")
                        continue

                if screen_mode == "splash":
                    screen_mode = "menu"
                    play_sound("click")
                elif screen_mode == "menu":
                    if menu_buttons["play"].collidepoint(pos):
                        reset_world()
                        screen_mode = "play"
                        play_sound("click")
                    elif menu_buttons["shop"].collidepoint(pos):
                        screen_mode = "shop"
                        shop_scroll = 0
                        play_sound("click")
                    elif menu_buttons["settings"].collidepoint(pos):
                        screen_mode = "settings"
                        play_sound("click")
                    elif menu_buttons["exit"].collidepoint(pos):
                        running = False
                elif screen_mode == "settings":
                    if sound_rect.collidepoint(pos):
                        save["sound_on"] = not save.get("sound_on", True)
                        save_game()
                        play_sound("click")
                    elif names_rect.collidepoint(pos):
                        save["show_names"] = not save.get("show_names", True)
                        save_game()
                        play_sound("click")
                    elif pack_rect.collidepoint(pos):
                        packs = list(SOUND_PACKS.keys())
                        cur = save.get("sound_pack", "classic")
                        idx = packs.index(cur) if cur in packs else 0
                        save["sound_pack"] = packs[(idx+1) % len(packs)]
                        save_game()
                        SOUNDS = build_sounds(save["sound_pack"])
                        play_sound("click")
                    elif ads_rect.collidepoint(pos):
                        save["ads_on"] = not save.get("ads_on", True)
                        save_game()
                        play_sound("click")
                    elif vol_slider.inflate(0, 40).collidepoint(pos):
                        save["volume"] = max(0.0, min(1.0, (pos[0]-vol_slider.x)/vol_slider.width))
                        save_game()
                    elif reset_rect.collidepoint(pos):
                        save["apples"] = 0
                        save["owned"] = ["classic"]
                        save["skin"] = "classic"
                        save_game()
                        play_sound("death")
                    elif back_rect.collidepoint(pos):
                        screen_mode = "menu"
                        play_sound("click")
                elif screen_mode == "shop":
                    if editing_custom:
                        done_rect = pygame.Rect(W//2 - bw//2, H - bh - int(H*0.12), bw, bh)
                        if done_rect.collidepoint(pos):
                            editing_custom = False
                            save_game()
                            play_sound("click")
                        else:
                            for i, sr in enumerate(custom_sliders):
                                if sr.inflate(0, 40).collidepoint(pos):
                                    save["custom_colors"][i][0] = slider_value(sr, pos[0])
                    else:
                        if back_rect.collidepoint(pos):
                            screen_mode = "menu"
                            play_sound("click")
                        elif scroll_up_rect.collidepoint(pos):
                            shop_scroll = max(0, shop_scroll - CARD_H)
                            play_sound("click")
                        elif scroll_down_rect.collidepoint(pos):
                            shop_scroll = min(max(0, CONTENT_H - LIST_H), shop_scroll + CARD_H)
                            play_sound("click")
                        else:
                            local_y = pos[1] - LIST_TOP
                            if 0 <= local_y < LIST_H:
                                for i, key in enumerate(SKIN_ORDER):
                                    r = skin_card_rects[i].move(0, -shop_scroll)
                                    if r.collidepoint((pos[0], local_y)):
                                        info = SKINS[key]
                                        if key == "custom":
                                            if key not in save["owned"]:
                                                save["owned"].append(key)
                                            save["skin"] = key
                                            save_game()
                                            editing_custom = True
                                            play_sound("click")
                                        elif key in save["owned"]:
                                            save["skin"] = key
                                            save_game()
                                            play_sound("click")
                                        elif info["type"] == "apples":
                                            if save["apples"] >= info["price"]:
                                                save["apples"] -= info["price"]
                                                save["owned"].append(key)
                                                save["skin"] = key
                                                save_game()
                                                play_sound("buy")
                                                if save.get("ads_on", True):
                                                    interstitial_active = True
                                                    interstitial_start = now
                                                    interstitial_can_close = False
                                                    interstitial_next = "shop"
                                        elif info["type"] == "ads":
                                            if not save.get("ads_on", True):
                                                continue
                                            ad_active = True
                                            ad_start = now
                                            ad_skin_key = key
                                            ad_done = False
                            if LIST_TOP <= pos[1] <= LIST_BOTTOM:
                                scroll_dragging = True
                                scroll_drag_start_y = pos[1]
                                scroll_drag_start_scroll = shop_scroll
                elif screen_mode == "play":
                    if math.hypot(pos[0]-BOOST_CENTER[0], pos[1]-BOOST_CENTER[1]) <= BOOST_RADIUS * 1.15:
                        boost_pressed = True
                        play_sound("boost")
                    elif player.alive:
                        joy_active = True
                        joy_start = pos
                        joy_vec = (0,0)

        if e.type == pygame.MOUSEBUTTONUP:
            if e.button == 3:
                boost_pressed = False
            if e.button == 1:
                scroll_dragging = False
                joy_active = False
                joy_vec = (0,0)
                boost_pressed = False

        if e.type == pygame.MOUSEMOTION:
            if screen_mode == "settings" and vol_slider.inflate(0, 40).collidepoint(e.pos):
                save["volume"] = max(0.0, min(1.0, (e.pos[0]-vol_slider.x)/vol_slider.width))
            if screen_mode == "shop" and editing_custom:
                for i, sr in enumerate(custom_sliders):
                    if sr.inflate(0, 40).collidepoint(e.pos):
                        save["custom_colors"][i][0] = slider_value(sr, e.pos[0])
            if screen_mode == "shop" and scroll_dragging and not editing_custom:
                dy_move = e.pos[1] - scroll_drag_start_y
                shop_scroll = max(0, min(max(0, CONTENT_H - LIST_H),
                                         scroll_drag_start_scroll - dy_move))
            if screen_mode == "play" and joy_active:
                dx_m = e.pos[0] - joy_start[0]
                dy_m = e.pos[1] - joy_start[1]
                dist = math.hypot(dx_m, dy_m)
                if dist > 10:
                    joy_vec = (dx_m/dist, dy_m/dist)

    if screen_mode == "splash" and now - splash_start > SPLASH_DURATION:
        screen_mode = "menu"

    if interstitial_active:
        if not interstitial_can_close and now - interstitial_start >= interstitial_duration:
            interstitial_can_close = True
    if ad_active and not ad_done and now - ad_start >= ad_duration:
        ad_done = True

    screen.fill((12,14,20))

    # ---------- INTERSTITIAL ----------
    if interstitial_active:
        for y in range(0, H, 6):
            k = y / H
            col = (int(20 + 30*k), int(18 + 24*k), int(40 + 50*k))
            pygame.draw.line(screen, col, (0, y), (W, y))
        g = AD_GAMES[ad_index % len(AD_GAMES)]
        t1 = big_font.render("РЕКЛАМА", True, (255,255,255))
        screen.blit(t1, (W//2 - t1.get_width()//2, int(H*0.12)))
        icon = pygame.Rect(W//2 - int(W*0.12), int(H*0.30), int(W*0.24), int(W*0.24))
        pygame.draw.rect(screen, g["color"], icon, border_radius=24)
        pygame.draw.circle(screen, (255,255,255), icon.center, int(W*0.07))
        t2 = big_font.render(g["title"], True, (255,255,255))
        screen.blit(t2, (W//2 - t2.get_width()//2, int(H*0.58)))
        t3 = font.render(g["subtitle"], True, (220,220,240))
        screen.blit(t3, (W//2 - t3.get_width()//2, int(H*0.66)))
        btn = pygame.Rect(W//2 - int(W*0.30), int(H*0.75), int(W*0.60), int(H*0.08))
        interstitial_install_rect = btn
        pygame.draw.rect(screen, (80,150,255), btn, border_radius=16)
        bt = font.render("Установить", True, (255,255,255))
        screen.blit(bt, (btn.centerx - bt.get_width()//2, btn.centery - bt.get_height()//2))
        hint = tiny_font.render("Нажатие открывает Google Play", True, (180,180,200))
        screen.blit(hint, (W//2 - hint.get_width()//2, int(H*0.94)))
        if interstitial_can_close:
            cr = pygame.Rect(W - int(W*0.12), int(H*0.05), int(W*0.10), int(W*0.10))
            interstitial_close_rect = cr
            pygame.draw.rect(screen, (60,65,90), cr, border_radius=12)
            ct = big_font.render("×", True, (255,255,255))
            screen.blit(ct, (cr.centerx - ct.get_width()//2, cr.centery - ct.get_height()//2 - 4))
        else:
            rem = max(0, int(math.ceil((interstitial_duration - (now - interstitial_start)) / 1000)))
            rt = small_font.render(f"Закрыть через {rem} сек", True, (200,200,220))
            screen.blit(rt, (W//2 - rt.get_width()//2, int(H*0.90)))
        pygame.display.flip()
        continue

    # ---------- REWARDED ----------
    if ad_active:
        prog = min(1.0, (now - ad_start) / ad_duration)
        for y in range(0, H, 6):
            k = y / H
            col = (int(15 + 40*k), int(10 + 30*k), int(40 + 60*k))
            pygame.draw.line(screen, col, (0, y), (W, y))
        t1 = big_font.render("РЕКЛАМА", True, (255,220,90))
        screen.blit(t1, (W//2 - t1.get_width()//2, int(H*0.18)))
        t2 = font.render("Смотрите 5 секунд", True, (255,255,255))
        screen.blit(t2, (W//2 - t2.get_width()//2, int(H*0.30)))
        if ad_skin_key:
            t3 = font.render(f"Награда: скин «{SKINS[ad_skin_key]['name']}»", True, (150,255,170))
            screen.blit(t3, (W//2 - t3.get_width()//2, int(H*0.37)))
        cx, cy = W//2, int(H*0.55)
        r = int(W*0.18)
        ang = now * 0.004
        for i in range(6):
            a = ang + i * math.pi / 3
            px = cx + math.cos(a) * r * 0.6
            py = cy + math.sin(a) * r * 0.6
            col = pygame.Color(0); col.hsva = ((now//6 + i*50) % 360, 80, 100, 100)
            pygame.draw.circle(screen, tuple(col)[:3], (int(px), int(py)), int(W*0.035))
        pygame.draw.circle(screen, (0,0,0), (cx, cy), r, 4)
        bar_w = int(W*0.7)
        bar_h = max(10, H//70)
        bx0 = (W - bar_w)//2
        by0 = int(H*0.75)
        pygame.draw.rect(screen, (50,45,70), (bx0, by0, bar_w, bar_h), border_radius=bar_h//2)
        pygame.draw.rect(screen, (255,220,90), (bx0, by0, int(bar_w*prog), bar_h), border_radius=bar_h//2)
        rem = max(0, int(math.ceil((ad_duration - (now - ad_start)) / 1000)))
        if not ad_done:
            rt = small_font.render(f"Осталось: {rem} сек", True, (220,220,220))
            screen.blit(rt, (W//2 - rt.get_width()//2, by0 + bar_h + 14))
        else:
            close_rect = pygame.Rect(W//2 - bw//2, H - bh - int(H*0.05), bw, bh)
            pygame.draw.rect(screen, (60,110,80), close_rect, border_radius=16)
            pygame.draw.rect(screen, (150,255,170), close_rect, width=3, border_radius=16)
            ct = font.render("ЗАБРАТЬ НАГРАДУ", True, (255,255,255))
            screen.blit(ct, (close_rect.centerx - ct.get_width()//2, close_rect.centery - ct.get_height()//2))
        pygame.display.flip()
        continue

    # ---------- SPLASH ----------
    if screen_mode == "splash":
        for y in range(0, H, 4):
            t = y / H
            col = (int(12 + 24*t), int(34 + 54*t), int(20 + 30*t))
            pygame.draw.line(screen, col, (0, y), (W, y))
        title = splash_font.render("play sneyk", True, (150,255,170))
        screen.blit(title, (W//2 - title.get_width()//2, H//2 - title.get_height()//2))
        bar_w = int(W*0.6)
        bar_h = max(8, H//80)
        bx0 = (W - bar_w)//2
        by0b = int(H*0.72)
        pygame.draw.rect(screen, (50,80,55), (bx0, by0b, bar_w, bar_h), border_radius=bar_h//2)
        prog = min(1.0, (now - splash_start) / SPLASH_DURATION)
        pygame.draw.rect(screen, (150,255,170), (bx0, by0b, int(bar_w*prog), bar_h), border_radius=bar_h//2)
        hint = small_font.render("нажми, чтобы пропустить", True, (180,210,190))
        screen.blit(hint, (W//2 - hint.get_width()//2, by0b + bar_h + 20))

    elif screen_mode in ("menu", "shop", "settings"):
        draw_menu_bg(screen, dt, now)
        if save.get("ads_on", True):
            if not banner_visible:
                draw_ad_button(screen)
            else:
                banner_close_rect = draw_banner(screen)
                banner_timer += dt
                if banner_timer >= 5.0:
                    banner_visible = False
                    banner_timer = 0
                    ad_index += 1

        if screen_mode == "menu":
            title = big_font.render("ЗМЕЙКА", True, (150,255,170))
            screen.blit(title, (W//2 - title.get_width()//2, int(H*0.07)))
            sub = font.render(f"Яблок: {save['apples']}", True, (255,240,140))
            screen.blit(sub, (W//2 - sub.get_width()//2, int(H*0.15)))
            for name, rect in menu_buttons.items():
                txt = {"play": "Играть", "shop": "Магазин скинов",
                       "settings": "Настройки", "exit": "Выход"}[name]
                pygame.draw.rect(screen, (55,70,100), rect, border_radius=18)
                pygame.draw.rect(screen, (120,150,220), rect, width=3, border_radius=18)
                t = font.render(txt, True, (255,255,255))
                screen.blit(t, (rect.centerx - t.get_width()//2, rect.centery - t.get_height()//2))

        elif screen_mode == "settings":
            title = big_font.render("Настройки", True, (255,240,140))
            screen.blit(title, (W//2 - title.get_width()//2, int(H*0.06)))
            items = [
                (sound_rect, "Звук: ВКЛ" if save.get("sound_on", True) else "Звук: ВЫКЛ"),
                (names_rect, "Имена: ВКЛ" if save.get("show_names", True) else "Имена: ВЫКЛ"),
                (pack_rect, f"Набор: {save.get('sound_pack', 'classic')}"),
                (ads_rect, "Реклама: ВКЛ" if save.get("ads_on", True) else "Реклама: ВЫКЛ"),
            ]
            for rect, txt in items:
                pygame.draw.rect(screen, (55,70,100), rect, border_radius=16)
                pygame.draw.rect(screen, (120,150,220), rect, width=3, border_radius=16)
                t = font.render(txt, True, (255,255,255))
                screen.blit(t, (rect.centerx - t.get_width()//2, rect.centery - t.get_height()//2))
            lbl = small_font.render("Громкость", True, (255,255,255))
            screen.blit(lbl, (vol_slider.x, vol_slider.y - 26))
            pygame.draw.rect(screen, (45,55,75), vol_slider, border_radius=8)
            fill_w = int(vol_slider.width * save.get("volume", 0.7))
            pygame.draw.rect(screen, (150,255,170), (vol_slider.x, vol_slider.y, fill_w, vol_slider.height), border_radius=8)
            pygame.draw.rect(screen, (220,220,240), vol_slider, width=2, border_radius=8)
            pygame.draw.rect(screen, (110,55,55), reset_rect, border_radius=16)
            pygame.draw.rect(screen, (210,100,100), reset_rect, width=3, border_radius=16)
            t = font.render("Сбросить прогресс", True, (255,255,255))
            screen.blit(t, (reset_rect.centerx - t.get_width()//2, reset_rect.centery - t.get_height()//2))
            pygame.draw.rect(screen, (55,70,100), back_rect, border_radius=16)
            pygame.draw.rect(screen, (120,150,220), back_rect, width=3, border_radius=16)
            bt = font.render("Назад", True, (255,255,255))
            screen.blit(bt, (back_rect.centerx - bt.get_width()//2, back_rect.centery - bt.get_height()//2))

        else:
            title = big_font.render("Магазин", True, (255,240,140))
            screen.blit(title, (W//2 - title.get_width()//2, int(H*0.03)))
            bal = font.render(f"Яблок: {save['apples']}", True, (255,240,140))
            screen.blit(bal, (W//2 - bal.get_width()//2, int(H*0.10)))
            if editing_custom:
                tt = font.render("Своя змейка — цвета", True, (255,255,255))
                screen.blit(tt, (W//2 - tt.get_width()//2, int(H*0.17)))
                labels = ["Тело", "Блик", "Контур"]
                for i, sr in enumerate(custom_sliders):
                    ch_col = tuple(save["custom_colors"][i])
                    pygame.draw.rect(screen, (45,55,75), sr, border_radius=8)
                    pygame.draw.rect(screen, ch_col, sr, border_radius=8)
                    pygame.draw.rect(screen, (220,220,240), sr, width=2, border_radius=8)
                    lb = small_font.render(labels[i], True, (255,255,255))
                    screen.blit(lb, (int(W*0.02), sr.y + 2))
                    v = save["custom_colors"][i][0]
                    vt = small_font.render(str(v), True, (255,255,255))
                    screen.blit(vt, (int(W*0.90), sr.y + 2))
                done_rect = pygame.Rect(W//2 - bw//2, H - bh - int(H*0.12), bw, bh)
                pygame.draw.rect(screen, (55,70,100), done_rect, border_radius=16)
                pygame.draw.rect(screen, (120,150,220), done_rect, width=3, border_radius=16)
                dt_txt = font.render("Готово", True, (255,255,255))
                screen.blit(dt_txt, (done_rect.centerx - dt_txt.get_width()//2,
                                     done_rect.centery - dt_txt.get_height()//2))
            else:
                for i, key in enumerate(SKIN_ORDER):
                    rect = skin_card_rects[i].move(0, -shop_scroll)
                    if rect.bottom < 0 or rect.top > LIST_H:
                        continue
                    rect.y += LIST_TOP
                    info = SKINS[key]
                    owned = key in save["owned"] or key == "custom"
                    active = save["skin"] == key
                    border = (150,255,170) if active else ((100,110,140) if owned else (180,100,100))
                    pygame.draw.rect(screen, (40,48,70), rect, border_radius=18)
                    pygame.draw.rect(screen, border, rect, width=4, border_radius=18)
                    head_prev = pygame.Surface((int(RADIUS*2.0), int(RADIUS*2.0)), pygame.SRCALPHA)
                    base, light, dark = current_skin_colors(key, 0)
                    cr = int(RADIUS*0.9)
                    pygame.draw.circle(head_prev, dark, (cr+2, cr+2), cr)
                    pygame.draw.circle(head_prev, base, (cr+2, cr+2), cr-2)
                    pygame.draw.circle(head_prev, light, (cr+2-cr//3, cr+2-cr//3), cr//3)
                    screen.blit(head_prev, (rect.centerx - head_prev.get_width()//2, rect.y + int(CARD_H*0.05)))
                    nm = small_font.render(info["name"], True, (255,255,255))
                    screen.blit(nm, (rect.centerx - nm.get_width()//2, rect.y + int(CARD_H*0.48)))
                    if active:
                        st = small_font.render("Активен", True, (150,255,170))
                    elif key == "custom":
                        st = small_font.render("Бесплатно", True, (150,255,220))
                    elif owned:
                        st = small_font.render("Выбрать", True, (220,220,220))
                    elif info["type"] == "apples":
                        st = small_font.render(f"{info['price']} яблок", True, (255,210,140))
                    else:
                        st = small_font.render("Смотреть рекламу", True, (255,220,90))
                    screen.blit(st, (rect.centerx - st.get_width()//2, rect.y + int(CARD_H*0.72)))
                if CONTENT_H > LIST_H:
                    bar_x = W - 8
                    bar_w2 = 6
                    bar_h2 = int(LIST_H * (LIST_H / CONTENT_H))
                    bar_y = LIST_TOP + int((LIST_H - bar_h2) * (shop_scroll / max(1, CONTENT_H - LIST_H)))
                    pygame.draw.rect(screen, (70,80,100), (bar_x, LIST_TOP, bar_w2, LIST_H), border_radius=3)
                    pygame.draw.rect(screen, (160,210,160), (bar_x, bar_y, bar_w2, bar_h2), border_radius=3)
                for rect, up in ((scroll_up_rect, True), (scroll_down_rect, False)):
                    pygame.draw.rect(screen, (55,70,100), rect, border_radius=10)
                    pygame.draw.rect(screen, (120,150,220), rect, width=2, border_radius=10)
                    c = rect.center
                    r = min(rect.width, rect.height)//4
                    if up:
                        pts = [(c[0], c[1]-r), (c[0]-r, c[1]+r), (c[0]+r, c[1]+r)]
                    else:
                        pts = [(c[0], c[1]+r), (c[0]-r, c[1]-r), (c[0]+r, c[1]-r)]
                    pygame.draw.polygon(screen, (255,255,255), pts)
                pygame.draw.rect(screen, (55,70,100), back_rect, border_radius=16)
                pygame.draw.rect(screen, (120,150,220), back_rect, width=3, border_radius=16)
                bt = font.render("Назад", True, (255,255,255))
                screen.blit(bt, (back_rect.centerx - bt.get_width()//2, back_rect.centery - bt.get_height()//2))

    else:
        player.boosting = boost_pressed
        if player.alive and joy_active and joy_vec != (0,0):
            target = (player.pos[0][0] + joy_vec[0]*300, player.pos[0][1] + joy_vec[1]*300)
            player.move(dt, target, boost_pressed)
        elif player.alive:
            player.move(dt, None, boost_pressed)

        if boost_pressed and player.alive:
            hx, hy = player.head()
            add_particles(hx, hy, (255,200,60), 2, 80)

        cam_x += (((player.pos[0][0] - cam_x + WORLD/2) % WORLD) - WORLD/2) * min(1, dt*6)
        cam_y += (((player.pos[0][1] - cam_y + WORLD/2) % WORLD) - WORLD/2) * min(1, dt*6)

        ensure_fruits()
        all_snakes = [player] + bots

        for bot in bots:
            if not bot.alive:
                continue
            tgt, bboost = bot_smart_target(bot, all_snakes)
            if bboost and len(bot.pos) > 8:
                bot.boost_timer = 0.4
            else:
                bot.boost_timer = max(0, bot.boost_timer - dt)
            bot.move(dt, tgt, bboost)

        for sn in all_snakes:
            if not sn.alive:
                continue
            hx, hy = sn.head()
            for f in fruits[:]:
                dx = wrap_dx(f[0], hx)
                dy = wrap_dx(f[1], hy)
                if dx*dx + dy*dy < (RADIUS + f[3])**2:
                    fruits.remove(f)
                    sn.grow(2)
                    add_particles(f[0], f[1], FRUIT_COLORS[f[2]], 4, 100)
                    if sn is player:
                        score_apples += 1
                        play_sound("eat")

        for sn in all_snakes:
            if not sn.alive:
                continue
            hx, hy = sn.head()
            for other in all_snakes:
                if sn is other or not other.alive:
                    continue
                for k, (ox, oy) in enumerate(other.pos[1::2]):
                    dx = wrap_dx(hx, ox)
                    dy = wrap_dx(hy, oy)
                    rr = RADIUS + other.body_radius(k*2+1)
                    if dx*dx + dy*dy < rr*rr * 0.85:
                        if sn is player:
                            player.alive = False
                            ranked = sorted(all_snakes, key=lambda s: len(s.pos) if s.alive else 0, reverse=True)
                            death_rank = ranked.index(player) + 1 if player in ranked else 1
                            death_time = now
                            death_count += 1
                            save["apples"] += score_apples
                            save_game()
                            play_sound("death")
                        else:
                            sn.alive = False
                            if other is player:
                                play_sound("kill")
                            drop_fruits_from_body(sn)
                        break
                if not sn.alive:
                    break

        if not player.alive and death_time and now - death_time > 600:
            if save.get("ads_on", True) and death_count % 2 == 0:
                interstitial_active = True
                interstitial_start = now
                interstitial_can_close = False
                interstitial_next = "menu"
                screen_mode = "menu"
                continue
            screen_mode = "menu"
            continue

        grid = int(RADIUS * 2)
        off_x = -int((cam_x - W/2) % grid)
        off_y = -int((cam_y - H/2) % grid)
        for gx in range(off_x, W, grid):
            pygame.draw.line(screen, (32,44,34), (gx, 0), (gx, H), 1)
        for gy in range(off_y, H, grid):
            pygame.draw.line(screen, (32,44,34), (0, gy), (W, gy), 1)

        for p in particles[:]:
            p[4] -= dt
            if p[4] <= 0:
                particles.remove(p)
                continue
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            rx = ((p[0] - cam_x + WORLD/2) % WORLD) - WORLD/2 + W/2
            ry = ((p[1] - cam_y + WORLD/2) % WORLD) - WORLD/2 + H/2
            pygame.draw.circle(screen, p[5], (int(rx), int(ry)), p[6])

        for f in fruits:
            rx = ((f[0] - cam_x + WORLD/2) % WORLD) - WORLD/2 + W/2
            ry = ((f[1] - cam_y + WORLD/2) % WORLD) - WORLD/2 + H/2
            if -40 < rx < W+40 and -40 < ry < H+40:
                img = FRUITS[f[2]]
                screen.blit(img, (rx - img.get_width()//2, ry - img.get_height()//2))

        for bot in bots:
            if bot.alive:
                draw_snake(screen, bot, cam_x, cam_y)
        if player.alive:
            draw_snake(screen, player, cam_x, cam_y)

        if joy_active:
            pygame.draw.circle(screen, (255,255,255), joy_start, int(W*0.11), 2)
            kx = joy_start[0] + joy_vec[0]*int(W*0.075)
            ky = joy_start[1] + joy_vec[1]*int(W*0.075)
            pygame.draw.circle(screen, (255,255,255), (int(kx), int(ky)), int(W*0.038))

        pygame.draw.circle(screen, (255,210,70), tuple(BOOST_CENTER), BOOST_RADIUS)
        pygame.draw.circle(screen, (140,100,25), tuple(BOOST_CENTER), BOOST_RADIUS, 3)
        bt_txt = small_font.render("BOOST", True, (70,45,10))
        screen.blit(bt_txt, (BOOST_CENTER[0] - bt_txt.get_width()//2,
                              BOOST_CENTER[1] - bt_txt.get_height()//2))

        ranked = sorted(all_snakes, key=lambda s: len(s.pos) if s.alive else 0, reverse=True)[:7]
        lb_x = W - int(W*0.32)
        lb_y = int(H*0.03)
        pygame.draw.rect(screen, (25,32,42), (lb_x, lb_y, int(W*0.30), int(H*0.028)*(len(ranked)+1)), border_radius=8)
        hdr = tiny_font.render("Лидеры", True, (255,240,140))
        screen.blit(hdr, (lb_x + 8, lb_y + 2))
        for idx, sn in enumerate(ranked):
            is_me = sn is player
            col = (150,255,170) if is_me else (240,240,240)
            line = tiny_font.render(f"{idx+1}. {sn.name} — {len(sn.pos)}", True, col)
            screen.blit(line, (lb_x + 8, lb_y + int(H*0.028)*(idx+1) + 2))

        sc = font.render(f"Счёт: {score_apples}   Яблок: {save['apples']}", True, (255,255,255))
        screen.blit(sc, (20, 20))

        if not player.alive:
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            overlay.fill((0,0,0,150))
            screen.blit(overlay, (0,0))
            go = big_font.render("Ты умер", True, (255,90,90))
            screen.blit(go, (W//2-go.get_width()//2, H//2-40))
            sc2 = font.render(f"Место: {death_rank}", True, (255,255,255))
            screen.blit(sc2, (W//2-sc2.get_width()//2, H//2+30))
            hint = small_font.render("Возврат в меню...", True, (220,220,220))
            screen.blit(hint, (W//2-hint.get_width()//2, H//2+90))

    pygame.display.flip()

save_game()
pygame.quit()
sys.exit()
