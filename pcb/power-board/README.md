# 電源基板 Rev A（KiCad）

[docs/06-power-board.md](../../docs/06-power-board.md) の電源基板の回路図。KiCad 7 で開く。

## ファイル

| ファイル | 内容 |
|----------|------|
| `power-board.kicad_pro` | プロジェクト。これを KiCad で開く |
| `power-board.kicad_sch` | ルートシート（テストポイント、電源フラグ、各シートへのリンク） |
| `usb_pd.kicad_sch` | USB-C、PD シンク（STUSB4500）、入力の負荷スイッチ |
| `charger.kicad_sch` | 充電 IC（BQ25798）、Ship FET、電源ボタン（QON） |
| `battery_gauge.kicad_sch` | パックのコネクタ、シャント、燃料計（BQ34Z100-R2）とその LDO |
| `power_rails.kicad_sch` | 5V_MAIN（TPS56637）、5V_DISP（TPS62933）、3V3_AON（TPS70933） |
| `ec.kicad_sch` | EC（RP2040）、Flash、CMX2 とのコネクタ、デバッグ用ヘッダ |
| `power-board.kicad_sym` | 自作シンボル（BQ25798、TPS56637、TPS70933DBV、BQ34Z100-R2） |
| `power-board-bom.csv` | 部品表（値・フットプリント・型番でまとめたもの） |
| `tools/` | 回路図を生成するスクリプト |

## 回路図の作り方

回路図は `tools/design.py`（部品・定数・ネットの一覧）から生成している。
部品のピンにはグローバルラベルを直接置いてつないでいて、配線は引いていない。部品は格子状に並べただけなので、見やすい配置には KiCad で直す。

```sh
cd pcb/power-board/tools
python3 gen_schematic.py
```

生成のあと、`kicad-cli` で回路図からネットリストを書き出し、`design.py` のネットと一致するかを確かめる（1 か所にしかつながらないネットも検出する）。
KiCad 7 の `kicad-cli` には ERC がないので、ERC は Eeschema の「検査 → 電気的ルールチェック」で行う。

**KiCad で回路図を手で直し始めたら、それ以降は KiCad のファイルが正本になる**。スクリプトを実行すると手での変更は消えるので、その段階で `tools/` は使わない。

## 残っている作業

- **フットプリントのない部品**: BQ25798（VQFN-HR 29、RQM）と TPS56637（VQFN-HR 10、RPA）は KiCad の標準ライブラリにフットプリントがない。TI の製品ページ（Ultra Librarian）から KiCad 用のデータを取得して割り当てる。
- **型番が仮のもの**: CC の TVS（D2、D3）、インダクタ（L1〜L3 の Coilcraft の品番）、USB-C レセプタクル（ミッドマウント品にするか）。PCBway に BOM の見積もりを依頼して、在庫で確定する。
- **ERC**: Eeschema で実行し、出た警告を確認する。
- **レイアウト**: 外形は筐体 CAD で決める（目標 約 70 × 45 mm）。BQ25798 の周りは TI の EVM のレイアウトに合わせる（06 §6、データシート §8.4）。シャント（R23）の検出線はケルビン接続にする。
- **コネクタの高さ**: J2 / J4（Micro-Fit）は高さが 5 mm を超える（PB-13）。Rev A は評価用なので許容し、Rev B で見直す。
