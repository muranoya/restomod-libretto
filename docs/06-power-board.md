# 06. 電源基板（Power Board）設計

USB-C PD 入力、2S リチウムイオン充電、5 V 系統の生成、電源シーケンス制御（EC）を 1 枚に集約する自作基板。
PCBway 等への PCBA（実装込み）発注を前提とする。

> 本書は**実現可能性の評価を兼ねた設計の初版**であり、回路定数は暫定値。KiCad で回路図を作る段階で
> 各 IC のデータシートとリファレンス設計に照らして確定する。

> **版（リビジョン）の呼び方**: 基板の版は Revision の略で Rev A → Rev B → … と呼ぶ。**Rev A は最初に発注する版**で、
> 作り直す前提の試作として扱う。Rev A の評価結果を反映し、保護回路の統合（§2.1 の 1 次保護）や小型化を行った版を Rev B とする。

## 1. 要求仕様

| ID | 項目 | 仕様 | 由来 |
|----|------|------|------|
| PB-01 | 入力 | USB-C、PD シンク 5 / 9 / 15 / 20 V、最大 60 W（20 V × 3 A） | FR-03, PR-07 |
| PB-02 | 低出力入力 | 5 V / 3 A（PD 非対応の Type-C 含む）でも充電できる | PR-08 |
| PB-03 | 充電 | 2S Li-ion、CV 8.4 V（寿命を優先する場合は 8.2 V）、CC 3 A（上限 4 A） | PR-07 |
| PB-04 | パワーパス | NVDC。バッテリーが空でも入力があれば即起動 | FR-04 |
| PB-05 | 出力 #1 | 5.1 V / 6 A（CMX2 + CM5 + USB-A ×2） | 02 §4.3 |
| PB-06 | 出力 #2 | 5.0 V / 3 A（HDMI→eDP 変換基板） | 02 §4.3 |
| PB-07 | 常時電源 | 3.3 V / 100 mA（EC 用）。静止電流 10 µA 以下 | PR-09 |
| PB-08 | 待機電力 | 本体 OFF 時のバッテリーからの消費 1 mA 以下（目標） | PR-09 |
| PB-09 | 保護 | セル単位の過充電・過放電、過電流、短絡、バランス、温度、ヒューズ | SA-01〜06 |
| PB-10 | 残量計 | Linux 標準ドライバで `power_supply` として見える | FR-08 |
| PB-11 | 電源ボタン | 押すと起動、短押しでシャットダウン要求、長押し（10 秒）で強制 OFF | FR-09 |
| PB-12 | 表示 | 充電中 / 満充電 LED | FR-15 |
| PB-13 | 製造 | 4 層、PCBA 発注可能な部品のみ、片面実装（高さ ≦ 5 mm） | — |

## 2. 全体構成

```mermaid
flowchart LR
    USBC[USB-C<br/>レセプタクル] --> PD[STUSB4500<br/>PD シンク]
    PD -- VBUS_EN_SNK --> LSW[P-ch 負荷スイッチ]
    USBC --> LSW --> CHG[BQ25798<br/>昇降圧 NVDC 充電器]

    CHG -- BAT --> SFET[Ship FET<br/>N-ch]
    SFET --> PACK[18650 2S3P<br/>+ 2S 保護/バランス<br/>+ NTC + ヒューズ]
    PACK --- SENSE[シャント 10 mΩ] --- GAUGE[BQ34Z100-R2<br/>燃料計]

    CHG -- SYS --> B1[TPS56637<br/>5.1V 6A] --> CMX2[CMX2 GPIO 5V]
    CHG -- SYS --> B2[TPS62933<br/>5.0V 3A] --> EDP[eDP 変換基板]
    CHG -- SYS --> LDO[TPS70933<br/>3.3V 常時] --> EC[RP2040 EC]

    EC -- I2C0 --> CHG
    EC -- I2C0 --> PD
    EC -- EN --> B1 & B2
    EC -- PWR_BTN --> CMX2
    CMX2 -- 3V3 監視 --> EC
    EC -- USB --> CMX2USB[CMX2 内部 USB ヘッダ #2]
    GAUGE -- I2C1 --> PI[CM5 I2C]
    BTN[電源ボタン] --> EC
```

### 2.1 部品選定と理由

| 機能 | 採用 | 主な理由 | 不採用にした代替案 |
|------|------|----------|--------------------|
| PD シンク | **ST STUSB4500**（QFN-24 / STUSB4500QTR） | **MCU なしで自律的に PD 交渉**するため、バッテリーが空でも起動できる。PDO 3 つを NVM に保持。採用実績・情報が多い。QFN 版は Active（WLCSP 版は NRND なので使わない） | TPS25750（設定ツールとパッチが複雑）、CH224A / AP33772S（情報量が少ない） |
| 充電 | **TI BQ25798**（VQFN-HR 29pin 4×4 mm） | 1〜4S **昇降圧**（入力 3.6〜24 V）なので 5 V 入力でも 2S を充電できる。FET 内蔵の NVDC、最大 5 A、16bit ADC 内蔵、Ship FET ドライバ、**ホストなしでも既定値で自律充電**できる | BQ25713（FET 外付けで部品が増える）、IP2368（パワーバンク向けで NVDC として使えるかが不明確） |
| 5 V / 6 A | TI TPS56637 | 入力 4.5〜28 V、同期整流、6 A | — |
| 5 V / 3 A | TI TPS62933 | 入力 3.8〜30 V、3 A、小型 | — |
| 常時 3.3 V | TI TPS70933 | 入力 〜30 V、Iq 約 1 µA、150 mA | — |
| EC | **RP2040** | キーボード基板と同じ MCU・ツールチェーン。PIO、I2C ターゲットモード、USB を備える | STM32G0（低消費電力だがツールチェーンが別になる） |
| 燃料計 | TI BQ34Z100-R2 | Linux `bq27xxx_battery` ドライバで**カーネル標準**で `power_supply` に出る | MAX17205（Linux ドライバがない）、EC による推定（精度・工数） |
| 1 次保護 | **Rev A: 市販の 2S バランス付き BMS モジュール**をパック側に取り付ける／Rev B: 基板に統合（2S 保護 IC + デュアル N-FET + セルバランス IC） | 安全上最も重要な部分を、実績のある完成品で先に確保する。保護回路の設計を後回しにでき、Rev A のリスクを下げる | — |

### 2.2 BQ25798 の重要な仕様（データシート SLUSDV2C より）

| 項目 | 値 | 本設計への影響 |
|------|-----|----------------|
| PROG ピン | 8.2 kΩ → 2S・750 kHz ／ 6.04 kΩ → 2S・1.5 MHz | **8.2 kΩ（750 kHz）を採用**。効率を優先し、L = 2.2 µH |
| 2S の POR 既定値 | ICHG 1 A、VREG 8.4 V、VSYSMIN 7 V | EC が止まっても **1 A・8.4 V の安全側で自律充電**し続ける |
| ウォッチドッグ | 160 s。満了すると既定値（上記）に戻る | EC が定期的にキックする。EC がハングすると自動で安全側に戻る |
| 入力電流制限 | IINDPM 0.1〜3.3 A。ILIM_HIZ ピンで上限をクランプ | ILIM_HIZ は REGN に接続（クランプ最大）。EC が PD 契約に合わせて IINDPM を設定する |
| バッテリー放電電流 | **連続 6 A RMS、ピーク 10 A（1 秒まで）**、IBAT_OCP 9.3 A | 本機の最大は約 5.7 A（02 §4.3）。**マージンが小さい**ので、USB 外部機器の大電流使用に注意 |
| 静止電流 | バッテリーのみで 17 µA、シャットダウン時 0.5 µA | PB-08 を満たせる |
| Ship モード | SDRV で外付け N-FET を OFF。QON / アダプタ挿入 / I2C で復帰 | 長期保管モードとして使う |
| 単一入力構成 | VAC1 を VBUS に短絡すれば ACFET/RBFET が不要 | 部品点数を削減できる |

## 3. 回路設計（暫定定数）

### 3.1 USB-C / PD（STUSB4500）

| 項目 | 設定 |
|------|------|
| PDO1 | 5 V / 3 A |
| PDO2 | 15 V / 3 A |
| PDO3 | 20 V / 3 A |
| NVM 書き込み | 初回は EC から I2C で書き込む（以後は MCU なしで自律動作） |
| 負荷スイッチ | VBUS_EN_SNK で P-ch MOSFET（30 V 以上、Rds(on) 20 mΩ 以下）を駆動。ST のリファレンス回路に準拠 |
| ESD | CC1 / CC2 に TVS |
| e-marker | 3 A までなのでケーブルの e-marker は不要 |

### 3.2 充電（BQ25798）

| ピン / 部品 | 設定 |
|-------------|------|
| PROG | 8.2 kΩ ±1 %（2S、750 kHz） |
| インダクタ | 2.2 µH、Isat 8 A 以上、DCR 15 mΩ 以下（7 × 7 mm 級、高さ 4 mm 以下を探す） |
| VBUS / PMID / SYS / BAT コンデンサ | 2×10 µF（35 V）/ 3×10 µF（35 V）/ 5×10 µF（16 V）/ 2×10 µF（16 V）※データシートの試験条件に準拠 |
| VAC1 / VAC2 | VBUS に短絡（単一入力構成） |
| ILIM_HIZ | REGN に接続 |
| TS | パック内の NTC 10 kΩ（B=3435）と REGN 分圧。JEITA の窓はデータシートの計算式で決める |
| SDRV | Ship FET（N-ch、30 V、Rds(on) 5 mΩ 以下）を駆動。Rev A は 0 Ω でのバイパスも可能にしておく |
| QON / CE / INT / STAT | EC に接続（STAT は充電 LED にも接続） |
| D+ / D- | 未使用（Type-C は STUSB4500 で扱う） |

### 3.3 DC/DC

| レール | IC | Vin | Vout | Iout | 備考 |
|--------|-----|-----|------|------|------|
| 5V_MAIN | TPS56637 | SYS 6.0〜9.0 V | 5.10 V | 6 A | EN は EC 制御（既定 OFF）。ケーブルでの電圧降下を考慮して 5.1 V にする |
| 5V_DISP | TPS62933 | SYS | 5.00 V | 3 A | EN は EC 制御 |
| 3V3_AON | TPS70933 | SYS | 3.30 V | 150 mA | 常時 ON |

インダクタと補償の定数は TI WEBENCH で決める。

### 3.4 EC（RP2040）GPIO 割り当て（案）

| GPIO | 信号 | 方向 | 備考 |
|------|------|------|------|
| GP0 / GP1 | UART0 TX/RX | — | デバッグ用のテストパッド |
| GP4 / GP5 | I2C0 SDA/SCL | — | BQ25798、STUSB4500（プルアップ 10 kΩ → 3V3_AON） |
| GP6 | CHG_INT | in | BQ25798 INT（オープンドレイン、Dormant 解除に使う） |
| GP7 | PD_ALERT | in | STUSB4500 ALERT |
| GP8 | PD_ATTACH | in | STUSB4500 ATTACH（Dormant 解除に使う） |
| GP9 | PWR_BTN_IN | in | 筐体の電源ボタン（Dormant 解除に使う） |
| GP10 | CMX2_PWRBTN | out (OD) | N-FET 経由で CMX2 の電源ボタン端子へ。OS にシャットダウンを要求する |
| GP11 | PI_3V3_SENSE | in | CMX2 の 3.3 V を抵抗経由で監視。停止（halt）の検出に使う |
| GP12 | EN_5V_MAIN | out | 10 kΩ でプルダウン |
| GP13 | EN_5V_DISP | out | 10 kΩ でプルダウン |
| GP14 | CHG_CE_N | out | BQ25798 CE |
| GP15 | CHG_QON_N | out (OD) | Ship モードの解除 |
| GP16 / GP17 | LED_CHG / LED_PWR | out | — |
| GP18 | USB_VBUS_DET | in | CMX2 側 USB の VBUS（分圧）。セルフパワー機器として必要 |
| GP26 (ADC0) | VSYS_MON | ain | SYS の分圧。BQ25798 ADC のバックアップ |
| GP27 (ADC1) | BOARD_NTC | ain | 基板温度 |
| USB | D+ / D- | — | CMX2 内部 USB ヘッダ #2 へ。Pi との通信と、Pi からのファームウェア更新に使う |
| SWD | SWCLK / SWDIO | — | 書き込み用のパッド |

使用数は 18 本で、RP2040（30 本）に十分な余裕がある。周辺回路は W25Q16JV（USON-8）、12 MHz 水晶、デカップリング（RP2040 ハードウェア設計ガイドに準拠）。

### 3.5 燃料計（BQ34Z100-R2）

- パックの負極側にシャント 10 mΩ（1 %、2512）を入れる。
- 電圧は分圧して BAT ピンへ入れる。REGIN はパック電圧から取る（データシートの外付け回路に従う）。
- I2C は **CM5 の I2C1（GPIO2/3）に直結**し、EC のバスとは分ける（マルチマスタを避けるため）。
- Linux 側は `bq27xxx_battery` ドライバを使う（デバイスツリーオーバーレイで `compatible = "ti,bq34z100"`）。
- 初期設定（化学特性 ID、設計容量、セル数、分圧の較正）はデータフラッシュに書き込む。EV2400 があれば bqStudio で行える。
  なくても I2C 経由で書き込めるが、手順の検証が必要（後述の検証項目 V-06）。

## 4. 電源シーケンスと EC ファームウェア

```mermaid
stateDiagram-v2
    [*] --> OFF : バッテリー接続 / POR
    OFF --> BOOTING : 電源ボタン押下
    BOOTING --> ON : PI_3V3_SENSE = High
    BOOTING --> OFF : 10 s タイムアウト
    ON --> SHUTDOWN_REQ : 電源ボタン短押し / 低電圧（VBAT < 6.6 V）
    SHUTDOWN_REQ --> HALTED : PI_3V3_SENSE = Low
    ON --> HALTED : OS からのシャットダウン（PI_3V3_SENSE = Low）
    HALTED --> OFF : 5V_MAIN / 5V_DISP を OFF
    ON --> OFF : 長押し 10 s（強制 OFF）/ VBAT < 6.2 V
    OFF --> SHIP : Pi から長期保管コマンド（アダプタなし時）
    SHIP --> OFF : アダプタ挿入 / QON
```

| 状態 | EC の動作 | 5V_MAIN | 5V_DISP | EC 消費 |
|------|-----------|---------|---------|---------|
| OFF | Dormant（GPIO 割り込みで起床）。入力ありなら充電監視のため Active | OFF | OFF | 数百 µA 級（要実測）／充電中は約 20 mA |
| BOOTING | 5V_MAIN → 5V_DISP の順に ON | ON | ON | Active |
| ON | 充電パラメータの管理、ウォッチドッグのキック、USB で Pi へステータス送信 | ON | ON | Active |
| SHUTDOWN_REQ | CMX2_PWRBTN を 100 ms パルス → OS がシャットダウン | ON | ON | Active |
| HALTED | CM5 の 3.3 V が落ちたことを確認後、全 5 V を OFF | OFF | OFF | — |
| SHIP | BQ25798 の SDRV_CTRL=10（Ship FET OFF） | OFF | OFF | 0（EC も電源断） |

- EEPROM の `POWER_OFF_ON_HALT=1` によって、halt 後に CM5 の 3.3 V が落ちる。これを停止完了の検出に使う。
- PD 契約が成立したら、EC は STUSB4500 の RDO（契約電圧・電流）を読み、BQ25798 の IINDPM を設定する。
- 充電電流は、基板温度と NTC に応じて 3 A → 1 A へ段階的に下げる（JEITA に加えた EC 側の制御）。
- ファームウェアは Rust（`embassy-rp`）または Pico SDK（C）で書く。QMK は使わない（常時動作の EC 用途には向かないため）。

## 5. 外部インターフェース（ハーネス）

| コネクタ | 相手 | ピン | 形式（案） |
|----------|------|------|------------|
| J1 USB-C | 外部 | VBUS ×4, GND ×4, CC1, CC2 | 16pin ミッドマウント（筐体の側面） |
| J2 バッテリー | パック | PACK+ ×2, PACK− ×2 | JST-XH 互換、または Molex Micro-Fit（6 A 以上） |
| J3 バッテリーセンス | パック | NTC, NTC_GND, (MID) | JST-PH 3pin |
| J4 5V_MAIN | CMX2 GPIO | 5V ×2, GND ×2 | 2.54 mm ピッチ 2×2 ハウジングで pin 2/4/6/9 へ接続（または CMX2 の 5 V パッドへ直付け） |
| J5 5V_DISP | 変換基板 | 5V, GND | 変換基板の Type-C 入力へ（USB-C プラグ付きのピグテールを使う） |
| J6 Pi 信号 | CMX2 | PWRBTN, 3V3_SENSE, GND, I2C1 SDA/SCL（燃料計） | JST-SH 6pin |
| J7 USB | CMX2 内部 USB ヘッダ #2 | VBUS, D−, D+, GND | JST-PH 4pin（ピン順は CMX2 側に合わせる） |
| J8 電源ボタン / LED | 筐体 | BTN, LED_CHG, LED_PWR, GND | JST-SH 4pin |
| J9 SWD | 書き込み | SWCLK, SWDIO, GND, 3V3 | テストパッド（Tag-Connect 互換も検討） |

## 6. 基板仕様（PCBway 発注想定）

| 項目 | 値 |
|------|-----|
| 層数 | 4 層（L2 = GND ベタ、L3 = SYS / 電源ベタ） |
| 板厚 | 1.0 mm（高さを節約）。1.6 mm でも可 |
| 銅厚 | 外層 1 oz（大電流の経路は 2 oz を検討） |
| 外形 | 約 70 × 45 mm（目標）。奥行き拡張後の本体内で、バッテリーの横に置く |
| 部品高さ | ≦ 5 mm（インダクタが最も高い） |
| 実装 | 片面、PCBA ターンキー（部品調達込み）。QFN が多いため X 線検査オプションを推奨 |
| 表面処理 | ENIG |
| 熱 | BQ25798 の直下にサーマルビアを設け、L2/L3 へ放熱する。3 A 充電時の損失は 1.5 W 前後と見込む |

## 7. 実現可能性の評価

| ブロック | 判定 | 根拠 | 主なリスク |
|----------|------|------|------------|
| PD シンク | ◎ 高 | STUSB4500 は単体動作し、実績と評価ボードが多い | QFN 版の在庫 |
| 充電（BQ25798） | ○ 中〜高 | 単一 IC で要件を満たす。既定値で自律充電でき、安全側に倒れる | **レイアウト**（4 スイッチ昇降圧の大電流ループ）、発熱、VQFN-HR のはんだ付け品質 |
| DC/DC | ◎ 高 | 定番の降圧 IC。WEBENCH で設計できる | 5V_MAIN の 6 A 経路の配線抵抗 |
| EC ハードウェア | ◎ 高 | RP2040 の最小構成。公式の設計ガイドがある | — |
| EC ファームウェア | ○ 中 | 状態機械と I2C 制御で、規模は数千行程度 | ウォッチドッグ、Dormant と USB の両立 |
| 燃料計 | △ 中 | ハードウェアは単純 | **初期設定とデータフラッシュの書き込み手順** |
| 保護（Rev A はモジュール） | ◎ 高 | 完成品を使う | モジュール品質のばらつき（信頼できる製品を選ぶ） |
| 製造（PCBway） | ○ 中〜高 | 一般的な部品のみ | BQ25798 / STUSB4500 の調達可否（発注前に BOM チェックを依頼する） |

**総合**: 実現可能と判断する。技術的に最も難しいのは BQ25798 周辺のレイアウトと発熱で、TI の EVM のレイアウトを踏襲すれば軽減できる。
発注前に、下記の評価ボードで回路とファームウェアを先に検証すれば、基板の作り直しを 1〜2 回に抑えられる見込み。

## 8. 段階的な検証計画

| 段階 | 内容 | 使う物 |
|------|------|--------|
| V-01 | PD 交渉の確認（5/15/20 V への切り替え、NVM 書き込み） | STUSB4500 評価ボード（SparkFun Power Delivery Board 等）＋ Pico。**省略可**: 省略する場合は V-02 以降の VBUS を安定化電源で与え、V-01 は Rev A 基板で行う |
| V-02 | 2S 充電、NVDC 動作、ウォッチドッグ、Ship モード | TI BQ25798 評価ボード（EVM）＋ Pico ＋ 2S パック（BMS 付き）。ホビー用充電器を使わないため、組んだパックの初回充電もここで行う（EVM を使わない場合は安定化電源の CC/CV で行う） |
| V-03 | 実負荷試験（CM5 + CMX2 + 変換基板 + パネル） | V-02 の構成 ＋ 市販の 5 V 降圧モジュール |
| V-04 | EC ファームウェアの状態機械（電源ボタン、halt 検出、強制 OFF） | Pico ＋ 上記 |
| V-05 | 消費電力の実測 → 02 の電力収支を更新 | USB PD 電力計、電子負荷 |
| V-06 | BQ34Z100-R2 の設定手順の確立 | BQ34Z100 評価ボード、または変換基板付きのモジュール |
| V-07 | Rev A 基板の発注・評価 | PCBway |

V-01〜V-05 は基板を発注する前に行う。V-03 では「CMX2 が GPIO 給電でどこまで電流を取れるか」も確認する。
