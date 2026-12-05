"""電源基板の KiCad プロジェクトを生成し、ERC とネットリストで検証する。

    python3 gen_schematic.py          # 生成して検証する
    python3 gen_schematic.py --no-check

生成物は 1 つ上のディレクトリ（pcb/power-board/）に書く。
KiCad で回路図を手で直したあとは、このスクリプトで上書きしないこと。
"""
import csv
import json
import os
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import design  # noqa: E402
import kisch  # noqa: E402
from sexp import find, parse, unq  # noqa: E402

OUT = os.path.dirname(HERE)
NAME = kisch.PROJECT


def write_aux():
    with open(os.path.join(OUT, f"{NAME}.kicad_sym"), "w") as f:
        f.write(kisch.library_file_text(design.CUSTOM))
    with open(os.path.join(OUT, "sym-lib-table"), "w") as f:
        f.write('(sym_lib_table\n  (version 7)\n'
                f'  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.kicad_sym")(options "")(descr "restomod-libretto power board"))\n)\n')
    pro = os.path.join(OUT, f"{NAME}.kicad_pro")
    if not os.path.exists(pro):
        with open(pro, "w") as f:
            json.dump({"meta": {"filename": f"{NAME}.kicad_pro", "version": 1}}, f, indent=2)
            f.write("\n")


def write_bom(comps):
    groups = defaultdict(list)
    for c, sh in comps:
        if c.lib_id.startswith("power:"):
            continue
        fp = c.footprint if c.footprint is not None else kisch.libsym(c.lib_id).props.get("Footprint", ("",))[0]
        groups[(c.value, fp, c.mpn, c.dnp)].append(c.ref)

    def refkey(r):
        import re
        m = re.match(r"([A-Z#]+)(\d+)", r)
        return (m.group(1), int(m.group(2))) if m else (r, 0)

    rows = sorted(groups.items(), key=lambda kv: refkey(sorted(kv[1], key=refkey)[0]))
    with open(os.path.join(OUT, f"{NAME}-bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["References", "Qty", "Value", "Footprint", "MPN", "DNP"])
        for (value, fp, mpn, dnp), refs in rows:
            refs = sorted(refs, key=refkey)
            w.writerow([" ".join(refs), len(refs), value, fp, mpn, "DNP" if dnp else ""])


def expected_nets(comps):
    nets = defaultdict(set)
    for c, sh in comps:
        if c.lib_id.startswith("power:"):
            continue
        for num, net in c.pinmap.items():
            if net:
                nets[net].add((c.ref, num))
    return nets


def check(comps):
    sch = os.path.join(OUT, f"{NAME}.kicad_sch")
    net = os.path.join(HERE, "build", f"{NAME}.net")
    erc = os.path.join(HERE, "build", "erc.json")
    os.makedirs(os.path.dirname(net), exist_ok=True)
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", net, sch], check=True,
                   stdout=subprocess.DEVNULL)
    subprocess.run(["kicad-cli", "sch", "erc", "--format", "json", "-o", erc, sch], check=False,
                   stdout=subprocess.DEVNULL)
    # ネットリストを読む
    doc = parse(open(net).read())[0]
    got = {}
    for n in find(find(doc, "nets")[0], "net"):
        name = unq(find(n, "name")[0][1]).lstrip("/")
        got[name] = {(unq(find(nd, "ref")[0][1]), unq(find(nd, "pin")[0][1])) for nd in find(n, "node")}
    exp = expected_nets(comps)
    ok = True
    for name, nodes in exp.items():
        g = got.get(name)
        if g is None:
            print(f"NET MISSING: {name}")
            ok = False
            continue
        g = {x for x in g if not x[0].startswith("#")}
        if g != nodes:
            print(f"NET MISMATCH: {name}\n  only in schematic: {sorted(g - nodes)}\n  only in design: {sorted(nodes - g)}")
            ok = False
    for name in got:
        if name not in exp and not name.startswith("unconnected-") and not name.startswith("Net-("):
            print(f"EXTRA NET: {name}")
    # 1 か所にしかつながらないネット（つなぎ忘れの疑い）
    for name, nodes in exp.items():
        if len(nodes) < 2:
            print(f"SINGLE-NODE NET: {name} {sorted(nodes)}")
            ok = False
    # ERC（kicad-cli 8 以降。7 には sch erc がない）
    errors = 0
    if os.path.exists(erc):
        rep = json.load(open(erc))
        counts = defaultdict(int)
        for sheet in rep.get("sheets", []):
            for v in sheet.get("violations", []):
                counts[(v["severity"], v["type"])] += 1
                if v["severity"] == "error":
                    errors += 1
                    print("ERC error:", v["type"], "-", v["description"])
        print("ERC summary:", dict(counts))
    else:
        print("ERC: skipped (kicad-cli 7 has no 'sch erc'; run it from Eeschema)")
    print("nets:", len(exp), "netlist check:", "OK" if ok else "FAILED")
    return ok and errors == 0


def main():
    write_aux()
    comps = kisch.write_project(OUT, design.root, design.SUBSHEETS, date="2026-12-05")
    write_bom(comps)
    print(f"components: {sum(1 for c, _ in comps if not c.lib_id.startswith('power:'))}")
    if "--no-check" not in sys.argv:
        sys.exit(0 if check(comps) else 1)


if __name__ == "__main__":
    main()
