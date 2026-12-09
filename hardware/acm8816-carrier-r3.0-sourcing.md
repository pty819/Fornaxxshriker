# R3.0 国产化选型与 PCB 变更核对

依据「查看功放板布局」中最后确认的 R3.0 方案，以 222 × 130 mm 的 R2.9 四层板为基线。保留双 HA-816、24 V 电源、两路易成 Buck、ESP32 USB 独立供电、左右地址和 BTL 输出拓扑。

[R3.0 BOM](acm8816-carrier-r3.0-bom.csv) · [R3.0 制板与采购](releases/r3.0/) · [版本记录](README.md)

## 采购核对

| 器件 | R3.0 候选与封装处理 |
| --- | --- |
| L11、L12、L21、L22 | 驰兴 APS0660M100F，C49261305，10 µH，6.6 × 6.4 mm。外壳尺寸接近原线圈，铜箔按原厂焊端和推荐焊盘核对。[目录](https://www.lcsc.com/product-detail/C49261305.html) |
| 每腿 470 nF 主支路 | 法拉 C322E474J60C000，C7422437，250 V，P15，标称本体 17.5 × 7.5 mm。原板 P15，检查实际引线和本体余量。[立创商城](https://item.szlcsc.com/8404890.html) |
| 每腿 47 nF 主支路 | 圣融达 MPP473K2E1304095LC，C109757，250 V，P10。[立创商城](https://item.szlcsc.com/110978.html) |
| 100 nF RC 支路 | 法拉 C322G104K40C450，C19190552，400 V，P10。尾缀 C000 可作为同系列询价项，核对实际供货引线与包装。[立创商城](https://item.szlcsc.com/20426385.html) |
| C1、C17、C27 | 艾华 ERF，1000 µF 和 470 µF 均为 50 V。核对径向孔距、引线直径、净高和额定纹波。[1000 µF](https://item.szlcsc.com/764922.html) · [470 µF](https://item.szlcsc.com/764926.html) |
| J1、J7、J8 | 高正／高松 DG127-5.08-02P-14-02A(H)，C691860，5.08 mm 双位、15 A。核对进线朝向、针脚截面和成品孔径。[立创商城](https://item.szlcsc.com/723618.html) |

两档 BOM 继续只由 C31–C38 决定。默认 987 nF 每腿装 470 + 470 + 47 nF，470 nF 档留空这八个位号，两档均装 RC 和 SS58B。目录核对确认品牌、料号和规格，实际库存、起订量及交期要以大陆采购渠道的下单页为准。

## I²C 受控开关

U5 改为 SGM7222YMS10/TR，C113292。U10 SGM2202-ADJ 由 12 V 供电，以 3.24 kΩ 和 806 Ω 反馈分压形成约 4.0 V，仅供 U5 与 U11。U11 ME2807A36M3G 监控偏置。Q2 根据两路 3.3 V 的放行信号动作，Q3 根据偏置监控动作。Q2、Q3 串联下拉 U5 的低有效 OE，R66 把 OE 拉到 4 V。C45 在 U5 就近去耦，R67、R68 为默认空焊的功放侧上拉。测试点及左右 I²C 断接跳线保留。[SGM7222 手册](https://www.sg-micro.com/rect/assets/d63a1778-5bba-4cb4-b375-3bfad1eeaca1/SGM7222.pdf) · [SGM2202 手册](https://www.sg-micro.com/rect/assets/9ee48cc0-cd97-4a11-905c-edebb3b5cd3e/SGM2202.pdf) · [电压监控目录](https://item.szlcsc.com/3000627.html)

| U5 引脚 | 网络 | U5 引脚 | 网络 |
| --- | --- | --- | --- |
| 1 S | GND | 6 D− | ESP_SDA |
| 2 HSD1+ | SCL | 7 HSD2− | NC |
| 3 HSD2+ | NC | 8 HSD1− | SDA |
| 4 D+ | ESP_SCL | 9 OE 低有效 | I2C_SW_OE_N |
| 5 GND | GND | 10 V+ | I2C_BIAS_4V |

手册的掉电漏电上限 1 µA 针对 V+=0 时的 D+、D−，因此 ESP 侧接这两个引脚。4 V 偏置为两路独立的 3.3 V 高电平留出裕量。首板需实测偏置范围、开关释放门限、USB 和 24 V 的两种上电顺序以及运行中任一侧断电的过渡波形。

两端接通时，ESP 原 1 kΩ 上拉在 3.3 V、总线低电平 0.4 V 时单项就需要 2.90 mA。再并一组 4.7 kΩ 会升至约 3.52 mA。先核对两颗 HA-816 是否自带上拉，再在 100 kHz 下实测总线高低电平、上升时间和掉电残余电压。

## 24 V 输入与 Buck 电容

- 删除 U9、R65、C52。Q1 后的 VIN_SURGE 合到 PVDD_24V，D1、D2、C51 和 TP8 接到合并后的节点。母线入口以约 2.5 mm 顶层走线和 3 × 3 过孔接入 L3。保留 F1、Q1 与 1,940 µF 母线储能，确认冷启动浪涌、电源限流和 5 A 铜路温升。72 W 为两声道在 24 V／8 Ω 的理论正弦上限。
- F1 候选是旭程 24T 5 A 慢断，按 24 V DC 开断条件、I²t 及电源短路限流定值。D1 预留现有 SMC，东沃 SMCJ26A 在额定脉冲条件下钳位为 42.1 V，而两路 Buck 的工作输入上限为 36 V。它可以作为低能尖峰的候选，电源与线缆的启动、断开和负载骤降波形需验证后定装配。[保险丝目录](https://item.szlcsc.com/3175301.html) · [TVS 规格](https://www.lcsc.com/product-detail/C332277.html) · [易成 Buck 规格](https://www.lcsc.com/zh-CN/product-detail/C46641461.html)
- C3/C5 各预留 2220，信昌 C784103 是 22 µF／50 V X7R 的目录候选。兼容方案是每路预留三个 1210 风华 10 µF／50 V X7R 位，依据 24 V 下有效电容量、模块推荐输入电容及启动测试决定装配。容值标称相加仅用于估料。贴近各 Buck VIN/GND 布局，预留位和 2220 分开安排焊盘。[2220 目录](https://item.szlcsc.com/839503.html) · [国产 1210 目录](https://item.szlcsc.com/3451734.html)

原理图和 PCB 网表对照了 136 个器件和 383 个焊盘，嘉立创严格原理图检查和 PCB DRC 均为 0 项。显式异网铜边最小间距约 0.168 mm，未发现平行至少 3 mm 且净距小于 0.25 mm 的走线。R2.9 的 LC 仿真采用原器件寄生参数，R3.0 国产 LC 的高频损耗和线性度待首板实测。
