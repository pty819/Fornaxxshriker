# Fornaxxshriker 双 HA-816 载板 R2.4

R2.4 是 220 × 112 mm 的四层验证板，使用 24 V 外部电源和两只标称 8 Ω 的喇叭。ESP32-P4M 独立板、J9 的引脚和 5V_SYS 连法沿用 R2.3。本次没有运行仿真。

[嘉立创工程](Fornaxxshriker-ACM8816-R2.4/Fornaxxshriker-ACM8816-R2.4.eprj3) · [BOM](acm8816-carrier-r2.4-bom.csv) · [原理图预览](acm8816-carrier-r2.4-schematic.png) · [PCB 预览](acm8816-carrier-r2.4-pcb.png) · [装配位置预览](acm8816-carrier-r2.4-assembly.png)

## 输出和布线

每条 BTL 输出腿有 10 µH 串联电感、470 nF + 470 nF + 47 nF 对地电容、10 Ω 串 100 nF 对地阻尼，以及电感前的 SS58B 钳位。钳位阴极接 SW，阳极接 GND。全板共 16 颗直插 MKP。喇叭接 J7/J8 的 1、2 两脚，端子 2 为 SPK−，在机箱上使用绝缘接线柱。用差分探头量 SW 和 SPK，探头地夹接电路 GND。SW 可就近探测钳位二极管阴极，滤波后从 J7/J8 测量。

输出电容选型按脉冲用途和脚距约束。470 nF 使用 15 mm 脚距，47 nF 和 100 nF 使用 10 mm 脚距。装进机箱前用实物确认电容高度、电感温升、核心板散热器及夹具间隙。原厂 PADS 工程的容量取自 Comment 字段，原厂实物装配清单未核实。

[470 nF 尺寸与规格](https://www.digikey.com/en/products/detail/kemet/R76II3470SE30J/18195548) · [47 nF 尺寸与规格](https://www.digikey.com/en/products/detail/kemet/R76IF24704030K/10063771) · [100 nF 尺寸与规格](https://www.digikey.com/en/products/detail/epcos-tdk-electronics/B32621A5104J000/592948) · [SS58B 规格](https://www.mdddiodes.com/product/schottky-diode-smb-series-ss58b/)

## 电源和控制

- 24 V 入口使用 P 沟道 MOSFET 反接保护和 12 V 栅极钳位。保护后经八个并联过孔接 L3 PVDD。每块 HA-816 的两个 PVDD 焊盘各有四个并联过孔，功率地焊盘也增加了就近过孔。主储能 1000 µF，左右各 470 µF 加局部高频旁路。
- 保留 3 A 慢熔保险丝以匹配当前低连续功率用途。24 V 电源的 5 A 是供电额定值。提高连续输出目标前需复核保险丝、接线端子、反接器件温升和冷启动浪涌。D1 是 TVS 预留位，峰值钳位需与现用 Buck 的输入上限一起核算。
- 两个 Buck 和 3.3 V LDO 保持原有电压。12 V 分支采用磁珠，原位可换 0 Ω。12 V 和 3.3 V 走外层，L2 为 GND、L3 为 PVDD。BCLK、LRCK、SDIN 全在顶层。若线束需要串联端接，阻尼电阻放在线束的 ESP32 驱动端。
- 左右 ADR 分别是 4.7 kΩ 和 15 kΩ，对应七位 I²C 地址 0x40、0x41。总线默认装一组 3.3 kΩ 上拉，左右分支各有 0 Ω 隔离位。J5/J6 各引出 GND、MUTE_N、PDN_N、WARN_N、FAULT_N。PDN_N 默认拉低保持关断，MUTE_N 按原厂 Demo 设偏置。线束将控制信号接到 ESP32 之前，先确认其实际 GPIO 配置和启动时序。
- TP1 至 TP5 依次用于 VIN、PVDD、12 V、3.3 V、GND。J10 是机壳连接点，R2 和 C8 默认空位，用于按整机测量选择直接搭接或高频搭接。输出线束可双绞，共模磁环放在线束上按整机测量选装。

## 检查结果

嘉立创原理图严格检查和 PCB DRC 均为 0 项。重建两层内层覆铜后，对比了 85 个器件、218 个引脚，原理图和 PCB 网表一致。按现有封装边界和铜线宽度检查，电容两焊盘之间没有异网走线。实物机械、上电浪涌、带载频响、温升、爆音和 EMI 仍需首板验证。
