#!/usr/bin/env python3
"""Regenerate hero-logo.svg — the animated ProCripiq wordmark.

Sequence (~5.3s, SMIL, frozen final frame):
  1. cream ticker bars grow up from the baseline, staggered
  2. letters rise through a baseline clip left->right; Q scales in last
  3. pictogram runner sprints in from the left along the ground, lime
     speed lines trailing
  4. anticipation crouch, then a parabolic leap to the Q tail (lime arc)
  5. catch: impact ticks + the Q flashes lime
  6. damped pendulum swing around the grip, then a crossfade into the
     exact hanging-figure silhouette shared with icon.svg/logo-static.svg

The wordmark letter paths, cream bars, Q glyph and the final silhouette
are copied verbatim from logo-static.svg so the end state always matches
the brand asset. Run: python3 tools/build_logo.py
"""
import math
import re
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'logo-static.svg')
OUT = os.path.join(ROOT, 'hero-logo.svg')

TOTAL = 5.3  # seconds

# ------------------------------------------------------------------ source art
src = open(SRC).read()
BARS = re.findall(r'<rect x="\d+"\s+y="\d+" width="13" height="\d+"\s+rx="2"/>', src)
LETTER_PATHS = re.findall(r'<path transform="translate\([\d.]+ [\d.]+\)" d="[^"]+"/>', src)
I_RECTS = {
    5: re.findall(r'<rect x="852\.2"[^>]*/>', src),
    7: re.findall(r'<rect x="1066\.9"[^>]*/>', src),
}
Q_PATH = LETTER_PATHS[-1]  # last path is the Q
SIL_RECT = '<rect x="1336.5" y="150.0" width="14" height="95" rx="7"/>'
SIL_GROUP = re.search(
    r'<path fill-rule="evenodd" transform="translate\(242\.1 -68\.6\) scale\(1\.28\)" d="[^"]+"/>',
    src, re.S).group(0)

GRIP = (1343.0, 150.0)   # point on the Q tail the figure hangs from
GROUND = 390.0           # feet line for the run


# ------------------------------------------------------------------ rig
def seg(p, ang, length):
    """ang: degrees, 0 = straight down (+y), positive = forward (+x)."""
    r = math.radians(ang)
    return (p[0] + length * math.sin(r), p[1] + length * math.cos(r))


def pt(x, y):
    return (round(x, 1), round(y, 1))


def pose_joints(p):
    """Resolve a pose dict to absolute local joint coords (hip = 0,0)."""
    hip = (0.0, 0.0)
    neck = p.get('neck', (11.0, -51.0))
    sh = p.get('sh', (9.0, -46.0))
    head = p.get('head', (16.0, -72.0))

    j = {'hip': hip, 'neck': neck, 'sh': sh, 'head': head}
    for name in ('legR', 'legL'):
        if isinstance(p[name], str):
            j[name] = HANG_JOINTS[name]
            continue
        if isinstance(p[name][0], tuple):
            j[name] = p[name]
            continue
        a1, bend = p[name]
        knee = seg(hip, a1, 36)
        foot = seg(knee, a1 - bend, 36)
        j[name] = (hip, pt(*knee), pt(*foot))
    for name in ('armR', 'armL'):
        if isinstance(p[name], str):
            j[name] = HANG_JOINTS[name]
            continue
        if isinstance(p[name][0], tuple):
            j[name] = p[name]
            continue
        a1, flex = p[name]
        el = seg(sh, a1, 26)
        ha = seg(el, a1 + flex, 26)
        j[name] = (sh, pt(*el), pt(*ha))
    return j


# 8-pose run stride: (R thigh,flex) (L thigh,flex) (R arm ang) (L arm ang) bob
RUN = [
    ((35, 20), (-5, 100), -25, 30, 2),
    ((8, 45), (28, 80), -5, 10, 6),
    ((-12, 25), (38, 40), 20, -15, 2),
    ((-38, 8), (36, 25), 32, -28, -4),
    ((-5, 100), (35, 20), 30, -25, 2),
    ((28, 80), (8, 45), 10, -5, 6),
    ((38, 40), (-12, 25), -15, 20, 2),
    ((36, 25), (-38, 8), -28, 32, -4),
]
FLEX = 100
STRIDE = 0.33          # seconds per stride (~3/s)
STRIDES = 6            # over the 0.9 -> 2.85s run-in

RUN_T0, RUN_T1 = 0.9, 2.85
RUN_X0, RUN_X1 = -170.0, 1292.0
HIP_Y = 326.0


def run_pose(i):
    (lr, ll, ar, al, dy) = RUN[i % 8]
    return {
        'legR': lr, 'legL': ll, 'armR': (ar, FLEX), 'armL': (al, FLEX),
        'dy': dy,
    }


CROUCH = {
    'neck': (16, -34), 'sh': (14, -30), 'head': (22, -52),
    'legR': (45, 78), 'legL': (-15, 95),
    'armR': (40, 90), 'armL': (35, 95), 'dy': 14,
}
LAUNCH = {
    'neck': (13, -48), 'sh': (11, -44), 'head': (18, -68),
    'legR': (-48, 6), 'legL': (28, 65),
    'armR': (-140, 25), 'armL': (-60, 60), 'dy': -2,
}
TUCK = {
    'neck': (10, -46), 'sh': (9, -42), 'head': (16, -64),
    'legR': (70, 95), 'legL': (55, 110),
    'armR': (-160, 15), 'armL': (-150, 20), 'dy': 0,
}
REACH = {
    'neck': (4, -54), 'sh': (2, -48), 'head': (5, -75),
    'legR': (30, 90), 'legL': (15, 105),
    'armR': ((2, -48), (2, -82), (3, -112)),
    'armL': ((4, -48), (4, -80), (5, -110)), 'dy': 0,
}
# hang: arms stretched straight up to the grip at local (3,-116);
# legs dangle long so the figure matches the silhouette's ~240px height
HANG = {
    'neck': (2, -60), 'sh': (1, -52), 'head': (2, -84),
    'legR': 'h', 'legL': 'h', 'armR': 'h', 'armL': 'h',
}
HANG_JOINTS = {
    'legR': ((0, 0), (8, 60), (4, 116)),
    'legL': ((0, 0), (-4, 56), (-8, 112)),
    'armR': ((1, -52), (2, -82), (3, -114)),
    'armL': ((3, -52), (4, -80), (5, -112)),
}


def joints_of(p):
    return pose_joints(p)


# ------------------------------------------------------- master keyframe list
# entries: (t, x, y, pose)
keys = [(0.0, RUN_X0, HIP_Y + 2, run_pose(0))]  # t=0 sentinel (keyTimes must start at 0)
# run-in: off-screen start pose + STRIDES*8 stride keys
n_run = STRIDES * 8
for i in range(n_run + 1):
    t = RUN_T0 + (RUN_T1 - RUN_T0) * i / n_run
    x = RUN_X0 + (RUN_X1 - RUN_X0) * i / n_run
    p = run_pose(i)
    keys.append((t, x, HIP_Y + p['dy'], p))
# anticipation crouch + leap + catch/hang
keys += [
    (2.95, 1296.0, HIP_Y + CROUCH['dy'], CROUCH),
    (3.05, 1302.0, 308.0, LAUNCH),
    (3.30, 1326.0, 272.0, TUCK),
    (3.45, 1338.0, 268.0, REACH),
    (3.55, 1340.0, 266.0, HANG),
    (4.75, 1340.0, 266.0, HANG),
    (TOTAL, 1340.0, 266.0, HANG),  # t=end sentinel (keyTimes must end at 1)
]
KT = [round(t / TOTAL, 4) for t, _, _, _ in keys]


def fmt(v):
    return f"{v:g}"


def anim(attr, values, kts, dur=TOTAL, spline=None):
    vt = ';'.join(values)
    kt = ';'.join(fmt(k) for k in kts)
    if spline:
        return (f'<animate attributeName="{attr}" values="{vt}" keyTimes="{kt}" '
                f'calcMode="spline" keySplines="{spline}" dur="{dur}s" '
                f'repeatCount="1" fill="freeze"/>')
    return (f'<animate attributeName="{attr}" values="{vt}" keyTimes="{kt}" '
            f'dur="{dur}s" repeatCount="1" fill="freeze"/>')


def d_of(pts):
    return 'M{} {}L{} {}L{} {}'.format(*pts[0], *pts[1], *pts[2])


# per-limb value lists across all master keys
limb_vals = {k: [] for k in ('legR', 'legL', 'armR', 'armL')}
torso_vals, head_x, head_y, trans_vals = [], [], [], []
for t, x, y, p in keys:
    j = joints_of(p)
    for k in limb_vals:
        limb_vals[k].append(d_of(j[k]))
    torso_vals.append(f"M0 0L{fmt(j['neck'][0])} {fmt(j['neck'][1])}")
    head_x.append(fmt(j['head'][0]))
    head_y.append(fmt(j['head'][1]))
    trans_vals.append(f"{fmt(x)} {fmt(y)}")

LIME = '#C8FF2E'
parts = []
parts.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1719 400">')
parts.append('<defs><clipPath id="rise"><rect x="0" y="0" width="1719" height="184"/></clipPath></defs>')

# ------------------------------------------------- 1. cream bars grow (0-0.6s)
parts.append('<g fill="#e8dcc9">')
for i, b in enumerate(BARS):
    m = re.search(r'x="(\d+)"\s+y="(\d+)" width="13" height="(\d+)"', b)
    x, y, h = int(m.group(1)), int(m.group(2)), int(m.group(3))
    beg = i * 0.15
    parts.append(
        f'<rect x="{x}" y="182" width="13" height="0" rx="2">'
        f'<animate attributeName="height" values="0;{h}" begin="{beg}s" dur="0.45s" '
        f'calcMode="spline" keySplines="0.2 0.8 0.3 1" repeatCount="1" fill="freeze"/>'
        f'<animate attributeName="y" values="182;{y}" begin="{beg}s" dur="0.45s" '
        f'calcMode="spline" keySplines="0.2 0.8 0.3 1" repeatCount="1" fill="freeze"/>'
        f'</rect>')
parts.append('</g>')

# --------------------------------- 2. letters rise through baseline (0.3-1.2s)
parts.append('<g clip-path="url(#rise)"><g fill="#fff">')
for i, lp in enumerate(LETTER_PATHS[:-1]):  # all but Q
    beg = 0.30 + i * 0.06
    inner = lp
    if i in I_RECTS:
        inner = lp + ''.join(I_RECTS[i])
    parts.append(
        f'<g transform="translate(0 150)">'
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="0 150;0 0" begin="{beg:.2f}s" dur="0.5s" calcMode="spline" '
        f'keySplines="0.2 0.8 0.3 1" repeatCount="1" fill="freeze"/>{inner}</g>')
parts.append('</g></g>')

# Q scales in last (~0.95-1.2s) around its ring centre (1339,116)
qd = re.search(r'd="([^"]+)"', Q_PATH).group(1)
parts.append(
    f'<g transform="translate(1339.2 116)"><g transform="scale(0)">'
    f'<animateTransform attributeName="transform" type="scale" values="0;1" '
    f'begin="0.95s" dur="0.35s" calcMode="spline" keySplines="0.2 0.8 0.2 1" '
    f'repeatCount="1" fill="freeze"/>'
    f'<path fill="#fff" transform="translate(-67.7 66)" d="{qd}">'
    f'<animate attributeName="fill" values="#fff;{LIME};#fff" keyTimes="0;.5;1" '
    f'begin="3.55s" dur="0.3s" repeatCount="1" fill="freeze"/>'
    f'</path></g></g>')

# ----------------------------------------------------- lime jump arc trail
parts.append(
    f'<path d="M1292 332 Q1298 235 1341 152" fill="none" stroke="{LIME}" '
    f'stroke-width="4" stroke-linecap="round" stroke-dasharray="240" '
    f'stroke-dashoffset="240" opacity="0">'
    f'<animate attributeName="opacity" values="0;0;.55;.55;0;0" '
    f'keyTimes="0;.566;.58;.68;.72;1" dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'<animate attributeName="stroke-dashoffset" values="240;240;0;0" '
    f'keyTimes="0;.566;.66;1" dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'</path>')

# ----------------------------------------------------- impact ticks at grip
parts.append(f'<g stroke="{LIME}" stroke-width="4" stroke-linecap="round" opacity="0">'
             f'<animate attributeName="opacity" values="0;0;1;0;0" '
             f'keyTimes="0;.668;.674;.70;1" dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
             f'<path d="M1320 128 l-14 -12"/><path d="M1344 118 l0 -18"/>'
             f'<path d="M1366 130 l14 -14"/></g>')

# --------------------------------------------------------------- the runner
char = []
char.append(f'<g opacity="0">')
char.append(anim('opacity', ['0', '0', '1', '1', '0', '0'],
                 [0, RUN_T0 / TOTAL - 0.002, RUN_T0 / TOTAL, 4.78 / TOTAL, 5.02 / TOTAL, 1]))
char.append('<g>')
# translate across master keys
char.append(f'<animateTransform attributeName="transform" type="translate" '
            f'values="{";".join(trans_vals)}" keyTimes="{";".join(fmt(k) for k in KT)}" '
            f'dur="{TOTAL}s" repeatCount="1" fill="freeze"/>')
# swing rotation around the grip (local 3,-116): -14,9,-5,2,0 from 3.5->4.75s
char.append('<g>')
char.append(
    f'<animateTransform attributeName="transform" type="rotate" '
    f'values="0 3 -116;-14 3 -116;9 3 -116;-5 3 -116;2 3 -116;0 3 -116;0 3 -116" '
    f'keyTimes="0;.670;.726;.792;.849;.896;1" dur="{TOTAL}s" '
            f'repeatCount="1" fill="freeze"/>')
# speed lines (lime), local coords behind the figure
char.append(
    f'<g stroke="{LIME}" stroke-width="4" stroke-linecap="round" opacity="0">'
    f'<animate attributeName="opacity" values="0;0;.9;.4;.9;0;0" '
    f'keyTimes="0;.17;.25;.35;.45;.55;1" dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'<path d="M-40 -66 h-34"/><path d="M-52 -34 h-46"/><path d="M-36 -2 h-28"/></g>')
W = 14
for name in ('legL', 'armL', 'legR', 'armR'):
    char.append(f'<path fill="none" stroke="#fff" stroke-width="{W}" '
                f'stroke-linecap="round" stroke-linejoin="round" d="{limb_vals[name][0]}">'
                + anim('d', limb_vals[name], KT) + '</path>')
char.append(f'<path fill="none" stroke="#fff" stroke-width="{W}" '
            f'stroke-linecap="round" d="{torso_vals[0]}">'
            + anim('d', torso_vals, KT) + '</path>')
char.append(f'<circle cx="{head_x[0]}" cy="{head_y[0]}" r="13" fill="#fff">'
            + anim('cx', head_x, KT) + anim('cy', head_y, KT) + '</circle>')
char.append('</g></g></g>')
parts.append(''.join(char))

# ------------------------------------------- final frozen hanging silhouette
parts.append(
    f'<g fill="#fff" opacity="0">'
    f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;.90;1" '
    f'dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'{SIL_RECT}{SIL_GROUP}</g>')

parts.append('</svg>')
out = '\n'.join(parts) + '\n'
open(OUT, 'w').write(out)
print(f"wrote {OUT} ({len(out)} bytes, dur {TOTAL}s, {len(keys)} char keyframes)")
