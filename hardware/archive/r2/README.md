# Fornaxxshriker 双 ACM8816 载板 R2

- [嘉立创原理图与四层 PCB 工程](Fornaxxshriker-ACM8816-R2/Fornaxxshriker-ACM8816-R2.eprj3)
- [R2 BOM](acm8816-carrier-r2-bom.csv)
- [PCB 布线预览](acm8816-carrier-r2-pcb.png)

R2.1 手工重布四条 BTL 输出并缩短 LC 支路，继续使用同一份 R2 BOM。原理图与输出网络拓扑一致，重建覆铜后嘉立创 PCB DRC 为 0 项。 [R2.1 工程](../r2.1/Fornaxxshriker-ACM8816-R2.1/Fornaxxshriker-ACM8816-R2.1.eprj3) · [R2.1 PCB 预览](../r2.1/acm8816-carrier-r2.1-pcb.png)

R2.2 重布左侧电源和接口区。两路 Buck 各自就近放置输入、输出电容，J9 与左右控制排针沿板边放置，BCLK、LRCK 和 SDIN 使用独立的平行通道。12 V 和 3.3 V 的长距离分配移到 L3，L2 仍为连续地。四条 BTL 输出的铜线几何与 R2.1 一致，BOM 沿用 R2。嘉立创回读 179 个引脚连接一致，原理图和 PCB 检查均为 0 项。 [R2.2 工程](../r2.2/Fornaxxshriker-ACM8816-R2.2/Fornaxxshriker-ACM8816-R2.2.eprj3) · [R2.2 PCB 预览](../r2.2/acm8816-carrier-r2.2-pcb.png)

R2.3 重新摆放输入端子、稳压器及附近电容。GND18 旁是 PVDD 储能电容 C17 和 C27 的原外形框，两颗电容分别留出装配空间。元件外形框位于顶层装配层，生产丝印保留位号和接线标识。按参考封装外形和安装孔预留区检查了 67 个位置，轮廓没有重叠，最小模型间隔约 0.9 mm。HA‑816 实物及装配公差仍需复核。四条 BTL 输出铜线和 R2.2 一致，BOM 沿用 R2。179 个引脚连接一致，原理图和 PCB 检查均为 0 项。 [R2.3 工程](../r2.3/Fornaxxshriker-ACM8816-R2.3/Fornaxxshriker-ACM8816-R2.3.eprj3) · [PCB 预览](../r2.3/acm8816-carrier-r2.3-pcb.png) · [装配预览](../r2.3/acm8816-carrier-r2.3-assembly.png)

R2.4 按原厂 Demo V0.3 恢复四路输出滤波和保护，更新电源和控制电路，并重布四层 PCB。见 [R2.4 说明与文件](../r2.4/README.md)。

R2.5 由 USB 独立给 ESP32-P4M 供电，载板改用两颗 Buck，并加入跨板接口的掉电防反灌电路。见 [R2.5 说明与文件](../r2.5/README.md)。

R2.6 收紧 BTL 输出，补齐 I²S 源端阻尼、I²C 调试和 24 V 保护。见 [R2.6 说明与文件](../r2.6/README.md)。

R2.7 拉开左侧线束和接口器件，优化同层走线间距。见 [R2.7 说明与文件](../r2.7/README.md)。

R2 将三颗电源器件换成国内厂商型号。载板维持 150 × 112 mm、四层、24 V／5 A 输入、双 8 Ω BTL 输出和每声道连续不超过 10 W 的设计条件。P4M 仍通过 J9 线束接入，USB 高速接口在载板外。模块封装及输出滤波沿用 R1 的设计。 [R1 电路与模块核对说明](../r1/README.md)

## 国产电源料

| 位号 | 器件 | 核对结果 |
| --- | --- | --- |
| PS1 | 易成 K7812-2000R3，12 V／2 A | 16–36 V 输入。SIP-3，1=VIN、2=GND、3=VOUT。 [立创 C46641461](https://www.lcsc.com/product-detail/C46641461.html) |
| PS2 | 易成 K7805-2000R3，5 V／2 A | 8–36 V 输入。SIP-3，1=VIN、2=GND、3=VOUT。 [立创 C46641460](https://www.lcsc.com/product-detail/C46641460.html) |
| PS3 | 长晶 CJ6109A33GW，3.3 V | SOT-223，**1=GND、2 和散热片=VOUT、3=VIN**。R2 的原理图和 PCB 均按新脚位重接。 [立创 C17703064](https://www.lcsc.com/product-detail/C17703064.html) |

易成手册按直脚 SIP-3 给出 2.54 mm 脚距及 1.0 mm 推荐孔径。R2 按该手册重画外廓。模组高度为 17.5 mm，机箱仍需计入装配间隙。旧款 AP7361C 的脚序不能用于 R2 的 PS3。

两颗 Buck 按易成应用图各放一颗本地 22 µF／50 V 输入陶瓷电容（C3、C5），以及一颗 22 µF／25 V 输出陶瓷电容（C6、C7）。按装机条件检查 MLCC 的直流偏压有效容量与上电纹波。LDO 输入、输出分别保留 10 µF（C4、C2），保证有效容量各不少于 4.7 µF。

两颗 Buck 的输入上限仍是 36 V，输出额定电流要按机箱温度和手册降额。3.3 V 支路只为两块功放模块的数字电源供电，P4M 从 5 V 支路取电。LDO 损耗按 `(5.0 − 3.3) × I_3V3` 估算，首板核对两块模块的实际电流和 LDO 温升。

嘉立创已同步原理图和 PCB，重建两层覆铜，逐引脚对比 179 个连接一致。原理图规则检查和 PCB DRC 均为 0 项。

## 数据手册

- [易成 K78xx-2000R3 系列手册，封装及外围电路见第 1、5 页](https://datasheet.lcsc.com/datasheet/pdf/73f111cb54c6627c4e04adebee24da72.pdf?productCode=C46641460)
- [长晶 CJ6109A 系列手册，脚位和推荐焊盘见第 2、7 页](https://uploadcdn.oneyac.com/attachments/files/brand_pdf/jscj/CD/75/CJ6109A33GW.pdf)
- [TDK 22 µF／50 V 输入电容规格与偏压曲线](https://atta.szlcsc.com/upload/public/pdf/source/20261203/35A1B6F9B6307DF6778E934E4B60686F.pdf)
- [风华 22 µF／25 V 输出电容 C5204920](https://www.lcsc.com/product-detail/C5204920.html)
