# Fornaxxshriker 双 HA-816 载板 R2.9 国产化 BOM

R2.9 按 Chat 的首板选型方案更新 R2.8 的采购料号。原有 222 × 130 mm 四层板的摆放、走线、过孔、焊盘与网表沿用。

[嘉立创工程](Fornaxxshriker-ACM8816-R2.9/Fornaxxshriker-ACM8816-R2.9.eprj3) · [PCB 源文件](Fornaxxshriker-ACM8816-R2.9/pcb/Carrier%204L.epcb2) · [987 nF 主 BOM](acm8816-carrier-r2.9-bom.csv) · [470 nF 装配 BOM](acm8816-carrier-r2.9-bom-470nf.csv)

## 已替换的物料

| 位号 | 国产料号 | 核对项 |
| --- | --- | --- |
| U3、U4 | 长晶 CJ74LVC8T245BHN，C52145712 | 逐脚核对 TSSOP-24，支持双电源轨掉电隔离。[数据手册](https://datasheet.lcsc.com/datasheet/pdf/567e6d2fee6203916ac889b080c87141.pdf?productCode=C52145712) |
| U6、U7 | 如韵 CN809S，C246435 | SOT-23，低有效推挽，门限标称 2.93 V，复位释放延时最小/典型/最大 140/240/400 ms，复位输出保证的最低供电电压为 1.15 V。[厂商资料](https://consonance-elec.com/44.html) |
| U8 | 中微爱芯 AiP74LVC2G00YA8.TR，C52121055 | 双 NAND，VSSOP-8 的 YA8 封装脚距为 0.50 mm，支持掉电保护。[数据手册](https://datasheet.lcsc.com/datasheet/pdf/458ca687223a7155f3ace46897040030.pdf?productCode=C52121055) |
| FB1、FB2 | 顺络 PZ3216D101-3R0TF，C370089 | 1206，100 Ω @ 100 MHz，3 A |
| R17、R18、R27、R28 | 厚声 HS0607F100KT5E，C55251155 | 1206，10 Ω，1%，0.75 W。首板按实际脉冲和温升复核。[目录参数](https://www.lcsc.com/product-detail/C55251155.html) |
| 其余替换位号 | 风华电容、厚声电阻、MDD 稳压管 | 对照采购 BOM 的制造商、MPN、立创编号和原规格列 |

共更新 64 个位号，其中 61 个装配位和 3 个原有 DNP 位。C18、C28、R65 按制造商料号采购。已核对的立创编号同时写入了原理图和 PCB 的 `LCSC Order Code`，采购时使用单列位号的 CSV。

## 首板保留的选型

输出 LC 沿用 Coilcraft XAL6060 和 KEMET／TDK 薄膜电容。24 V 母线附近沿用 Panasonic FR（C1、C17、C27）和原 TDK 高偏压去耦（C3、C5）。I²C 缓冲保留 U5 TI TCA9800 及其 B 侧内部上拉电流源，入口保护保留 U9 TI TPS26633。PS1、PS2 沿用原有国产 EVISUN 降压模块。

| 后续可做 A/B 的器件 | Chat 候选 |
| --- | --- |
| 输出电感 10 µH | 顺翔诺 SMTC0660A-100MT（C5632464） |
| 输出薄膜电容 470 nF／47 nF／100 nF | 法拉 C322E474J60C000（C7422437）、SRD MPP473K2E1304095LC（C109757）、法拉 C322G104K40C450（C19190552） |
| 电源电解 1000 µF／470 µF | 艾华 ERF1HM102L20OT（C721173）、ERF1HM471W20OT（C721177） |

这些候选仍需核对实物脚距、温升和电气表现。首板通电时，分别测试 USB 先上电和 24 V 先上电，测量复位释放、掉电时 GPIO 电平、I²S 接收波形及输出 RC 温升。

嘉立创原理图检查与 PCB DRC 均为 0 项。原理图和 PCB 的 120 个器件、361 个引脚连接一致。
