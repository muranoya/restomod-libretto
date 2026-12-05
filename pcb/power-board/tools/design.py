"""電源基板 Rev A の回路の定義（部品・定数・ネット）。

ここを直して gen_schematic.py を実行すると、KiCad の回路図が作り直される。
定数の根拠は docs/06-power-board.md と docs/08-power-board-schematic.md に書く。
"""
from kisch import Comp, Sheet, custom_symbol

LIB = "power-board"

# ---------------------------------------------------------------- footprints
R0402 = "Resistor_SMD:R_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0805 = "Resistor_SMD:R_0805_2012Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
TP = "TestPoint:TestPoint_Pad_D1.5mm"

# ---------------------------------------------------------------- custom symbols
BQ25798 = custom_symbol(
    LIB, "BQ25798", "U",
    left=[("2", "VBUS", "power_in"), ("3", "VBUS", "power_in"), ("9", "VAC1", "passive"),
          ("8", "VAC2", "passive"), ("11", "ACDRV1", "passive"), ("10", "ACDRV2", "passive"),
          ("29", "PMID", "passive"), None, ("6", "D+", "bidirectional"), ("7", "D-", "bidirectional"),
          None, ("17", "ILIM_HIZ", "input"), ("20", "PROG", "passive"), ("16", "TS", "input"), None,
          ("14", "SCL", "input"), ("15", "SDA", "bidirectional"), ("21", "~{INT}", "open_collector"),
          ("1", "STAT", "open_collector"), ("13", "~{CE}", "input"), ("12", "~{QON}", "input")],
    right=[("28", "SW1", "output"), ("4", "BTST1", "passive"), ("26", "SW2", "output"),
           ("19", "BTST2", "passive"), None, ("5", "REGN", "power_out"), None,
           ("25", "SYS", "power_out"), None, ("22", "BAT", "passive"), ("23", "BAT", "passive"),
           ("18", "BATP", "input"), ("24", "SDRV", "output"), None, None, None, None, None, None,
           None, ("27", "GND", "power_in")],
    footprint="",
    datasheet="https://www.ti.com/lit/ds/symlink/bq25798.pdf",
    description="1-4S buck-boost NVDC charger, VQFN-HR 29 (RQM). フットプリントは TI の Ultra Librarian から取得する",
    width=22.86)

TPS56637 = custom_symbol(
    LIB, "TPS56637", "U",
    left=[("8", "VIN", "power_in"), None, ("1", "EN", "input"), ("10", "MODE", "input"), None,
          ("3", "AGND", "power_in"), ("9", "PGND", "power_in")],
    right=[("7", "BOOT", "passive"), ("6", "SW", "output"), None, ("2", "FB", "input"),
           ("4", "PG", "open_collector"), None, ("5", "NC", "no_connect")],
    footprint="",
    datasheet="https://www.ti.com/lit/ds/symlink/tps56637.pdf",
    description="4.5-28V 6A sync buck, VQFN-HR 10 (RPA). フットプリントは TI の Ultra Librarian から取得する",
    width=15.24)

TPS70933 = custom_symbol(
    LIB, "TPS70933DBV", "U",
    left=[("1", "IN", "power_in"), ("3", "EN", "input"), ("2", "GND", "power_in")],
    right=[("5", "OUT", "power_out"), ("4", "NC", "no_connect")],
    footprint="Package_TO_SOT_SMD:SOT-23-5",
    datasheet="https://www.ti.com/lit/ds/symlink/tps709.pdf",
    description="150mA 30V LDO, Iq 1uA, 3.3V, SOT-23-5 (DBV)",
    width=10.16)

BQ34Z100 = custom_symbol(
    LIB, "BQ34Z100-R2", "U",
    left=[("6", "REGIN", "power_in"), ("5", "CE", "input"), ("7", "REG25", "power_out"), None,
          ("4", "BAT", "input"), ("11", "P6/TS", "input"), None, ("9", "SRP", "input"),
          ("10", "SRN", "input"), None, ("8", "VSS", "power_in")],
    right=[("14", "P3/SDA", "bidirectional"), ("13", "P4/SCL", "input"), ("12", "P5/HDQ", "bidirectional"),
           None, ("2", "VEN", "output"), ("3", "P1", "output"), ("1", "P2", "output")],
    footprint="Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
    datasheet="https://www.ti.com/lit/ds/symlink/bq34z100-r2.pdf",
    description="Impedance Track gas gauge for 1-16S, TSSOP-14",
    width=17.78)

CUSTOM = [BQ25798, TPS56637, TPS70933, BQ34Z100]


# ---------------------------------------------------------------- helpers
def R(value, a, b, fp=R0402, **kw):
    return Comp("R", "Device:R", value, fp, {"1": a, "2": b}, **kw)


def C(value, a, b, fp=C0402, **kw):
    return Comp("C", "Device:C", value, fp, {"1": a, "2": b}, **kw)


def L(value, a, b, fp, **kw):
    return Comp("L", "Device:L", value, fp, {"1": a, "2": b}, **kw)


def NFET(g, s, d, value="2N7002", **kw):
    return Comp("Q", "Transistor_FET:2N7002", value, None, {"1": g, "2": s, "3": d}, **kw)


def TP_(net):
    return Comp("TP", "Connector:TestPoint", net, TP, {"1": net})


def FLAG(net):
    return Comp("#FLG", "power:PWR_FLAG", "PWR_FLAG", "", {"1": net})


def conn(n, nets, fp, value=None, **kw):
    lib = f"Connector_Generic:Conn_01x{n:02d}"
    return Comp("J", lib, value or f"Conn_01x{n:02d}", fp, {str(i + 1): v for i, v in enumerate(nets)}, **kw)


# ================================================================ sheets
root = Sheet("power-board", "power-board.kicad_sch", "Power board Rev A (restomod-libretto)", paper="A4")
usb = Sheet("USB-C / PD", "usb_pd.kicad_sch", "USB-C receptacle and PD sink (STUSB4500)")
chg = Sheet("Charger", "charger.kicad_sch", "2S NVDC buck-boost charger (BQ25798)")
bat = Sheet("Battery / Gauge", "battery_gauge.kicad_sch", "Battery connectors, shunt and gas gauge (BQ34Z100-R2)")
rails = Sheet("Power rails", "power_rails.kicad_sch", "5V_MAIN (TPS56637), 5V_DISP (TPS62933), 3V3_AON (TPS70933)")
ec = Sheet("EC", "ec.kicad_sch", "Embedded controller (RP2040) and Pi interface")

# ---------------------------------------------------------------- USB-C / PD
usb.add(Comp("J", "Connector:USB_C_Receptacle_USB2.0_16P", "USB_C_Receptacle",
             "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
             {"A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "S1": "GND",
              "A4": "VBUS_C", "A9": "VBUS_C", "B4": "VBUS_C", "B9": "VBUS_C",
              "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM",
              "A8": None, "B8": None},
             note="筐体の側面に出す。ミッドマウント品に替えるかは筐体 CAD で決める", mpn="GCT USB4105-GF-A"))
usb.add(Comp("U", "Interface_USB:STUSB4500QTR", "STUSB4500QTR", None,
             {"1": "CC1", "2": "CC1", "4": "CC2", "5": "CC2", "6": "PD_RESET", "7": "I2C1_SCL",
              "8": "I2C1_SDA", "9": "PD_DISCH", "10": "GND", "11": "PD_ATTACH", "12": "GND", "13": "GND",
              "14": None, "15": None, "16": "PD_VBUS_EN", "17": None, "18": "PD_VSENSE", "19": "PD_ALERT",
              "20": None, "21": "PD_VREG12", "22": "GND", "23": "PD_VREG27", "24": "VBUS_C", "25": "GND"},
             note="CC1DB/CC2DB を CC1/CC2 につなぎ、デッドバッテリーに対応する。I2C アドレスは 0x28"))
usb.add(
    C("1uF 50V", "VBUS_C", "GND", C0603, note="VDD のデカップリング"),
    C("1uF", "PD_VREG12", "GND"),
    C("1uF", "PD_VREG27", "GND"),
    R("1k", "VBUS_C", "PD_VSENSE", R0805, note="VBUS の監視と放電（最大 50 mA）"),
    R("470", "VBUS_SNK", "PD_DISCH", R1206, note="負荷側の放電（最大 500 mA）"),
    Comp("Q", "Transistor_FET:DMP3013SFV", "DMP3013SFV", None,
         {"1": "VBUS_C", "2": "VBUS_C", "3": "VBUS_C", "4": "PD_GATE", "5": "VBUS_SNK"},
         note="入力の負荷スイッチ（P-ch 30 V）。VBUS_EN_SNK で ON"),
    R("100k", "VBUS_C", "PD_GATE", note="ゲートとソースの間"),
    C("100nF 50V", "VBUS_C", "PD_GATE", C0603, note="突入電流を抑えるソフトスタート"),
    R("22k", "PD_GATE", "PD_VBUS_EN", note="20 V 入力でも Vgs を -16.4 V に抑える分圧"),
    Comp("D", "Device:D_Zener", "SMF24A", "Diode_SMD:D_SMF", {"1": "VBUS_C", "2": "GND"},
         note="VBUS の TVS（単方向、VRWM 24 V）"),
    Comp("D", "Device:D_TVS", "TVS 24V low-C", "Diode_SMD:D_SOD-882", {"1": "CC1", "2": "GND"},
         note="CC の TVS。VRWM 22〜24 V、低容量（例: Nexperia PESD24VS1UL）。型番は要確認"),
    Comp("D", "Device:D_TVS", "TVS 24V low-C", "Diode_SMD:D_SOD-882", {"1": "CC2", "2": "GND"},
         note="CC の TVS。D の上と同じ"),
    R("0", "VBUS_SNK", "CHG_VBUS", R2512, note="切り離し用（Rev A の段階的な通電）。定格 3 A 以上"),
    R("10k", "I2C1_SCL", "3V3_AON"),
    R("10k", "I2C1_SDA", "3V3_AON"),
    R("10k", "PD_ALERT", "3V3_AON"),
    R("10k", "PD_ATTACH", "3V3_AON"),
    R("100k", "PD_RESET", "GND", note="EC が動いていないときは RESET を解除しておく"),
)

# ---------------------------------------------------------------- Charger
chg.add(Comp("U", f"{LIB}:BQ25798", "BQ25798RQMR", "",
             {"1": "CHG_STAT", "2": "CHG_VBUS", "3": "CHG_VBUS", "4": "CHG_BTST1", "5": "REGN",
              "6": "USB_DP", "7": "USB_DM", "8": "CHG_VBUS", "9": "CHG_VBUS", "10": "GND", "11": "GND",
              "12": "PWR_BTN", "13": "CHG_CE_N", "14": "I2C0_SCL", "15": "I2C0_SDA", "16": "CHG_TS",
              "17": "REGN", "18": "CHG_BATP", "19": "CHG_BTST2", "20": "CHG_PROG", "21": "CHG_INT",
              "22": "CHG_BAT", "23": "CHG_BAT", "24": "CHG_SDRV", "25": "SYS", "26": "CHG_SW2",
              "27": "GND", "28": "CHG_SW1", "29": "PMID"},
             note="単一入力（VAC1/VAC2 を VBUS に短絡、ACDRV を GND）。ILIM_HIZ は REGN（上限で制限しない）"))
chg.add(
    C("10uF 35V", "CHG_VBUS", "GND", C1206), C("10uF 35V", "CHG_VBUS", "GND", C1206),
    C("100nF 50V", "CHG_VBUS", "GND", note="VBUS ピンの直近"),
    C("10uF 35V", "PMID", "GND", C1206), C("10uF 35V", "PMID", "GND", C1206), C("10uF 35V", "PMID", "GND", C1206),
    C("100nF 50V", "PMID", "GND", note="PMID ピンの直近"),
    C("10uF 25V", "SYS", "GND", C0805), C("10uF 25V", "SYS", "GND", C0805), C("10uF 25V", "SYS", "GND", C0805),
    C("10uF 25V", "SYS", "GND", C0805), C("10uF 25V", "SYS", "GND", C0805),
    C("100nF 50V", "SYS", "GND", note="SYS ピンの直近"),
    C("10uF 25V", "CHG_BAT", "GND", C0805), C("10uF 25V", "CHG_BAT", "GND", C0805),
    C("4.7uF 10V", "REGN", "GND", C0603),
    C("47nF 25V", "CHG_BTST1", "CHG_SW1"),
    C("47nF 25V", "CHG_BTST2", "CHG_SW2"),
    L("2.2uH", "CHG_SW1", "CHG_SW2", "Inductor_SMD:L_Coilcraft_XAL6030-XXX",
      mpn="Coilcraft XAL6030-222ME", note="750 kHz では 2.2 uH が必須。Isat 10 A 以上・高さ 4 mm 以下（品番は要確認）"),
    R("8.2k 1%", "CHG_PROG", "GND", note="PROG: 2S・750 kHz"),
    R("5.23k 1%", "REGN", "CHG_TS", note="TS の分圧（データシートの 5.24k/30.31k、NTC は 103AT）"),
    R("30.1k 1%", "CHG_TS", "GND"),
    R("2.2k", "REGN", "CHG_STAT_LED"),
    Comp("D", "Device:LED", "LED red", LED0603, {"1": "CHG_STAT", "2": "CHG_STAT_LED"}, note="充電中に点灯（評価用）"),
    R("10k", "CHG_INT", "3V3_AON"),
    R("10k", "I2C0_SCL", "3V3_AON"),
    R("10k", "I2C0_SDA", "3V3_AON"),
    R("10k", "CHG_CE_N", "GND", note="EC が止まっていても充電は有効（既定値で自律充電）"),
    R("100", "PACK_P", "CHG_BATP", note="BATP の直列抵抗"),
    Comp("Q", "Transistor_FET:CSD17577Q3A", "CSD17577Q3A", None,
         {"1": "CHG_BAT", "2": "CHG_BAT", "3": "CHG_BAT", "4": "CHG_SDRV", "5": "PACK_P"},
         note="Ship FET（N-ch 30 V）。ソースを BAT ピン側にして、OFF のとき電池からの放電を止める"),
    R("0", "CHG_BAT", "PACK_P", R2512, dnp=True, note="Ship FET を使わない場合だけ実装する（その場合 SFET_PRESENT=0）"),
    C("1nF 50V", "CHG_SDRV", "GND", dnp=True, note="Ship FET を使わない場合だけ実装する"),
    NFET("PWR_BTN", "GND", "PWR_BTN_SENSE", note="QON（約 3.7 V）を EC の 3.3 V 入力に変換。押すと PWR_BTN_SENSE が High"),
    R("100k", "PWR_BTN_SENSE", "3V3_AON"),
    NFET("CHG_QON_DRV", "GND", "PWR_BTN", note="EC から QON を引く（システムの電源リセット）"),
    R("100k", "CHG_QON_DRV", "GND"),
)

# ---------------------------------------------------------------- Battery / Gauge
bat.add(Comp("J", "Connector_Generic:Conn_02x02_Odd_Even", "Battery",
             "Connector_Molex:Molex_Micro-Fit_3.0_43045-0400_2x02_P3.00mm_Horizontal",
             {"1": "PACK_P", "2": "PACK_P", "3": "PACK_N", "4": "PACK_N"},
             mpn="Molex 43045-0400", note="パック（BMS の P+ / P-）。1 ピン 5 A × 2"))
bat.add(conn(3, ["CHG_TS", "GAUGE_TS", "GND"], "Connector_JST:JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal",
             value="Battery NTC", note="パックの NTC 2 本（103AT, B=3435）: 1 = 充電器用、2 = 燃料計用"))
bat.add(Comp("R", "Device:R_Shunt", "10m 1%", "Resistor_SMD:R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm",
             {"1": "PACK_N", "2": "GAUGE_SENSE_P", "3": "GAUGE_SENSE_N", "4": "GND"},
             mpn="Vishay WSK2512R0100FEA", note="4 端子（ケルビン）。5.3 A で 53 mV"))
bat.add(
    R("100", "GAUGE_SENSE_P", "GAUGE_SRP"),
    R("100", "GAUGE_SENSE_N", "GAUGE_SRN"),
    C("100nF", "GAUGE_SRP", "GAUGE_SRN", note="電流検出のフィルタ"),
    Comp("U", f"{LIB}:BQ34Z100-R2", "BQ34Z100PWR-R2", None,
         {"1": "GND", "2": None, "3": "GND", "4": "GAUGE_BAT", "5": "GAUGE_3V3", "6": "GAUGE_3V3",
          "7": "GAUGE_REG25", "8": "GND", "9": "GAUGE_SRP", "10": "GAUGE_SRN", "11": "GAUGE_TS",
          "12": None, "13": "GAUGE_SCL", "14": "GAUGE_SDA"},
         note="CM5 の I2C1（GPIO2/3）に直結。LED は使わない"),
    C("100nF", "GAUGE_3V3", "GND", note="REGIN"),
    C("1uF", "GAUGE_REG25", "GND"),
    R("147k 0.1%", "PACK_P", "GAUGE_BAT", note="8.4 V で約 0.85 V。Voltage Divider = 8918 mV から較正する"),
    R("16.5k 0.1%", "GAUGE_BAT", "GND"),
    C("100nF", "GAUGE_BAT", "GND"),
    Comp("U", f"{LIB}:TPS70933DBV", "TPS70933DBVR", None,
         {"1": "PACK_P", "2": "GND", "3": None, "4": None, "5": "GAUGE_3V3"},
         note="燃料計の電源（電池側から常時。Iq 1 uA）。EN は開放で有効"),
    C("1uF 25V", "PACK_P", "GND", C0603),
    C("2.2uF 10V", "GAUGE_3V3", "GND", C0603),
)

# ---------------------------------------------------------------- Power rails
rails.add(Comp("U", f"{LIB}:TPS56637", "TPS56637RPAR", "",
               {"8": "SYS", "1": "EN_5V_MAIN", "10": "GND", "3": "GND", "9": "GND",
                "7": "MAIN_BOOT", "6": "MAIN_SW", "2": "MAIN_FB", "4": "PG_5V_MAIN", "5": None},
               note="5V_MAIN 5.1 V / 6 A。MODE=GND で軽負荷は Eco-mode"))
rails.add(
    C("10uF 25V", "SYS", "GND", C0805), C("10uF 25V", "SYS", "GND", C0805),
    C("100nF 50V", "SYS", "GND"),
    R("0", "MAIN_BOOT", "MAIN_BOOT_C"),
    C("100nF 25V", "MAIN_BOOT_C", "MAIN_SW"),
    L("3.3uH", "MAIN_SW", "5V_MAIN", "Inductor_SMD:L_Coilcraft_XAL6030-XXX",
      mpn="Coilcraft XAL6030-332ME", note="Isat 8 A 以上（品番は要確認）"),
    R("75k 1%", "5V_MAIN", "MAIN_FB", note="Vout = 0.6 x (1 + 75/10) = 5.10 V"),
    R("10k 1%", "MAIN_FB", "GND"),
    C("22uF 16V", "5V_MAIN", "GND", C1206), C("22uF 16V", "5V_MAIN", "GND", C1206),
    C("22uF 16V", "5V_MAIN", "GND", C1206), C("22uF 16V", "5V_MAIN", "GND", C1206),
    R("10k", "EN_5V_MAIN", "GND", note="既定は OFF"),
    R("100k", "PG_5V_MAIN", "3V3_AON"),
)
rails.add(conn(4, ["5V_MAIN", "5V_MAIN", "GND", "GND"], "Connector_Molex:Molex_Micro-Fit_3.0_43045-0400_2x02_P3.00mm_Horizontal",
               value="5V_MAIN", note="CMX2 の 40pin（pin 2/4 = 5V、pin 6/9 = GND）へ"))
rails.add(Comp("U", "Regulator_Switching:TPS62933", "TPS62933DRLR", None,
               {"1": None, "2": "EN_5V_DISP", "3": "SYS_DISP", "4": "GND", "5": "DISP_SW", "6": "DISP_BST",
                "7": "DISP_SS", "8": "DISP_FB"},
               note="5V_DISP 5.0 V / 1 A。RT 開放で 500 kHz"))
rails.add(
    R("0", "SYS", "SYS_DISP", R0805, note="切り離し用"),
    C("10uF 25V", "SYS_DISP", "GND", C0805),
    C("100nF 50V", "SYS_DISP", "GND"),
    C("100nF 25V", "DISP_BST", "DISP_SW"),
    C("33nF", "DISP_SS", "GND", note="ソフトスタート約 5 ms"),
    L("6.8uH", "DISP_SW", "5V_DISP", "Inductor_SMD:L_Coilcraft_XAL5030-XXX",
      mpn="Coilcraft XAL5030-682ME", note="Isat 2 A 以上（品番は要確認）"),
    R("52.3k 1%", "5V_DISP", "DISP_FB", note="Vout = 0.8 x (1 + 52.3/10) = 4.98 V"),
    R("10k 1%", "DISP_FB", "GND"),
    C("22uF 16V", "5V_DISP", "GND", C1206), C("22uF 16V", "5V_DISP", "GND", C1206),
    R("10k", "EN_5V_DISP", "GND", note="既定は OFF"),
)
rails.add(conn(2, ["5V_DISP", "GND"], "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
               value="5V_DISP", note="DSI 変換基板（本体側）へ"))
rails.add(Comp("U", f"{LIB}:TPS70933DBV", "TPS70933DBVR", None,
               {"1": "SYS_LDO", "2": "GND", "3": None, "4": None, "5": "3V3_AON"},
               note="3V3_AON（EC の常時電源）。EN は開放で有効"))
rails.add(
    R("0", "SYS", "SYS_LDO", note="切り離し用"),
    C("1uF 25V", "SYS_LDO", "GND", C0603),
    C("2.2uF 10V", "3V3_AON", "GND", C0603),
    C("10uF 10V", "3V3_AON", "GND", C0805, note="RP2040 の負荷変動用"),
)

# ---------------------------------------------------------------- EC
rp = {"1": "3V3_AON", "10": "3V3_AON", "22": "3V3_AON", "33": "3V3_AON", "42": "3V3_AON", "49": "3V3_AON",
      "2": "UART_TX", "3": "UART_RX", "4": "I2C1_SDA", "5": "I2C1_SCL", "6": "I2C0_SDA", "7": "I2C0_SCL",
      "8": "CHG_INT", "9": "PD_ALERT", "11": "PD_ATTACH", "12": "PWR_BTN_SENSE", "13": "CMX2_PWRBTN_DRV",
      "14": "PI_3V3_SENSE", "15": "EN_5V_MAIN", "16": "EN_5V_DISP", "17": "CHG_CE_N", "18": "CHG_QON_DRV",
      "19": "GND", "20": "XIN", "21": "XOUT", "23": "EC_1V1", "50": "EC_1V1", "24": "SWCLK", "25": "SWDIO",
      "26": "EC_RUN", "27": "LED_CHG_DRV", "28": "LED_PWR_DRV", "29": "USB_VBUS_DET", "30": "PD_RESET",
      "31": "PG_5V_MAIN", "32": None, "34": None, "35": None, "36": None, "37": None,
      "38": "VSYS_MON", "39": "BOARD_NTC", "40": None, "41": None,
      "43": "3V3_AON", "44": "3V3_AON", "45": "EC_1V1", "46": "EC_DM", "47": "EC_DP", "48": "3V3_AON",
      "51": "QSPI_SD3", "52": "QSPI_SCLK", "53": "QSPI_SD0", "54": "QSPI_SD2", "55": "QSPI_SD1",
      "56": "QSPI_SS", "57": "GND"}
ec.add(Comp("U", "MCU_RaspberryPi:RP2040", "RP2040", None, rp,
            note="GPIO の割り当ては docs/06 §3.4。I2C0 = 充電器、I2C1 = PD（電源が切れると SDA/SCL を引き込むので分ける）"))
ec.add(*[C("100nF", "3V3_AON", "GND", note="IOVDD") for _ in range(6)])
ec.add(
    C("100nF", "EC_1V1", "GND", note="DVDD"), C("100nF", "EC_1V1", "GND", note="DVDD"),
    C("1uF", "3V3_AON", "GND", note="VREG_IN"),
    C("1uF", "EC_1V1", "GND", note="VREG_VOUT"),
    C("100nF", "3V3_AON", "GND", note="USB_VDD"),
    C("100nF", "3V3_AON", "GND", note="ADC_AVDD"),
    Comp("Y", "Device:Crystal_GND24", "12MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
         {"1": "XIN", "2": "GND", "3": "XOUT_X", "4": "GND"}, mpn="Abracon ABM8-272-T3"),
    R("1k", "XOUT", "XOUT_X"),
    C("15pF", "XIN", "GND"), C("15pF", "XOUT_X", "GND"),
    Comp("U", "Memory_Flash:W25Q32JVSS", "W25Q16JVSNIQ", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
         {"1": "QSPI_SS", "2": "QSPI_SD1", "3": "QSPI_SD2", "4": "GND", "5": "QSPI_SD0", "6": "QSPI_SCLK",
          "7": "QSPI_SD3", "8": "3V3_AON"}, note="2 MB。ピン配置は W25Q32JV と同じ"),
    C("100nF", "3V3_AON", "GND", note="Flash"),
    R("1k", "QSPI_SS", "BOOTSEL_N"),
    Comp("SW", "Switch:SW_Push", "BOOTSEL", "Button_Switch_SMD:SW_SPST_PTS810", {"1": "BOOTSEL_N", "2": "GND"}),
    R("10k", "EC_RUN", "3V3_AON"),
    R("27", "EC_DP", "EC_USB_DP"),
    R("27", "EC_DM", "EC_USB_DM"),
    R("22k", "EC_USB_VBUS", "USB_VBUS_DET"),
    R("33k", "USB_VBUS_DET", "GND"),
    R("100k", "SYS", "VSYS_MON", note="9.6 V で 2.38 V"),
    R("33k", "VSYS_MON", "GND"),
    C("100nF", "VSYS_MON", "GND"),
    R("10k", "3V3_AON", "BOARD_NTC"),
    Comp("TH", "Device:Thermistor_NTC", "10k B3435", "Resistor_SMD:R_0402_1005Metric", {"1": "BOARD_NTC", "2": "GND"},
         note="基板温度（BQ25798 の近くに置く）"),
    NFET("CMX2_PWRBTN_DRV", "GND", "CMX2_PWRBTN", note="CMX2 の電源ボタン端子を引く"),
    R("100k", "CMX2_PWRBTN_DRV", "GND"),
    R("10k", "PI_3V3", "PI_3V3_SENSE", note="CM5 の 3.3 V で停止を検出"),
    R("100k", "PI_3V3_SENSE", "GND"),
    R("10k", "GAUGE_SDA", "PI_3V3", dnp=True, note="CM5 側にプルアップがなければ実装する"),
    R("10k", "GAUGE_SCL", "PI_3V3", dnp=True, note="同上"),
    R("1k", "LED_CHG_DRV", "LED_CHG"),
    R("1k", "LED_PWR_DRV", "LED_PWR"),
)
ec.add(
    conn(6, ["CMX2_PWRBTN", "PI_3V3", "GND", "GAUGE_SDA", "GAUGE_SCL", "GND"],
         "Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal", value="Pi signals"),
    conn(4, ["EC_USB_VBUS", "EC_USB_DM", "EC_USB_DP", "GND"],
         "Connector_JST:JST_PH_S4B-PH-SM4-TB_1x04-1MP_P2.00mm_Horizontal", value="CMX2 USB",
         note="CMX2 の内部 USB ヘッダ（0.5 A 側）。ピン順は CMX2 のシルクに合わせてケーブルで入れ替える"),
    conn(4, ["PWR_BTN", "LED_CHG", "LED_PWR", "GND"],
         "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", value="Button / LED",
         note="筐体の電源ボタン（GND に落とす）と LED（アノード側）"),
    conn(5, ["3V3_AON", "SWCLK", "SWDIO", "EC_RUN", "GND"], "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
         value="SWD", dnp=True, note="デバッグ用。手で付ける"),
    conn(3, ["UART_TX", "UART_RX", "GND"], "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
         value="UART", dnp=True, note="デバッグ用。手で付ける"),
    conn(4, ["3V3_AON", "I2C0_SDA", "I2C0_SCL", "GND"], "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
         value="I2C0", dnp=True, note="ロジックアナライザ・外部 Pico 用。手で付ける"),
)

# ---------------------------------------------------------------- root: test points and power flags
for net in ["VBUS_C", "CHG_VBUS", "PMID", "SYS", "CHG_BAT", "PACK_P", "REGN", "5V_MAIN", "5V_DISP",
            "3V3_AON", "GAUGE_3V3", "GND", "GND", "GND"]:
    root.add(TP_(net))
for net in ["GND", "VBUS_C", "CHG_VBUS", "SYS_DISP", "SYS_LDO", "PACK_P", "5V_MAIN", "5V_DISP"]:
    root.add(FLAG(net))
root.notes.append("Power board Rev A. Each block is on its own sheet; nets connect through global labels.\n"
                  "Generated by tools/gen_schematic.py from tools/design.py.")

SUBSHEETS = [usb, chg, bat, rails, ec]
