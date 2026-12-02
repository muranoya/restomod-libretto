# 02. システム構成

## 1. ブロック図

```mermaid
flowchart LR
    subgraph LID[蓋 Lid]
        LCD[LVDS LCD パネル<br/>N070ICG-LD1 7型 1280x800]
        ANT[Wi-Fi アンテナ<br/>U.FL]
        HALL[ホールセンサー<br/>蓋開閉]
    end

    subgraph BASE[本体 Base]
        subgraph PWR[電源基板（自作）]
            USBC[USB-C レセプタクル<br/>PD 入力]
            PD[PD シンク<br/>STUSB4500]
            CHG[NVDC 充電 IC<br/>BQ25798 2S]
            GAUGE[燃料計<br/>BQ34Z100-R2]
            EC[EC<br/>RP2040]
            BUCK1[5V 6A Buck<br/>→ CMX2]
            BUCK2[5V 3A Buck<br/>→ 表示系]
        end
        PACK[バッテリーパック<br/>18650 2S3P<br/>保護IC+バランス+NTC+Fuse]
        CMX2[Bentoio CMX2<br/>+ CM5 16GB Wireless]
        SSD[M.2 2230/2242 NVMe]
        HDMIB[HDMI/LAN ドーター<br/>または自作 FPC→HDMI 基板]
        DISPB[表示コントローラー<br/>VS-V56SP-V1 82x60 mm]
        KBD[RP2040 キーボード<br/>コントローラ（自作）]
        KEYS[キーボード<br/>（オリジナル流用 or 新規）]
        PT[ポインティング<br/>デバイス（任意）]
        AUD[I2S アンプ+SP<br/>（任意）]
        FAN[ブロワーファン]
        USBA[USB 3.0 Type-A x2]
    end

    USBC --> PD --> CHG
    CHG <--> PACK
    PACK --- GAUGE
    CHG -- SYS 6.0–8.4V --> BUCK1 & BUCK2
    BUCK1 -- 5V GPIO pin2/6 --> CMX2
    BUCK2 -- 5V --> DISPB
    GAUGE -- I2C --> CMX2
    EC -- I2C --> CHG & PD
    EC -- EN --> BUCK1 & BUCK2
    EC -- 内部 USB2 / PWRBTN --> CMX2
    CMX2 --- SSD
    CMX2 --- USBA
    CMX2 -- 20pin FPC --> HDMIB -- Mini HDMI --> DISPB -- LVDS 40pin --> LCD
    CMX2 -- 内部 USB2 JST-PH --> KBD
    KEYS --> KBD
    PT --> KBD
    HALL --> CMX2
    ANT --- CMX2
    CMX2 -- I2S --> AUD
    CMX2 --> FAN
```

## 2. 主要コンポーネントの役割

| 部位 | 採用（予定） | 主な仕様 | 備考 |
|------|-------------|----------|------|
| SoC モジュール | Raspberry Pi CM5（Wireless, 16 GB RAM, Lite = eMMC なし） | BCM2712 Cortex-A76 ×4 @2.4 GHz | SSD ブートなので eMMC は不要。eMMC 付きでも可 |
| キャリアボード | Bentoio CMX2 V2 | 85 × 85 mm、高さ 11 mm、USB 3.0 Type-A ×2、内部 USB 2.0 JST-PH ×2、M.2 M-Key（2230/2242、PCIe Gen2 x1）、HDMI/LAN は 20pin/12pin FPC でドーター基板へ、DSI/CSI 22pin、ファン 4pin、RTC 電池、電源ボタン | 入力は 5 V・25 W 以上。USB-C PD 入力、または GPIO pin 2/6 からの給電（VIN–VBUS ジャンパ）。**2 系統同時給電は禁止** |
| ストレージ | M.2 2230 NVMe（低消費電力・DRAM レス） | 512 GB〜1 TB | Gen2 x1 なので約 400 MB/s が上限。高速品は不要で、低発熱品を選ぶ |
| 液晶 | N070ICG-LD1（Innolux、7.0", 1280×800, IPS, LVDS 1ch 8bit 40pin） | 外形 161 × 107 × 最大 4.5 mm、表示領域 149.76 × 93.6 mm（販売店の掲載値） | 筐体の奥行きを約 10 mm 拡張して収める（D-012） |
| 表示変換 | HDMI→LVDS 表示コントローラー VSDISPLAY VS-V56SP-V1 | 82 × 60 × 5 mm、Mini HDMI ×2 入力、LVDS 40pin 出力、DC 12 V（2 A 以上の電源を推奨） | パネルとのセット品（OI-02）。輝度の操作方法は未確認 → OI-04 |
| キーボード | RP2040 自作コントローラ（QMK） | USB HID。CMX2 内部 USB ヘッダ #1 へ接続 | 詳細は [07-keyboard-board.md](07-keyboard-board.md) |
| 電源 | 自作電源基板 | USB-C PD シンク + 2S NVDC 充電 + 燃料計 + 5 V 降圧 ×2 + RP2040 EC | 詳細は [06-power-board.md](06-power-board.md)。評価ボードは使わず、最初の版（Rev A）を評価用を兼ねて製作する |
| バッテリー | 18650 × 6（2S3P） | 公称 7.2 V、約 10.2〜10.5 Ah（約 74 Wh） | 2S 保護・バランス・NTC・ヒューズ付き |

## 3. 電源系統

### 3.1 電源ツリー

```
USB-C (5–20 V, PD)
 └─ PD コントローラ（電圧ネゴシエーション：20V > 15V > 9V > 5V）
     └─ 2S NVDC 充電 IC（降圧/昇降圧、入力電流制限、JEITA）
         ├─ BAT ── 保護IC/FET ── Fuse ── 18650 2S3P（NTC, バランス）
         │                         └─ 燃料計（シャント抵抗）
         └─ SYS（6.0–8.4 V）
             ├─ Buck #1  5.1 V / 6 A ──► CMX2（GPIO 5V/GND、またはパッドへ直付け）
             │                             ├─ CM5
             │                             ├─ USB-A ×2（最大 0.9 A ×2）
             │                             ├─ M.2 SSD
             │                             ├─ ファン
             │                             └─ 内部 USB → RP2040 キーボード
             └─ Buck #2  5.0 V / 3 A ──► HDMI→eDP 変換基板（→ LCD・バックライト）
                                          └─ オーディオアンプ（任意）
```

### 3.2 設計上の注意点

1. **5 A 給電の明示設定**: Pi 5 / CM5 は PD で 5 A 給電を確認できない場合、USB ポートの合計電流を 600 mA に制限する。
   GPIO から給電する場合は、`config.txt` に `usb_max_current_enable=1` を、EEPROM に `PSU_MAX_CURRENT=5000` を設定する。
2. **GPIO ヘッダ経由の大電流**: 40pin ヘッダのピンで 5 A を流すのはマージンが小さい。5V ピン 2 本（pin 2, 4）を並列に使うか、CMX2 の 5V パッドや電源出力端子へ直接配線することを検討する（CMX2 の回路図で確認）。
3. **CMX2 の USB-C ポート**: GPIO から給電する場合、CMX2 の USB-C には給電しない（2 系統同時給電は禁止）。筐体に露出させるのは自作電源基板の USB-C だけにする。CMX2 の USB-C は塞ぐか、内部で未使用にする。
4. **電源 OFF 時の待機電力**: 既定設定では、CM5 は停止後も約 1 W 消費する。EEPROM で `POWER_OFF_ON_HALT=1` を設定する。長期保管用に、充電 IC の Ship Mode（バッテリー切り離し）を使えるようにする。
5. **NVDC パワーパス**: 充電 IC の SYS 出力から本体へ給電する。こうすると、バッテリーが空でも USB-C 接続で即起動でき、満充電後も充電器からの給電で動作し続けられる（FR-04）。
6. **表示系を別レール（Buck #2）にする理由**: 変換基板は「5 V/2〜3 A 以上」を要求している。CM5 の負荷変動（USB 機器の挿抜など）で5 V が落ち込むと表示が乱れるおそれがあるため、レールを分ける。

## 4. 電力収支（推定）

> 数値はデータシート値・一般的な実測報告に基づく**推定値**。試作機での実測により更新すること。

### 4.1 負荷別消費電力（5 V 側）

| 負荷 | 条件 A: HEVC HW 再生 | 条件 B: YouTube（SW デコード） | 開発作業（平均） | 最大 |
|------|---------------------|-------------------------------|------------------|------|
| CM5（SoC/RAM/Wi-Fi） | 2.8 W | 6.0 W | 5.0 W | 12 W |
| CMX2 周辺回路 | 0.3 W | 0.3 W | 0.3 W | 0.5 W |
| NVMe SSD | 0.4 W | 0.4 W | 0.8 W | 2.5 W |
| LCD パネル（輝度 150 cd/m² 相当） | 1.2 W | 1.2 W | 1.2 W | 2.5 W |
| 表示コントローラー（VS-V56SP-V1） | 1.0 W | 1.0 W | 1.0 W | 1.5 W |
| キーボード（RP2040） | 0.1 W | 0.1 W | 0.1 W | 0.15 W |
| ファン | 0 W | 0.2 W | 0.2 W | 0.5 W |
| USB 外部機器 | 0 W | 0 W | 0 W | 9 W |
| **小計（5 V 側）** | **5.8 W** | **9.2 W** | **8.6 W** | **約 29 W** |
| バッテリー側（DC/DC 効率 88 %） | 6.6 W | 10.5 W | 9.8 W | 33 W |

### 4.2 駆動時間の見積もり

| セル容量 | パック容量（7.2 V 公称） | 実効容量（×0.9） | 条件 A | 条件 B | 開発作業 |
|----------|----------------------|------------------|--------|--------|----------|
| 3000 mAh | 64.8 Wh | 58 Wh | 8.8 h | 5.5 h | 5.9 h |
| 3450 mAh（NCR18650GA 等） | 74.5 Wh | 67 Wh | **10.2 h** | **6.4 h** | 6.8 h |
| 3500 mAh（MJ1 / 35E 等） | 75.6 Wh | 68 Wh | 10.3 h | 6.5 h | 6.9 h |

**結論**: 条件 A（PR-01 の主要件）は、3000 mAh 級のセルでも 6 時間を十分に超える見込み。
条件 B は、3450 mAh 以上のセルなら 6 時間をわずかに超える見込み。余裕は小さいので、輝度を抑えたり、再生解像度を 720p に下げたりする運用上の工夫も考えておく（Pi 5 は H.264 のハードウェアデコードを持たないため、コーデックの切り替えでは改善しない）。

### 4.3 電流定格

| 項目 | 値 | 根拠 |
|------|-----|------|
| Buck #1 出力 | 5.1 V / 6 A | CMX2 要求 25 W ＋ マージン |
| Buck #2 出力 | 5.0 V / 3 A | 変換基板の要求 |
| バッテリー最大放電 | 約 5.5 A（セルあたり約 1.8 A） | 33 W ÷ 6.0 V（放電末期電圧） |
| 充電電流 | 3〜4 A（セルあたり 1.0〜1.3 A ≒ 0.3〜0.4 C） | 発熱と寿命のバランス |
| 必要な PD 電力 | 45 W 以上推奨（60 W で余裕あり） | 充電 8.4 V × 4 A ＝ 34 W ＋ システム 10 W ÷ 効率 0.92 |
