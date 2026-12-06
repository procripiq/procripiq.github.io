#!/usr/bin/env python3
"""Build all ProCripiq logo artwork from one parametric source.

The wordmark outlines are extracted at build time from the bundled Anton font
(assets/fonts/anton-latin-400-normal.woff2). Anton is Copyright 2011-2019
Vernon Adams, licensed under the SIL Open Font License 1.1.

Outputs: hero-logo.svg (SMIL animation), logo-static.svg (the frozen final
frame), icon.svg (square ring/person mark), mascot.svg (person-only chapter
figure), and favicon.ico. Run: python3 tools/build_logo.py
"""
import math
import os
import re
import subprocess
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, 'assets/fonts/anton-latin-400-normal.woff2')
HERO_OUT = os.path.join(ROOT, 'hero-logo.svg')
STATIC_OUT = os.path.join(ROOT, 'logo-static.svg')
ICON_OUT = os.path.join(ROOT, 'icon.svg')
MASCOT_OUT = os.path.join(ROOT, 'mascot.svg')
ICO_OUT = os.path.join(ROOT, 'favicon.ico')

TOTAL = 5.2
H = 400
BASELINE = 238.0
CAP = 228.0                      # 57% of the canvas height
SCALE = CAP / 1760.0             # Anton cap height in font units
TRACKING = 14.0
WORD_X = 155.0
BAR_BOTTOM = 238.0
WHITE = '#fff'
CREAM = '#e8dcc9'
LIME = '#C8FF2E'

# ------------------------------------------------------------------ wordmark
font = TTFont(FONT)
glyph_set = font.getGlyphSet()
cmap = font.getBestCmap()
LETTERS = 'PROCRIPI'             # correct spelling; the final Q is pictorial

def ntos(v):
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s

def glyph_path(ch):
    pen = SVGPathPen(glyph_set)
    glyph_set[cmap[ord(ch)]].draw(pen)
    d = pen.getCommands()
    # Build-time outlines are integer font units; compact any decimal noise.
    return re.sub(r'-?\d+\.\d+', lambda m: ntos(float(m.group(0))), d)

GLYPH_D = {ch: glyph_path(ch) for ch in sorted(set(LETTERS))}
letter_uses = []
x = WORD_X
for ch in LETTERS:
    adv = font['hmtx'][cmap[ord(ch)]][0] * SCALE
    matrix = f'matrix({ntos(SCALE)} 0 0 {ntos(-SCALE)} {ntos(x)} {ntos(BASELINE)})'
    letter_uses.append((ch, matrix))
    x += adv + TRACKING
word_end = x - TRACKING

# ------------------------------------------------------------------ Q geometry
RING_R = 68.0                    # centerline radius
RING_W = 36.0                    # heavy, matching Anton's stems
RING_CX = round(word_end + 28 + RING_R + RING_W / 2)
RING_CY = 104.0
GRIP = (float(RING_CX), RING_CY + RING_R)  # 6 o'clock on the ring centerline
RING_OR = RING_R + RING_W / 2

def ring_d(cx=RING_CX, cy=RING_CY, r=RING_R):
    # Starts at 6 o'clock, travels clockwise back to 6 o'clock.
    return (f'M{ntos(cx)} {ntos(cy+r)} '
            f'A{ntos(r)} {ntos(r)} 0 1 1 {ntos(cx)} {ntos(cy-r)} '
            f'A{ntos(r)} {ntos(r)} 0 1 1 {ntos(cx)} {ntos(cy+r)} Z')

RING_D = ring_d()

# ------------------------------------------------------------------ figure rig
def seg(p, ang, length):
    """ang: degrees, 0 = straight down (+y), positive = forward (+x)."""
    r = math.radians(ang)
    return (p[0] + length * math.sin(r), p[1] + length * math.cos(r))

def pt(x, y):
    return (round(x, 1), round(y, 1))

# Final hanging figure, in hip-local coordinates. The torso and limbs already
# lean down-right; hanging vertically would not read strongly enough as a Q tail.
HANG_JOINTS = {
    'legR': ((0, 0), (22, 42), (58, 78)),
    'legL': ((0, 0), (12, 45), (36, 86)),
    'armR': ((8, -38), (-20, -68), (-50, -99)),
    'armL': ((-24, -38), (-36, -68), (-46, -98)),
}
HANG = {
    'neck': (-5, -47), 'sh': (-8, -38), 'head': (-9, -69),
    'legR': 'h', 'legL': 'h', 'armR': 'h', 'armL': 'h',
}
# Effective grip midpoint used as the pendulum pivot and for exact catch placement.
GRIP_LOCAL = (-48.0, -98.5)
HANG_HIP = (GRIP[0] - GRIP_LOCAL[0], GRIP[1] - GRIP_LOCAL[1])

def pose_joints(p):
    hip = (0.0, 0.0)
    neck = p.get('neck', (9.0, -51.0))
    sh = p.get('sh', (7.0, -46.0))
    head = p.get('head', (14.0, -72.0))
    j = {'hip': hip, 'neck': neck, 'sh': sh, 'head': head}
    for name in ('legR', 'legL'):
        if isinstance(p[name], str):
            j[name] = HANG_JOINTS[name]
            continue
        if isinstance(p[name][0], tuple):
            j[name] = p[name]
            continue
        a1, bend = p[name]
        knee = seg(hip, a1, 34)
        foot = seg(knee, a1 - bend, 34)
        j[name] = (hip, pt(*knee), pt(*foot))
    for name in ('armR', 'armL'):
        if isinstance(p[name], str):
            j[name] = HANG_JOINTS[name]
            continue
        if isinstance(p[name][0], tuple):
            j[name] = p[name]
            continue
        a1, flex = p[name]
        el = seg(sh, a1, 25)
        ha = seg(el, a1 + flex, 25)
        j[name] = (sh, pt(*el), pt(*ha))
    return j

# Eight-pose forward stride. Positive leg angles step right/forward; the arm
# swing opposes the legs. Small hip bob keeps the cycle elastic rather than linear.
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

def run_pose(i):
    lr, ll, ar, al, dy = RUN[i % 8]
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
    # Explicit, nearly straight arms reaching upward for the grip.
    'armR': ((2, -48), (5, -80), (8, -113)),
    'armL': ((4, -48), (7, -79), (10, -111)), 'dy': 0,
}

RUN_T0, RUN_T1 = 0.9, 2.9
RUN_X0, RUN_X1 = -165.0, RING_CX - 72.0
HIP_Y = 315.0
STRIDES = 6

# Master keyframes: (time, hip-x, hip-y, pose)
keys = [(0.0, RUN_X0, HIP_Y + 2, run_pose(0))]
n_run = STRIDES * 8
for i in range(n_run + 1):
    t = RUN_T0 + (RUN_T1 - RUN_T0) * i / n_run
    xx = RUN_X0 + (RUN_X1 - RUN_X0) * i / n_run
    p = run_pose(i)
    keys.append((t, xx, HIP_Y + p['dy'], p))
keys += [
    (3.02, RING_CX - 62.0, HIP_Y + CROUCH['dy'], CROUCH),
    (3.15, RING_CX - 55.0, HIP_Y + 9.0, CROUCH),
    (3.25, RING_CX - 43.0, HIP_Y - 18.0, LAUNCH),
    (3.43, RING_CX - 18.0, HIP_Y - 65.0, TUCK),
    (3.59, RING_CX + 5.0, HIP_Y - 58.0, REACH),
    (3.70, HANG_HIP[0], HANG_HIP[1], HANG),
    (4.20, HANG_HIP[0], HANG_HIP[1], HANG),
    (TOTAL, HANG_HIP[0], HANG_HIP[1], HANG),
]
KT = [round(t / TOTAL, 5) for t, _, _, _ in keys]

def anim(attr, values, kts, dur=TOTAL):
    return (f'<animate attributeName="{attr}" values="{";".join(values)}" '
            f'keyTimes="{";".join(fmt(k) for k in kts)}" dur="{dur}s" '
            f'repeatCount="1" fill="freeze"/>')

def fmt(v):
    return f'{v:g}'

def limb_d(points):
    return 'M{} {}L{} {}L{} {}'.format(*points[0], *points[1], *points[2])

limb_vals = {k: [] for k in ('legR', 'legL', 'armR', 'armL')}
torso_vals, head_x, head_y, trans_vals = [], [], [], []
for t, xx, yy, p in keys:
    j = pose_joints(p)
    for k in limb_vals:
        limb_vals[k].append(limb_d(j[k]))
    torso_vals.append(f'M0 0L{fmt(j["neck"][0])} {fmt(j["neck"][1])}')
    head_x.append(fmt(j['head'][0]))
    head_y.append(fmt(j['head'][1]))
    trans_vals.append(f'{fmt(xx)} {fmt(yy)}')

FIG_W = 15

def person_static_elements():
    j = pose_joints(HANG)
    out = []
    for name in ('legL', 'armL', 'legR', 'armR'):
        out.append(f'<path fill="none" stroke="{WHITE}" stroke-width="{FIG_W}" '
                   f'stroke-linecap="round" stroke-linejoin="round" d="{limb_d(j[name])}"/>')
    out.append(f'<path fill="none" stroke="{WHITE}" stroke-width="{FIG_W}" '
               f'stroke-linecap="round" d="M0 0L{fmt(j["neck"][0])} {fmt(j["neck"][1])}"/>')
    out.append(f'<circle cx="{fmt(j["head"][0])}" cy="{fmt(j["head"][1])}" r="13" fill="{WHITE}"/>')
    return ''.join(out)

def person_static_transformed():
    return f'<g transform="translate({fmt(HANG_HIP[0])} {fmt(HANG_HIP[1])})">{person_static_elements()}</g>'

def bars_static():
    bars = [(28, 62), (64, 122), (100, 88)]
    return ''.join(
        f'<rect x="{x0}" y="{ntos(BAR_BOTTOM-hh)}" width="13" height="{hh}" rx="2"/>'
        for x0, hh in bars)

def letters_static():
    return ''.join(f'<use href="#g{ch}" transform="{matrix}"/>' for ch, matrix in letter_uses)

def defs():
    gs = ''.join(f'<path id="g{ch}" d="{d}"/>' for ch, d in GLYPH_D.items())
    clip = (f'<clipPath id="rise"><rect x="0" y="0" width="{CANVAS_W}" '
            f'height="{ntos(BASELINE + 4)}"/></clipPath>')
    return f'<defs>{gs}{clip}</defs>'

# Width is set by the rightmost foot plus breathing room; never squash Anton.
foot_right = HANG_HIP[0] + max(HANG_JOINTS['legR'][2][0], HANG_JOINTS['legL'][2][0]) + FIG_W / 2
CANVAS_W = int(math.ceil(max(foot_right + 24, RING_CX + RING_OR + 24)))

# ------------------------------------------------------------------ static SVG
static_parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CANVAS_W} {H}">',
    defs(),
    f'<g fill="{CREAM}">{bars_static()}</g>',
    f'<g fill="{WHITE}">{letters_static()}</g>',
    f'<path d="{RING_D}" fill="none" stroke="{WHITE}" stroke-width="{ntos(RING_W)}"/>',
    person_static_transformed(),
    '</svg>'
]
static_svg = '\n'.join(static_parts) + '\n'
open(STATIC_OUT, 'w').write(static_svg)

# ------------------------------------------------------------------ icon SVG
# Square crop of just the pictorial Q, centered with a small pad. The crop is
# intentionally tall because the human body is the Q tail.
minx = min(RING_CX - RING_OR, HANG_HIP[0] - 20)
maxx = max(RING_CX + RING_OR, foot_right)
miny = RING_CY - RING_OR
maxy = HANG_HIP[1] + HANG_JOINTS['legL'][2][1] + FIG_W / 2
pad = 12.0
content_w, content_h = maxx - minx, maxy - miny
side = math.ceil(max(content_w, content_h) + 2 * pad)
cxmid, cymid = (minx + maxx) / 2, (miny + maxy) / 2
vx, vy = cxmid - side / 2, cymid - side / 2
icon_svg = '\n'.join([
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side} {side}">',
    f'<g transform="translate({ntos(-vx)} {ntos(-vy)})">',
    f'<path d="{RING_D}" fill="none" stroke="{WHITE}" stroke-width="{ntos(RING_W)}"/>',
    person_static_transformed(),
    '</g>',
    '</svg>'
]) + '\n'
open(ICON_OUT, 'w').write(icon_svg)

# ------------------------------------------------------------------ hero SVG
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CANVAS_W} {H}">', defs()]

# 1. Cream bars tick upward, staggered, ease-out.
parts.append(f'<g fill="{CREAM}">')
for i, (x0, hh) in enumerate([(28, 62), (64, 122), (100, 88)]):
    beg = i * 0.08
    parts.append(
        f'<rect x="{x0}" y="{ntos(BAR_BOTTOM)}" width="13" height="0" rx="2">'
        f'<animate attributeName="height" values="0;{hh}" begin="{beg}s" dur="0.34s" '
        f'calcMode="spline" keySplines="0.2 0.8 0.3 1" repeatCount="1" fill="freeze"/>'
        f'<animate attributeName="y" values="{ntos(BAR_BOTTOM)};{ntos(BAR_BOTTOM-hh)}" begin="{beg}s" dur="0.34s" '
        f'calcMode="spline" keySplines="0.2 0.8 0.3 1" repeatCount="1" fill="freeze"/>'
        f'</rect>')
parts.append('</g>')

# 2. Correctly-spelled letters rise through the baseline clip, left to right.
parts.append(f'<g clip-path="url(#rise)"><g fill="{WHITE}">')
for i, (ch, matrix) in enumerate(letter_uses):
    beg = 0.35 + i * 0.07
    parts.append(
        f'<g transform="translate(0 245)">'
        f'<animateTransform attributeName="transform" type="translate" values="0 245;0 0" '
        f'begin="{beg:.2f}s" dur="0.46s" calcMode="spline" keySplines="0.2 0.8 0.3 1" '
        f'repeatCount="1" fill="freeze"/>'
        f'<use href="#g{ch}" transform="{matrix}"/></g>')
parts.append('</g></g>')

# The ring draws clockwise from the grip and closes at the grip.
parts.append(
    f'<path d="{RING_D}" fill="none" stroke="{WHITE}" stroke-width="{ntos(RING_W)}" '
    f'pathLength="100" stroke-dasharray="100" stroke-dashoffset="100">'
    # Dashing is only a draw-on device. At completion it discretely becomes
    # zero (solid), so the frozen ring rasterizes exactly like logo-static.svg.
    f'<animate attributeName="stroke-dasharray" values="100;0;0" keyTimes="0;.807692;1" '
    f'calcMode="discrete" dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'<animate attributeName="stroke-dashoffset" values="100;100;0;0" '
    f'keyTimes="0;.711538;.807692;1" dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'<animate attributeName="stroke" values="{LIME};{LIME};{WHITE};{WHITE}" '
    f'keyTimes="0;.711538;.807692;1" dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'</path>')

# Catch flash ticks at the grip.
parts.append(
    f'<g stroke="{LIME}" stroke-width="4" stroke-linecap="round" opacity="0">'
    f'<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;.708;.724;.775;1" '
    f'dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'<path d="M{ntos(GRIP[0]-22)} {ntos(GRIP[1]-16)}l-13 -11"/>'
    f'<path d="M{ntos(GRIP[0])} {ntos(GRIP[1]-24)}l0 -18"/>'
    f'<path d="M{ntos(GRIP[0]+22)} {ntos(GRIP[1]-16)}l13 -11"/></g>')

# Runner / climber. It is the final mark: there is no replacement or crossfade.
char = ['<g opacity="0">']
char.append(anim('opacity', ['0', '0', '1', '1'], [0, RUN_T0/TOTAL - 0.002, RUN_T0/TOTAL, 1]))
char.append('<g>')
char.append(f'<animateTransform attributeName="transform" type="translate" '
            f'values="{";".join(trans_vals)}" keyTimes="{";".join(fmt(k) for k in KT)}" '
            f'dur="{TOTAL}s" repeatCount="1" fill="freeze"/>')
char.append('<g>')
# Damped pendulum around the exact grip point. Before 4.2s rotation is zero.
pivx, pivy = GRIP_LOCAL
swing_times = [0, 4.20/TOTAL, 4.38/TOTAL, 4.65/TOTAL, 4.86/TOTAL, 5.04/TOTAL, 5.19/TOTAL, 1]
swing_vals = [0, 0, -14, 9, -4, 1.5, 0, 0]
char.append(
    f'<animateTransform attributeName="transform" type="rotate" '
    f'values="{";".join(f"{fmt(a)} {fmt(pivx)} {fmt(pivy)}" for a in swing_vals)}" '
    f'keyTimes="{";".join(fmt(k) for k in swing_times)}" dur="{TOTAL}s" '
    f'repeatCount="1" fill="freeze"/>')
# Trailing speed lines, visible only in the sprint.
char.append(
    f'<g stroke="{LIME}" stroke-width="4" stroke-linecap="round" opacity="0">'
    f'<animate attributeName="opacity" values="0;0;.9;.55;.85;0;0" '
    f'keyTimes="0;.172;.23;.37;.49;.565;1" dur="{TOTAL}s" repeatCount="1" fill="freeze"/>'
    f'<path d="M-40 -66h-34"/><path d="M-54 -34h-46"/><path d="M-36 -2h-28"/></g>')
for name in ('legL', 'armL', 'legR', 'armR'):
    char.append(f'<path fill="none" stroke="{WHITE}" stroke-width="{FIG_W}" '
                f'stroke-linecap="round" stroke-linejoin="round" d="{limb_vals[name][0]}">'
                + anim('d', limb_vals[name], KT) + '</path>')
char.append(f'<path fill="none" stroke="{WHITE}" stroke-width="{FIG_W}" '
            f'stroke-linecap="round" d="{torso_vals[0]}">'
            + anim('d', torso_vals, KT) + '</path>')
char.append(f'<circle cx="{head_x[0]}" cy="{head_y[0]}" r="13" fill="{WHITE}">'
            + anim('cx', head_x, KT) + anim('cy', head_y, KT) + '</circle>')
char.append('</g></g></g>')
parts.append(''.join(char))
parts.append('</svg>')
hero_svg = '\n'.join(parts) + '\n'
open(HERO_OUT, 'w').write(hero_svg)

# ------------------------------------------------------------------ mascot SVG
# Person-only hanging pictogram used on chapter dividers and the 404 page.
# The grip sits close to the top-left corner so CSS can pivot it on a divider.
mg_minx = GRIP[0] - 12
mg_miny = GRIP[1] - 12
mg_maxx = HANG_HIP[0] + max(HANG_JOINTS['legR'][2][0], HANG_JOINTS['legL'][2][0]) + FIG_W / 2 + 8
mg_maxy = HANG_HIP[1] + HANG_JOINTS['legL'][2][1] + FIG_W / 2 + 8
mg_w, mg_h = math.ceil(mg_maxx - mg_minx), math.ceil(mg_maxy - mg_miny)
mascot_svg = '\n'.join([
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {mg_w} {mg_h}">',
    f'<g transform="translate({ntos(-mg_minx)} {ntos(-mg_miny)})">',
    # A slightly oversized dark underlay keeps the white pictogram legible
    # when the 404 mascot swings across the cream numeral; on the site's dark
    # background the underlay simply disappears into the page.
    person_static_transformed().replace('stroke-width="15"', 'stroke-width="21"').replace('r="13"', 'r="16"').replace('#fff', '#07090a'),
    person_static_transformed(),
    '</g>',
    '</svg>'
]) + '\n'
open(MASCOT_OUT, 'w').write(mascot_svg)

# ------------------------------------------------------------------ favicon
pngs = []
for size in (16, 32, 48):
    png = f'/tmp/procripiq-icon-{size}.png'
    subprocess.run(['inkscape', ICON_OUT, '-o', png, '-w', str(size), '-h', str(size)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pngs.append(png)
subprocess.run(['magick', *pngs, ICO_OUT], check=True)

print(f'wrote hero-logo.svg {len(hero_svg)} bytes; logo-static.svg {len(static_svg)} bytes; '
      f'icon.svg {len(icon_svg)} bytes; mascot.svg {len(mascot_svg)} bytes; canvas {CANVAS_W}x{H}; icon {side}x{side}; grip {GRIP}')
