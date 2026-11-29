import tkinter as tk
import random
import ctypes
import os
import socket
from ctypes import wintypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

PORT = 47651               # local-only port: a second launch tells the first to add a pet
MAX_PETS = 6
P = 5                      # pixel size
GW, GH = 32, 14            # sprite grid
HEAD = 40                  # headroom for hearts / zzz / code
W, H = GW * P, GH * P + HEAD
KEY = '#ff00ff'            # transparent colour
EYE, TAIL = '#111111', '#8e8e8e'
# body, dark back strip, legs, snout, nose
PALETTES = [
    ('#c97b5c', '#b06b52', '#b36e53', '#d08a6a', '#b9694c'),   # original orange
    ('#5c8fc9', '#4a73a6', '#4d78ae', '#7ba7d9', '#3c5f90'),   # blue
    ('#6bb27a', '#55935f', '#59986a', '#8ccb98', '#467a50'),   # green
    ('#a67bc9', '#8962a8', '#8c66ad', '#bf9ad8', '#70508f'),   # purple
    ('#e08aa8', '#c0728c', '#c4768f', '#eeaac2', '#a85d77'),   # pink
    ('#d9b34f', '#b8953d', '#bd9a40', '#e8c874', '#9a7c2f'),   # yellow
]
PATS = {
    'h': (["01010", "11111", "11111", "01110", "00100"], '#ff6b81'),
    'z': (["111", "001", "010", "111"], '#8aa4ff'),
    '!': (["1", "1", "1", "0", "1"], '#ffb020'),
    'k': (["11101"], '#7ee787'),
    'n': (["0011", "0010", "0010", "1110", "1110"], '#ffd23f'),
    '?': (["111", "001", "011", "000", "010"], '#9ad0ff'),
}
TAIL_UP = [(24, 12, 2), (26, 11, 2), (28, 10, 2)]
TAIL_MID = [(24, 12, 2), (26, 12, 2), (28, 11, 2)]
TAIL_RUN = [(24, 12, 2), (26, 12, 2), (28, 12, 2)]
TAIL_TYPE = [(22, 8, 2), (24, 7, 2), (26, 6, 2), (28, 5, 2)]


# ---------------------------------------------------------------------
# Read-only look at the open windows (position / size only).
# Nothing is clicked, typed, moved or resized.
# ---------------------------------------------------------------------
def enum_windows(self_pid):
    res = []
    try:
        user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
        proc_t = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

        def cb(hwnd, lp):
            try:
                if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                    return True
                cloaked = ctypes.c_int(0)
                dwm.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), 4)
                if cloaked.value:
                    return True
                ex = user32.GetWindowLongW(hwnd, -20)
                if ex & 0x80 or ex & 0x08000000:      # tool window / no-activate
                    return True
                if user32.GetWindowTextLengthW(hwnd) == 0:
                    return True
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == self_pid:
                    return True
                cls = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, cls, 64)
                if cls.value in ('Progman', 'WorkerW', 'Shell_TrayWnd',
                                 'Shell_SecondaryTrayWnd'):
                    return True
                rc = wintypes.RECT()
                if dwm.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rc),
                                             ctypes.sizeof(rc)) != 0:
                    user32.GetWindowRect(hwnd, ctypes.byref(rc))
                if rc.right - rc.left < 200 or rc.bottom - rc.top < 100:
                    return True
                res.append((int(hwnd), rc.left, rc.top, rc.right, rc.bottom))
            except Exception:
                pass
            return True

        user32.EnumWindows(proc_t(cb), 0)
    except Exception:
        pass
    return res


def transparent_win(w):
    w.overrideredirect(True)
    w.attributes('-topmost', True)
    w.config(bg=KEY)
    w.attributes('-transparentcolor', KEY)


# ---------------------------------------------------------------------
class Ball:
    N, S = 5, 4
    PAT = ["01110", "11111", "11111", "11111", "01110"]

    def __init__(b, app, x, y):
        b.app = app
        b.top = tk.Toplevel(app.root)
        transparent_win(b.top)
        size = b.N * b.S
        cv = tk.Canvas(b.top, width=size, height=size, bg=KEY, highlightthickness=0)
        cv.pack()
        for r, row in enumerate(b.PAT):
            for q, ch in enumerate(row):
                if ch == '1':
                    cv.create_rectangle(q * b.S, r * b.S, q * b.S + b.S, r * b.S + b.S,
                                        fill='#ff6b6b', outline='')
        cv.create_rectangle(b.S, b.S, b.S * 2, b.S * 2, fill='#ffd0d0', outline='')
        b.size = size
        b.x, b.y = x, y
        b.vx = random.choice((-1, 1)) * random.uniform(2, 5)
        b.vy = 0
        b.life = 800
        b.alive = True
        b.top.geometry('+%d+%d' % (b.x, b.y))

    def step(b):
        if not b.alive:
            return
        a = b.app
        feet_prev = b.y + b.size
        b.vy += 1.3
        b.y += b.vy
        b.x += b.vx
        py, _ = a.platform_at(b.x + b.size / 2, feet_prev)
        if b.y + b.size >= py and b.vy >= 0:
            b.y = py - b.size
            b.vy = -b.vy * 0.65 if b.vy > 3 else 0
        if b.vy == 0:
            b.vx *= 0.97
        if b.x < a.l:
            b.x, b.vx = a.l, abs(b.vx) * 0.8
        if b.x > a.rt - b.size:
            b.x, b.vx = a.rt - b.size, -abs(b.vx) * 0.8
        b.life -= 1
        if b.life <= 0:
            b.alive = False
            b.top.destroy()
            return
        b.top.geometry('+%d+%d' % (b.x, b.y))


# ---------------------------------------------------------------------
class Pet:
    def __init__(s, app, pal_i):
        s.a = app
        s.pi = pal_i
        s.pal = PALETTES[pal_i]
        s.l, s.top, s.rt, s.b = app.l, app.top, app.rt, app.b
        s.win = tk.Toplevel(app.root)
        transparent_win(s.win)
        s.cv = tk.Canvas(s.win, width=W, height=H, bg=KEY, highlightthickness=0)
        s.cv.pack()
        s.x = random.randint(s.l, max(s.l, s.rt - W))
        s.y = s.top
        s.vy = 0
        s.dir = random.choice((-1, 1))
        s.state = 'idle'
        s.timer = 30
        s.blink = s.happy = s.squash = s.kick = s.esc = s.rounds = 0
        s.gcd = 120                       # greet cool-down
        s.drag = False
        s.moved = 0
        s.parts = []
        s.grounded = False
        s.stand = None
        s.air = True
        s.tgt = None
        s.chw, s.cside, s.cphase = None, -1, 'goto'
        s.vx = 0
        s.mid, s.mmode, s.vact = 0, 'five', 'greet'
        s.snack, s.fmove, s.sc = 0, False, 0
        s.cv.bind('<ButtonPress-1>', s.press)
        s.cv.bind('<B1-Motion>', s.motion)
        s.cv.bind('<ButtonRelease-1>', s.release)
        m = s.menu = tk.Menu(s.win, tearoff=0)
        m.add_command(label='跳一下', command=lambda: s.hop())
        m.add_command(label='敲键盘', command=lambda: s.set('type', 220))
        m.add_command(label='玩球（一起）', command=lambda: app.start_play(s))
        m.add_command(label='追逐游戏', command=lambda: s.start_tag() or s.set('idle', 20))
        m.add_command(label='爬到窗口上', command=lambda: s.start_climb() or s.set('idle', 20))
        m.add_command(label='坐下', command=lambda: s.set('sit', 150))
        m.add_command(label='睡觉', command=lambda: s.set('sleep', 300))
        mi = tk.Menu(m, tearoff=0)
        mi.add_command(label='跳舞', command=s.start_dance)
        mi.add_command(label='吃零食', command=s.start_eat)
        mi.add_command(label='扑鼠标', command=lambda: s.start_stalk() or s.set('idle', 20))
        mi.add_command(label='跟着鼠标', command=lambda: s.start_follow() or s.set('idle', 20))
        mi.add_command(label='跳到别的窗口', command=lambda: s.start_leap() or s.set('idle', 20))
        mi.add_command(label='四处张望', command=lambda: s.set('look', 80))
        m.add_cascade(label='更多动作', menu=mi)
        mf = tk.Menu(m, tearoff=0)
        mf.add_command(label='击掌', command=lambda: s.start_meet('five') or s.set('idle', 20))
        mf.add_command(label='顶牛', command=lambda: s.start_meet('bump') or s.set('idle', 20))
        mf.add_command(label='赛跑', command=lambda: s.start_race() or s.set('idle', 20))
        mf.add_command(label='一起睡', command=lambda: s.start_visit('nap') or s.set('idle', 20))
        mf.add_command(label='一起敲键盘', command=lambda: s.start_visit('type') or s.set('idle', 20))
        m.add_cascade(label='和朋友', menu=mf)
        m.add_separator()
        m.add_command(label='再来一只', command=app.spawn)
        m.add_command(label='送走这只', command=lambda: app.remove(s))
        m.add_command(label='全部退出', command=app.quit)
        s.cv.bind('<Button-3>', lambda e: m.tk_popup(e.x_root, e.y_root))
        s.add('!')

    # --- helpers -------------------------------------------------------
    def set(s, st, t):
        s.state, s.timer = st, t

    def hop(s, v=-20):
        s.vy = v
        s.grounded = False

    def add(s, kind, x=None, y=None):
        if x is None:
            x = W // 2 - 6
        if y is None:
            y = HEAD - 8
        s.parts.append([kind, x, y, 32])

    def cx(s):
        return s.x + W * 0.4

    # --- mouse ---------------------------------------------------------
    def press(s, e):
        s.drag = True
        s.moved = 0
        s.ox, s.oy = e.x_root - s.x, e.y_root - s.y
        s.vy = 0
        s.vx = 0

    def motion(s, e):
        if s.drag:
            nx, ny = e.x_root - s.ox, e.y_root - s.oy
            s.moved += abs(nx - s.x) + abs(ny - s.y)
            s.x, s.y = nx, ny

    def release(s, e):
        s.drag = False
        s.grounded = False
        if s.moved < 6:
            s.hop()
            s.happy = 40
            s.add('h')
        s.set('idle', 25)

    # --- behaviours ----------------------------------------------------
    def start_climb(s):
        feet = s.y + H
        c = [p for p in s.a.plats if p[3] <= feet - 60 and p[2] - p[1] >= 160]
        random.shuffle(c)
        mid = s.x + W / 2
        for hwnd, l, r, y in c:
            sides = [(-1, l - 100), (1, r - 60)]
            sides.sort(key=lambda q: abs(q[1] - mid))
            for side, tx in sides:
                if s.l - 80 <= tx <= s.rt - W + 80:
                    s.chw, s.cside, s.cphase = hwnd, side, 'goto'
                    s.set('climb', 10 ** 9)
                    return True
        return False

    def start_tag(s):
        others = [o for o in s.a.pets if o is not s and o.grounded
                  and o.state not in ('climb', 'chase', 'flee')]
        if not others:
            return False
        o = random.choice(others)
        s.tgt, o.tgt = o, s
        s.rounds = o.rounds = 4
        s.set('chase', 220)
        o.set('flee', 220)
        return True

    def greet(s, o):
        s.dir = 1 if o.x > s.x else -1
        o.dir = -s.dir
        for p in (s, o):
            p.happy = 40
            p.add('h')
            p.set('idle', 40)
            p.gcd = 300
        s.hop(-12)
        o.hop(-10)

    # --- more behaviours -----------------------------------------------
    def busy(s):
        return s.state in ('climb', 'chase', 'flee', 'play', 'meet', 'race',
                           'visit', 'stalk')

    def mates(s, rng=700):
        return [o for o in s.a.pets if o is not s and o.grounded and not o.drag
                and not o.busy() and abs(o.y - s.y) < 40 and abs(o.cx() - s.cx()) < rng]

    def start_eat(s):
        s.snack = 4
        s.set('eat', 120)
        return True

    def start_dance(s):
        s.set('dance', 140)
        for o in s.mates(500):
            if random.random() < .7:
                o.set('dance', 140)
                o.dir = 1 if s.x > o.x else -1
        return True

    def start_stalk(s):
        a = s.a
        dx = a.mx - s.cx()
        if abs(a.my - (s.y + H * 0.7)) < 250 and 120 < abs(dx) < 700:
            s.dir = 1 if dx > 0 else -1
            s.set('stalk', 36)
            return True
        return False

    def do_stalk(s):                               # crouch, then pounce at the cursor
        dx = s.a.mx - s.cx()
        s.dir = 1 if dx > 0 else -1
        s.timer -= 1
        if s.timer <= 0:
            s.hop(-14)
            s.vx = max(-16, min(16, dx / 18))
            s.happy = 40
            s.add('!')
            s.set('idle', 25)

    def start_follow(s):
        a = s.a
        if abs(a.my - (s.y + H * 0.7)) < 300 and abs(a.mx - s.cx()) < 900:
            s.set('follow', 200)
            return True
        return False

    def do_follow(s):                              # tag along behind the cursor
        dx = s.a.mx - s.cx()
        s.timer -= 1
        s.fmove = abs(dx) > 150
        s.dir = 1 if dx > 0 else -1
        if s.fmove:
            s.x += s.dir * (6 if abs(dx) > 400 else 4)
        else:
            s.happy = max(s.happy, 2)
        if s.timer <= 0:
            s.set('idle', 30)

    def start_leap(s):                             # jump to another window / the floor
        a = s.a
        cands = []
        for hwnd, l, r, y in list(a.plats) + [(None, a.l, a.rt, a.b)]:
            if hwnd == s.stand:
                continue
            if r - l < 140:
                continue
            tcx = min(max(s.cx(), l + 70), r - 70)
            dx = tcx - s.cx()
            dy = (y - H) - s.y
            if abs(dx) > 450 or dy < -220 or dy > 700:
                continue
            vy0 = -((2 * 1.6 * (max(0, -dy) + 50)) ** 0.5)
            disc = vy0 * vy0 + 3.2 * dy
            if disc <= 0:
                continue
            tt = (-vy0 + disc ** 0.5) / 1.6
            vx = dx / tt
            if abs(vx) > 18:
                continue
            cands.append((vy0, vx, dx))
        if not cands:
            return False
        vy0, vx, dx = random.choice(cands)
        if abs(dx) > 4:
            s.dir = 1 if dx > 0 else -1
        s.hop(vy0)
        s.vx = vx
        s.add('!')
        s.set('idle', 30)
        return True

    def start_visit(s, vact):
        m = s.mates(1000)
        if not m:
            return False
        o = random.choice(m)
        s.tgt, s.vact = o, vact
        s.dir = 1 if o.x > s.x else -1
        s.set('visit', 200)
        return True

    def start_meet(s, mode):                       # 'five' = high-five, 'bump' = bump
        m = s.mates(800)
        if not m:
            return False
        o = random.choice(m)
        mid = (s.cx() + o.cx()) / 2
        for p, q in ((s, o), (o, s)):
            p.tgt, p.mid, p.mmode = q, mid, mode
            p.set('meet', 220)
        return True

    def do_meet(s):
        o = s.tgt
        if o is None or o not in s.a.pets or o.state != 'meet':
            s.set('idle', 20)
            return
        s.timer -= 1
        side = -1 if s.cx() < o.cx() else 1
        d = s.mid + side * 40 - s.cx()
        s.dir = -side
        if abs(s.cx() - o.cx()) < 130:
            for p, sg in ((s, side), (o, -side)):
                p.happy = 40
                p.dir = -sg
                if s.mmode == 'five':
                    p.add('h')
                    p.hop(-17)
                else:
                    p.add('!')
                    p.hop(-12)
                    p.vx = sg * 6                   # bounce apart
                p.set('idle', 40)
            return
        s.x += (1 if d > 0 else -1) * 6
        if s.timer <= 0:
            s.set('idle', 20)
            o.set('idle', 20)

    def start_race(s):
        m = s.mates(1200)
        if not m:
            return False
        o = random.choice(m)
        line = random.choice((s.l + 20, s.rt - W - 20))
        for p, q in ((s, o), (o, s)):
            p.tgt, p.mid = q, line
            p.dir = 1 if line > p.x else -1
            p.set('race', 300)
        return True

    def do_race(s):
        o = s.tgt
        if o is None or o not in s.a.pets or o.state != 'race':
            s.set('idle', 20)
            return
        d = s.mid - s.x
        s.dir = 1 if d > 0 else -1
        step = random.uniform(4.5, 8)
        s.timer -= 1
        if abs(d) <= step or s.timer <= 0:             # first across the line wins
            s.x = s.mid if abs(d) <= step else s.x
            s.happy = 60
            s.add('h')
            s.hop(-18)
            s.set('idle', 50)
            o.add('?')
            o.set('sit', 70)
        else:
            s.x += s.dir * step

    def choose(s):
        r = random.random()
        s.dir = random.choice((-1, 1))
        name = random.choices(
            ['walk', 'run', 'idle', 'sit', 'sleep', 'hop', 'type', 'climb', 'play',
             'tag', 'greet', 'stalk', 'follow', 'dance', 'eat', 'look', 'leap',
             'five', 'bump', 'race', 'nap', 'type2'],
            [13, 5, 8, 5, 5, 4, 6, 7, 6, 5, 5, 5, 4, 5, 4, 3, 6, 2, 2, 3, 2, 2])[0]
        a = s.a
        others = [o for o in a.pets if o is not s]
        if name == 'walk':
            s.set('walk', random.randint(40, 120))
        elif name == 'run':
            s.set('run', random.randint(30, 70))
        elif name == 'idle':
            s.set('idle', random.randint(30, 80))
        elif name == 'sit':
            s.set('sit', random.randint(60, 150))
        elif name == 'sleep':
            s.set('sleep', random.randint(150, 300))
        elif name == 'type':
            s.set('type', random.randint(120, 260))
        elif name == 'climb':
            if not s.start_climb():
                s.set('idle', 30)
        elif name == 'play':
            a.start_play(s)
            if s.state != 'play':
                s.set('idle', 30)
        elif name == 'tag':
            if not s.start_tag():
                s.set('idle', 30)
        elif name == 'greet':
            near = [o for o in others if o.grounded and abs(o.y - s.y) < 40
                    and o.state in ('idle', 'sit', 'walk', 'type', 'sleep')]
            if near:
                o = min(near, key=lambda q: abs(q.x - s.x))
                s.set('walk', 120)          # walk over, greeting triggers on arrival
                s.dir = 1 if o.x > s.x else -1
                s.tgt = o
                s.state = 'visit'
                s.timer = 140
            else:
                s.set('idle', 30)
        elif name in ('stalk', 'follow', 'leap', 'five', 'bump', 'race', 'nap', 'type2'):
            ok = {'stalk': s.start_stalk, 'follow': s.start_follow,
                  'leap': s.start_leap, 'race': s.start_race,
                  'five': lambda: s.start_meet('five'),
                  'bump': lambda: s.start_meet('bump'),
                  'nap': lambda: s.start_visit('nap'),
                  'type2': lambda: s.start_visit('type')}[name]()
            if not ok:
                s.set('idle', 30)
        elif name == 'dance':
            s.start_dance()
        elif name == 'eat':
            s.start_eat()
        elif name == 'look':
            s.set('look', 80)
        else:
            s.hop(-18)
            s.set('idle', 25)

    def tick(s):
        a = s.a
        t = a.t
        py, hw = a.platform_at(s.cx(), s.y + H, s.stand if s.grounded else None)
        g = py - H
        climbing_up = s.state == 'climb' and s.cphase == 'up'
        if not s.drag and not climbing_up:
            s.vy += 1.6
            s.y += s.vy
            if s.y >= g:
                if s.vy > 8:
                    s.squash = 4
                s.y, s.vy, s.vx = g, 0, 0
                s.grounded, s.stand = True, hw
            elif s.y < g - 1:
                s.grounded, s.stand = False, None
        s.air = (not s.drag) and (not climbing_up) and s.y < g - 1
        if s.air and s.vx:
            s.x += s.vx
        on_ground = s.grounded and not s.drag

        if on_ground or climbing_up:
            st = s.state
            if st == 'climb':
                s.do_climb()
            elif st == 'play':
                s.do_play()
            elif st == 'chase':
                s.do_chase()
            elif st == 'flee':
                s.do_flee()
            elif st == 'visit':
                s.do_visit()
            elif st == 'stalk':
                s.do_stalk()
            elif st == 'follow':
                s.do_follow()
            elif st == 'meet':
                s.do_meet()
            elif st == 'race':
                s.do_race()
            else:
                s.idle_logic()
                s.timer -= 1
                if s.timer <= 0:
                    s.choose()
                if s.state in ('walk', 'run'):
                    s.x += s.dir * (3 if s.state == 'walk' else 7)
                    if random.random() < .006:
                        s.hop(-17)
                if s.state == 'sleep' and t % 45 == 0:
                    s.add('z')
                if s.state == 'dance':
                    s.happy = max(s.happy, 2)
                    if t % 8 == 0:
                        s.add('n', random.randint(20, 100), HEAD - 4)
                if s.state == 'eat':
                    s.snack = max(0, min(4, s.timer // 30))
                    s.happy = max(s.happy, 2)
                    if s.timer == 1:
                        s.add('h')
                if s.state == 'look' and s.timer % 25 == 0:
                    s.dir = -s.dir
                    s.add('?')
                if s.state == 'type' and t % 6 == 0:
                    s.add('k', W // 2 + random.randint(-10, 30) if s.dir > 0
                          else W // 2 - random.randint(-30, 10) - 30, HEAD + 30)
        if s.state == 'climb':
            s.x = min(max(s.x, s.l - 90), s.rt - W + 90)
        else:
            s.x = min(max(s.x, s.l), s.rt - W)
        if s.state in ('walk', 'run') and (
                (s.x <= s.l and s.dir < 0) or (s.x >= s.rt - W and s.dir > 0)):
            s.dir = -s.dir
        if s.gcd > 0:
            s.gcd -= 1
        if s.blink > 0:
            s.blink -= 1
        elif random.random() < .012:
            s.blink = 3
        if s.happy > 0:
            s.happy -= 1
        if s.squash > 0:
            s.squash -= 1
        for p in s.parts:
            p[2] -= 1.2
            p[3] -= 1
        s.parts = [p for p in s.parts if p[3] > 0]
        s.draw()
        s.win.geometry('+%d+%d' % (s.x, s.y))

    def idle_logic(s):
        a = s.a
        mx, my = a.mx, a.my
        near = abs(mx - (s.x + W / 2)) < 120 and abs(my - (s.y + H / 2)) < 100
        if s.sc > 0:
            s.sc -= 1
        if a.mv > 90 and near and s.sc <= 0 and s.state in ('idle', 'sit', 'walk'):
            d = 1 if mx > s.x + W / 2 else -1       # cursor whipped past: startle
            s.add('!')
            s.hop(-12)
            s.vx = -d * 4
            s.dir = d
            s.sc = 150
            s.set('idle', 30)
        if s.state == 'sleep' and near:
            s.set('idle', 40)
            s.add('!')
        if near and s.state in ('idle', 'sit'):
            s.dir = 1 if mx > s.x + W / 2 else -1
            s.happy = max(s.happy, 2)
        # bump into a friend -> say hi
        if s.gcd <= 0 and s.state in ('idle', 'sit', 'walk') and random.random() < .03:
            for o in s.a.pets:
                if (o is not s and o.gcd <= 0 and o.grounded and abs(o.y - s.y) < 40
                        and abs(o.cx() - s.cx()) < 160
                        and o.state in ('idle', 'sit', 'walk', 'type')):
                    s.greet(o)
                    break

    def do_visit(s):
        o = s.tgt
        s.timer -= 1
        if o is None or o not in s.a.pets or s.timer <= 0:
            s.set('idle', 20)
            return
        d = o.cx() - s.cx()
        if abs(d) < 110 and abs(o.y - s.y) < 40:
            va, s.vact = s.vact, 'greet'
            if va == 'nap' and o.state != 'meet':
                for p in (s, o):
                    p.set('sleep', 250)
            elif va == 'type' and o.state != 'meet':
                o.dir = s.dir
                for p in (s, o):
                    p.set('type', 220)
            else:
                s.greet(o)
            return
        s.dir = 1 if d > 0 else -1
        s.x += s.dir * 4

    def do_chase(s):
        o = s.tgt
        if o is None or o not in s.a.pets or o.state != 'flee':
            s.set('idle', 20)
            return
        dx = o.cx() - s.cx()
        dy = o.y - s.y
        s.dir = 1 if dx > 0 else -1
        s.x += s.dir * 7
        s.timer -= 1
        if abs(dx) < 60 and abs(dy) < 60:                 # caught -> swap roles
            s.happy = o.happy = 20
            s.add('h')
            s.rounds -= 1
            o.rounds = s.rounds
            if s.rounds <= 0:
                s.set('idle', 30)
                o.set('idle', 30)
                s.hop(-14)
                o.hop(-14)
                o.add('h')
                return
            s.set('flee', 220)
            o.set('chase', 220)
            s.hop(-12)
        elif s.timer <= 0:
            s.set('idle', 30)
            o.set('idle', 30)

    def do_flee(s):
        o = s.tgt
        if o is None or o not in s.a.pets or o.state != 'chase':
            s.set('idle', 20)
            return
        if s.esc > 0:
            s.esc -= 1
        else:
            s.dir = 1 if s.cx() >= o.cx() else -1
        s.x += s.dir * 6
        s.timer -= 1
        if (s.x <= s.l and s.dir < 0) or (s.x >= s.rt - W and s.dir > 0):
            s.dir = -s.dir                                 # cornered: hop back over
            s.esc = 24
            s.hop(-16)
        if s.timer <= 0:
            s.set('idle', 30)

    def do_climb(s):
        p = next((q for q in s.a.plats if q[0] == s.chw), None)
        if p is None:
            s.set('idle', 20)
            return
        hwnd, l, r, y = p
        tx = l - 100 if s.cside < 0 else r - 60
        if s.cphase == 'goto':
            d = tx - s.x
            if abs(d) <= 6:
                s.x, s.cphase, s.vy = tx, 'up', 0
            else:
                s.dir = 1 if d > 0 else -1
                s.x += s.dir * 6
        else:
            s.dir = -s.cside
            s.x = tx
            s.y -= 3
            if s.y + H <= y:
                s.y = y - H
                s.x += s.dir * 70
                s.vy, s.grounded, s.stand = 0, True, hwnd
                s.happy = 30
                s.add('h')
                s.set('idle', 30)

    def do_play(s):
        a = s.a
        b = a.ball
        if b is None:
            s.set('idle', 20)
            return
        players = [p for p in a.pets if p.state == 'play' and p.grounded]
        bxc = b.x + b.size / 2
        cx = s.cx()
        dx = bxc - cx
        dy = (b.y + b.size / 2) - (s.y + H * 0.7)
        nearest = min(players, key=lambda p: abs(bxc - p.cx())) if players else s
        if nearest is s or len(players) <= 1:
            if abs(dx) > 70:
                s.dir = 1 if dx > 0 else -1
                s.x += s.dir * 6
            elif abs(dy) < 80 and s.kick <= 0:
                s.dir = 1 if dx > 0 else -1
                mates = [p for p in players if p is not s]
                if mates:                                   # pass it to a friend
                    m = min(mates, key=lambda p: abs(p.cx() - cx))
                    d = m.cx() - bxc
                    vx = max(-16, min(16, d / 20))
                    if abs(vx) < 6:
                        vx = 6 if d >= 0 else -6
                    b.vx = vx
                else:
                    b.vx = s.dir * random.uniform(8, 14)
                b.vy = -random.uniform(11, 16)
                s.hop(-8)
                s.kick = 18
                s.happy = 15
                if random.random() < .3:
                    s.add('h')
        else:                                               # wait for the pass
            s.dir = 1 if dx > 0 else -1
            side = -1 if cx < bxc else 1
            d = bxc + side * 220 - cx
            if abs(d) > 20:
                s.x += (1 if d > 0 else -1) * 5
        s.kick -= 1

    # --- drawing -------------------------------------------------------
    def draw(s):
        BODY, DARK, LEG, SNOUT, NOSE = s.pal
        c = s.cv
        c.delete('all')
        st = s.state
        fast = st in ('run', 'chase', 'flee', 'race', 'meet') or (st == 'climb' and s.cphase == 'up')
        f = s.a.t // 2 if fast else s.a.t // 4
        flip = s.dir < 0
        air = s.air
        sit = st in ('sit', 'sleep', 'type', 'stalk', 'eat') and not air

        def R(col, row, w, h, color):
            if flip:
                col = GW - col - w
            c.create_rectangle(col * P, HEAD + row * P, (col + w) * P,
                               HEAD + (row + h) * P, fill=color, outline='')

        by = 2 if sit else 0
        if st in ('type', 'eat') and sit:
            by = 2 - (f % 2)
        moving = (st in ('walk', 'run', 'climb', 'play', 'chase', 'flee', 'visit',
                         'dance', 'meet', 'race') or (st == 'follow' and s.fmove))
        if moving and not air:
            by = -(f % 2)
        if st == 'dance' and not air:
            by = -(f % 2) * 2
        if air:
            by = -1
        if s.squash:
            by = 1
        # body
        R(1, by, 4, 12, DARK)
        R(5, by, 12, 12, BODY)
        R(17, by + 5, 4, 2, SNOUT)
        R(19, by + 5, 2, 1, NOSE)
        # eyes
        for e in (7, 15):
            if st == 'sleep' or s.blink:
                R(e, by + 4, 2, 1, EYE)
            elif s.happy:
                R(e - 1, by + 4, 1, 1, EYE)
                R(e, by + 3, 1, 1, EYE)
                R(e + 1, by + 4, 1, 1, EYE)
            else:
                R(e, by + 3, 2, 2, EYE)
        # legs
        if not sit:
            for i, lx in enumerate((0, 4, 10, 14)):
                base = 2 - by
                if s.drag:
                    h = 3
                elif air or s.squash:
                    h = 2
                elif moving and (f + i) % 2 == 0:
                    h = max(1, base - 1)
                else:
                    h = base
                R(lx, by + 12, 2, h, DARK if i == 0 else LEG)
        if st == 'eat' and s.snack > 0:
            n = s.snack
            R(21, 9, n, 3, '#d9a05b')
            R(21, 9, n, 1, '#e9bd7c')
            if n >= 2:
                R(22, 10, 1, 1, '#6b3f1d')
            if n >= 4:
                R(24, 11, 1, 1, '#6b3f1d')
        # keyboard + paws
        if st == 'type' and sit:
            R(18, 12, 12, 2, '#4a4a4f')
            for i in range(12):
                R(18 + i, 12, 1, 1, '#8a8a92')
            hot = (f * 5 + 3) % 12
            R(18 + hot, 12, 1, 1, '#ffd070')
            R(17, 10 + (f % 2), 3, 1, LEG)
            R(20, 11 - (f % 2), 3, 1, LEG)
        # tail
        if st == 'type' and sit:
            for i, (col, row, w) in enumerate(TAIL_TYPE):
                R(col, row - ((f + i) % 2 if i >= 2 else 0), w, 1, TAIL)
        else:
            R(19, 13, 5, 1, TAIL)
            if (st == 'sleep' and sit) or s.drag:
                R(24, 13, 6, 1, TAIL)
            else:
                pat = TAIL_UP if (f // (3 if st == 'idle' else 1)) % 2 == 0 else TAIL_MID
                if st in ('run', 'chase', 'flee', 'race', 'meet'):
                    pat = TAIL_RUN
                for col, row, w in pat:
                    R(col, row, w, 1, TAIL)
        # particles
        for kind, px, py, life in s.parts:
            rows, color = PATS[kind]
            for r, line in enumerate(rows):
                for q, ch in enumerate(line):
                    if ch == '1':
                        c.create_rectangle(px + q * 3, py + r * 3, px + q * 3 + 3,
                                           py + r * 3 + 3, fill=color, outline='')


# ---------------------------------------------------------------------
class App:
    def __init__(s, srv):
        s.root = tk.Tk()
        s.root.withdraw()
        s.srv = srv
        s.l, s.top, s.rt, s.b = s.area()
        s.t = 0
        s.pets = []
        s.plats = []
        s.ball = None
        try:
            s.mx, s.my = s.root.winfo_pointerxy()
        except Exception:
            s.mx = s.my = 0
        s.mv = 0
        s.refresh()
        s.spawn()
        s.loop()

    def area(s):
        try:
            rc = wintypes.RECT()
            ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(rc), 0)
            return rc.left, rc.top, rc.right, rc.bottom
        except Exception:
            return 0, 0, s.root.winfo_screenwidth(), s.root.winfo_screenheight() - 48

    def spawn(s):
        if len(s.pets) >= MAX_PETS:
            return
        used = {p.pi for p in s.pets}
        free = [i for i in range(len(PALETTES)) if i not in used]
        pet = Pet(s, free[0])
        s.pets.append(pet)
        if len(s.pets) > 1:                       # newcomer says hi to a friend
            o = random.choice([p for p in s.pets if p is not pet])
            pet.x = min(max(o.x + random.choice((-220, 220)), s.l), s.rt - W)
            pet.dir = 1 if o.x > pet.x else -1
            pet.state, pet.tgt, pet.timer = 'visit', o, 160

    def remove(s, pet):
        if pet in s.pets:
            s.pets.remove(pet)
            pet.win.destroy()
        if not s.pets:
            s.quit()

    def quit(s):
        try:
            if s.srv:
                s.srv.close()
        except Exception:
            pass
        s.root.destroy()

    def refresh(s):
        wins = enum_windows(os.getpid())
        plats = []
        for i, (hwnd, l, t, r, b) in enumerate(wins):
            y = t
            if y < s.top + H or y > s.b - 40:
                continue
            segs = [(l, r)]
            for (_, l2, t2, r2, b2) in wins[:i]:       # windows above this one
                if t2 <= y < b2:
                    ns = []
                    for a, c in segs:
                        if r2 <= a or l2 >= c:
                            ns.append((a, c))
                        else:
                            if l2 > a:
                                ns.append((a, l2))
                            if r2 < c:
                                ns.append((r2, c))
                    segs = ns
            segs = [q for q in segs if q[1] - q[0] >= 80]
            if segs:
                a, c = max(segs, key=lambda q: q[1] - q[0])
                plats.append((hwnd, a, c, y))
        s.plats = plats

    def platform_at(s, cx, feet, prefer=None):
        if prefer is not None:
            for hwnd, l, r, y in s.plats:
                if hwnd == prefer and l <= cx <= r and abs(y - feet) <= 60:
                    return y, hwnd
        best = (s.b, None)
        for hwnd, l, r, y in s.plats:
            if l <= cx <= r and y >= feet - 6 and y < best[0]:
                best = (y, hwnd)
        return best

    def start_play(s, starter):
        if s.ball is not None and s.ball.alive:
            return
        bx = min(max(starter.cx() + random.randint(-250, 250), s.l), s.rt - 30)
        s.ball = Ball(s, bx, max(s.top, starter.y - 120))
        starter.set('play', 900)
        for o in s.pets:                           # invite friends
            if (o is not starter and o.grounded and not o.drag
                    and o.state not in ('climb', 'chase', 'flee') and random.random() < .8):
                o.set('play', 900)
                o.add('!')

    def poll_mouse(s):
        try:
            x, y = s.root.winfo_pointerxy()
        except Exception:
            return
        s.mv = ((x - s.mx) ** 2 + (y - s.my) ** 2) ** 0.5
        s.mx, s.my = x, y

    def poll(s):
        if not s.srv:
            return
        try:
            conn, _ = s.srv.accept()
            try:
                conn.settimeout(0.2)
                if conn.recv(16) == b'spawn':
                    s.spawn()
            finally:
                conn.close()
        except (BlockingIOError, OSError):
            pass

    def loop(s):
        s.t += 1
        if s.t % 10 == 1:
            s.refresh()
        s.poll()
        s.poll_mouse()
        for p in list(s.pets):
            if p in s.pets:
                p.tick()
        if s.ball is not None:
            s.ball.step()
            if not s.ball.alive:
                s.ball = None
        s.root.after(40, s.loop)


def main():
    # A second launch just asks the running copy to add another pet, then exits.
    try:
        with socket.create_connection(('127.0.0.1', PORT), timeout=0.5) as c:
            c.sendall(b'spawn')
        return
    except OSError:
        pass
    srv = None
    try:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(('127.0.0.1', PORT))
        srv.listen(5)
        srv.setblocking(False)
    except OSError:
        srv = None
    App(srv)
    tk.mainloop()


if __name__ == '__main__':
    main()
