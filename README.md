# restomod-libretto

東芝 Libretto 30 の外観デザイン・サイズ感を活かしつつ、内部を Raspberry Pi CM5 ベースの現代的なハードウェアに置き換え、日常的に使えるモバイル PC として蘇らせるプロジェクト。

筐体は 3D プリンターで新規出力し、USB ポート等の開口部を新しい内部構成に合わせて調整する。

## 目標

| 項目 | 目標 |
|------|------|
| 外観 | Libretto 30 のデザイン・サイズ感 |
| SoC | Raspberry Pi CM5 + Bentoio CMX2 キャリアボード |
| 用途 | Web ブラウジング、AI コーディングエージェントによる開発 |
| バッテリー | 18650 × 6 本（2S3P構成）、動画再生 6 時間以上目標 |
| 給電・充電 | USB-C PD |
| ストレージ | M.2 NVMe SSD |
| 入出力 | USB × 2 以上、無線 LAN、キーボード |

## ドキュメント

| ファイル | 内容 |
|----------|------|
| [docs/01-requirements.md](docs/01-requirements.md) | 機能・性能要求（要求 ID・検証条件付き） |
| [docs/02-architecture.md](docs/02-architecture.md) | システム構成・電源系統・電力収支 |
| [docs/03-bom.md](docs/03-bom.md) | 部品表（BOM） |
| [docs/04-tools.md](docs/04-tools.md) | 必要な道具・ソフトウェア |
| [docs/05-risks-and-open-issues.md](docs/05-risks-and-open-issues.md) | リスク・未決事項・決定記録 |
| [docs/06-power-board.md](docs/06-power-board.md) | 電源基板（USB-C PD / 2S 充電 / 5 V 系統 / RP2040 EC）の設計と実現可能性の評価 |
| [docs/07-keyboard-board.md](docs/07-keyboard-board.md) | キーボード基板（RP2040 + QMK、オーディオ、蓋スイッチ）の設計と実現可能性の評価 |

## 3D データ

筐体の 3D データは [cad/](cad/README.md) にある（CadQuery のスクリプトから STEP / STL を生成する）。

## 基板

基板の KiCad プロジェクトは [pcb/](pcb/) にある。

| ディレクトリ | 内容 |
|--------------|------|
| [pcb/power-board/](pcb/power-board/README.md) | 電源基板 Rev A の回路図（KiCad 7）と BOM |
