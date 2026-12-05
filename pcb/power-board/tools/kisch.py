"""KiCad 7 の回路図（.kicad_sch）を、部品とネットの一覧から生成する小さなエンジン。

部品のピンにはグローバルラベルを直接置いてつなぐ（配線は引かない）。
レイアウトは部品を格子状に並べるだけなので、見た目は KiCad で整えること。
"""
import math
import uuid as uuidlib

from sexp import dump, find, lib_symbol, parse, unq

PROJECT = "power-board"
GRID = 2.54
FONT = 1.27


def uid(*key):
    # 再生成しても UUID が変わらないように、キーから決める
    return str(uuidlib.uuid5(uuidlib.NAMESPACE_URL, "restomod-libretto/" + "/".join(map(str, key))))


def q(s):
    s = str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + s + '"'


def snap(v, g=GRID):
    return round(v / g) * g


def fmt(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ---------------------------------------------------------------- symbols

class SymbolDef:
    """回路図に埋め込むシンボル定義（ライブラリのもの、または自作）"""

    def __init__(self, lib_id, sexp, pins, props):
        self.lib_id = lib_id
        self.sexp = sexp  # lib_symbols に入れる形（名前は lib_id）
        self.pins = pins  # dict(num, name, type, x, y, rot, hidden)
        self.props = props  # name -> (value, x, y, angle, hidden)


def _collect_pins(sym):
    out = []

    def walk(x):
        for e in x:
            if isinstance(e, list) and e and e[0] == "pin":
                at = find(e, "at")[0]
                out.append(dict(
                    type=e[1],
                    num=unq(find(e, "number")[0][1]),
                    name=unq(find(e, "name")[0][1]),
                    x=float(at[1]), y=float(at[2]),
                    rot=float(at[3]) if len(at) > 3 else 0.0,
                    hidden="hide" in e,
                ))
            elif isinstance(e, list):
                walk(e)

    walk(sym)
    return out


def _collect_props(sym):
    props = {}
    for p in find(sym, "property"):
        at = find(p, "at")[0]
        eff = find(p, "effects")
        hidden = bool(eff) and "hide" in eff[0]
        props[unq(p[1])] = (unq(p[2]), float(at[1]), float(at[2]),
                            float(at[3]) if len(at) > 3 else 0.0, hidden)
    return props


_symcache = {}


def libsym(lib_id):
    """KiCad 標準ライブラリのシンボルを、extends を展開した形で返す"""
    if lib_id in _symcache:
        return _symcache[lib_id]
    lib, name = lib_id.split(":")
    child = lib_symbol(lib, name)
    ext = find(child, "extends")
    if ext:
        parent_name = unq(ext[0][1])
        parent = lib_symbol(lib, parent_name)
        body = []
        for e in parent[2:]:
            if isinstance(e, list) and e[0] == "symbol":
                sub = list(e)
                sub[1] = q(unq(sub[1]).replace(parent_name, name, 1))
                body.append(sub)
            elif isinstance(e, list) and e[0] in ("property",):
                continue
            else:
                body.append(e)
        flat = ["symbol", q(lib_id)]
        flat += [e for e in child[2:] if not (isinstance(e, list) and e[0] == "extends")]
        # 子の property の後に、親の図形とピンなどを足す
        flat += [e for e in body if not (isinstance(e, list) and e[0] in ("pin_names", "pin_numbers", "in_bom", "on_board", "exclude_from_sim"))
                 or not find(child, e[0])]
        sexp = flat
    else:
        sexp = ["symbol", q(lib_id)] + child[2:]
    sd = SymbolDef(lib_id, sexp, _collect_pins(sexp), _collect_props(sexp))
    _symcache[lib_id] = sd
    return sd


def custom_symbol(lib, name, ref, left, right, footprint="", datasheet="", description="",
                  width=20.32):
    """左右にピンを並べた箱型のシンボルを作る。

    left / right は (番号, 名前, 種類) の並び。None を入れると 1 段空ける。
    """
    pitch = GRID
    n = max(len(left), len(right))
    top = snap((n - 1) * pitch / 2)
    half = width / 2
    plen = 2.54
    pins = []
    graphics = []
    for side, items in (("L", left), ("R", right)):
        for i, it in enumerate(items):
            if it is None:
                continue
            num, pname, ptype = it
            y = top - i * pitch
            if side == "L":
                x, rot = -half - plen, 0
            else:
                x, rot = half + plen, 180
            pins.append(["pin", ptype, "line", ["at", fmt(x), fmt(y), str(rot)], ["length", fmt(plen)],
                         ["name", q(pname), ["effects", ["font", ["size", "1.27", "1.27"]]]],
                         ["number", q(num), ["effects", ["font", ["size", "1.27", "1.27"]]]]])
    ytop = top + pitch
    ybot = top - n * pitch
    graphics.append(["rectangle", ["start", fmt(-half), fmt(ytop)], ["end", fmt(half), fmt(ybot)],
                     ["stroke", ["width", "0.254"], ["type", "default"]], ["fill", ["type", "background"]]])

    def prop(k, v, x, y, hide=False, just=None):
        eff = ["effects", ["font", ["size", "1.27", "1.27"]]]
        if just:
            eff.append(["justify", just])
        if hide:
            eff.append("hide")
        return ["property", q(k), q(v), ["at", fmt(x), fmt(y), "0"], eff]

    lib_id = f"{lib}:{name}"
    body = ["symbol", q(lib_id), ["in_bom", "yes"], ["on_board", "yes"],
            prop("Reference", ref, -half, ytop + 1.27, just="left"),
            prop("Value", name, -half, ybot - 1.27, just="left"),
            prop("Footprint", footprint, 0, 0, hide=True),
            prop("Datasheet", datasheet, 0, 0, hide=True),
            prop("ki_description", description, 0, 0, hide=True),
            ["symbol", q(f"{name}_0_1")] + graphics,
            ["symbol", q(f"{name}_1_1")] + pins]
    sd = SymbolDef(lib_id, body, _collect_pins(body), _collect_props(body))
    _symcache[lib_id] = sd
    return sd


def library_file_text(defs):
    """自作シンボルを .kicad_sym として書き出す"""
    out = ["kicad_symbol_lib", ["version", "20220914"], ["generator", "kicad_symbol_editor"]]
    for d in defs:
        s = list(d.sexp)
        s[1] = q(d.lib_id.split(":")[1])
        out.append(s)
    return dump(out) + "\n"


# ---------------------------------------------------------------- components

class Comp:
    def __init__(self, prefix, lib_id, value, footprint=None, pins=None, dnp=False, note="",
                 mpn="", ref=None):
        self.prefix = prefix
        self.lib_id = lib_id
        self.value = value
        self.footprint = footprint
        self.pinmap = pins or {}
        self.dnp = dnp
        self.note = note
        self.mpn = mpn
        self.ref = ref
        self.pos = None

    @property
    def sym(self):
        return libsym(self.lib_id) if self.lib_id in _symcache or ":" in self.lib_id else None


SIDE_TEXT = {"Device:R", "Device:C", "Device:L", "Device:Thermistor_NTC"}


def label_len(text):
    return len(text) * FONT * 0.9 + 4.0


class Sheet:
    def __init__(self, name, filename, title, paper="A3"):
        self.name = name
        self.filename = filename
        self.title = title
        self.paper = paper
        self.comps = []
        self.notes = []  # (text)
        self.uuid = uid("sheet", filename)

    def add(self, *comps):
        self.comps.extend(comps)
        return comps[0] if len(comps) == 1 else comps


PAPER = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594)}


def place(sheet):
    """部品を左上から格子状に並べる（棚詰め）"""
    W, H = PAPER[sheet.paper]
    x0, y0 = 15.0, 30.0
    x, y, row_h = x0, y0, 0.0
    for c in sheet.comps:
        sd = libsym(c.lib_id)
        ps = sd.pins
        xs = [p["x"] for p in ps] or [0]
        ys = [p["y"] for p in ps] or [0]
        lm = rm = tm = bm = 2.54
        for p in ps:
            net = c.pinmap.get(p["num"], None)
            L = label_len(net) if net else 2.0
            if p["rot"] == 0:
                lm = max(lm, L)
            elif p["rot"] == 180:
                rm = max(rm, L)
            elif p["rot"] == 270:
                tm = max(tm, L)
            else:
                bm = max(bm, L)
        minx, maxx = min(xs) - lm, max(xs) + rm
        if c.lib_id in SIDE_TEXT:
            maxx = max(maxx, 2.54 + len(c.value) * FONT * 0.9)
        # 文字の分も見込む
        if maxx - minx < 12:
            maxx = minx + 12
        top, bot = max(ys) + tm, min(ys) - bm
        w = maxx - minx + 5.08
        h = top - bot + 7.62
        if x + w > W - 10 and x > x0:
            x, y = x0, y + row_h
            row_h = 0
        c.pos = (snap(x - minx), snap(y + top + 3.81))
        x += w
        row_h = max(row_h, h)
    if y + row_h > H - 35:
        return False
    return True


# ---------------------------------------------------------------- writer

def _eff(size=FONT, just=None, hide=False):
    e = ["effects", ["font", ["size", fmt(size), fmt(size)]]]
    if just:
        e.append(["justify"] + just.split())
    if hide:
        e.append("hide")
    return e


def sheet_items(sheet, root_uuid, path, comps_out):
    items = []
    for c in sheet.comps:
        sd = libsym(c.lib_id)
        X, Y = c.pos
        su = uid("sym", sheet.filename, c.ref)
        is_power = c.lib_id.startswith("power:")
        props = []
        side = c.lib_id in SIDE_TEXT
        for key in ("Reference", "Value", "Footprint", "Datasheet"):
            v0, px, py, pa, hidden = sd.props.get(key, ("", 0, 0, 0, True))
            just = None
            if side and key in ("Reference", "Value"):
                px, py, pa, just = 2.54, (1.27 if key == "Reference" else -1.27), 0, "left"
            if key == "Reference":
                v = c.ref
            elif key == "Value":
                v = c.value
            elif key == "Footprint":
                v = c.footprint if c.footprint is not None else v0
            else:
                v = v0
            hide = hidden or key in ("Footprint", "Datasheet")
            if is_power and key == "Reference":
                hide = True
            props.append(["property", q(key), q(v), ["at", fmt(X + px), fmt(Y - py), fmt(pa)],
                          _eff(just=just, hide=hide)])
        for key, val in (("MPN", c.mpn), ("Note", c.note)):
            if val:
                props.append(["property", q(key), q(val), ["at", fmt(X), fmt(Y), "0"], _eff(hide=True)])
        pin_entries = []
        seen = set()
        for p in sd.pins:
            if p["num"] in seen:
                continue
            seen.add(p["num"])
            pin_entries.append(["pin", q(p["num"]), ["uuid", uid("pin", sheet.filename, c.ref, p["num"])]])
        inst = ["instances", ["project", q(PROJECT),
                              ["path", q(path), ["reference", q(c.ref)], ["unit", "1"]]]]
        bom = "no" if is_power else "yes"
        items.append(["symbol", ["lib_id", q(c.lib_id)], ["at", fmt(X), fmt(Y), "0"], ["unit", "1"],
                      ["in_bom", bom], ["on_board", bom], ["dnp", "yes" if c.dnp else "no"],
                      ["uuid", su]] + props + pin_entries + [inst])
        # ピンにラベルを置く
        placed = {}
        for p in sd.pins:
            ax, ay = X + p["x"], Y - p["y"]
            key = (round(ax, 3), round(ay, 3))
            net = c.pinmap.get(p["num"], "__missing__")
            if p["type"] == "no_connect" and p["num"] not in c.pinmap:
                continue
            if net == "__missing__":
                raise ValueError(f"{c.ref}: pin {p['num']} ({p['name']}) has no net")
            if key in placed:
                if placed[key] != net:
                    raise ValueError(f"{c.ref}: stacked pins at {key} have different nets")
                continue
            placed[key] = net
            if is_power:
                continue
            if net is None:
                items.append(["no_connect", ["at", fmt(ax), fmt(ay)], ["uuid", uid("nc", sheet.filename, c.ref, p["num"])]])
                continue
            ang, just = {0: (180, "right"), 180: (0, "left"), 270: (90, "left"), 90: (270, "right")}[int(p["rot"])]
            items.append(["global_label", q(net), ["shape", "passive"], ["at", fmt(ax), fmt(ay), str(ang)],
                          ["fields_autoplaced"], _eff(just=just),
                          ["uuid", uid("gl", sheet.filename, c.ref, p["num"])],
                          ["property", q("Intersheetrefs"), q("${INTERSHEET_REFS}"),
                           ["at", fmt(ax), fmt(ay), "0"], _eff(hide=True)]])
        if is_power:
            # PWR_FLAG は 1 本のピンなので、そこにラベルを付ける
            p = sd.pins[0]
            ax, ay = X + p["x"], Y - p["y"]
            net = c.pinmap["1"]
            items.append(["global_label", q(net), ["shape", "passive"], ["at", fmt(ax), fmt(ay), "270"],
                          ["fields_autoplaced"], _eff(just="right"),
                          ["uuid", uid("gl", sheet.filename, c.ref, "1")],
                          ["property", q("Intersheetrefs"), q("${INTERSHEET_REFS}"),
                           ["at", fmt(ax), fmt(ay), "0"], _eff(hide=True)]])
        comps_out.append((c, sheet))
    W, H = PAPER[sheet.paper]
    for i, text in enumerate(sheet.notes):
        items.append(["text", q(text), ["at", "15", fmt(H - 30 - i * 8), "0"],
                      _eff(just="left bottom"), ["uuid", uid("text", sheet.filename, i)]])
    return items


def header(sheet, uuid_, page=None, rev="A", date=""):
    return ["kicad_sch", ["version", "20230121"], ["generator", "eeschema"], ["uuid", uuid_],
            ["paper", q(sheet.paper)],
            ["title_block", ["title", q(sheet.title)], ["date", q(date)], ["rev", q(rev)],
             ["company", q("restomod-libretto")]]]


def lib_symbols_block(sheet):
    ids = []
    for c in sheet.comps:
        if c.lib_id not in ids:
            ids.append(c.lib_id)
    return ["lib_symbols"] + [libsym(i).sexp for i in ids]


def write_project(outdir, root, subsheets, date=""):
    import os
    root_uuid = root.uuid
    allcomps = []
    # 参照番号を振る
    counters = {}
    for sh in [root] + subsheets:
        for c in sh.comps:
            if c.ref is None:
                n = counters.get(c.prefix, 0) + 1
                counters[c.prefix] = n
                c.ref = f"{c.prefix}{n}" if not c.prefix.startswith("#") else f"{c.prefix}{n:02d}"
    for sh in subsheets + [root]:
        while not place(sh):
            sh.paper = {"A4": "A3", "A3": "A2", "A2": "A1"}[sh.paper]
    # サブシート
    for i, sh in enumerate(subsheets):
        path = f"/{root_uuid}/{uid('sheetsym', sh.filename)}"
        doc = header(sh, sh.uuid, date=date)
        doc.append(lib_symbols_block(sh))
        doc += sheet_items(sh, root_uuid, path, allcomps)
        with open(os.path.join(outdir, sh.filename), "w") as f:
            f.write(dump(doc) + "\n")
    # ルート
    doc = header(root, root_uuid, date=date)
    doc.append(lib_symbols_block(root))
    W, H = PAPER[root.paper]
    sx, sy = 20.0, 150.0
    for i, sh in enumerate(subsheets):
        x = sx + (i % 4) * 95
        y = sy + (i // 4) * 45
        su = uid("sheetsym", sh.filename)
        doc.append(["sheet", ["at", fmt(x), fmt(y)], ["size", "76.2", "25.4"], ["fields_autoplaced"],
                    ["stroke", ["width", "0.1524"], ["type", "solid"]],
                    ["fill", ["color", "0", "0", "0", "0.0000"]], ["uuid", su],
                    ["property", q("Sheetname"), q(sh.name), ["at", fmt(x), fmt(y - 0.7), "0"],
                     _eff(just="left bottom")],
                    ["property", q("Sheetfile"), q(sh.filename), ["at", fmt(x), fmt(y + 26), "0"],
                     _eff(just="left top")],
                    ["instances", ["project", q(PROJECT), ["path", q(f"/{root_uuid}"), ["page", q(str(i + 2))]]]]])
    doc += sheet_items(root, root_uuid, f"/{root_uuid}", allcomps)
    doc.append(["sheet_instances", ["path", q("/"), ["page", q("1")]]])
    with open(os.path.join(outdir, root.filename), "w") as f:
        f.write(dump(doc) + "\n")
    return allcomps
