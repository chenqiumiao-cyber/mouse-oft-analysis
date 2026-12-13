# -*- coding: utf-8 -*-
"""
NEON RUSH · 霓虹极速
一个使用 Python + Tkinter 编写的霓虹风格赛车小游戏。
运行：python neon_rush.py
"""

import json
import math
import os
import random
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path

import tkinter as tk

try:
    import winsound
except ImportError:  # 非 Windows 平台也能安静地运行
    winsound = None

# ----------------------------------------------------------------------------
# 基础配置
# ----------------------------------------------------------------------------
W, H = 1120, 700
CX = W / 2
HORIZON = 238
ROAD_TOP_HALF = 46
ROAD_BOTTOM_HALF = 476
PLAYER_Z = 18.0
Z_HORIZON = 115.0
PLAYER_P = 1.0 - PLAYER_Z / Z_HORIZON
PLAYER_Y = HORIZON + (H - HORIZON) * (PLAYER_P ** 1.55)
PLAYER_HALF_W = 57
TARGET_FPS = 60

CYAN = "#00e5ff"
MAGENTA = "#ff2bd6"
ORANGE = "#ff933d"
LIME = "#b8ff3c"
WHITE = "#f8f6ff"
MUTED = "#8e7fa8"
DIM = "#3c2a52"
PANEL = "#0a0515"
BG = "#05020d"

TITLE_FONT = ("Bahnschrift", -88, "bold")
NUM_FONT = ("Bahnschrift", -46, "bold")
LABEL_FONT = ("Bahnschrift", -12, "bold")
CN_FONT = ("Microsoft YaHei UI", -13)
CN_BOLD = ("Microsoft YaHei UI", -14, "bold")
CN_SMALL = ("Microsoft YaHei UI", -11)

LANE_CENTERS = (-0.72, -0.24, 0.24, 0.72)
CAR_PALETTES = (
    ("#ff2b8f", "#4b0528", "#ffb8dc"),
    ("#1bccff", "#043042", "#bff8ff"),
    ("#ff9b3d", "#441704", "#ffd7a8"),
    ("#b8ff3c", "#294307", "#ecffc0"),
    ("#a66bff", "#2b0c54", "#e0ccff"),
    ("#ff5252", "#410707", "#ffc2c2"),
)


def clamp(value, low, high):
    return low if value < low else high if value > high else value


def lerp(a, b, t):
    return a + (b - a) * t


def hex_rgb(color):
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def mix(color_a, color_b, t):
    """在两个 #rrggbb 颜色之间插值。"""
    t = clamp(t, 0.0, 1.0)
    ar, ag, ab = hex_rgb(color_a)
    br, bg, bb = hex_rgb(color_b)
    return "#%02x%02x%02x" % (
        int(lerp(ar, br, t)),
        int(lerp(ag, bg, t)),
        int(lerp(ab, bb, t)),
    )


def screen_y(p):
    return HORIZON + (H - HORIZON) * (max(0.0, p) ** 1.55)


def road_half(p):
    return ROAD_TOP_HALF + (ROAD_BOTTOM_HALF - ROAD_TOP_HALF) * (max(0.0, p) ** 1.25)


def z_to_p(z):
    return 1.0 - z / Z_HORIZON


# ----------------------------------------------------------------------------
# 音效：用纯 Python 合成 WAV，然后交给 winsound 播放
# ----------------------------------------------------------------------------
class SoundSystem:
    def __init__(self):
        self.enabled = True
        self.available = False
        self.folder = Path(tempfile.gettempdir()) / "neon_rush_sfx_v3"
        self.files = {}
        if winsound is None:
            return
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            self._make_effects()
            self.available = True
        except Exception:
            self.available = False

    # -- 合成 ----------------------------------------------------------------
    def _write_wav(self, name, duration, func):
        path = self.folder / (name + ".wav")
        self.files[name] = str(path)
        if path.exists():
            return
        rate = 22050
        count = int(rate * duration)
        frames = bytearray()
        for i in range(count):
            t = i / rate
            value = func(t, duration, i, rate)
            value = clamp(value, -1.0, 1.0)
            frames += struct.pack("<h", int(value * 32767))
        with wave.open(str(path), "wb") as fh:
            fh.setnchannels(1)
            fh.setsampwidth(2)
            fh.setframerate(rate)
            fh.writeframes(bytes(frames))

    def _make_effects(self):
        def click(t, d, i, r):
            return 0.16 * math.sin(2 * math.pi * 880 * t) * math.exp(-t * 36)

        def count(t, d, i, r):
            return 0.22 * math.sin(2 * math.pi * 520 * t) * math.exp(-t * 9)

        def go(t, d, i, r):
            return (0.18 * math.sin(2 * math.pi * 880 * t)
                    + 0.08 * math.sin(2 * math.pi * 1320 * t)) * math.exp(-t * 6)

        def crash(t, d, i, r):
            noise = random.uniform(-1.0, 1.0)
            body = math.sin(2 * math.pi * (90 - 55 * t / d) * t)
            return (0.28 * noise + 0.3 * body) * math.exp(-t * 7.5)

        def pickup(t, d, i, r):
            freq = 720 + 950 * (t / d)
            env = math.sin(math.pi * clamp(t / d, 0, 1)) ** 0.5
            return 0.17 * math.sin(2 * math.pi * freq * t) * env

        def repair(t, d, i, r):
            freq = 520 + 500 * (t / d)
            return 0.13 * math.sin(2 * math.pi * freq * t) * math.exp(-t * 5)

        def nitro(t, d, i, r):
            noise = random.uniform(-1.0, 1.0)
            env = math.sin(math.pi * clamp(t / d, 0, 1))
            tone = math.sin(2 * math.pi * (110 + 220 * t / d) * t)
            return (0.14 * noise + 0.12 * tone) * env

        def gameover(t, d, i, r):
            freq = 390 - 250 * (t / d)
            return (0.2 * math.sin(2 * math.pi * freq * t)
                    + 0.08 * math.sin(2 * math.pi * freq * 0.5 * t)) * math.exp(-t * 1.4)

        self._write_wav("click", 0.08, click)
        self._write_wav("count", 0.20, count)
        self._write_wav("go", 0.40, go)
        self._write_wav("crash", 0.55, crash)
        self._write_wav("pickup", 0.20, pickup)
        self._write_wav("repair", 0.25, repair)
        self._write_wav("nitro", 0.55, nitro)
        self._write_wav("gameover", 0.85, gameover)

    # -- 播放 ----------------------------------------------------------------
    def play(self, name):
        if not (self.available and self.enabled):
            return
        path = self.files.get(name)
        if not path:
            return
        try:
            winsound.PlaySound(
                path,
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
        except Exception:
            pass

    def toggle(self):
        self.enabled = not self.enabled
        if not self.enabled and winsound is not None:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        return self.enabled


# ----------------------------------------------------------------------------
# 游戏主体
# ----------------------------------------------------------------------------
class TrafficCar:
    def __init__(self, uid, z, lane, palette, kind="sedan"):
        self.uid = uid
        self.z = z
        self.lane = lane
        self.target_u = LANE_CENTERS[lane]
        self.u = self.target_u
        self.palette = palette
        self.kind = kind
        self.base_w = 98 if kind == "sedan" else 112 if kind == "sport" else 124
        self.aspect = 1.88 if kind == "sedan" else 1.72 if kind == "sport" else 2.02
        self.speed_kmh = random.uniform(55, 112)
        self.lane_timer = random.uniform(2.5, 7.5)
        self.passed = False
        self.items = {}
        self.tag = "car%d" % uid
        self.w = 0
        self.h = 0
        self.x = 0
        self.y = 0
        self.scale = 0


class Pickup:
    def __init__(self, uid, z, lane, kind):
        self.uid = uid
        self.z = z
        self.u = LANE_CENTERS[lane]
        self.kind = kind
        self.items = []
        self.tag = "pickup%d" % uid
        self.x = 0
        self.y = 0
        self.scale = 0


class NeonRush:
    def __init__(self, root):
        self.root = root
        self.sound = SoundSystem()
        self.highscore_path = Path(__file__).with_name("neon_rush_best.json")
        self.best = self._load_best()
        self.state = "menu"
        self.paused_from = "playing"
        self.keys = set()
        self.menu_time = 0.0
        self.anim = 0.0
        self.last_tick = time.perf_counter()
        self.last_countdown_number = 4
        self.car_uid = 0
        self.pickup_uid = 0
        self.traffic = []
        self.pickups = []
        self.particles = []
        self.floats = []
        self.shake_time = 0.0
        self.shake_mag = 0.0
        self.shake_applied = (0, 0)
        self.flash_time = 0.0
        self.new_record = False
        self.gameover_delay = 0.0
        self.gameover_shown = False

        self._setup_window()
        self._init_scene_state()
        self._build_scene()
        self._build_motion()
        self._build_player()
        self._build_hud()
        self._build_menu()
        self._build_countdown()
        self._build_pause_overlay()
        self._build_gameover_overlay()
        self._bind_events()

        self.show_menu(initial=True)
        self.root.after(16, self.tick)

    # ---------------------------------------------------------------- window
    def _setup_window(self):
        self.root.title("NEON RUSH · 霓虹极速")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - W) // 2)
        y = max(0, (sh - H) // 2 - 18)
        self.root.geometry("%dx%d+%d+%d" % (W, H, x, y))
        self.canvas = tk.Canvas(
            self.root,
            width=W,
            height=H,
            bg=BG,
            highlightthickness=0,
            bd=0,
            takefocus=True,
        )
        self.canvas.pack(fill="both", expand=True)
        self.root.update_idletasks()
        self.root.lift()
        try:
            self.root.focus_force()
        except Exception:
            pass
        self.canvas.focus_set()

    def _init_scene_state(self):
        self.speed = 0.0
        self.visual_speed = 90.0
        self.road_scroll = 0.0
        self.score = 0.0
        self.distance_m = 0.0
        self.elapsed = 0.0
        self.health = 3
        self.nitro = 55.0
        self.boosting = False
        self.boost_cooldown = 0.0
        self.player_u = 0.0
        self.player_vx = 0.0
        self.player_tilt = 0.0
        self.invincible = 0.0
        self.countdown = 0.0
        self.go_timer = 0.0
        self.spawn_timer = 0.0
        self.pickup_timer = 4.0
        self.near_misses = 0
        self.overtakes = 0
        self.last_star_update = 0.0
        self.star_ids = []
        self.grid_ids = []
        self.dash_ids = []
        self.chevron_ids = []
        self.lamp_ids = []
        self.streak_ids = []
        self.streak_data = []
        self.player_visible = True
        self.player_state = "normal"
        self.flames_on = False
        self.hud_values = {}
        self.blink_on = True
        self.last_blink = -1
        self.player_render_x = CX
        self.player_render_y = PLAYER_Y

    # ------------------------------------------------------------- static art
    def _tag(self, *tags):
        return ("scene",) + tags

    def _build_scene(self):
        c = self.canvas
        # 天空渐变
        for i in range(42):
            t = i / 41
            y0 = HORIZON * t
            y1 = HORIZON * (i + 1) / 41 + 1
            color = mix("#03010a", "#351039", t ** 1.7)
            c.create_rectangle(0, y0, W, y1, fill=color, outline="",
                               tags=self._tag("sky"))

        # 星空
        random.seed(17)
        for _ in range(110):
            x = random.uniform(8, W - 8)
            y = random.uniform(8, HORIZON - 18)
            size = random.choice((1, 1, 1, 2, 2, 3))
            color = random.choice(("#ffffff", "#bdefff", "#ffd4f4", "#8d8cff"))
            item = c.create_oval(x, y, x + size, y + size, fill=color, outline="",
                                 tags=self._tag("star"))
            self.star_ids.append(item)

        # 落日
        sun_cx, sun_cy, radius = CX, 205, 107
        c.create_oval(sun_cx - radius - 40, sun_cy - radius - 40,
                      sun_cx + radius + 40, sun_cy + radius + 40,
                      fill="#1e0826", outline="", tags=self._tag("sun_glow"))
        c.create_oval(sun_cx - radius - 18, sun_cy - radius - 18,
                      sun_cx + radius + 18, sun_cy + radius + 18,
                      fill="#360d36", outline="", tags=self._tag("sun_glow"))
        strip = 4
        y = sun_cy - radius
        while y < HORIZON:
            dy = y + strip / 2 - sun_cy
            if abs(dy) < radius:
                dx = math.sqrt(max(0.0, radius * radius - dy * dy))
                progress = (y - (sun_cy - radius)) / (2 * radius)
                color = mix("#ffdf63", "#ff7d48", clamp(progress * 1.5, 0, 1))
                color = mix(color, "#ff2bd6", clamp((progress - 0.35) * 1.3, 0, 1))
                gap = y > 145 and (y - 145) % 13 < 2
                if not gap:
                    c.create_rectangle(sun_cx - dx, y, sun_cx + dx, y + strip,
                                       fill=color, outline="", tags=self._tag("sun"))
            y += strip

        # 远山
        c.create_polygon(
            0, HORIZON, 0, 196, 74, 170, 143, 204, 215, 178, 292, 216,
            353, 195, 412, 219, HORIZON, HORIZON,
            fill="#12081f", outline="", tags=self._tag("mountain"),
        )
        c.create_polygon(
            W, HORIZON, W, 184, 1053, 160, 991, 204, 921, 176, 862, 210,
            788, 187, 709, 219, HORIZON, HORIZON,
            fill="#12081f", outline="", tags=self._tag("mountain"),
        )

        # 城市天际线
        random.seed(31)
        x = -10
        while x < W + 10:
            bw = random.randint(22, 54)
            bh = random.randint(14, 76)
            top = HORIZON - bh
            color = random.choice(("#0b0615", "#0e0719", "#10081c"))
            c.create_rectangle(x, top, x + bw, HORIZON + 8, fill=color,
                               outline="", tags=self._tag("city"))
            if bh > 32 and random.random() < 0.8:
                for _ in range(random.randint(2, 7)):
                    wx = random.randint(x + 4, x + max(5, bw - 6))
                    wy = random.randint(top + 6, HORIZON - 5)
                    wc = random.choice(("#ffb35c", "#7ee8ff", "#ff6dcc"))
                    c.create_rectangle(wx, wy, wx + 2, wy + 3, fill=wc,
                                       outline="", tags=self._tag("city"))
            if bh > 62:
                c.create_line(x + bw / 2, top, x + bw / 2, top - 8,
                              fill="#5f2b68", tags=self._tag("city"))
                c.create_oval(x + bw / 2 - 2, top - 10, x + bw / 2 + 2, top - 6,
                              fill=MAGENTA, outline="", tags=self._tag("city"))
            x += bw + random.randint(1, 8)

        # 地平线与地面
        c.create_rectangle(0, HORIZON, W, H, fill="#07030e", outline="",
                           tags=self._tag("ground"))
        for i in range(7):
            y0 = HORIZON + (H - HORIZON) * (i / 7) ** 1.7
            y1 = HORIZON + (H - HORIZON) * ((i + 1) / 7) ** 1.7 + 1
            c.create_rectangle(0, y0, W, y1,
                               fill=mix("#07030e", "#0f0618", i / 7), outline="",
                               tags=self._tag("ground"))
        c.create_line(0, HORIZON, W, HORIZON, fill="#3e153f", width=7,
                      tags=self._tag("horizon_glow"))
        c.create_line(0, HORIZON, W, HORIZON, fill=MAGENTA, width=2,
                      tags=self._tag("horizon"))

        # 放射透视网格
        for i in range(-5, 15):
            x_end = i * 115 - 60
            c.create_line(CX, HORIZON, x_end, H, fill="#190825", width=1,
                          tags=self._tag("grid", "grid_radial"))

        # 随速度移动的横向网格
        for i in range(11):
            item = c.create_line(0, HORIZON, W, HORIZON, fill="#2b0c37", width=1,
                                 tags=self._tag("grid", "grid_h"))
            self.grid_ids.append(item)

        # 路肩
        for side in (-1, 1):
            pts = []
            samples = 30
            for i in range(samples + 1):
                p = i / samples
                yy = screen_y(p)
                half = road_half(p)
                outer = half + 10 + 22 * p
                pts.append((CX + side * outer, yy))
            for i in range(samples, -1, -1):
                p = i / samples
                yy = screen_y(p)
                half = road_half(p)
                pts.append((CX + side * half, yy))
            c.create_polygon([v for point in pts for v in point],
                             fill="#170a20", outline="", tags=self._tag("shoulder"))

        # 路面：分条绘制以营造远近层次
        self.road_ids = []
        strips = 34
        for i in range(strips):
            p0 = i / strips
            p1 = (i + 1) / strips
            y0 = screen_y(p0)
            y1 = screen_y(p1) + 1
            h0 = road_half(p0)
            h1 = road_half(p1)
            color = mix("#0a0613", "#1c0e28", clamp((p0 + 0.05) ** 0.75, 0, 1))
            item = c.create_polygon(
                CX - h0, y0, CX - h1, y1, CX + h1, y1, CX + h0, y0,
                fill=color, outline="", tags=self._tag("road"),
            )
            self.road_ids.append(item)

        # 路面边缘霓虹
        for side, color, glow in ((-1, CYAN, "#043744"), (1, MAGENTA, "#3d0735")):
            edge_pts = []
            for i in range(30):
                p = i / 29
                edge_pts.extend((CX + side * road_half(p), screen_y(p)))
            c.create_line(*edge_pts, fill=glow, width=11, smooth=True,
                          tags=self._tag("edge_glow"))
            c.create_line(*edge_pts, fill=color, width=3, smooth=True,
                          tags=self._tag("edge"))

        # 道路中央的微光
        center_pts = []
        for i in range(25):
            p = i / 24
            center_pts.extend((CX, screen_y(p)))
        c.create_line(*center_pts, fill="#13091c", width=30, smooth=True,
                      tags=self._tag("road_gloss"))

    # --------------------------------------------------------- moving scenery
    def _build_motion(self):
        c = self.canvas
        # 车道虚线
        for divider in (-0.5, 0.0, 0.5):
            for i in range(15):
                item = c.create_line(0, 0, 0, 0, fill="#dfefff", width=2,
                                     capstyle="round", tags=self._tag("dash"))
                self.dash_ids.append((divider, item))

        # 路边反光标
        for side in (-1, 1):
            for i in range(7):
                color = CYAN if side < 0 else MAGENTA
                item = c.create_line(0, 0, 0, 0, fill=color, width=2,
                                     capstyle="round", tags=self._tag("chevron"))
                self.chevron_ids.append((side, i, item))

        # 路灯（灯杆 + 光晕）
        for side in (-1, 1):
            for i in range(4):
                pole = c.create_line(0, 0, 0, 0, fill="#4b2459", width=2,
                                     tags=self._tag("lamp"))
                arm = c.create_line(0, 0, 0, 0, fill="#4b2459", width=2,
                                    tags=self._tag("lamp"))
                glow = c.create_oval(0, 0, 0, 0, fill="#3b0a37", outline="",
                                     tags=self._tag("lamp"))
                bulb = c.create_oval(0, 0, 0, 0, fill="#ff9cec", outline="",
                                     tags=self._tag("lamp"))
                self.lamp_ids.append((side, i, pole, arm, glow, bulb))

        # 高速掠过的光线
        random.seed(91)
        for i in range(26):
            x = random.uniform(12, 175) if i % 2 == 0 else random.uniform(W - 175, W - 12)
            y = random.uniform(HORIZON, H)
            length = random.uniform(28, 100)
            color = CYAN if i % 3 else MAGENTA
            item = c.create_line(x, y, x + random.uniform(-5, 5), y + length,
                                 fill=color, width=random.choice((1, 1, 2)),
                                 tags=self._tag("streak"))
            self.streak_ids.append(item)
            self.streak_data.append({
                "x": x,
                "y": y,
                "len": length,
                "speed": random.uniform(0.7, 1.7),
                "color": color,
            })

    # ---------------------------------------------------------------- player
    def _build_player(self):
        c = self.canvas
        self.player_items = []

        def add(kind, points, fill, outline="", width=0, smooth=False, flame=False):
            tags = ("scene", "player") + (("flame",) if flame else ())
            if kind == "oval":
                item = c.create_oval(*points, fill=fill, outline=outline,
                                     width=width, tags=tags)
            elif kind == "line":
                item = c.create_line(*points, fill=fill, width=width,
                                     capstyle="round", smooth=smooth, tags=tags)
            else:
                item = c.create_polygon(*points, fill=fill, outline=outline,
                                        width=width, smooth=smooth, tags=tags)
            self.player_items.append((item, kind, points, flame))
            return item

        # 底部光晕与影子
        add("oval", (-66, 28, 66, 98), "#051b20")
        add("oval", (-48, 47, 48, 98), "#00252d")
        add("oval", (-58, 68, 58, 103), "#020107")
        # 四只轮胎
        add("polygon", (-58, -51, -43, -51, -43, -5, -58, -5), "#030208")
        add("polygon", (43, -51, 58, -51, 58, -5, 43, -5), "#030208")
        add("polygon", (-58, 22, -43, 22, -43, 68, -58, 68), "#030208")
        add("polygon", (43, 22, 58, 22, 58, 68, 43, 68), "#030208")
        # 车身
        add("polygon",
            (-44, -90, 44, -90, 55, -58, 60, 0, 56, 62, 38, 88,
             -38, 88, -56, 62, -60, 0, -55, -58),
            "#087b91")
        add("polygon",
            (-42, -86, 42, -86, 52, -54, 56, 0, 52, 58, 35, 83,
             -35, 83, -52, 58, -56, 0, -52, -54),
            "#10c5e0", smooth=True)
        add("polygon",
            (-33, -67, 33, -67, 43, -24, 44, 29, 35, 60, -35, 60,
             -44, 29, -43, -24),
            "#086b86", smooth=True)
        # 座舱与玻璃
        add("polygon",
            (-30, -40, 30, -40, 37, 8, 30, 44, -30, 44, -37, 8),
            "#06121d", smooth=True)
        add("polygon",
            (-27, -34, 27, -34, 32, -3, -32, -3),
            "#20455c", smooth=True)
        add("polygon",
            (-24, 17, 24, 17, 19, 38, -19, 38),
            "#0d2b3c", smooth=True)
        add("line", (-28, -4, 28, -4), "#79e7ff", width=2)
        add("line", (0, -38, 0, 43), "#ff2bd6", width=4)
        add("line", (-40, 52, 40, 52), "#043845", width=8)
        add("line", (-35, 56, 35, 56), "#00e5ff", width=2)
        # 尾灯
        add("oval", (-35, 66, -12, 77), "#4d0318")
        add("oval", (12, 66, 35, 77), "#4d0318")
        add("oval", (-31, 68, -16, 75), "#ff315f")
        add("oval", (16, 68, 31, 75), "#ff315f")
        # 氮气火焰
        add("oval", (-24, 84, -4, 108), "#4d99ff", flame=True)
        add("oval", (4, 84, 24, 108), "#4d99ff", flame=True)
        add("polygon", (-21, 92, 0, 130, 21, 92), "#b8f8ff", flame=True)
        add("polygon", (-13, 93, 0, 116, 13, 93), "#ff3ee0", flame=True)

    # ------------------------------------------------------------------- HUD
    def _text_pair(self, x, y, text, font, fill, anchor="nw", tags=("hud",)):
        shadow = self.canvas.create_text(x + 2, y + 2, text=text, font=font,
                                         fill="#020106", anchor=anchor,
                                         tags=("ui",) + tags)
        main = self.canvas.create_text(x, y, text=text, font=font, fill=fill,
                                       anchor=anchor, tags=("ui",) + tags)
        return shadow, main

    def _build_hud(self):
        c = self.canvas
        self.hud_items = []

        # 左上：分数
        self._text_pair(30, 22, "SCORE / 得分", LABEL_FONT, CYAN)
        self.hud_score_shadow, self.hud_score = self._text_pair(
            30, 39, "0", ("Bahnschrift", -38, "bold"), WHITE)
        self.hud_best_shadow, self.hud_best = self._text_pair(
            30, 88, "BEST  0", ("Bahnschrift", -14, "bold"), MUTED)

        # 中间：距离
        self._text_pair(CX, 22, "DISTANCE / 距离", LABEL_FONT, "#9e8cb6",
                        anchor="n")
        self.hud_dist_shadow, self.hud_dist = self._text_pair(
            CX, 38, "0.00 KM", ("Bahnschrift", -22, "bold"), WHITE, anchor="n")

        # 右上：速度
        self._text_pair(W - 30, 22, "SPEED / 速度", LABEL_FONT, MAGENTA,
                        anchor="ne")
        self.hud_speed_shadow, self.hud_speed = self._text_pair(
            W - 30, 32, "0", ("Bahnschrift", -58, "bold"), WHITE, anchor="ne")
        self._text_pair(W - 31, 93, "KM/H", LABEL_FONT, MAGENTA, anchor="ne")
        self.speed_bar_bg = c.create_line(W - 208, 113, W - 30, 113,
                                          fill="#32153e", width=4, capstyle="round",
                                          tags=("ui", "hud"))
        self.speed_bar = c.create_line(W - 208, 113, W - 208, 113,
                                       fill=MAGENTA, width=4, capstyle="round",
                                       tags=("ui", "hud"))

        # 氮气条
        self._text_pair(30, 620, "NITRO / 氮气", LABEL_FONT, CYAN)
        c.create_rectangle(30, 641, 298, 655, fill="#0a101a", outline="#3c4657",
                           width=1, tags=("ui", "hud"))
        self.nitro_bar = c.create_rectangle(33, 644, 33, 652, fill=CYAN,
                                            outline="", tags=("ui", "hud"))
        for i in range(1, 10):
            xx = 30 + 268 * i / 10
            c.create_line(xx, 642, xx, 654, fill="#111a25", width=1,
                          tags=("ui", "hud"))
        self._text_pair(303, 636, "SPACE", ("Bahnschrift", -11, "bold"), MUTED)

        # 护盾
        self._text_pair(W - 30, 620, "HULL / 护盾", LABEL_FONT, MAGENTA,
                        anchor="ne")
        self.health_items = []
        for i in range(3):
            x0 = W - 30 - (2 - i) * 38
            item = c.create_polygon(
                x0 + 13, 643, x0 + 25, 648, x0 + 25, 660, x0 + 13, 667,
                x0 + 1, 660, x0 + 1, 648,
                fill=CYAN, outline="#bffaff", width=1, tags=("ui", "hud"),
            )
            self.health_items.append(item)

        # 加速倍率
        self.mult_shadow, self.mult_text = self._text_pair(
            W - 30, 128, "×2  NITRO", ("Bahnschrift", -18, "bold"),
            MAGENTA, anchor="ne")

        self.pause_hint_shadow, self.pause_hint = self._text_pair(
            CX, 682, "P / ESC 暂停    ·    M 静音", ("Bahnschrift", -11),
            "#55456d", anchor="s")
        self._set_group("hud", "hidden")

    # ------------------------------------------------------------------ menu
    def _build_menu(self):
        c = self.canvas
        self.menu_items = []
        tags = ("ui", "menu")

        # 左上小标识
        c.create_line(38, 42, 94, 42, fill=MAGENTA, width=2, tags=tags)
        c.create_text(38, 52, text="PYTHON ARCADE", font=("Bahnschrift", -12, "bold"),
                      fill="#a56dbd", anchor="nw", tags=tags)
        c.create_text(W - 38, 52, text="SYSTEM ONLINE", font=("Bahnschrift", -11, "bold"),
                      fill="#447d84", anchor="ne", tags=tags)

        # 标题的色差与发光层
        self.menu_title_cyan = c.create_text(CX - 4, 125, text="NEON RUSH",
                                             font=TITLE_FONT, fill="#017f93",
                                             tags=tags)
        self.menu_title_mag = c.create_text(CX + 4, 125, text="NEON RUSH",
                                            font=TITLE_FONT, fill="#b20d86",
                                            tags=tags)
        self.menu_title = c.create_text(CX, 125, text="NEON RUSH", font=TITLE_FONT,
                                        fill=WHITE, tags=tags)
        c.create_text(CX, 200, text="霓 虹 极 速", font=("Microsoft YaHei UI", -22, "bold"),
                      fill="#ffb9f0", tags=tags)
        c.create_text(CX, 225, text="DODGE  ·  DRIFT  ·  BOOST", font=("Bahnschrift", -12, "bold"),
                      fill="#826996", tags=tags)

        self.menu_prompt_shadow, self.menu_prompt = self._text_pair(
            CX, 276, "按  ENTER  或  点击屏幕  发车", CN_BOLD, CYAN,
            anchor="n", tags=("ui", "menu"))

        # 操作面板
        c.create_rectangle(300, 326, 820, 540, fill="#080411", outline="#39164c",
                           width=1, tags=tags)
        c.create_line(300, 326, 430, 326, fill=MAGENTA, width=2, tags=tags)
        c.create_line(690, 540, 820, 540, fill=CYAN, width=2, tags=tags)
        c.create_text(324, 346, text="操作说明  /  CONTROLS", font=("Bahnschrift", -13, "bold"),
                      fill="#c58fda", anchor="nw", tags=tags)
        rows = (
            ("← →  /  A D", "转向，穿梭于车流之间", CYAN),
            ("↑ ↓  /  W S", "加速 / 刹车", WHITE),
            ("SPACE", "氮气加速，分数 ×2", MAGENTA),
            ("P / ESC", "暂停比赛", "#a08bb2"),
            ("M", "开启 / 关闭音效", "#a08bb2"),
        )
        y = 380
        for key, desc, color in rows:
            c.create_text(326, y, text=key, font=("Bahnschrift", -15, "bold"),
                          fill=color, anchor="nw", tags=tags)
            c.create_text(496, y + 1, text=desc, font=CN_SMALL,
                          fill="#b9abc8", anchor="nw", tags=tags)
            y += 28
        c.create_text(324, 511, text="擦身超车可以补充氮气 · 撞击会损失护盾",
                      font=CN_SMALL, fill="#6e5a84", anchor="nw", tags=tags)

        self.menu_best_shadow, self.menu_best = self._text_pair(
            CX, 573, "最高分  BEST   0", ("Microsoft YaHei UI", -14, "bold"),
            "#ffd46b", anchor="n", tags=("ui", "menu"))
        self.menu_record = c.create_text(CX, 596, text="", font=("Bahnschrift", -11, "bold"),
                                         fill=MAGENTA, tags=tags)
        c.create_text(CX, 678, text="M 静音    ·    ESC 暂停    ·    ENTER 开始",
                      font=("Bahnschrift", -11), fill="#4f3e63", anchor="s",
                      tags=tags)

    # ------------------------------------------------------------- countdown
    def _build_countdown(self):
        c = self.canvas
        tags = ("ui", "countdown")
        self.cd_ring_glow = c.create_oval(CX - 106, 282, CX + 106, 484,
                                          outline="#3d0b38", width=10, tags=tags)
        self.cd_ring = c.create_oval(CX - 96, 292, CX + 96, 474,
                                     outline=MAGENTA, width=2, tags=tags)
        self.cd_ring2 = c.create_oval(CX - 118, 274, CX + 118, 492,
                                      outline="#0e4751", width=1, tags=tags)
        self.cd_shadow = c.create_text(CX + 5, 383, text="3",
                                       font=("Bahnschrift", -150, "bold"),
                                       fill="#09020d", tags=tags)
        self.cd_text = c.create_text(CX, 378, text="3",
                                     font=("Bahnschrift", -150, "bold"),
                                     fill=WHITE, tags=tags)
        c.create_text(CX, 458, text="准 备 发 车", font=CN_BOLD,
                      fill="#d8a9ff", tags=tags)
        self.cd_hint = c.create_text(CX, 494, text="HOLD  SPACE  FOR  BOOST",
                                     font=("Bahnschrift", -10, "bold"),
                                     fill="#684c78", tags=tags)
        self.go_text = c.create_text(CX, 360, text="GO!", font=("Bahnschrift", -150, "bold"),
                                     fill=CYAN, tags=("ui", "go"))
        c.itemconfigure("go", state="hidden")
        self._set_group("countdown", "hidden")

    # ------------------------------------------------------------ pause UI
    def _build_pause_overlay(self):
        c = self.canvas
        tags = ("ui", "pause")
        c.create_rectangle(0, 0, W, H, fill="#030109", outline="", stipple="gray50",
                           tags=tags)
        c.create_rectangle(340, 252, 780, 476, fill="#0a0516", outline="#4b1c5f",
                           width=1, tags=tags)
        c.create_text(CX, 300, text="已 暂 停", font=("Microsoft YaHei UI", -34, "bold"),
                      fill=WHITE, tags=tags)
        c.create_text(CX, 346, text="PAUSED", font=("Bahnschrift", -18, "bold"),
                      fill=MAGENTA, tags=tags)
        c.create_line(CX - 110, 382, CX + 110, 382, fill="#3a1b4b", tags=tags)
        c.create_text(CX, 404, text="P / ESC  继续        R  重新开始", font=CN_FONT,
                      fill="#b3a2c4", tags=tags)
        c.create_text(CX, 447, text="按  ENTER  返回主菜单", font=CN_SMALL,
                      fill="#6c587e", tags=tags)
        self._set_group("pause", "hidden")

    def _build_gameover_overlay(self):
        c = self.canvas
        tags = ("ui", "gameover")
        c.create_rectangle(0, 0, W, H, fill="#030109", outline="", stipple="gray50",
                           tags=tags)
        c.create_rectangle(292, 154, 828, 580, fill="#080411", outline="#701b58",
                           width=1, tags=tags)
        c.create_line(292, 154, 520, 154, fill=MAGENTA, width=3, tags=tags)
        c.create_line(600, 580, 828, 580, fill=CYAN, width=2, tags=tags)
        c.create_text(CX, 195, text="比 赛 结 束", font=("Microsoft YaHei UI", -30, "bold"),
                      fill=WHITE, tags=tags)
        c.create_text(CX, 234, text="GAME OVER", font=("Bahnschrift", -14, "bold"),
                      fill="#8e6a99", tags=tags)
        self.go_newrecord = c.create_text(CX, 270, text="★  NEW RECORD  ★",
                                          font=("Bahnschrift", -15, "bold"),
                                          fill="#ffd45e", tags=tags)
        c.itemconfigure(self.go_newrecord, state="hidden")
        self.go_score_shadow, self.go_score = self._text_pair(
            CX, 300, "0", ("Bahnschrift", -58, "bold"), WHITE,
            anchor="n", tags=("ui", "gameover"))
        c.create_text(CX, 370, text="FINAL SCORE / 最终得分",
                      font=("Bahnschrift", -11, "bold"), fill="#8a7298",
                      anchor="n", tags=tags)
        self.go_stats = c.create_text(CX, 415, text="", font=CN_FONT,
                                      fill="#a596b5", tags=tags)
        self.go_best = c.create_text(CX, 460, text="", font=("Bahnschrift", -14, "bold"),
                                     fill="#ffd46b", tags=tags)
        self.go_prompt_shadow, self.go_prompt = self._text_pair(
            CX, 507, "按  ENTER  再战一局", CN_BOLD, CYAN,
            anchor="n", tags=("ui", "gameover"))
        c.create_text(CX, 548, text="ESC  返回主菜单", font=CN_SMALL,
                      fill="#68557a", tags=tags)
        self._set_group("gameover", "hidden")

    # ----------------------------------------------------------------- events
    def _bind_events(self):
        self.root.bind("<KeyPress>", self._on_key_down)
        self.root.bind("<KeyRelease>", self._on_key_up)
        self.canvas.bind("<Button-1>", self._on_click)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<FocusOut>", self._on_focus_out)

    def _on_key_down(self, event):
        key = event.keysym.lower()
        if key in ("shift_l", "shift_r"):
            key = "shift"
        self.keys.add(key)

        if key == "m":
            on = self.sound.toggle()
            if self.state == "menu":
                self.canvas.itemconfigure(self.menu_record,
                                          text="音效：开" if on else "音效：关")
            return

        if self.state == "menu":
            if key in ("return", "space", "kp_enter"):
                self.start_game()
            return

        if self.state == "countdown" or self.state == "playing":
            if key in ("p", "escape"):
                self.pause_game()
            elif key == "r" and self.state == "playing":
                self.start_game()
            return

        if self.state == "paused":
            if key in ("p", "escape"):
                self.resume_game()
            elif key in ("return", "kp_enter"):
                self.show_menu()
            elif key == "r":
                self.start_game()
            return

        if self.state == "gameover":
            if key in ("return", "kp_enter", "r", "space"):
                if self.gameover_shown:
                    self.start_game()
            elif key == "escape":
                self.show_menu()
            return

    def _on_key_up(self, event):
        key = event.keysym.lower()
        if key in ("shift_l", "shift_r"):
            key = "shift"
        self.keys.discard(key)

    def _on_click(self, _event):
        if self.state == "menu":
            self.start_game()
        elif self.state == "gameover" and self.gameover_shown:
            self.start_game()
        elif self.state == "paused":
            self.resume_game()

    def _on_focus_out(self, _event):
        if self.state in ("playing", "countdown"):
            self.pause_game()

    def _on_close(self):
        self._save_best()
        try:
            self.root.destroy()
        except Exception:
            pass

    # ------------------------------------------------------------ group helper
    def _set_group(self, group, state):
        try:
            self.canvas.itemconfigure(group, state=state)
        except Exception:
            pass

    # ----------------------------------------------------------- high score
    def _load_best(self):
        try:
            with open(self.highscore_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return int(data.get("best", 0))
        except Exception:
            return 0

    def _save_best(self):
        try:
            with open(self.highscore_path, "w", encoding="utf-8") as fh:
                json.dump({"best": int(self.best)}, fh)
        except Exception:
            pass

    # ------------------------------------------------------------ state flow
    def show_menu(self, initial=False):
        self.state = "menu"
        self._clear_dynamic()
        self._set_group("hud", "hidden")
        self._set_group("pause", "hidden")
        self._set_group("gameover", "hidden")
        self._set_group("countdown", "hidden")
        self._set_group("go", "hidden")
        self._set_group("menu", "normal")
        self.player_visible = True
        self._set_player_state("normal")
        self.menu_time = 0.0
        self.speed = 0.0
        self.visual_speed = 88.0
        self.player_u = 0.0
        self.player_vx = 0.0
        self.player_tilt = 0.0
        self.health = 3
        self.nitro = 55.0
        self.keys.clear()
        self.canvas.itemconfigure(self.menu_best, text="最高分  BEST   %s" % f"{self.best:,}")
        self.canvas.itemconfigure(self.menu_best_shadow,
                                  text="最高分  BEST   %s" % f"{self.best:,}")
        self._populate_menu()
        if not initial:
            self.sound.play("click")

    def _populate_menu(self):
        # 菜单里的装饰车流
        for _ in range(6):
            self._spawn_traffic(z=random.uniform(28, 112), menu=True)
        self._spawn_pickup(z=random.uniform(40, 90), menu=True)

    def start_game(self):
        self._clear_dynamic()
        self.state = "countdown"
        self.countdown = 3.35
        self.last_countdown_number = 4
        self.go_timer = 0.0
        self.score = 0.0
        self.distance_m = 0.0
        self.elapsed = 0.0
        self.health = 3
        self.nitro = 55.0
        self.boosting = False
        self.boost_cooldown = 0.0
        self.speed = 0.0
        self.visual_speed = 0.0
        self.player_u = 0.0
        self.player_vx = 0.0
        self.player_tilt = 0.0
        self.invincible = 0.0
        self.spawn_timer = 1.0
        self.pickup_timer = 3.8
        self.near_misses = 0
        self.overtakes = 0
        self.shake_time = 0.0
        self.flash_time = 0.0
        self.new_record = False
        self.gameover_shown = False
        self.gameover_delay = 0.0
        self.player_visible = True
        self._set_player_state("normal")
        self.keys.clear()
        self._set_group("menu", "hidden")
        self._set_group("pause", "hidden")
        self._set_group("gameover", "hidden")
        self._set_group("hud", "normal")
        self._set_group("countdown", "normal")
        self._set_group("go", "hidden")
        self.canvas.itemconfigure(self.cd_text, text="3")
        self.canvas.itemconfigure(self.cd_shadow, text="3")
        self._set_group("hud", "normal")
        self.canvas.tag_raise("ui")
        self._spawn_traffic(z=88, lanes=(0, 3), menu=True)
        self.sound.play("count")

    def pause_game(self):
        if self.state not in ("playing", "countdown"):
            return
        self.paused_from = self.state
        self.state = "paused"
        self._set_group("pause", "normal")
        self.canvas.tag_raise("ui")
        self.sound.play("click")

    def resume_game(self):
        if self.state != "paused":
            return
        self.state = self.paused_from
        self._set_group("pause", "hidden")
        self.sound.play("click")

    def end_game(self):
        if self.state == "gameover":
            return
        self.state = "gameover"
        self.gameover_delay = 0.85
        self.gameover_shown = False
        self.new_record = self.score > self.best
        if self.new_record:
            self.best = int(self.score)
            self._save_best()
        self.player_visible = False
        self._set_player_state("hidden")
        self._set_group("countdown", "hidden")
        self._set_group("go", "hidden")
        self.boosting = False
        self.shake_time = 0.55
        self.shake_mag = 16
        self.flash_time = 0.2
        self.burst(self.player_render_x, self.player_render_y, 60, big=True)
        self.sound.play("gameover")

    def _finish_gameover(self):
        self.gameover_shown = True
        self._set_group("gameover", "normal")
        self.canvas.tag_raise("ui")
        score_text = f"{int(self.score):,}"
        self.canvas.itemconfigure(self.go_score, text=score_text)
        self.canvas.itemconfigure(self.go_score_shadow, text=score_text)
        self.canvas.itemconfigure(
            self.go_stats,
            text="距离  %.2f KM    擦身  %d    超车  %d" % (
                self.distance_m / 1000.0, self.near_misses, self.overtakes),
        )
        self.canvas.itemconfigure(
            self.go_best,
            text="最高分  BEST   %s" % f"{self.best:,}",
        )
        if self.new_record:
            self.canvas.itemconfigure(self.go_newrecord, state="normal")
        else:
            self.canvas.itemconfigure(self.go_newrecord, state="hidden")

    # ------------------------------------------------------------- dynamic
    def _clear_dynamic(self):
        for car in self.traffic:
            self.canvas.delete(car.tag)
        self.traffic.clear()
        for pickup in self.pickups:
            self.canvas.delete(pickup.tag)
        self.pickups.clear()
        for p in self.particles:
            try:
                self.canvas.delete(p["item"])
            except Exception:
                pass
        self.particles.clear()
        for f in self.floats:
            try:
                self.canvas.delete(f["item"])
            except Exception:
                pass
        self.floats.clear()
        if self.shake_applied != (0, 0):
            self.canvas.move("scene", -self.shake_applied[0], -self.shake_applied[1])
            self.shake_applied = (0, 0)

    def _spawn_traffic(self, z=None, lanes=None, menu=False):
        if len(self.traffic) >= 10:
            return
        lane = random.choice(lanes) if lanes else random.randrange(4)
        new_z = z if z is not None else random.uniform(100, 114)
        for car in self.traffic:
            if car.lane == lane and car.z > new_z - 12 and car.z < new_z + 18:
                return
        self.car_uid += 1
        kind = random.choices(("sedan", "sport", "truck"), (0.55, 0.30, 0.15))[0]
        car = TrafficCar(self.car_uid, new_z, lane,
                         random.choice(CAR_PALETTES), kind)
        car.speed_kmh = random.uniform(52, 108)
        if menu:
            car.speed_kmh = random.uniform(35, 90)
        self.traffic.append(car)
        self._create_car_visual(car)

    def _spawn_pickup(self, z=None, menu=False):
        if len(self.pickups) >= 3:
            return
        lane = random.randrange(4)
        kind = "nitro" if random.random() < 0.72 else "repair"
        self.pickup_uid += 1
        pickup = Pickup(self.pickup_uid, z if z is not None else 114.0, lane, kind)
        self.pickups.append(pickup)
        self._create_pickup_visual(pickup)

    # ------------------------------------------------------------- car visuals
    def _create_car_visual(self, car):
        c = self.canvas
        tag = car.tag
        tags = ("scene", "traffic", tag)
        body, dark, accent = car.palette
        prev = car.items
        prev["shadow"] = c.create_oval(0, 0, 0, 0, fill="#020107", outline="",
                                       tags=tags)
        for key in ("wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"):
            prev[key] = c.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, fill="#05040a",
                                         outline="", tags=tags)
        prev["body_glow"] = c.create_polygon(0, 0, 0, 0, fill=dark, outline="",
                                             smooth=True, tags=tags)
        prev["body"] = c.create_polygon(0, 0, 0, 0, fill=body, outline=accent,
                                        width=1, smooth=True, tags=tags)
        prev["roof"] = c.create_polygon(0, 0, 0, 0, fill=dark, outline="",
                                        smooth=True, tags=tags)
        prev["glass"] = c.create_polygon(0, 0, 0, 0, fill="#07131d", outline="",
                                         smooth=True, tags=tags)
        prev["tail_l"] = c.create_oval(0, 0, 0, 0, fill="#ff274f", outline="",
                                       tags=tags)
        prev["tail_r"] = c.create_oval(0, 0, 0, 0, fill="#ff274f", outline="",
                                       tags=tags)
        prev["spoiler"] = c.create_line(0, 0, 0, 0, fill=accent, width=2,
                                        capstyle="round", tags=tags)

    def _update_car_visual(self, car):
        c = self.canvas
        x, y, w, h = car.x, car.y, car.w, car.h
        if w < 1 or h < 1:
            return
        items = car.items
        c.coords(items["shadow"], x - w * 0.55, y + h * 0.38,
                 x + w * 0.55, y + h * 0.50)
        # 轮胎
        wheel_w = w * 0.10
        wheel_h = h * 0.19
        for key, sx, sy in (
            ("wheel_fl", -0.43, -0.25), ("wheel_fr", 0.43, -0.25),
            ("wheel_rl", -0.43, 0.25), ("wheel_rr", 0.43, 0.25),
        ):
            wx = x + sx * w
            wy = y + sy * h
            c.coords(items[key], wx - wheel_w, wy - wheel_h,
                     wx + wheel_w, wy - wheel_h,
                     wx + wheel_w, wy + wheel_h,
                     wx - wheel_w, wy + wheel_h)
        if car.kind == "truck":
            body_pts = (
                x - w * 0.47, y + h * 0.48,
                x - w * 0.51, y - h * 0.31,
                x - w * 0.42, y - h * 0.50,
                x + w * 0.42, y - h * 0.50,
                x + w * 0.51, y - h * 0.31,
                x + w * 0.47, y + h * 0.48,
            )
        else:
            body_pts = (
                x - w * 0.44, y + h * 0.48,
                x - w * 0.50, y + h * 0.16,
                x - w * 0.42, y - h * 0.30,
                x - w * 0.26, y - h * 0.50,
                x + w * 0.26, y - h * 0.50,
                x + w * 0.42, y - h * 0.30,
                x + w * 0.50, y + h * 0.16,
                x + w * 0.44, y + h * 0.48,
            )
        c.coords(items["body_glow"], *body_pts)
        inner = []
        for i in range(0, len(body_pts), 2):
            dx = body_pts[i] - x
            dy = body_pts[i + 1] - y
            inner.extend((x + dx * 0.93, y + dy * 0.93))
        c.coords(items["body"], *inner)

        if car.kind == "truck":
            roof_pts = (x - w * 0.37, y - h * 0.38,
                        x + w * 0.37, y - h * 0.38,
                        x + w * 0.39, y + h * 0.30,
                        x - w * 0.39, y + h * 0.30)
            c.coords(items["roof"], *roof_pts)
            c.coords(items["glass"], x - 1, y, x + 1, y + 1)
            c.itemconfigure(items["glass"], state="hidden")
        else:
            roof_pts = (x - w * 0.30, y - h * 0.37,
                        x + w * 0.30, y - h * 0.37,
                        x + w * 0.36, y + h * 0.06,
                        x + w * 0.24, y + h * 0.27,
                        x - w * 0.24, y + h * 0.27,
                        x - w * 0.36, y + h * 0.06)
            c.coords(items["roof"], *roof_pts)
            glass_pts = (x - w * 0.24, y + h * 0.10,
                         x + w * 0.24, y + h * 0.10,
                         x + w * 0.18, y + h * 0.29,
                         x - w * 0.18, y + h * 0.29)
            c.coords(items["glass"], *glass_pts)
            c.itemconfigure(items["glass"], state="normal")
        light_w = max(2.0, w * 0.17)
        light_h = max(1.5, h * 0.035)
        light_y = y + h * 0.41
        c.coords(items["tail_l"], x - w * 0.30 - light_w / 2, light_y - light_h / 2,
                 x - w * 0.30 + light_w / 2, light_y + light_h / 2)
        c.coords(items["tail_r"], x + w * 0.30 - light_w / 2, light_y - light_h / 2,
                 x + w * 0.30 + light_w / 2, light_y + light_h / 2)
        c.coords(items["spoiler"], x - w * 0.34, y + h * 0.33,
                 x + w * 0.34, y + h * 0.33)
        width = max(1, int(round(car.scale * 2.2)))
        c.itemconfigure(items["body"], width=width)
        c.itemconfigure(items["spoiler"], width=max(1, width))

    # ---------------------------------------------------------- pickup visual
    def _create_pickup_visual(self, pickup):
        c = self.canvas
        tags = ("scene", "pickup", pickup.tag)
        color = "#59f7ff" if pickup.kind == "nitro" else "#8dff5a"
        glow = "#0a4c52" if pickup.kind == "nitro" else "#244f13"
        pickup.items = [
            c.create_oval(0, 0, 0, 0, fill=glow, outline="", tags=tags),
            c.create_polygon(0, 0, 0, 0, fill=color, outline="#eaffff",
                             width=1, tags=tags),
            c.create_polygon(0, 0, 0, 0, fill="#ffffff", outline="", tags=tags),
        ]

    def _update_pickup_visual(self, pickup):
        c = self.canvas
        size = pickup.scale * 20
        if size < 0.5:
            return
        x, y = pickup.x, pickup.y
        pulse = 1.0 + 0.10 * math.sin(self.anim * 8 + pickup.uid)
        size *= pulse
        c.coords(pickup.items[0], x - size * 1.7, y - size * 1.7,
                 x + size * 1.7, y + size * 1.7)
        angle = self.anim * 2.0 + pickup.uid
        pts = []
        for i in range(4):
            a = angle + i * math.pi / 2
            pts.extend((x + math.cos(a) * size, y + math.sin(a) * size * 1.25))
        c.coords(pickup.items[1], *pts)
        inner = []
        for i in range(4):
            a = angle + math.pi / 4 + i * math.pi / 2
            inner.extend((x + math.cos(a) * size * 0.42,
                          y + math.sin(a) * size * 0.52))
        c.coords(pickup.items[2], *inner)

    # ------------------------------------------------------------- particles
    def burst(self, x, y, count=24, big=False):
        colors = ("#fff6c4", "#ffd15c", "#ff7b32", "#ff2b5b",
                  "#ffb8f0", "#6ceaff")
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(60, 440 if big else 260)
            life = random.uniform(0.35, 1.05)
            size = random.uniform(1.5, 5.5 if big else 3.6)
            color = random.choice(colors)
            item = self.canvas.create_oval(x - size, y - size, x + size, y + size,
                                           fill=color, outline="",
                                           tags=("scene", "particle", "fx"))
            self.particles.append({
                "x": x, "y": y,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - (50 if big else 0),
                "life": life, "max_life": life,
                "size": size, "color": color, "item": item,
                "drag": random.uniform(1.8, 3.6),
            })
        if len(self.particles) > 240:
            for p in self.particles[:-240]:
                self.canvas.delete(p["item"])
            self.particles = self.particles[-240:]

    def add_float(self, x, y, text, color=CYAN, size=-18):
        shadow = self.canvas.create_text(x + 2, y + 2, text=text,
                                         font=("Microsoft YaHei UI", size, "bold"),
                                         fill="#06030b",
                                         tags=("scene", "floattext", "fx"))
        item = self.canvas.create_text(x, y, text=text,
                                       font=("Microsoft YaHei UI", size, "bold"),
                                       fill=color,
                                       tags=("scene", "floattext", "fx"))
        self.floats.append({
            "item": item, "shadow": shadow, "text": text,
            "x": x, "y": y, "life": 1.05, "max_life": 1.05,
            "color": color,
        })
        self.canvas.tag_raise("fx")

    # ------------------------------------------------------------- game update
    def tick(self):
        now = time.perf_counter()
        dt = now - self.last_tick
        self.last_tick = now
        dt = clamp(dt, 0.0, 0.05)
        self.anim += dt
        try:
            self.update(dt)
            self.render()
        except Exception:
            # 即使发生异常也不要让窗口直接消失，便于定位问题
            import traceback
            traceback.print_exc()
            self.root.after(50, self.tick)
            return
        self.root.after(16, self.tick)

    def update(self, dt):
        if self.state == "paused":
            return
        self._update_blink(dt)
        self._update_particles(dt)
        self._update_floats(dt)
        self._update_stars()

        if self.state == "menu":
            self._update_menu(dt)
        elif self.state == "countdown":
            self._update_countdown(dt)
        elif self.state == "playing":
            self._update_playing(dt)
        elif self.state == "gameover":
            self._update_gameover(dt)

        if self.flash_time > 0:
            self.flash_time = max(0.0, self.flash_time - dt)
        if self.shake_time > 0:
            self.shake_time = max(0.0, self.shake_time - dt)

    def _update_blink(self, dt):
        phase = int(self.anim * 2.2)
        if phase != self.last_blink:
            self.last_blink = phase
            self.blink_on = not self.blink_on
            if self.state == "menu":
                color = CYAN if self.blink_on else "#2d7880"
                self.canvas.itemconfigure(self.menu_prompt, fill=color)
            elif self.state == "gameover" and self.gameover_shown:
                color = CYAN if self.blink_on else "#2d7880"
                self.canvas.itemconfigure(self.go_prompt, fill=color)

    def _update_stars(self):
        if self.anim - self.last_star_update < 0.28:
            return
        self.last_star_update = self.anim
        for _ in range(8):
            item = random.choice(self.star_ids)
            self.canvas.itemconfigure(
                item, fill=random.choice(("#ffffff", "#bdefff", "#ffd4f4",
                                          "#6e78d9", "#8466a8")),
            )

    def _update_menu(self, dt):
        self.menu_time += dt
        self.visual_speed = 88.0
        self.road_scroll += (88 * 0.11 + 4) * dt
        self.player_u = math.sin(self.menu_time * 0.55) * 0.055
        self.player_vx = math.cos(self.menu_time * 0.55) * 0.055 * 400
        self.player_tilt = self.player_vx / 7000

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._spawn_traffic(menu=True)
            self.spawn_timer = random.uniform(0.8, 1.7)
        for car in self.traffic:
            car.z -= (88 * 0.11 + 4) * random.uniform(0.72, 1.0) * dt
        self.traffic = [car for car in self.traffic if car.z > -3]
        self._clean_cars()
        for pickup in self.pickups:
            pickup.z -= (88 * 0.11 + 4) * dt
        self.pickups = [p for p in self.pickups if p.z > -3]
        self._clean_pickups()

        # 标题偶尔抖动一下
        if random.random() < dt * 5:
            offset = random.choice((-4, -2, 2, 4))
            self.canvas.coords(self.menu_title_cyan, CX - 4 + offset, 125)
            self.canvas.coords(self.menu_title_mag, CX + 4 - offset, 125)
        else:
            self.canvas.coords(self.menu_title_cyan, CX - 4, 125)
            self.canvas.coords(self.menu_title_mag, CX + 4, 125)

    def _update_countdown(self, dt):
        self.countdown -= dt
        self.visual_speed = 0.0
        number = int(math.ceil(self.countdown))
        if number != self.last_countdown_number:
            self.last_countdown_number = number
            if 1 <= number <= 3:
                self.sound.play("count")
                self.canvas.itemconfigure(self.cd_text, text=str(number))
                self.canvas.itemconfigure(self.cd_shadow, text=str(number))
        frac = self.countdown - math.floor(self.countdown)
        scale = 1.0 + 0.10 * (1.0 - frac)
        size = int(150 * scale)
        self.canvas.itemconfigure(self.cd_text, font=("Bahnschrift", -size, "bold"))
        self.canvas.itemconfigure(self.cd_shadow, font=("Bahnschrift", -size, "bold"))
        if self.countdown <= 0:
            self.state = "playing"
            self.speed = 62.0
            self.elapsed = 0.0
            self.spawn_timer = 1.2
            self._set_group("countdown", "hidden")
            self._set_group("go", "normal")
            self.go_timer = 0.75
            self.sound.play("go")

    def _update_player_controls(self, dt):
        left = ("left" in self.keys) or ("a" in self.keys)
        right = ("right" in self.keys) or ("d" in self.keys)
        steer = (1 if right else 0) - (1 if left else 0)
        max_vx = 660.0
        if steer:
            self.player_vx += steer * 3600.0 * dt
            self.player_vx = clamp(self.player_vx, -max_vx, max_vx)
        else:
            self.player_vx *= math.exp(-8.0 * dt)
        self.player_u += self.player_vx * dt / 410.0
        limit = 0.84
        if self.player_u < -limit:
            self.player_u = -limit
            self.player_vx = 0
        elif self.player_u > limit:
            self.player_u = limit
            self.player_vx = 0
        target_tilt = clamp(self.player_vx / max_vx, -1, 1) * 0.12
        self.player_tilt += (target_tilt - self.player_tilt) * min(1.0, dt * 12)

    def _update_playing(self, dt):
        self.elapsed += dt
        self._update_player_controls(dt)

        up = ("up" in self.keys) or ("w" in self.keys)
        down = ("down" in self.keys) or ("s" in self.keys)
        want_boost = ("space" in self.keys) and self.nitro > 0.0
        if want_boost and not self.boosting and self.boost_cooldown <= 0 and self.nitro > 8:
            self.boosting = True
            self.sound.play("nitro")
        if self.boosting:
            if not want_boost:
                self.boosting = False
            else:
                self.nitro -= 29.0 * dt
                if self.nitro <= 0:
                    self.nitro = 0.0
                    self.boosting = False
                    self.boost_cooldown = 1.2
        if self.boost_cooldown > 0:
            self.boost_cooldown = max(0.0, self.boost_cooldown - dt)

        if not self.boosting:
            self.nitro = min(100.0, self.nitro + 3.6 * dt)

        base_target = 152.0 + min(112.0, self.elapsed * 3.2)
        if up:
            base_target += 48
        if down:
            base_target -= 88
        if self.boosting:
            base_target += 104
        target = clamp(base_target, 55, 350)
        diff = target - self.speed
        rate = 155.0 if self.boosting else 82.0
        if down:
            rate = 175.0
        if abs(diff) <= rate * dt:
            self.speed = target
        else:
            self.speed += math.copysign(rate * dt, diff)
        self.visual_speed = self.speed

        self.road_scroll += (self.speed * 0.11 + 4.0) * dt
        self.distance_m += self.speed / 3.6 * dt
        multiplier = 2.0 if self.boosting else 1.0
        self.score += (self.speed * 0.23 + 11.0) * dt * multiplier

        if self.invincible > 0:
            self.invincible = max(0.0, self.invincible - dt)

        # 生成车流 / 道具
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._spawn_traffic()
            self.spawn_timer = max(0.55, 1.38 - self.elapsed * 0.008)
            self.spawn_timer *= random.uniform(0.78, 1.22)
            if self.elapsed > 22 and random.random() < 0.25:
                self._spawn_traffic(z=random.uniform(102, 114))
        self.pickup_timer -= dt
        if self.pickup_timer <= 0:
            self._spawn_pickup()
            self.pickup_timer = random.uniform(4.8, 7.8)

        # 车流运动与碰撞
        for car in list(self.traffic):
            rel = max(3.2, (self.speed - car.speed_kmh) * 0.115 + 3.0)
            car.z -= rel * dt
            car.lane_timer -= dt
            if car.lane_timer <= 0 and car.z > PLAYER_Z + 22:
                car.lane_timer = random.uniform(4.0, 9.0)
                if random.random() < 0.55:
                    new_lane = random.choice([l for l in range(4) if l != car.lane])
                    car.lane = new_lane
                    car.target_u = LANE_CENTERS[new_lane]
            car.u += (car.target_u - car.u) * min(1.0, dt * 2.2)
            car.scale = clamp(0.10 + 0.90 * max(0.0, z_to_p(car.z)) ** 1.35, 0.08, 1.1)
            car.w = car.base_w * car.scale
            car.h = car.w * car.aspect
            p = max(0.0, z_to_p(car.z))
            car.x = CX + car.u * road_half(p)
            car.y = screen_y(p)

            if not self.gameover_shown and abs(car.z - PLAYER_Z) < 2.45:
                gap = abs(car.x - self.player_render_x)
                if gap < (car.w * 0.44 + PLAYER_HALF_W * 0.72) and self.invincible <= 0:
                    self._crash(car)
                    break

            if car.z < PLAYER_Z - 2.2 and not car.passed:
                car.passed = True
                gap = abs(car.x - self.player_render_x)
                if gap < 150:
                    self.near_misses += 1
                    bonus = int(150 * multiplier)
                    self.score += bonus
                    self.nitro = min(100.0, self.nitro + 12.0)
                    self.add_float(car.x, car.y - 28, "擦身而过  +%d" % bonus,
                                   CYAN, -18)
                else:
                    self.overtakes += 1
                    bonus = int(35 * multiplier)
                    self.score += bonus
                    self.nitro = min(100.0, self.nitro + 2.5)
                car.passed = True
            if car.z < -4:
                self.canvas.delete(car.tag)
                if car in self.traffic:
                    self.traffic.remove(car)

        # 道具
        for pickup in list(self.pickups):
            pickup.z -= (self.speed * 0.11 + 4.0) * dt
            pickup.scale = clamp(0.10 + 0.90 * max(0.0, z_to_p(pickup.z)) ** 1.35,
                                 0.08, 1.1)
            p = max(0.0, z_to_p(pickup.z))
            pickup.x = CX + pickup.u * road_half(p)
            pickup.y = screen_y(p)
            if abs(pickup.z - PLAYER_Z) < 3.0 and abs(pickup.x - self.player_render_x) < 53:
                self._collect_pickup(pickup)
                continue
            if pickup.z < -4:
                self.canvas.delete(pickup.tag)
                if pickup in self.pickups:
                    self.pickups.remove(pickup)

        if self.state != "playing":
            return

        if self.go_timer > 0:
            self.go_timer -= dt
            if self.go_timer <= 0:
                self._set_group("go", "hidden")

        # 车速越快，场景侧边的速度线越亮
        self._update_streaks(dt)

    def _update_gameover(self, dt):
        self.speed *= math.exp(-1.5 * dt)
        self.visual_speed = self.speed
        self.road_scroll += (self.speed * 0.11 + 2.0) * dt
        for car in list(self.traffic):
            car.z -= 7.0 * dt
            p = max(0.0, z_to_p(car.z))
            car.scale = clamp(0.10 + 0.90 * p ** 1.35, 0.08, 1.1)
            car.w = car.base_w * car.scale
            car.h = car.w * car.aspect
            car.x = CX + car.u * road_half(p)
            car.y = screen_y(p)
            if car.z < -4:
                self.canvas.delete(car.tag)
                if car in self.traffic:
                    self.traffic.remove(car)
        if not self.gameover_shown:
            self.gameover_delay -= dt
            if self.gameover_delay <= 0:
                self._finish_gameover()
        self._update_streaks(dt)

    def _clean_cars(self):
        # 清理已越过的车辆
        for car in list(self.traffic):
            if car.z < -4:
                self.canvas.delete(car.tag)
                self.traffic.remove(car)

    def _clean_pickups(self):
        for pickup in list(self.pickups):
            if pickup.z < -4:
                self.canvas.delete(pickup.tag)
                self.pickups.remove(pickup)

    def _crash(self, car):
        self.health -= 1
        self.invincible = 2.0
        self.speed = max(58.0, self.speed * 0.45)
        self.nitro = max(0.0, self.nitro - 18)
        self.boosting = False
        self.boost_cooldown = 0.9
        self.shake_time = 0.42
        self.shake_mag = 13
        self.flash_time = 0.16
        self.burst(car.x, car.y, 34, big=True)
        self.add_float(car.x, car.y - 35, "撞击！", "#ff4d78", -22)
        self.sound.play("crash")
        self.canvas.delete(car.tag)
        if car in self.traffic:
            self.traffic.remove(car)
        if self.health <= 0:
            self.end_game()

    def _collect_pickup(self, pickup):
        x, y = pickup.x, pickup.y
        self.canvas.delete(pickup.tag)
        if pickup in self.pickups:
            self.pickups.remove(pickup)
        if pickup.kind == "nitro":
            self.nitro = min(100.0, self.nitro + 34.0)
            bonus = 120
            self.score += bonus
            self.add_float(x, y - 26, "氮气 +34", CYAN, -17)
            self.sound.play("pickup")
            self.burst(x, y, 16)
        else:
            if self.health < 3:
                self.health += 1
                self.add_float(x, y - 26, "护盾修复", LIME, -17)
                self.sound.play("repair")
            else:
                bonus = 200
                self.score += bonus
                self.add_float(x, y - 26, "+%d" % bonus, LIME, -17)
                self.sound.play("pickup")
            self.burst(x, y, 18)
        self.invincible = max(self.invincible, 0.4)

    # --------------------------------------------------------------- effects
    def _update_particles(self, dt):
        dead = []
        for p in self.particles:
            p["life"] -= dt
            if p["life"] <= 0:
                dead.append(p)
                continue
            drag = math.exp(-p["drag"] * dt)
            p["vx"] *= drag
            p["vy"] = p["vy"] * drag + 120 * dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            t = p["life"] / p["max_life"]
            color = mix("#4a1020", p["color"], clamp(t * 1.5, 0, 1))
            size = p["size"] * (0.4 + 0.6 * t)
            self.canvas.coords(p["item"], p["x"] - size, p["y"] - size,
                               p["x"] + size, p["y"] + size)
            self.canvas.itemconfigure(p["item"], fill=color)
        for p in dead:
            self.canvas.delete(p["item"])
            if p in self.particles:
                self.particles.remove(p)

    def _update_floats(self, dt):
        dead = []
        for f in self.floats:
            f["life"] -= dt
            if f["life"] <= 0:
                dead.append(f)
                continue
            f["y"] -= 42 * dt
            t = f["life"] / f["max_life"]
            fade = mix("#150a1c", f["color"], clamp(t * 1.2, 0, 1))
            self.canvas.coords(f["item"], f["x"], f["y"])
            self.canvas.coords(f["shadow"], f["x"] + 2, f["y"] + 2)
            self.canvas.itemconfigure(f["item"], fill=fade)
        for f in dead:
            self.canvas.delete(f["item"])
            self.canvas.delete(f["shadow"])
            if f in self.floats:
                self.floats.remove(f)

    def _update_streaks(self, dt):
        intensity = clamp((self.visual_speed - 110) / 160, 0.0, 1.0)
        if self.boosting:
            intensity = 1.0
        speed_px = (120 + self.visual_speed * 2.4) * dt
        for i, item in enumerate(self.streak_ids):
            data = self.streak_data[i]
            data["y"] += speed_px * data["speed"]
            if data["y"] > H + 20:
                data["y"] = HORIZON + random.uniform(0, 80)
                data["x"] = (random.uniform(12, 165) if i % 2 == 0
                             else random.uniform(W - 165, W - 12))
                data["len"] = random.uniform(24, 80)
            x = data["x"]
            y = data["y"]
            length = data["len"] * (0.55 + intensity * 1.1)
            color = data["color"] if intensity > 0.35 else "#183346"
            if intensity < 0.1:
                color = "#0e1c2a"
            self.canvas.coords(item, x, y, x + math.sin(i) * 3, y + length)
            self.canvas.itemconfigure(item, fill=color,
                                      width=2 if self.boosting else 1)

    # ---------------------------------------------------------------- render
    def _shake_start(self):
        if self.shake_applied != (0, 0):
            self.canvas.move("scene", -self.shake_applied[0], -self.shake_applied[1])
            self.shake_applied = (0, 0)

    def _shake_apply(self):
        if self.shake_time > 0:
            power = self.shake_mag * (self.shake_time / 0.5)
            ox = int(random.uniform(-power, power))
            oy = int(random.uniform(-power, power))
            self.canvas.move("scene", ox, oy)
            self.shake_applied = (ox, oy)
        else:
            self.shake_applied = (0, 0)

    def render(self):
        self._shake_start()
        self._render_grid()
        self._render_dashes()
        self._render_chevrons()
        self._render_lamps()
        self._render_traffic()
        self._render_pickups()
        self._render_player()
        self.canvas.tag_raise("player")
        self._render_floats_order()
        self._render_countdown_rings()
        self._render_hud()
        if self.flash_time > 0:
            if not hasattr(self, "flash_item"):
                self.flash_item = self.canvas.create_rectangle(
                    0, 0, W, H, fill="#7d0b28", outline="", stipple="gray50",
                    tags=("ui", "flash"))
                self.canvas.tag_raise("flash")
            self.canvas.itemconfigure(self.flash_item, state="normal")
        elif hasattr(self, "flash_item"):
            self.canvas.itemconfigure(self.flash_item, state="hidden")
        self._shake_apply()
        self.canvas.tag_raise("ui")
        self.canvas.tag_raise("hud")
        if self.state == "menu":
            self.canvas.tag_raise("menu")
        elif self.state == "gameover" and self.gameover_shown:
            self.canvas.tag_raise("gameover")
        elif self.state == "paused":
            self.canvas.tag_raise("pause")

    def _render_grid(self):
        phase = self.road_scroll % 13.0
        for i, item in enumerate(self.grid_ids):
            z = (i * 13.0 - phase) % 143.0
            p = 1.0 - z / Z_HORIZON
            if p < 0.01:
                self.canvas.itemconfigure(item, state="hidden")
                continue
            y = screen_y(p)
            if y > H:
                self.canvas.itemconfigure(item, state="hidden")
                continue
            self.canvas.itemconfigure(item, state="normal")
            self.canvas.coords(item, 0, y, W, y)
            self.canvas.itemconfigure(item, fill=mix("#12051b", "#3b0d4b",
                                                     clamp(p, 0, 1)))

    def _render_dashes(self):
        phase = self.road_scroll % 9.2
        for j in range(3):
            divider = (-0.5, 0.0, 0.5)[j]
            for i in range(15):
                item = self.dash_ids[j * 15 + i][1]
                z = (i * 9.2 - phase) % 138.0
                p0 = 1.0 - z / Z_HORIZON
                p1 = 1.0 - (z - 4.0) / Z_HORIZON
                if p0 < 0.02 or p1 <= p0:
                    self.canvas.itemconfigure(item, state="hidden")
                    continue
                p0 = min(p0, 0.995)
                p1 = min(p1, 0.995)
                x0 = CX + divider * road_half(p0)
                x1 = CX + divider * road_half(p1)
                y0 = screen_y(p0)
                y1 = screen_y(p1)
                self.canvas.itemconfigure(item, state="normal")
                self.canvas.coords(item, x0, y0, x1, y1)
                self.canvas.itemconfigure(
                    item,
                    width=max(1, int(1 + 4.7 * (p0 ** 1.3))),
                    fill=mix("#426074", "#eef8ff", clamp(p0 * 1.6, 0, 1)),
                )

    def _render_chevrons(self):
        phase = (self.road_scroll * 1.3) % 17.5
        for side, i, item in self.chevron_ids:
            z = (i * 17.5 - phase) % 140.0
            p = 1.0 - z / Z_HORIZON
            if p < 0.035 or p > 0.995:
                self.canvas.itemconfigure(item, state="hidden")
                continue
            y = screen_y(p)
            half = road_half(p)
            x = CX + side * (half + 7)
            length = max(2.0, 24 * p)
            self.canvas.itemconfigure(item, state="normal")
            self.canvas.coords(item, x, y, x + side * 4 * p, y - length)
            self.canvas.itemconfigure(
                item,
                width=max(1, int(1 + 4 * p)),
                fill=mix("#3b102b", "#ff65dd", clamp(p * 1.5, 0, 1)) if side > 0
                else mix("#0d3740", "#5ff5ff", clamp(p * 1.5, 0, 1)),
            )

    def _render_lamps(self):
        scroll = self.road_scroll * 1.05
        for side, i, pole, arm, glow, bulb in self.lamp_ids:
            z = (i * 33.0 - (scroll + 14) % 132.0) % 132.0
            p = 1.0 - z / Z_HORIZON
            if p < 0.035 or p > 0.99:
                self.canvas.itemconfigure(pole, state="hidden")
                self.canvas.itemconfigure(arm, state="hidden")
                self.canvas.itemconfigure(glow, state="hidden")
                self.canvas.itemconfigure(bulb, state="hidden")
                continue
            y = screen_y(p)
            half = road_half(p)
            base_x = CX + side * (half + 26 + 22 * p)
            height = 26 + 142 * p
            top_x = base_x + side * 20 * p
            top_y = y - height
            self.canvas.itemconfigure(pole, state="normal")
            self.canvas.itemconfigure(arm, state="normal")
            self.canvas.itemconfigure(glow, state="normal")
            self.canvas.itemconfigure(bulb, state="normal")
            self.canvas.coords(pole, base_x, y, base_x, top_y)
            self.canvas.coords(arm, base_x, top_y, top_x, top_y + 2)
            radius = max(2.0, 9 * p)
            self.canvas.coords(glow, top_x - radius * 2.2, top_y - radius * 2.2,
                               top_x + radius * 2.2, top_y + radius * 2.2)
            self.canvas.coords(bulb, top_x - radius, top_y - radius,
                               top_x + radius, top_y + radius)
            self.canvas.itemconfigure(pole, width=max(1, int(1 + 3 * p)))
            self.canvas.itemconfigure(arm, width=max(1, int(1 + 3 * p)))
            self.canvas.itemconfigure(glow, fill=mix("#12051b", "#44103c", p))
            self.canvas.itemconfigure(bulb, fill=mix("#5b204f", "#ffa8ee", p))

    def _render_traffic(self):
        for car in self.traffic:
            p = max(0.0, z_to_p(car.z))
            car.scale = clamp(0.10 + 0.90 * p ** 1.35, 0.08, 1.1)
            car.w = car.base_w * car.scale
            car.h = car.w * car.aspect
            car.x = CX + car.u * road_half(p)
            car.y = screen_y(p)
            if car.y < HORIZON - 5:
                continue
            self._update_car_visual(car)
        # 由远及近重新排序
        for car in sorted(self.traffic, key=lambda c: c.z, reverse=True):
            self.canvas.tag_raise(car.tag)
        self.canvas.tag_raise("pickup")

    def _render_pickups(self):
        for pickup in self.pickups:
            p = max(0.0, z_to_p(pickup.z))
            pickup.scale = clamp(0.10 + 0.90 * p ** 1.35, 0.08, 1.1)
            pickup.x = CX + pickup.u * road_half(p)
            pickup.y = screen_y(p)
            if pickup.y < HORIZON - 5:
                continue
            self._update_pickup_visual(pickup)
        self.canvas.tag_raise("pickup")

    def _render_player(self):
        if self.player_visible:
            half = road_half(PLAYER_P)
            px = CX + self.player_u * half
            py = PLAYER_Y
            if self.state == "menu":
                py += math.sin(self.menu_time * 2.2) * 2.0
            if self.invincible > 0 and self.state == "playing":
                blink = int(self.invincible * 14) % 2 == 0
                visible = blink
            else:
                visible = True
            self._set_player_state("normal" if visible else "hidden")
            self._draw_player_shape(px, py, self.player_tilt)
            self.player_render_x = px
            self.player_render_y = py
            flames = visible and (self.boosting or self.state == "menu")
            self.flames_on = flames
            for item, kind, points, flame in self.player_items:
                if flame:
                    self.canvas.itemconfigure(item, state="normal" if flames else "hidden")
            if flames:
                flicker = 0.8 + 0.3 * math.sin(self.anim * 30)
                if self.boosting:
                    flicker *= 1.25
                for item, kind, points, flame in self.player_items:
                    if flame and kind != "oval":
                        self.canvas.scale(item, px, py + 88, 1.0, flicker)
        else:
            self._set_player_state("hidden")
            self.flames_on = False
            for item, kind, points, flame in self.player_items:
                if flame:
                    self.canvas.itemconfigure(item, state="hidden")

    def _draw_player_shape(self, px, py, angle):
        ca = math.cos(angle)
        sa = math.sin(angle)
        for item, kind, points, flame in self.player_items:
            if kind == "oval":
                # 椭圆不旋转，仅平移
                x0, y0, x1, y1 = points
                self.canvas.coords(item, px + x0, py + y0, px + x1, py + y1)
            else:
                transformed = []
                for i in range(0, len(points), 2):
                    lx = points[i]
                    ly = points[i + 1]
                    transformed.append(px + lx * ca - ly * sa)
                    transformed.append(py + lx * sa + ly * ca)
                self.canvas.coords(item, *transformed)

    def _set_player_state(self, state):
        if self.player_state != state:
            self.player_state = state
            self.canvas.itemconfigure("player", state=state)
            if state == "hidden":
                self.canvas.itemconfigure("flame", state="hidden")
                self.flames_on = False

    def _render_floats_order(self):
        self.canvas.tag_raise("fx")
    def _render_countdown_rings(self):
        if self.state != "countdown":
            return
        frac = 1.0 - (self.countdown - math.floor(self.countdown))
        pulse = 1.0 + 0.08 * math.sin(self.anim * 7)
        r = (88 + 18 * pulse)
        self.canvas.coords(self.cd_ring, CX - r, 388 - r, CX + r, 388 + r)
        self.canvas.coords(self.cd_ring2, CX - r - 22, 388 - r - 22,
                           CX + r + 22, 388 + r + 22)
        self.canvas.itemconfigure(self.cd_ring, outline=mix(MAGENTA, CYAN, frac))

    def _render_hud(self):
        if self.state == "menu":
            return
        score_str = f"{int(self.score):,}"
        self.canvas.itemconfigure(self.hud_score, text=score_str)
        self.canvas.itemconfigure(self.hud_score_shadow, text=score_str)
        self.canvas.itemconfigure(self.hud_best, text="BEST  %s" % f"{max(self.best, int(self.score)):,}")
        self.canvas.itemconfigure(self.hud_best_shadow,
                                  text="BEST  %s" % f"{max(self.best, int(self.score)):,}")
        dist = self.distance_m / 1000.0
        self.canvas.itemconfigure(self.hud_dist, text="%.2f KM" % dist)
        self.canvas.itemconfigure(self.hud_dist_shadow, text="%.2f KM" % dist)
        speed_int = int(round(self.speed))
        self.canvas.itemconfigure(self.hud_speed, text=str(speed_int))
        self.canvas.itemconfigure(self.hud_speed_shadow, text=str(speed_int))
        frac = clamp(self.speed / 350.0, 0, 1)
        self.canvas.coords(self.speed_bar, W - 208, 113, W - 208 + 178 * frac, 113)
        self.canvas.itemconfigure(self.speed_bar, fill=MAGENTA if self.boosting else CYAN)
        # 氮气条
        nfrac = clamp(self.nitro / 100.0, 0, 1)
        self.canvas.coords(self.nitro_bar, 33, 644, 33 + 262 * nfrac, 652)
        self.canvas.itemconfigure(self.nitro_bar,
                                  fill=MAGENTA if self.boosting else CYAN)
        for i, item in enumerate(self.health_items):
            active = i < self.health
            self.canvas.itemconfigure(item, fill=CYAN if active else "#15212b",
                                      outline="#bffaff" if active else "#283642")
        if self.boosting:
            self.canvas.itemconfigure(self.mult_text, text="×2  NITRO", fill=MAGENTA)
            self.canvas.itemconfigure(self.mult_shadow, text="×2  NITRO")
        else:
            self.canvas.itemconfigure(self.mult_text, text="", fill=MAGENTA)
            self.canvas.itemconfigure(self.mult_shadow, text="")

    # ------------------------------------------------------------- game loop
    def run(self):
        self.root.mainloop()


# ----------------------------------------------------------------------------
def main():
    root = tk.Tk()
    game = NeonRush(root)
    game.run()


if __name__ == "__main__":
    main()
