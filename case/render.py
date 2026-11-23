"""Z-buffer renders of the case, headless. From the repo root:
    freecadcmd -c "exec(open('case/render.py').read())"
Writes case/img/*.png. About 30 s."""
import os, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import FreeCAD, Part
ns = {"__name__": "plc_case_lib"}
exec(open("case/plc_case.py").read(), ns)
parts, mocks, ok = ns["build"](export=False)
od = ns["open_door"]; OUT = os.environ.get("OUTDIR", "case/img"); os.makedirs(OUT, exist_ok=True)
RES = 900

def tris(shape, tol=0.08):
    v, f = shape.tessellate(tol)
    v = np.array([[p.x, p.y, p.z] for p in v]); return v[np.array(f)]

def look(az, el):
    # camera direction (from target to eye) in model coords; model Y is up
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)])  # az=0 -> front (+Z)
    up = np.array([0, 1.0, 0]) if abs(e) < np.radians(89) else np.array([0, 0, -1.0])
    r = np.cross(up, d); r /= np.linalg.norm(r); u = np.cross(d, r)
    return r, u, d

def render(items, az, el, name, title, cut_x=None):
    r, u, d = look(az, el)
    allT, cols, ids = [], [], []
    for i, (s, c) in enumerate(items):
        if cut_x is not None:
            s = s.common(Part.makeBox(300, 300, 300, FreeCAD.Vector(cut_x, -150, -100)))
            if s.Volume < 1e-3: continue
        t = tris(s); allT.append(t); cols += [c] * len(t); ids += [i] * len(t)
    T = np.concatenate(allT); C = np.array(cols); ID = np.array(ids)
    P = np.stack([T @ r, T @ u, T @ d], axis=-1)          # screen x, y, depth (bigger = closer)
    lo = P[:, :, :2].reshape(-1, 2).min(0); hi = P[:, :, :2].reshape(-1, 2).max(0)
    sc = (RES * 0.9) / (hi - lo).max(); off = (RES - (hi - lo) * sc) / 2
    S2 = (P[:, :, :2] - lo) * sc + off
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    N[(N @ d) < 0] *= -1
    L1 = d * 0.6 + u * 0.6 + r * -0.5; L1 /= np.linalg.norm(L1)
    shade = 0.30 + 0.55 * np.clip(N @ L1, 0, 1) + 0.25 * np.clip(N @ d, 0, 1) ** 4
    zb = np.full((RES, RES), -1e9); img = np.ones((RES, RES, 3)); nb = np.zeros((RES, RES, 3)); ib = -np.ones((RES, RES), int)
    for k in range(len(T)):
        (x0, y0), (x1, y1), (x2, y2) = S2[k]; z = P[k, :, 2]
        xa, xb = int(max(min(x0, x1, x2), 0)), int(min(max(x0, x1, x2) + 1, RES))
        ya, yb = int(max(min(y0, y1, y2), 0)), int(min(max(y0, y1, y2) + 1, RES))
        if xa >= xb or ya >= yb: continue
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
        w0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
        w1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not m.any(): continue
        Z = w0 * z[0] + w1 * z[1] + w2 * z[2]
        sub = zb[ya:yb, xa:xb]; upd = m & (Z > sub)
        sub[upd] = Z[upd]
        img[ya:yb, xa:xb][upd] = np.clip(C[k] * shade[k], 0, 1)
        nb[ya:yb, xa:xb][upd] = N[k]; ib[ya:yb, xa:xb][upd] = ID[k]
    # outlines: depth jumps, normal creases, part boundaries
    edge = np.zeros((RES, RES), bool)
    for ax in (0, 1):
        dz = np.abs(np.diff(zb, axis=ax)); dn = 1 - (np.roll(nb, -1, axis=ax) * nb).sum(-1)
        di = np.roll(ib, -1, axis=ax) != ib
        e = (dz > 1.2) | (np.take(dn, range(dz.shape[ax]), axis=ax) > 0.25) | np.take(di, range(dz.shape[ax]), axis=ax)
        if ax == 0: edge[:-1] |= e
        else: edge[:, :-1] |= e
    edge &= (zb > -1e8) | np.roll(zb > -1e8, 1, 0) | np.roll(zb > -1e8, 1, 1)
    img[edge] *= 0.35
    img = img[::-1]
    plt.figure(figsize=(7, 7), dpi=130); plt.imshow(img); plt.axis("off"); plt.title(title, fontsize=10)
    plt.tight_layout(); plt.savefig(os.path.join(OUT, name)); plt.close(); print("wrote", name)

CASE = np.array([0.30, 0.33, 0.36]); DOOR = np.array([0.72, 0.75, 0.78]); LATCH = np.array([0.15, 0.15, 0.15])
MC = {"terminals": (0.20, 0.60, 0.30), "rj45": (0.85, 0.85, 0.82), "sma": (0.95, 0.78, 0.30),
      "io_board": (0.10, 0.45, 0.20), "cpu_board": (0.10, 0.45, 0.20), "stack_header": (0.1, 0.1, 0.1)}
def scene(deg=0, mk=False, mk_only=None):
    it = [(parts["base"], CASE), (parts["cover"], CASE), (parts["latch"], LATCH),
          (od(parts["door_top"], 1, deg) if deg else parts["door_top"], DOOR), (parts["door_bottom"], DOOR)]
    if mk: it += [(m, np.array(MC[k])) for k, m in mocks.items() if mk_only is None or k in mk_only]
    return it
render(scene(), -35, 22, "v1_front.png", "Closed, front-left")
render(scene(105, mk=True, mk_only=("terminals", "sma")), -30, 30, "v2_door_open.png", "Top door open, terminals + SMA right-angle plug")
render(scene(mk=True, mk_only=("rj45",)), 25, -35, "v3_below.png", "From below: RJ45 and USB-C under the hump")
render(scene(mk=True), -90, 0, "v4_section.png", "Section at x = 40 mm (SMA / RJ45 plane), front to the right", cut_x=40.0)
render(scene(), 150, 15, "v5_back.png", "Back: DIN hooks and latch")
