#!/usr/bin/env python3
"""Winding Number / Angle Summation demo (point-in-polygon via oriented angles).

Controls:
    Mouse drag / click     move the test point t (restarts the animation)
    Space                  pause / resume
    Right / Left arrow     step to the next / previous side (pauses)
    Tab                    cycle through the polygons
    R                      restart the animation from vertex 0
    D                      draw your own polygon: click = vertex, Enter = finish,
                           Backspace = remove last point, Esc = cancel
    Shift (while moving t) disable snapping to edges and vertices
    Q                      switch method: angle summation / quadrant crossings
    L                      switch language (English / Nederlands)
    Esc                    quit

Math (coordinates are y-up internally, flipped only when drawing):
    v_i  = p_i - t
    dθ_i = atan2(cross(v_i, v_{i+1}), dot(v_i, v_{i+1}))     (each |dθ| < π)
    Σ dθ_i = 2π·w   →  w ≠ 0: t is inside, w = 0: t is outside.

Quadrant method (same answer, integers only): the axes through t split the plane into quadrants
0..3 (counter-clockwise). For each side, dq = (q2 - q1) mod 4 → 0, +1, -1, or ±2 (sign from the
cross product). Σ dq = 4·w.
"""

import asyncio
import math
import os

import pygame

# ------------------------------------------------------------------ constants
CANVAS_W, H, PANEL_W = 820, 760, 380
W = CANVAS_W + PANEL_W
FPS = 60
SPEED = 170.0            # px/s along the outline
EPS = 1e-9
ON_EDGE_TOL = 0.75       # px: closer than this to a side counts as "on the boundary"
TAU = 2 * math.pi
VERTEX_SNAP = 12.0       # px: t snaps to a vertex within this distance
EDGE_SNAP = 9.0          # px: t snaps onto a side within this distance
MAX_CUSTOM = 12          # the side panel has room for about 12 rows

BG = (18, 20, 28)
PANEL_BG = (26, 29, 40)
POLY_FILL = (36, 42, 60)
POLY_LINE = (150, 160, 190)
TEXT = (225, 228, 238)
DIM = (120, 126, 145)
POS_COL = (60, 190, 235)     # blue: positive angle (counter-clockwise)
NEG_COL = (250, 140, 50)     # orange: negative angle (clockwise)
IN_COL = (70, 220, 120)
OUT_COL = (240, 80, 80)
EDGE_COL = (240, 200, 80)
MOVER_COL = (255, 235, 110)

# ------------------------------------------------------------------ language
STRINGS = {
    "en": {
        "title": "Winding number",
        "method_angle": "Method: angle sum",
        "method_quad": "Method: quadrant crossings",
        "formula_q": "Δq = (q2-q1) mod 4, ±2 via cross",
        "running_q": "Running sum ΣΔq",
        "cross_tag": "(cross)",
        "w_line_q": "w = ΣΔq/4 = {s}/4 = {w}",
        "sum_nonzero_q": "ΣΔq = 4·w  →  ≠ 0: t is inside",
        "sum_zero_q": "ΣΔq = 4·w  →  = 0: t is outside",
        "caption": "Winding number / angle summation",
        "poly_hex": "Convex hexagon",
        "poly_notch": "Non-convex polygon (deep notch)",
        "poly_custom": "Custom polygon",
        "poly_tri": "Triangle",
        "poly_L": "L-shape (reflex corner)",
        "poly_star": "Star (10 vertices, concave)",
        "poly_comb": "Comb (three teeth)",
        "poly_pentagram": "Pentagram (self-intersecting)",
        "per_side": "Contribution per side",
        "running": "Running sum ΣΔθ",
        "anim": "Animation",
        "st_done": "done",
        "st_paused": "paused",
        "st_running": "running…",
        "side": "side",
        "verdict": "Verdict",
        "inside": "INSIDE",
        "outside": "OUTSIDE",
        "on_edge": "ON THE EDGE",
        "after_all": "(after all sides are done)",
        "on_side": "(edge)",
        "edge_note1": "t lies on the boundary: this side",
        "edge_note2": "has no defined angle (±180°), so it",
        "edge_note3": "counts as 0: sum = a half turn.",
        "t_edge_label": "ON THE EDGE",
        "t_vertex_label": "ON A VERTEX",
        "on_vertex_tag": "(vertex)",
        "edge_or_vertex": "ON THE EDGE OR ON A VERTEX",
        "book_note1": "Note: the quadrant method cannot",
        "book_note2": "reliably tell if t is on an edge or",
        "book_note3": "vertex; here that comes from an",
        "book_note4": "explicit distance check.",
        "vertex_note1": "t is on a vertex: the two sides",
        "vertex_note2": "meeting here have no defined",
        "vertex_note3": "angle and both count as 0.",
        "w_line": "winding number w = {w}",
        "sum_nonzero": "Σ = 2π·w  →  ≠ 0: t is inside",
        "sum_zero": "Σ = 2π·w  →  = 0: t is outside",
        "hint": "Space: pause · ←/→: step · Tab: polygon · D: draw · Q: method · R: restart · L: NL",
        "draw_hint": "DRAW MODE: click = vertex ({n}/{max}) · Enter: finish (min. 3) · "
                     "Backspace: undo · Esc: cancel",
    },
    "nl": {
        "title": "Winding number",
        "method_angle": "Methode: hoeksom",
        "method_quad": "Methode: kwadrantovergangen",
        "formula_q": "Δq = (q2-q1) mod 4, ±2 via cross",
        "running_q": "Lopende som ΣΔq",
        "cross_tag": "(cross)",
        "w_line_q": "w = ΣΔq/4 = {s}/4 = {w}",
        "sum_nonzero_q": "ΣΔq = 4·w  →  ≠ 0: t ligt binnen",
        "sum_zero_q": "ΣΔq = 4·w  →  = 0: t ligt buiten",
        "caption": "Winding number / hoeksommatie",
        "poly_hex": "Convexe zeshoek",
        "poly_notch": "Niet-convexe veelhoek (diepe inkeping)",
        "poly_custom": "Eigen veelhoek",
        "poly_tri": "Driehoek",
        "poly_L": "L-vorm (holle hoek)",
        "poly_star": "Ster (10 hoekpunten, hol)",
        "poly_comb": "Kam (drie tanden)",
        "poly_pentagram": "Pentagram (zelfdoorsnijdend)",
        "per_side": "Bijdrage per zijde",
        "running": "Lopende som ΣΔθ",
        "anim": "Animatie",
        "st_done": "klaar",
        "st_paused": "gepauzeerd",
        "st_running": "bezig…",
        "side": "zijde",
        "verdict": "Eindoordeel",
        "inside": "BINNEN",
        "outside": "BUITEN",
        "on_edge": "OP DE RAND",
        "after_all": "(na afloop van alle zijden)",
        "on_side": "(rand)",
        "edge_note1": "t ligt op de rand: deze zijde heeft",
        "edge_note2": "geen gedefinieerde hoek (±180°), telt",
        "edge_note3": "dus als 0: som = een halve draai.",
        "t_edge_label": "OP DE RAND",
        "t_vertex_label": "OP EEN HOEKPUNT",
        "on_vertex_tag": "(hoekpunt)",
        "edge_or_vertex": "OP DE RAND OF OP EEN HOEKPUNT",
        "book_note1": "Let op: de kwadrantmethode kan niet",
        "book_note2": "betrouwbaar zien of t op een rand of",
        "book_note3": "hoekpunt ligt; dit komt hier uit een",
        "book_note4": "expliciete afstandscontrole.",
        "vertex_note1": "t ligt op een hoekpunt: de twee",
        "vertex_note2": "zijden die hier samenkomen hebben",
        "vertex_note3": "geen hoek en tellen als 0.",
        "w_line": "winding number w = {w}",
        "sum_nonzero": "Σ = 2π·w  →  ≠ 0: t ligt binnen",
        "sum_zero": "Σ = 2π·w  →  = 0: t ligt buiten",
        "hint": "Spatie: pauze · ←/→: stap · Tab: veelhoek · D: tekenen · Q: methode · R: herstart · L: EN",
        "draw_hint": "TEKENMODUS: klik = punt ({n}/{max}) · Enter: klaar (min. 3) · "
                     "Backspace: terug · Esc: stop",
    },
}
lang = "en"


def tr(key, **kw):
    text = STRINGS[lang][key]
    return text.format(**kw) if kw else text


# Polygons in counter-clockwise order (y up). Names are string keys, see STRINGS.
HEXAGON = [(410 + 230 * math.cos(math.radians(60 * k + 20)),
            380 + 230 * math.sin(math.radians(60 * k + 20))) for k in range(6)]
NOTCHED = [(120, 110), (290, 110), (410, 470), (530, 110),
           (700, 110), (700, 620), (420, 680), (120, 600)]
TRIANGLE = [(150, 140), (670, 180), (380, 640)]
L_SHAPE = [(150, 120), (670, 120), (670, 300), (350, 300), (350, 650), (150, 650)]
STAR = [(410 + (300 if k % 2 == 0 else 130) * math.cos(math.radians(90 + 36 * k)),
         380 + (300 if k % 2 == 0 else 130) * math.sin(math.radians(90 + 36 * k))) for k in range(10)]
PENTAGRAM = [(410 + 300 * math.cos(math.radians(90 + 144 * k)),
              380 + 300 * math.sin(math.radians(90 + 144 * k))) for k in range(5)]  # self-intersecting
COMB = [(100, 120), (720, 120), (720, 640), (600, 640), (600, 260), (465, 260),
        (465, 640), (355, 640), (355, 260), (220, 260), (220, 640), (100, 640)]
POLYGONS = [("poly_hex", HEXAGON), ("poly_notch", NOTCHED), ("poly_tri", TRIANGLE), ("poly_L", L_SHAPE),
            ("poly_star", STAR), ("poly_comb", COMB), ("poly_pentagram", PENTAGRAM),
            ("poly_custom", [])]       # the custom polygon must stay last
CUSTOM = len(POLYGONS) - 1


# ----------------------------------------------------------------------- math
def signed_angle(v1, v2):
    """Signed angle from v1 to v2; 0 for a zero vector (no division by zero)."""
    if math.hypot(*v1) < EPS or math.hypot(*v2) < EPS:
        return 0.0
    cross = v1[0] * v2[1] - v1[1] * v2[0]
    dot = v1[0] * v2[0] + v1[1] * v2[1]
    return math.atan2(cross, dot)


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def quadrant(v):
    """Quadrant 0..3 of v around t, counter-clockwise, following Weiler (Graphics Gems IV).

    The axes belong to the left and lower quadrants: t is treated as lying just inside quadrant 2, so a
    vertex on t is in quadrant 2 and every vector, also a zero or axis vector, is in exactly one quadrant.
    """
    dx, dy = v
    if dy > 0:
        return 0 if dx > 0 else 1
    return 3 if dx > 0 else 2


def quad_step(q1, q2, v1, v2):
    """Signed quadrant steps from v1 (in q1) to v2 (in q2): 0, +1, -1, or ±2 (a jump over a diagonal).

    A jump of two is resolved by which side of t the side passes: the sign of cross(v1, v2). If it passes
    exactly through t (cross = 0), t is treated as lying infinitesimally down-left inside Q2, which breaks the
    tie by the direction of the side (v2 - v1).
    """
    d = (q2 - q1) % 4
    if d == 0:
        return 0
    if d == 1:
        return 1
    if d == 3:
        return -1
    c = cross2(v1, v2)
    if c == 0:
        dx, dy = v2[0] - v1[0], v2[1] - v1[1]
        c = -dy if dy != 0 else dx
    return 2 if c >= 0 else -2


def dist_to_segment(t, a, b):
    ab = (b[0] - a[0], b[1] - a[1])
    L2 = ab[0] ** 2 + ab[1] ** 2
    u = 0.0 if L2 < EPS else max(0.0, min(1.0, ((t[0] - a[0]) * ab[0] + (t[1] - a[1]) * ab[1]) / L2))
    return math.hypot(t[0] - (a[0] + u * ab[0]), t[1] - (a[1] + u * ab[1]))


class Model:
    """Holds the polygon, the test point and the animation progress."""

    def __init__(self):
        self.poly_idx = 0
        self.t = (430.0, 400.0)
        self.pos = 0.0          # 0..n: integer part = side, fraction = progress along that side
        self.playing = True
        self.quad = False       # False: angle summation, True: quadrant crossings
        self.recompute()

    @property
    def pts(self):
        return POLYGONS[self.poly_idx][1]

    @property
    def n(self):
        return len(self.pts)

    def recompute(self):
        """dθ per side (0 if t lies on that side) and the full sum."""
        p, t = self.pts, self.t
        self.on_edge = [dist_to_segment(t, p[i], p[(i + 1) % self.n]) < ON_EDGE_TOL for i in range(self.n)]
        self.deltas = []
        for i in range(self.n):
            if self.on_edge[i]:
                self.deltas.append(0.0)
            else:
                self.deltas.append(signed_angle(self.vec(i), self.vec((i + 1) % self.n)))
        self.on_vertex = any(math.dist(t, q) < ON_EDGE_TOL for q in p)
        self.total = sum(self.deltas)
        self.winding = round(self.total / TAU)
        self.inside = self.winding != 0 and not any(self.on_edge)
        # quadrant method: quadrant of every vertex, and the signed steps per side
        self.quads = [quadrant(self.vec(i)) for i in range(self.n)]
        self.qdeltas = [quad_step(self.quads[i], self.quads[(i + 1) % self.n],
                                  self.vec(i), self.vec((i + 1) % self.n)) for i in range(self.n)]
        self.qtotal = sum(self.qdeltas)

    def vec(self, i):
        p = self.pts[i % self.n]
        return (p[0] - self.t[0], p[1] - self.t[1])

    def restart(self):
        self.pos = 0.0

    def snapped(self, t):
        """Nearest vertex within VERTEX_SNAP, else nearest point on a side within EDGE_SNAP, else t."""
        p, n = self.pts, self.n
        v = min(p, key=lambda q: math.dist(q, t))
        if math.dist(v, t) <= VERTEX_SNAP:
            return v
        best, best_d = t, EDGE_SNAP
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]
            ab = (b[0] - a[0], b[1] - a[1])
            L2 = ab[0] ** 2 + ab[1] ** 2
            if L2 < EPS:
                continue
            u = max(0.0, min(1.0, ((t[0] - a[0]) * ab[0] + (t[1] - a[1]) * ab[1]) / L2))
            q = (a[0] + u * ab[0], a[1] + u * ab[1])
            if math.dist(q, t) < best_d:
                best, best_d = q, math.dist(q, t)
        return best

    def set_t(self, t, snap=False):
        if snap:
            t = self.snapped(t)
        self.t = (max(0.0, min(CANVAS_W, t[0])), max(0.0, min(H, t[1])))
        self.recompute()
        self.restart()

    def set_custom(self, pts):
        """Adopt a drawn polygon; force counter-clockwise order via the shoelace formula."""
        area2 = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        POLYGONS[CUSTOM] = ("poly_custom", list(pts) if area2 >= 0 else list(reversed(pts)))
        self.poly_idx = CUSTOM
        self.recompute()
        self.restart()

    def switch_poly(self):
        while True:  # skip a custom polygon that has not been drawn yet
            self.poly_idx = (self.poly_idx + 1) % len(POLYGONS)
            if len(POLYGONS[self.poly_idx][1]) >= 3:
                break
        self.recompute()
        self.restart()

    def update(self, dt):
        if not self.playing or self.pos >= self.n:
            return
        i = int(self.pos)
        a, b = self.pts[i], self.pts[(i + 1) % self.n]
        length = max(math.dist(a, b), 1.0)
        self.pos = min(self.n, self.pos + SPEED * dt / length)

    def step(self, direction):
        self.playing = False
        if direction > 0:
            self.pos = min(self.n, math.floor(self.pos + EPS) + 1)
        else:
            self.pos = max(0, math.ceil(self.pos - EPS) - 1)

    # --- derived animation quantities
    @property
    def done(self):
        return self.pos >= self.n

    @property
    def cur(self):
        """Index of the side currently being walked (n when finished)."""
        return min(int(self.pos), self.n)

    def mover(self):
        if self.done:
            return self.pts[0]
        i, f = self.cur, self.pos - int(self.pos)
        a, b = self.pts[i], self.pts[(i + 1) % self.n]
        return (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))

    def partial(self):
        """Angle already covered on the current side (from p_i to the moving point)."""
        if self.done or self.on_edge[self.cur]:
            return 0.0
        m = self.mover()
        return signed_angle(self.vec(self.cur), (m[0] - self.t[0], m[1] - self.t[1]))

    def running_total(self):
        return sum(self.deltas[:self.cur]) + self.partial()

    def mover_vec(self):
        m = self.mover()
        return (m[0] - self.t[0], m[1] - self.t[1])

    def mover_quadrant(self):
        return quadrant(self.mover_vec())

    def qpartial(self):
        """Quadrant steps already taken on the current side."""
        if self.done:
            return 0
        return quad_step(self.quads[self.cur], self.mover_quadrant(), self.vec(self.cur), self.mover_vec())

    def qrunning(self):
        return sum(self.qdeltas[:self.cur]) + self.qpartial()


# -------------------------------------------------------------------- drawing
def S(p):
    """Math coordinates (y up) → screen."""
    return (p[0], H - p[1])


def arc_pts(c, r, a0, da):
    steps = max(2, int(abs(da) / 0.05) + 1)
    return [S((c[0] + r * math.cos(a0 + da * k / steps), c[1] + r * math.sin(a0 + da * k / steps)))
            for k in range(steps + 1)]


def dashed(surf, color, a, b, dash=5, gap=7, width=1):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 1:
        return
    ux, uy = dx / L, dy / L
    d = 0.0
    while d < L:
        e = min(d + dash, L)
        pygame.draw.line(surf, color, (a[0] + ux * d, a[1] + uy * d), (a[0] + ux * e, a[1] + uy * e), width)
        d += dash + gap


def fmt_deg(rad):
    d = math.degrees(rad)
    if abs(d) < 0.05:
        d = 0.0
    return f"{d:+.1f}°"


def fmt_rad(rad):
    return f"{0.0 if abs(rad) < 5e-4 else rad:+.3f}"


def fmt_total(rad):
    d = math.degrees(rad)
    d = 0.0 if abs(d) < 0.05 else d
    k = rad / TAU
    if abs(k) < 1e-3:
        pi_txt = "0"
    elif abs(k - round(k)) < 1e-3:
        r = round(k)
        pi_txt = ("-" if r < 0 else "") + f"{2 * abs(r)}π"
    else:
        pi_txt = f"{rad:.3f} rad"
    return f"{d:.1f}° ({pi_txt})"


def draw_draft(screen, small, draft):
    sp = [S(p) for p in draft]
    if len(sp) >= 3:
        pygame.draw.polygon(screen, POLY_FILL, sp)
    if len(sp) >= 2:
        pygame.draw.lines(screen, POLY_LINE, len(sp) >= 3, sp, 2)
    if sp:
        dashed(screen, DIM, sp[-1], pygame.mouse.get_pos())
    for i, p in enumerate(sp):
        pygame.draw.circle(screen, MOVER_COL if i == 0 else POLY_LINE, p, 5)
        screen.blit(small.render(f"p{i}", True, DIM), (p[0] + 8, p[1] - 22))
    msg = tr("draw_hint", n=len(draft), max=MAX_CUSTOM)
    screen.blit(small.render(msg, True, MOVER_COL), (12, H - 24))


def draw_scene(screen, overlay, fonts, m, draft=None):
    small, mid, big = fonts
    t, pts, n = m.t, m.pts, m.n
    screen.fill(BG)
    pygame.draw.rect(screen, (22, 25, 35), (0, 0, CANVAS_W, H))
    if draft is not None:
        draw_draft(screen, small, draft)
        draw_panel(screen, fonts, m)
        return

    # polygon
    sp = [S(p) for p in pts]
    pygame.draw.polygon(screen, POLY_FILL, sp)
    pygame.draw.polygon(screen, POLY_LINE, sp, 2)
    cx = sum(q[0] for q in sp) / n
    cy = sum(q[1] for q in sp) / n
    for i, p in enumerate(sp):
        pygame.draw.circle(screen, POLY_LINE, p, 4)
        a, b = sp[i], sp[(i + 1) % n]
        mid_pt = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        ux, uy, nx, ny = dx / L, dy / L, -dy / L, dx / L
        tip = (mid_pt[0] + ux * 7, mid_pt[1] + uy * 7)  # direction arrow
        pygame.draw.polygon(screen, POLY_LINE, [tip, (mid_pt[0] - ux * 5 + nx * 5, mid_pt[1] - uy * 5 + ny * 5),
                                                (mid_pt[0] - ux * 5 - nx * 5, mid_pt[1] - uy * 5 - ny * 5)])
        # vertex label, pushed away from the centroid
        lx, ly = p[0] - cx, p[1] - cy
        ll = math.hypot(lx, ly) or 1
        lab = small.render(f"p{i}" + (f" q{m.quads[i]}" if m.quad else ""), True, DIM)
        screen.blit(lab, (p[0] + lx / ll * 16 - lab.get_width() / 2, p[1] + ly / ll * 16 - lab.get_height() / 2))

    cur, done = m.cur, m.done
    mover = m.mover()
    ts = S(t)

    # finished angle sectors (faint) + current sector (bright)
    overlay.fill((0, 0, 0, 0))
    for i in (() if m.quad else range(cur)):
        d = m.deltas[i]
        if abs(d) < 1e-6:
            continue
        a0 = math.atan2(m.vec(i)[1], m.vec(i)[0])
        col = POS_COL if d > 0 else NEG_COL
        pygame.draw.polygon(overlay, (*col, 38), [ts] + arc_pts(t, 70, a0, d))
    part = m.partial()
    if not m.quad and not done and abs(part) > 1e-6:
        a0 = math.atan2(m.vec(cur)[1], m.vec(cur)[0])
        col = POS_COL if part > 0 else NEG_COL
        pygame.draw.polygon(overlay, (*col, 150), [ts] + arc_pts(t, 70, a0, part))
    if m.quad:
        if not done:  # tint the quadrant the moving point is in
            qm = m.mover_quadrant()
            x, y = ts
            rects = {0: (x, 0, CANVAS_W - x, y), 1: (0, 0, x, y), 2: (0, y, x, H - y), 3: (x, y, CANVAS_W - x, H - y)}
            pygame.draw.rect(overlay, (*MOVER_COL, 34), rects[qm])
    screen.blit(overlay, (0, 0))
    if m.quad:
        dashed(screen, (120, 130, 165), (0, ts[1]), (CANVAS_W, ts[1]))
        dashed(screen, (120, 130, 165), (ts[0], 0), (ts[0], H))
        for k, (ox, oy) in enumerate([(80, -95), (-80, -95), (-80, 125), (80, 125)]):
            lab = small.render(f"Q{k}", True, (150, 158, 190))
            screen.blit(lab, (ts[0] + ox - lab.get_width() / 2, ts[1] + oy - lab.get_height() / 2))

    # rays from t: visited vertices (dotted), previous vertex, moving point
    last_visited = n - 1 if done else cur
    for i in range(0, last_visited + 1):
        if i == cur and not done:
            continue
        dashed(screen, (85, 92, 120), ts, S(pts[i]))
    if not done:
        dashed(screen, (190, 195, 215), ts, S(pts[cur]), width=2)       # previous vertex p_i
        pygame.draw.line(screen, MOVER_COL, ts, S(mover), 2)             # ray to the moving point
        pygame.draw.line(screen, MOVER_COL, S(pts[cur]), S(mover), 3)    # part of the side already walked

    # cumulative arc meter around t
    total = m.running_total()
    R = 42
    pygame.draw.circle(screen, (60, 66, 88), ts, R, 1)
    a_start = (m.quads[0] + 0.5) * math.pi / 2 if m.quad else math.atan2(m.vec(0)[1], m.vec(0)[0])
    shown = max(-TAU, min(TAU, total))
    if m.quad:
        sweep = max(-TAU, min(TAU, m.qrunning() * math.pi / 2))
        if abs(sweep) > 1e-4:
            col = IN_COL if abs(abs(sweep) - TAU) < 1e-3 else POS_COL if sweep > 0 else NEG_COL
            pygame.draw.lines(screen, col, False, arc_pts(t, R, a_start, sweep), 6)
    elif any(m.on_edge):
        # t is on a side: that side's half turn is undefined and counts as 0. Draw each side at its
        # true angle (like the sectors) so the ring lines up, with the skipped half turn dotted.
        for i in range(cur):
            a0 = math.atan2(m.vec(i)[1], m.vec(i)[0])
            if m.on_edge[i]:
                if math.hypot(*m.vec(i)) < EPS or math.hypot(*m.vec(i + 1)) < EPS:
                    continue  # t is a vertex of this side: no direction to anchor the dotted arc
                for q in arc_pts(t, R, a0, math.pi)[::3]:
                    pygame.draw.circle(screen, EDGE_COL, q, 2)
            elif abs(m.deltas[i]) > 1e-6:
                pygame.draw.lines(screen, POS_COL if m.deltas[i] > 0 else NEG_COL, False,
                                  arc_pts(t, R, a0, m.deltas[i]), 6)
        if not done and abs(part) > 1e-6:
            a0 = math.atan2(m.vec(cur)[1], m.vec(cur)[0])
            pygame.draw.lines(screen, POS_COL if part > 0 else NEG_COL, False, arc_pts(t, R, a0, part), 6)
    elif abs(shown) > 1e-4:
        col = POS_COL if shown > 0 else NEG_COL
        if abs(abs(shown) - TAU) < 1e-3:
            col = IN_COL
        pygame.draw.lines(screen, col, False, arc_pts(t, R, a_start, shown), 6)
    s0 = S((t[0] + (R - 7) * math.cos(a_start), t[1] + (R - 7) * math.sin(a_start)))
    s1 = S((t[0] + (R + 7) * math.cos(a_start), t[1] + (R + 7) * math.sin(a_start)))
    pygame.draw.line(screen, TEXT, s0, s1, 1)  # start mark of the meter

    # moving point + test point
    if not done:
        pygame.draw.circle(screen, MOVER_COL, S(mover), 7)
        pygame.draw.circle(screen, (20, 20, 20), S(mover), 7, 1)
    on_edge = any(m.on_edge)
    # the verdict colour is only revealed once the animation has finished
    tcol = (EDGE_COL if on_edge else IN_COL if m.inside else OUT_COL) if done else (200, 205, 220)
    pygame.draw.circle(screen, tcol, ts, 9)
    pygame.draw.circle(screen, (255, 255, 255), ts, 9, 2)
    screen.blit(small.render("t", True, TEXT), (ts[0] + 12, ts[1] - 24))
    sum_txt = f"ΣΔq = {m.qrunning()} ({m.qrunning() * 90}°)" if m.quad else f"ΣΔθ = {fmt_total(total)}"
    lab = small.render(sum_txt, True, TEXT)
    screen.blit(lab, (ts[0] - lab.get_width() / 2, ts[1] + R + 8))
    if on_edge and done:
        lab = small.render(tr("edge_or_vertex" if m.quad else "t_vertex_label" if m.on_vertex else "t_edge_label"),
                           True, EDGE_COL)
        screen.blit(lab, (ts[0] - lab.get_width() / 2, ts[1] + R + 28))

    screen.blit(small.render(tr("hint"), True, DIM), (12, H - 24))
    draw_panel(screen, fonts, m)


def draw_panel(screen, fonts, m):
    small, mid, big = fonts
    total = m.running_total()
    x0 = CANVAS_W
    pygame.draw.rect(screen, PANEL_BG, (x0, 0, PANEL_W, H))
    pygame.draw.line(screen, (50, 55, 75), (x0, 0), (x0, H), 1)
    x, y = x0 + 20, 18

    def put(text, font, col, dy, xx=None):
        nonlocal y
        screen.blit(font.render(text, True, col), (xx if xx is not None else x, y))
        y += dy

    put(tr("title"), big, TEXT, 30)
    put(tr(POLYGONS[m.poly_idx][0]), small, DIM, 24)
    put(tr("method_quad" if m.quad else "method_angle"), small, MOVER_COL, 22)
    put(tr("formula_q") if m.quad else "Δθ = atan2(cross(v1,v2), dot(v1,v2))", small, DIM, 30)

    put(tr("per_side"), mid, TEXT, 26)
    for i in range(m.n):
        j = (i + 1) % m.n
        label = f"p{i}→p{j}"
        if i < m.cur or m.done:
            if m.quad:
                dq = m.qdeltas[i]
                col = POS_COL if dq > 0 else NEG_COL if dq < 0 else DIM
                txt = f"q{m.quads[i]}→q{m.quads[j]}  {dq:+d} ({dq * 90:+d}°)"
            else:
                d = m.deltas[i]
                col = POS_COL if d > 0.0005 else NEG_COL if d < -0.0005 else DIM
                txt = f"{fmt_deg(d):>8}  {fmt_rad(d):>7} rad"
            at_vertex = math.hypot(*m.vec(i)) < ON_EDGE_TOL or math.hypot(*m.vec(j)) < ON_EDGE_TOL
            if m.quad:
                tag = "  " + tr("cross_tag") if abs(m.qdeltas[i]) == 2 else ""
            elif m.on_edge[i]:
                tag = "  " + tr("on_vertex_tag" if at_vertex else "on_side")
            else:
                tag = ""
        elif i == m.cur:
            col = MOVER_COL
            if m.quad:
                dq = m.qpartial()
                txt = f"q{m.quads[i]}→q{m.mover_quadrant()}  {dq:+d} ({dq * 90:+d}°)"
            else:
                d = m.partial()
                txt = f"{fmt_deg(d):>8}  {fmt_rad(d):>7} rad"
            tag = "  ◄"
        else:
            col, txt, tag = (70, 75, 95), "     …", ""
        if i == m.cur and not m.done:
            pygame.draw.rect(screen, (45, 50, 72), (x - 8, y - 2, PANEL_W - 24, 24), border_radius=4)
        put(label, small, DIM, 0)
        put(txt + tag, small, col, 24, x + 78)

    y += 10
    pygame.draw.line(screen, (50, 55, 75), (x, y), (x0 + PANEL_W - 20, y), 1)
    y += 12
    if m.quad:
        q = m.qrunning()
        put(tr("running_q"), mid, TEXT, 26)
        put(f"{q} ({q * 90}°)", big, POS_COL if q > 0 else NEG_COL if q < 0 else TEXT, 40)
    else:
        put(tr("running"), mid, TEXT, 26)
        scol = POS_COL if total > 0.0005 else NEG_COL if total < -0.0005 else TEXT
        put(fmt_total(total), big, scol, 40)

    status = tr("st_done") if m.done else (tr("st_paused") if not m.playing else tr("st_running"))
    put(f"{tr('anim')}: {status}   ({tr('side')} {min(m.cur + (0 if m.done else 1), m.n)}/{m.n})",
        small, DIM, 30)

    if m.quad:  # the quadrant convention always decides inside/outside, boundary or not
        verdict, vcol = (tr("inside"), IN_COL) if m.qtotal else (tr("outside"), OUT_COL)
    elif any(m.on_edge):
        verdict, vcol = tr("t_vertex_label" if m.on_vertex else "on_edge"), EDGE_COL
    elif m.inside:
        verdict, vcol = tr("inside"), IN_COL
    else:
        verdict, vcol = tr("outside"), OUT_COL
    put(tr("verdict"), mid, TEXT, 26)
    if m.done:
        put(verdict, big, vcol, 34)
        if m.quad and any(m.on_edge):
            put(tr("edge_or_vertex"), small, EDGE_COL, 22)
            for k in ("book_note1", "book_note2", "book_note3", "book_note4"):
                put(tr(k), small, DIM, 20)
        elif any(m.on_edge):
            for k in (("vertex_note1", "vertex_note2", "vertex_note3") if m.on_vertex
                      else ("edge_note1", "edge_note2", "edge_note3")):
                put(tr(k), small, DIM, 20)
        else:
            if m.quad:
                put(tr("w_line_q", s=m.qtotal, w=m.qtotal // 4), small, DIM, 22)
                put(tr("sum_nonzero_q") if m.qtotal else tr("sum_zero_q"), small, DIM, 22)
            else:
                put(tr("w_line", w=m.winding), small, DIM, 22)
                put(tr("sum_nonzero") if m.winding else tr("sum_zero"), small, DIM, 22)
    else:
        put(tr("after_all"), small, DIM, 26)


# ----------------------------------------------------------------------- main
async def main():
    global lang
    pygame.init()
    pygame.display.set_caption(tr("caption"))
    screen = pygame.display.set_mode((W, H))
    overlay = pygame.Surface((CANVAS_W, H), pygame.SRCALPHA)
    ttf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "DejaVuSansMono.ttf")
    if os.path.exists(ttf):  # bundled font: required in the browser, also used on desktop
        fonts = (pygame.font.Font(ttf, 15), pygame.font.Font(ttf, 18), pygame.font.Font(ttf, 26))
    else:
        names = "menlo,consolas,dejavusansmono,couriernew,monospace"
        fonts = (pygame.font.SysFont(names, 15), pygame.font.SysFont(names, 18, bold=True),
                 pygame.font.SysFont(names, 26, bold=True))
    clock = pygame.time.Clock()
    m = Model()
    dragging = False
    draft = None  # list of vertices while in draw mode, otherwise None

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_l:
                lang = "nl" if lang == "en" else "en"
                pygame.display.set_caption(tr("caption"))
            elif e.type == pygame.KEYDOWN and draft is not None:
                if e.key == pygame.K_ESCAPE:
                    draft = None
                elif e.key == pygame.K_BACKSPACE and draft:
                    draft.pop()
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and len(draft) >= 3:
                    m.set_custom(draft)
                    m.playing = True
                    draft = None
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_d:
                    draft, dragging = [], False
                elif e.key == pygame.K_q:
                    m.quad = not m.quad
                elif e.key == pygame.K_SPACE:
                    if m.done:
                        m.restart()
                        m.playing = True
                    else:
                        m.playing = not m.playing
                elif e.key == pygame.K_RIGHT:
                    m.step(+1)
                elif e.key == pygame.K_LEFT:
                    m.step(-1)
                elif e.key == pygame.K_TAB:
                    m.switch_poly()
                elif e.key == pygame.K_r:
                    m.restart()
                    m.playing = True
            elif e.type == pygame.MOUSEBUTTONDOWN and draft is not None:
                if e.button == 1 and e.pos[0] < CANVAS_W and len(draft) < MAX_CUSTOM:
                    draft.append((float(e.pos[0]), float(H - e.pos[1])))
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and e.pos[0] < CANVAS_W:
                dragging = True
                m.set_t((e.pos[0], H - e.pos[1]), snap=not pygame.key.get_mods() & pygame.KMOD_SHIFT)
            elif e.type == pygame.MOUSEMOTION and dragging:
                m.set_t((e.pos[0], H - e.pos[1]), snap=not pygame.key.get_mods() & pygame.KMOD_SHIFT)
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                dragging = False
        m.update(dt)
        draw_scene(screen, overlay, fonts, m, draft)
        pygame.display.flip()
        await asyncio.sleep(0)  # lets the browser repaint (needed for the WebAssembly build)
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
