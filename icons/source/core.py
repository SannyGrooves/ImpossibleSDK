"""Impossible Symbols v2: exact geometry, authored per glyph and per grid.

A glyph is a function g(n) that returns a list of Part for grid n (16 or 20).
Nothing is snapped after the fact: the author picks coordinates for each grid
with the helpers below, and curves are true arcs and cubic Beziers.

Part roles:
  stroke  a 1-unit (or w) stroked path
  solid   always filled (dots, status discs, carets)
Flags:
  acc     on the accent layer in the Accent style
  fill    its closed area fills in the Filled style
  inner   a detail inside a fill shape: stroke in Regular, cut out in Filled
  hole    always cut out of everything drawn before it
  gap     clears a 1-unit gap around itself in everything drawn before it
  join    names parts it may touch (the overlap gate skips those pairs)
"""
import math
import re

# A 1-unit stroke that runs at 45 degrees and ends on a pixel centre leaves its end pixel only about
# three-quarters inked, so its end reads grey and the arrowhead or chevron looks frayed. Each free
# 45-degree end is carried this far further along its own line, which inks the end pixel fully and
# spills about 3 percent into the next one (measured with resvg; see test_crisp_ends).
DIAG_END = 0.25
_TOK = re.compile(r"[MLHVACZ]|-?\d*\.?\d+(?:e-?\d+)?")
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "A": 7, "C": 6, "Z": 0}


def _cmds(d):
    t, out, i = _TOK.findall(d), [], 0
    while i < len(t):
        c = t[i]; i += 1
        k = _ARGS[c]
        out.append([c, [float(v) for v in t[i:i + k]]]); i += k
    return out


def crisp_ends(d, ext=DIAG_END):
    """Extend every free end of an open path whose end segment is a 45-degree line by ext along that line."""
    cmds = _cmds(d)
    starts = [i for i, (c, _) in enumerate(cmds) if c == "M"]
    for si, s0 in enumerate(starts):
        s1 = starts[si + 1] if si + 1 < len(starts) else len(cmds)
        sub = cmds[s0:s1]
        if any(c == "Z" for c, _ in sub) or len(sub) < 2:
            continue
        # start: M followed by L
        if sub[1][0] == "L":
            (x0, y0), (x1, y1) = sub[0][1], sub[1][1]
            dx, dy = x1 - x0, y1 - y0
            if abs(dx) >= 0.5 and abs(abs(dx) - abs(dy)) < 1e-6:
                ln = math.hypot(dx, dy)
                sub[0][1] = [x0 - dx / ln * ext, y0 - dy / ln * ext]
        # end: last command an L, from the point before it
        if sub[-1][0] == "L":
            prev = None
            for c, a in sub[:-1]:
                if c in "ML": prev = (a[0], a[1])
                elif c == "H": prev = (a[0], prev[1])
                elif c == "V": prev = (prev[0], a[0])
                elif c == "A": prev = (a[5], a[6])
                elif c == "C": prev = (a[4], a[5])
            x1, y1 = sub[-1][1]
            dx, dy = x1 - prev[0], y1 - prev[1]
            if abs(dx) >= 0.5 and abs(abs(dx) - abs(dy)) < 1e-6:
                ln = math.hypot(dx, dy)
                sub[-1][1] = [x1 + dx / ln * ext, y1 + dy / ln * ext]
    out = []
    for c, a in cmds:
        if c == "A":
            out.append(f"A{fmt(a[0])} {fmt(a[1])} {int(a[2])} {int(a[3])} {int(a[4])} {fmt(a[5])} {fmt(a[6])}")
        else:
            out.append(c + " ".join(fmt(v) for v in a))
    return "".join(out)


def fmt(v):
    v = round(v, 4)
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Part:
    def __init__(self, d, role="stroke", w=1.0, acc=False, fill=False, inner=False, hole=False, gap=False,
                 join=(), closed=False, name="", knock_solid=False, knock_d=None, knock_w=None, only=None, gap_w=1.0):
        if role == "stroke" and w == 1 and not d.rstrip().endswith("Z"):
            d = crisp_ends(d)
        self.d, self.role, self.w = d, role, w
        self.acc, self.fill, self.inner, self.hole, self.gap = acc, fill, inner, hole, gap
        self.join, self.closed, self.name = tuple(join), closed, name
        self.knock_solid = knock_solid   # Filled: cut the whole enclosed area, not only the stroke
        self.knock_d = knock_d           # Filled: the path to cut, when it must stop short of the outline
        self.knock_w = knock_w or w      # Filled: the width of that cut
        self.only = only                 # 'outline' (Regular and Accent) or 'filled': the part exists only there
        self.gap_w = gap_w               # the clearance a gap part keeps, in units


class Path:
    """Absolute path builder. Arcs take a centre-free SVG form; helpers give exact shapes."""

    def __init__(self):
        self.c = []

    def M(self, x, y):
        self.c.append(f"M{fmt(x)} {fmt(y)}"); return self

    def L(self, x, y):
        self.c.append(f"L{fmt(x)} {fmt(y)}"); return self

    def H(self, x):
        self.c.append(f"H{fmt(x)}"); return self

    def V(self, y):
        self.c.append(f"V{fmt(y)}"); return self

    def A(self, r, x, y, large=0, sweep=1, ry=None):
        ry = r if ry is None else ry
        self.c.append(f"A{fmt(r)} {fmt(ry)} 0 {large} {sweep} {fmt(x)} {fmt(y)}"); return self

    def C(self, x1, y1, x2, y2, x, y):
        self.c.append(f"C{fmt(x1)} {fmt(y1)} {fmt(x2)} {fmt(y2)} {fmt(x)} {fmt(y)}"); return self

    def Z(self):
        self.c.append("Z"); return self

    def s(self):
        return "".join(self.c)


# ---- exact shapes ---------------------------------------------------------
def circle(cx, cy, r):
    return Path().M(cx - r, cy).A(r, cx + r, cy).A(r, cx - r, cy).Z().s()


def ellipse(cx, cy, rx, ry):
    return Path().M(cx - rx, cy).A(rx, cx + rx, cy, ry=ry).A(rx, cx - rx, cy, ry=ry).Z().s()


def rrect(x0, y0, x1, y1, r=1.0):
    """Rounded rectangle by stroke centreline corners; r is the centreline radius."""
    if r <= 0:
        return Path().M(x0, y0).H(x1).V(y1).H(x0).Z().s()
    p = Path().M(x0 + r, y0).H(x1 - r).A(r, x1, y0 + r).V(y1 - r).A(r, x1 - r, y1).H(x0 + r)
    return p.A(r, x0, y1 - r).V(y0 + r).A(r, x0 + r, y0).Z().s()


def arc(cx, cy, r, a0, a1):
    """Open arc from a0 to a1 degrees, clockwise on screen (0 = east, 90 = south)."""
    sweep = (a1 - a0) % 360 or 360
    p0 = (cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
    p1 = (cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1)))
    return Path().M(*p0).A(r, *p1, large=1 if sweep > 180 else 0, sweep=1).s()


def poly(pts, closed=False, r=0.0):
    """Polyline with optional rounded corners of centreline radius r at every interior vertex,
    drawn as exact circular fillets (not chord approximations)."""
    n = len(pts)
    radius = (lambda i: r.get(i, 0.0)) if isinstance(r, dict) else (lambda i: r)
    if isinstance(r, dict) and not any(r.values()):
        r = 0
    if not isinstance(r, dict) and r <= 0:
        p = Path().M(*pts[0])
        for q in pts[1:]:
            p.L(*q)
        return (p.Z() if closed else p).s()
    out = Path()
    verts = list(range(n)) if closed else list(range(1, n - 1))
    first = True
    seq = list(range(n)) + ([0] if closed else [])
    pending_start = None
    for idx, i in enumerate(seq[:-1] if closed else seq):
        x, y = pts[i]
        if i in verts and radius(i) > 0:
            rr = radius(i)
            px, py = pts[i - 1]
            nx, ny = pts[(i + 1) % n]
            v1 = (px - x, py - y); v2 = (nx - x, ny - y)
            l1, l2 = math.hypot(*v1), math.hypot(*v2)
            u1 = (v1[0] / l1, v1[1] / l1); u2 = (v2[0] / l2, v2[1] / l2)
            cosang = max(-1, min(1, u1[0] * u2[0] + u1[1] * u2[1]))
            ang = math.acos(cosang)
            t = rr / math.tan(ang / 2) if ang > 1e-6 else 0
            a = (x + u1[0] * t, y + u1[1] * t); b = (x + u2[0] * t, y + u2[1] * t)
            cross = u1[0] * u2[1] - u1[1] * u2[0]
            sweep = 1 if cross < 0 else 0
            if first:
                out.M(*a); first = False; pending_start = a
            else:
                out.L(*a)
            out.A(rr, *b, sweep=sweep)
        else:
            if first:
                out.M(x, y); first = False
            else:
                out.L(x, y)
    if closed:
        out.Z()
    return out.s()


# ---- grid helpers -----------------------------------------------------------
class Grid:
    """Coordinates for grid n. c = centre; e0/e1 = the stroke-centre extremes (1.5 and n-1.5),
    so a 1-unit stroke's ink spans 1..n-1."""

    def __init__(self, n):
        self.n = n
        self.c = n / 2
        self.e0 = 1.5
        self.e1 = n - 1.5
        self.k = n / 16

    def s(self, v16):
        """Scale a 16-grid length to this grid, unsnapped (for curves and diagonals)."""
        return v16 * self.k

    def px(self, v16):
        """A 16-grid coordinate mapped to this grid and put on a pixel centre (k + 0.5)."""
        v = self.c + (v16 - 8) * self.k
        return math.floor(v) + 0.5

    def edge(self, v16):
        """A 16-grid coordinate mapped to this grid and put on a pixel edge (whole number)."""
        v = self.c + (v16 - 8) * self.k
        return float(round(v))

    def at(self, v16):
        """A 16-grid coordinate mapped to this grid, unsnapped."""
        return self.c + (v16 - 8) * self.k
