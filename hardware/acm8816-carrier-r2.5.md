# Fornaxxshriker 双 HA-816 载板 R2.5

R2.5 使用两颗易成 Buck。24 V 经保护后分别进入 K7812-2000R3（12 V）和 K7803-2000R3（3.3 V），取消 K7805 和外加 LDO。ESP32-P4M 由 USB 供电，和功放载板共地。载板的 3.3 V 仅供功放侧电路，ESP 的板上 3.3 V 仅供接口的 ESP 侧电路。两路 3.3 V 分开布线。板框为 250 × 112 mm，增加的 30 mm 在接口侧。扬声器输出延续 R2.4 的原厂 Demo 拓扑和 16 颗 MKP。

[嘉立创工程](Fornaxxshriker-ACM8816-R2.5/Fornaxxshriker-ACM8816-R2.5.eprj3) · [BOM](acm8816-carrier-r2.5-bom.csv) · [原理图 SVG](acm8816-carrier-r2.5-schematic.svg) · [PCB](acm8816-carrier-r2.5-pcb.png) · [装配预览](acm8816-carrier-r2.5-assembly.png)

## 线束

| 载板接口 | 接法 |
| --- | --- |
| J9-1 | NC。旧线束里的 5 V 线应退出插壳。 |
| J9-2/6 | GND，共地。 |
| J9-3/4/5 | ESP32-P4M 的 BCLK、LRCK、SDIN，对应 P1-17/18/19（GPIO16/17/18）。 |
| J9-7/8 | ESP32-P4M 的 SCL、SDA，对应 P1-24/25（GPIO32/33）。 |
| J11-1/2 | 接 ESP32-P4M 的 P3-5/6（板上 ESP_3V3、GND）。J11-1 只接 3.3 V。 |
| J5、J6 | 左、右声道各一组 ESP 侧控制接口。依次是 GND、MUTE_N、PDN_N、WARN_N、FAULT_N。 |

如使用外接 USB HS 接口，D−/D+ 分别去 P4M P2-24/25，USB GND 接 P2-2。VBUS 经 USB 供电和浪涌控制路径送 P2-1 的 VCC5。外接 HS 取电路径并入 P2-1 时绕过 P4M 原板的 USB 限流开关。

## 掉电反灌保护

- U3、U4 为 SN74LXC8T245，分别负责 ESP 至功放的 I²S、MUTE_N、PDN_N，以及功放至 ESP 的 WARN_N、FAULT_N。两侧各用各自的 3.3 V，关断时输入输出进入高阻。
- U5 为 TCA9800。A 侧沿用 P4M 板上 1 kΩ I²C 上拉，B 侧使用 TCA9800 内置电流源。载板与功放模块的 B 侧总线均需保持无额外上拉，模块到货后确认实物。
- U6、U7 分别监测两侧的 3.3 V，使用 2.93 V 标称阈值。U8 由 ESP 侧供电并带掉电保护，只有两路监控都放行才启用跨板接口。ESP 控制输入有下拉，功放 PDN_N 有本地下拉。任一侧关机时，硬件能独立于固件阻断跨板信号。本版以防反灌为目标，24 V 母线提前关断和掉电淡出属于另外的功能。
- 两个 Buck 使用就近的 22 µF 输⼊和输出电容。K7803 轻载时的纹波、启动峰值以及 TCA9800 工作电压需用首板确认，TCA9800 推荐上限为 3.6 V。首板分别断开 USB 和 24 V，检查断电侧 3.3 V 是否被接口抬高，并观察 PDN_N 和总线电平。

## 检查记录

嘉立创原理图严格规则检查与 PCB DRC 均为 0 项。原理图与 PCB 的 106 个器件、317 个引脚记录一致。按封装焊盘间区域检查，未发现异网走线从电容焊盘之间穿过。为走出接口芯片，引入少量内层辅助走线，BCLK 和 SDIN 分别有底层区段，LRCK 留在顶层。BCLK、LRCK、SDIN 的波形和跨板时序仍需实测。该工程没有运行仿真或实板测试。固件须把 J5/J6 的控制脚接入实际 GPIO，现有 USB 音频应用尚未接入 HA-816 启动控制。

[易成 K7803-2000R3](https://www.lcsc.com/datasheet/C46641459.pdf) · [SN74LXC8T245](https://www.ti.com/product/SN74LXC8T245) · [TCA9800](https://www.ti.com/product/TCA9800) · [TLV809EA29](https://www.ti.com/product/TLV809E/part-details/TLV809EA29DBZR)
