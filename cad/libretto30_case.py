"""Libretto 30 (CTA) オリジナル筐体の外形モデル。

実機をノギスで測った寸法から、閉じた状態の外形を作る。
穴・欠け・天板のボタン・液晶面の凹凸はすべて埋めた、中身の詰まった外形にしてある。

座標系（閉じた状態、キーボード側を手前に置いて上から見る）:
    X: 幅（左端 0 → 右端 210）
    Y: 奥行き（手前 0 → 奥 115.2、ヒンジ側が奥）
    Z: 高さ（底面 0 → 上）

実行: uv run python libretto30_case.py   → out/ に STEP / STL を出力する
"""

from pathlib import Path

import cadquery as cq

# ---------------------------------------------------------------- 実測値
W = 210.0  # 全幅
D = 115.2  # 本体の奥行き
BASE_H = 22.6  # 本体（キーボード側）の厚さ
BASE_FRONT_BOTTOM_R = 8.2  # 本体の手前・下側の角の R

# キーボード開口
KB_SIDE = 3.9  # 開口の左右の縁の幅
KB_FRONT = 29.0  # パームレストの奥行き（手前の端 → 開口）
KB_DEPTH_Y = 72.9  # 開口の奥行き
KB_POCKET = 5.6  # 開口の深さ（キーボードの厚さ）

# ヒンジ（本体側の端キャップと液晶側の中央の筒）
HINGE_D = 11.4  # ヒンジ部の奥行き
HINGE_H = 10.0  # ヒンジ部の高さ（本体の上面から）
HINGE_GAP = 1.5  # 液晶の奥の端と端キャップの隙間
CAP_L = 16.5  # 左の端キャップの長さ
CAP_R = 27.0  # 右の端キャップの長さ

# 液晶側（奥行きは導出値。手前の端を本体の手前の端にそろえる。実測は 101.2 だった）
LID_H = 10.0  # 液晶側の厚さ（縁）
LID_CROWN = 1.0  # 天板中央の盛り上がり
LID_SEAM = 28.3  # 天板の分割線の位置（左右の端から）
GRIP_L = 39.6  # 液晶側の手前の面にある、開けるときの滑り止めのリブの長さ（中央）
GRIP_T = 1.0  # 滑り止めのリブの突き出し

# ---------------------------------------------------------------- 推定値（写真からの推定。実測で置き換える）
LID_GAP = 0.4  # 閉じたときの本体と液晶側の隙間（全高 34 mm のカタログ値から逆算）
BARREL_CLEAR = 0.5  # 端キャップと中央の筒の左右の隙間
CORNER_R = 2.0  # 上から見た四隅の R
EDGE_R = 1.0  # その他の稜線の R
HINGE_TOP_R = 3.0  # ヒンジ部の奥・上側の角の R
HINGE_FRONT_R = 5.0  # 端キャップの液晶側・上側の角の R（液晶側の回転に当たらない大きさ）
HINGE_CLEARANCE = 0.5  # 液晶側の回転と端キャップの間に最低限空けたい隙間
SEAM_W = 0.5  # 分割線の溝の幅
SEAM_DEPTH = 0.3  # 分割線の溝の深さ
GRIP_RIB_W = 1.0  # 滑り止めのリブ 1 本の太さ（2 本を液晶側の厚さの中央に置く）
GRIP_RIB_GAP = 1.5  # 滑り止めの 2 本のリブの間隔（リブの間の隙間）
GRIP_RIB_R = 0.3  # 滑り止めのリブの先端の稜線の R
HINGE_OPEN_MAX = 180  # 干渉を確かめる開き角の上限（度）

# ---------------------------------------------------------------- 導出値
HINGE_Y0 = D - HINGE_D  # ヒンジ部の手前の面
LID_Y1 = HINGE_Y0 - HINGE_GAP  # 液晶側の奥の端
LID_Y0 = 0.0  # 液晶側の手前の端（本体の手前の端にそろえる）
LID_D = LID_Y1 - LID_Y0  # 液晶側の奥行き（102.3）
LID_Z0 = BASE_H + LID_GAP
BARREL_X0 = CAP_L + BARREL_CLEAR
BARREL_X1 = W - CAP_R - BARREL_CLEAR
# ヒンジ軸（推定。ヒンジ部の断面の中心に置く）。X 方向に通る
HINGE_AXIS_Y = HINGE_Y0 + HINGE_D / 2
HINGE_AXIS_Z = BASE_H + HINGE_H / 2


def box(x0, y0, z0, x1, y1, z1) -> cq.Workplane:
    """2 点の座標で指定する直方体。"""
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        .translate((x0, y0, z0))
    )


def make_base() -> cq.Workplane:
    """本体（キーボード側）。ヒンジの端キャップを含む。"""
    # 側面の断面（手前・下の R8.2、手前・上の R1）を幅方向に押し出し、左右の面の外周を丸める。
    # 先に四隅を丸めると稜線が接線でつながり、手前だけに付けたい R が外周全体に広がるため、この順序にする。
    r, e = BASE_FRONT_BOTTOM_R, EDGE_R
    k = 1 - 0.5**0.5  # 円弧の中点（45°の位置）を出すための係数
    profile = (
        cq.Workplane("YZ")
        .moveTo(r, 0)
        .lineTo(D, 0)
        .lineTo(D, BASE_H)
        .lineTo(e, BASE_H)
        .threePointArc((e * k, BASE_H - e * k), (0, BASE_H - e))
        .lineTo(0, r)
        .threePointArc((r * k, r * k), (r, 0))
        .close()
    )
    base = profile.extrude(W).faces("<X or >X").edges().fillet(CORNER_R)

    # キーボード開口
    pocket = box(
        KB_SIDE,
        KB_FRONT,
        BASE_H - KB_POCKET,
        W - KB_SIDE,
        KB_FRONT + KB_DEPTH_Y,
        BASE_H + 1,
    )
    base = base.cut(pocket)

    # ヒンジの端キャップ（左右）
    for x0, x1 in ((0, CAP_L), (W - CAP_R, W)):
        cap = (
            box(x0, HINGE_Y0, BASE_H - 1, x1, D, BASE_H + HINGE_H)
            .edges(">Z and >Y")
            .fillet(HINGE_TOP_R)
            # 液晶側の角。液晶側の奥の端がヒンジ軸のまわりを回る円の内側に収める
            .edges(cq.selectors.NearestToPointSelector(((x0 + x1) / 2, HINGE_Y0, BASE_H + HINGE_H)))
            .fillet(HINGE_FRONT_R)
        )
        # 外側の縦の稜線を本体の四隅にそろえる
        outer = "<X" if x0 == 0 else ">X"
        cap = cap.edges(f"|Z and {outer} and >Y").fillet(CORNER_R)
        base = base.union(cap)

    return base


def make_lid() -> cq.Workplane:
    """液晶側（閉じた状態）。中央のヒンジの筒を含む。液晶面（下面）は平ら。"""
    # 奥行き方向の断面: 下面は平ら、上面は中央が LID_CROWN だけ高い円弧
    y_mid = (LID_Y0 + LID_Y1) / 2
    profile = (
        cq.Workplane("YZ", origin=(0, 0, 0))
        .moveTo(LID_Y0, LID_Z0)
        .lineTo(LID_Y1, LID_Z0)
        .lineTo(LID_Y1, LID_Z0 + LID_H)
        .threePointArc((y_mid, LID_Z0 + LID_H + LID_CROWN), (LID_Y0, LID_Z0 + LID_H))
        .close()
    )
    lid = profile.extrude(W)
    lid = lid.edges("|Z").fillet(CORNER_R)
    # 手前の上側の稜線（円弧と手前の面の境目）
    lid = lid.edges(cq.selectors.NearestToPointSelector((W / 2, LID_Y0, LID_Z0 + LID_H))).fillet(EDGE_R)

    # 中央のヒンジの筒: ヒンジ軸を中心とする円筒。半径は軸から本体の上面までの距離から LID_GAP を引いた値にし、
    # 回転しても本体の上面に潜り込まないようにする。液晶側の奥の端から軸までは同じ高さの板でつなぐ
    barrel_r = HINGE_AXIS_Z - BASE_H - LID_GAP
    barrel = (
        cq.Workplane("YZ", origin=(BARREL_X0, 0, 0))
        .center(HINGE_AXIS_Y, HINGE_AXIS_Z)
        .circle(barrel_r)
        .extrude(BARREL_X1 - BARREL_X0)
    )
    web = box(BARREL_X0, LID_Y1 - 1, HINGE_AXIS_Z - barrel_r, BARREL_X1, HINGE_AXIS_Y, HINGE_AXIS_Z + barrel_r)
    lid = lid.union(barrel).union(web)

    # 手前の面の滑り止め: 横向きの細いリブ 2 本（開けるときに指を掛ける）。正面から見て両端は丸い
    z_mid = LID_Z0 + LID_H / 2
    pitch = GRIP_RIB_W + GRIP_RIB_GAP
    for z in (z_mid - pitch / 2, z_mid + pitch / 2):
        rib = (
            # XZ 平面の法線は -Y なので、押し出すと手前に突き出す。手前の面に 0.5 食い込ませて一体にする
            cq.Workplane("XZ", origin=(W / 2, LID_Y0 + 0.5, z))
            .slot2D(GRIP_L, GRIP_RIB_W)
            .extrude(GRIP_T + 0.5)
            .faces("<Y")
            .edges()
            .fillet(GRIP_RIB_R)
        )
        lid = lid.union(rib)

    # 天板の分割線（左右の端から LID_SEAM の位置）
    top = LID_Z0 + LID_H + LID_CROWN
    for x in (LID_SEAM, W - LID_SEAM):
        groove = box(
            x - SEAM_W / 2,
            LID_Y0 - 1,
            top - SEAM_DEPTH - LID_CROWN,
            x + SEAM_W / 2,
            LID_Y1 + 0.01,
            top + 1,
        )
        # 円弧の上面に沿わせるため、上面を下にずらしたものとの差で溝を作る
        skin = lid.translate((0, 0, -SEAM_DEPTH))
        lid = lid.cut(groove.cut(skin))

    return lid


def open_lid(lid: cq.Workplane, angle: float) -> cq.Workplane:
    """液晶側をヒンジ軸のまわりに angle 度開いた位置に回す（手前の端が上がる向き）。"""
    return lid.rotate((0, HINGE_AXIS_Y, HINGE_AXIS_Z), (1, HINGE_AXIS_Y, HINGE_AXIS_Z), -angle)


def hinge_cap_clearance() -> float:
    """端キャップの液晶側・上側の角の R の円弧のうち、ヒンジ軸から一番遠い点と、液晶側の奥の端の隙間。"""
    # R の中心（軸からの相対座標）。円弧上の一番遠い点までの距離 = 中心までの距離 + R
    cy = HINGE_Y0 + HINGE_FRONT_R - HINGE_AXIS_Y
    cz = BASE_H + HINGE_H - HINGE_FRONT_R - HINGE_AXIS_Z
    farthest = (cy**2 + cz**2) ** 0.5 + HINGE_FRONT_R
    return (HINGE_AXIS_Y - LID_Y1) - farthest


def check_hinge_clearance(base: cq.Workplane, lid: cq.Workplane, step: int = 5) -> dict[str, list[tuple[int, float]]]:
    """液晶側を 0 度から HINGE_OPEN_MAX 度まで開き、本体と重なる角度と体積を範囲ごとに返す。

    範囲は「端キャップ」（左右のキャップの X の範囲）と「中央」（中央の筒の X の範囲）に分ける。
    """
    regions = {
        "端キャップ": [box(-1, -10, -10, CAP_L, D + 10, 60), box(W - CAP_R, -10, -10, W + 1, D + 10, 60)],
        "中央": [box(CAP_L, -10, -10, W - CAP_R, D + 10, 60)],
    }
    hits: dict[str, list[tuple[int, float]]] = {name: [] for name in regions}
    for angle in range(0, HINGE_OPEN_MAX + 1, step):
        common = base.val().intersect(open_lid(lid, angle).val())
        if common.Volume() <= 1e-3:  # 重なりが空のまま範囲の箱と交差させると箱が返るため、先に除く
            continue
        for name, boxes in regions.items():
            volume = sum(common.intersect(b.val()).Volume() for b in boxes)
            if volume > 1e-3:
                hits[name].append((angle, volume))
    return hits


def main() -> None:
    out = Path(__file__).parent / "out"
    out.mkdir(exist_ok=True)

    base = make_base()
    lid = make_lid()

    for name, part in (("base", base), ("lid", lid)):
        cq.exporters.export(part, str(out / f"libretto30_{name}.step"))
        cq.exporters.export(part, str(out / f"libretto30_{name}.stl"), tolerance=0.05, angularTolerance=0.1)

    assy = cq.Assembly(name="libretto30")
    assy.add(base, name="base", color=cq.Color(0.62, 0.64, 0.64))
    assy.add(lid, name="lid", color=cq.Color(0.70, 0.72, 0.72))
    assy.export(str(out / "libretto30_closed.step"))

    bb = base.union(lid).val().BoundingBox()
    print(f"外形: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
    for name, part in (("base", base), ("lid", lid)):
        print(f"{name}: valid={part.val().isValid()} volume={part.val().Volume() / 1000:.1f} cm3")

    clearance = hinge_cap_clearance()
    print(f"端キャップと液晶側の奥の端の隙間（回転中の最小）: {clearance:.2f} mm")
    assert clearance >= HINGE_CLEARANCE, "HINGE_FRONT_R が小さく、液晶側を開くと端キャップに近すぎる"

    for name, hits in check_hinge_clearance(base, lid).items():
        if hits:
            angles = [a for a, _ in hits]
            worst = max(v for _, v in hits)
            print(f"ヒンジの干渉（{name}）: {min(angles)}〜{max(angles)} 度で重なる（最大 {worst:.1f} mm3）")
        else:
            print(f"ヒンジの干渉（{name}）: 0〜{HINGE_OPEN_MAX} 度で重ならない")


if __name__ == "__main__":
    main()
