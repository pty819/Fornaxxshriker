# Fornaxxshriker 功放硬件

## R4.3 方案 B · 共用 MUTE 和 PDN_N

**禁止混用固件。** J9 的 17、18 芯从 ESP 输出改为输入，分别读取 ESP_PGOOD 与 LINK_OE_N。GPIO8/9 控制双片，GPIO10/11/14/15 保留分声道诊断。反馈稳定 10 ms 后读取两片 DIE_ID。原 R4.2 仍使用双地址探测。两种板都需要首板验证。

[硬件包](reviews/r4.3-98/Fornaxxshriker-ACM8816-R4.3-98-EVT-Full.zip) · [Gerber](reviews/r4.3-98/Fornaxxshriker-ACM8816-R4.3-98-EVT-Gerber.zip) · [BOM](reviews/r4.3-98/R4.3-BOM.csv) · [J9 针序](reviews/r4.3-98/R4.3-J9.csv) · [固件](reviews/r4.3-98/firmware.md) · [装配与测试](reviews/r4.3-98/)

![R4.3 顶层与底层](reviews/r4.3-98/R4.3-preview.png)

## R4.2 双 ACM8816 裸芯片首板

98 × 98 mm，四层，24 V 同源供电，双 8 Ω BTL。**仅用于工程验证，尚未实板通电。** 制板只上传 Gerber ZIP。钢网已剔除空焊位和测试点，SMT 前按实物确认芯片方向与坐标。双 HA-816 模块请使用下方 R3.3 文件。

[完整硬件包](reviews/r4.2-98/Fornaxxshriker-ACM8816-R4.2-98-EVT-Full.zip) · [Gerber](reviews/r4.2-98/Fornaxxshriker-ACM8816-R4.2-98-EVT-Gerber.zip) · [BOM](reviews/r4.2-98/R4.2-BOM.csv) · [工程与装配](reviews/r4.2-98/) · [固件构建](reviews/r4.2-98/firmware.md) · [在线图纸](https://pty819.github.io/Fornaxxshriker/native-amp-r42.html)

![R4.2 元件面与焊接面](reviews/r4.2-98/preview.png)

## R3.3 双 HA-816 模块载板

**R3.3 IDC20 试装版**使用 175 × 175 mm 四层板、24 V 输入和双 8 Ω BTL 输出。J9 为 20 针防呆座，P4M 由 USB 供电。实装 86 件，合并为 26 种采购规格，线束另配。首板电气验证待完成。

| 文件 | 用途 |
| --- | --- |
| [制板与采购整包](releases/r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20-Board-and-Purchase.zip) · [装配说明](releases/r3.3-idc20/) | 下载后解压，内含工程、Gerber、清单及接线图 |
| [Gerber ZIP](releases/r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20-Gerber.zip) · [嘉立创工程](reviews/r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20/) | 裸板制板数据和可编辑源文件 |
| [合并采购表](reviews/r3.3-idc20/R3.3-IDC20-BOM.csv) · [逐位号表](releases/r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20-References.csv) | 26 行采购明细、107 个位号的装配状态 |
| [J9 接线与原理图说明](https://pty819.github.io/Fornaxxshriker/carrier.html) · [设计历程](../docs/carrier-notes.rst) | 新版 20 针线束定义和历史版本 |
| [输出级仿真](simulation/r3.3-idc20/) | PCB 走线提取、8 Ω 频响及阻尼功耗 |

![R3.3 IDC20 顶层与底层](reviews/r3.3-idc20/overview.png)

## 版本记录

| 版本 | 记录 |
| --- | --- |
| R0 | [参考板网络、模块针脚和原理图草案](acm8816-carrier-r0.md) |
| R1 | [第一版四层载板及 BOM](acm8816-carrier-r1.md) |
| R2–R2.3 | [国产稳压模块、走线和装配布局迭代](acm8816-carrier-r2.md) |
| R2.4 | [完整 Demo 输出、MKP、供电和控制补全](acm8816-carrier-r2.4.md) |
| R2.5 | [双 Buck、USB 独立供电和掉电接口保护](acm8816-carrier-r2.5.md) |
| R2.6 | [输出区收紧、U3 阻尼和 24 V 入口保护](acm8816-carrier-r2.6.md) |
| R2.7 | [左侧线束、器件位置和铜箔间距](acm8816-carrier-r2.7.md) · [222 × 112 mm 历史制板包](releases/r2.7/) · [电源与 LC 仿真](simulation/r2.7/README.md) |
| R2.8 | [Placement V2、222 × 130 mm 与四层布线](acm8816-carrier-r2.8.md) |
| R2.9 | [国产化工程和装配选型](acm8816-carrier-r2.9.md) · [历史制板包](releases/r2.9/) · [输出 LC 仿真](simulation/r2.9/README.md) |
| R3.0 | [国产输出 LC、I²C 开关和 24 V 入口精简](acm8816-carrier-r3.0-sourcing.md) · [历史制板包](releases/r3.0/) |
| R3.1 | [元件间距改版与制板包](releases/r3.1/) |
| R3.2 | [222 × 130 mm 首板、四组线束接口及原采购资料](releases/r3.2/) |
| R3.3 IDC20 | [方形四层板、20 针线束和单颗 470 nF 输出](releases/r3.3-idc20/) |
| R4.0 原生版 | [175 mm 初版](reviews/r4.0-native/) → [100 mm 试排](reviews/r4.0-100/) → [98 mm 历史评审版](reviews/r4.0-98/) |
| R4.2 EVT | [原厂封装适配、单 Buck 及高有效静音](reviews/r4.2-98/) · [仿真](reviews/r4.2-98/simulation/) |
| R4.3 EVT | [共享 MUTE/PDN_N、GPIO 握手和 J9 反馈](reviews/r4.3-98/) |

首板应使用同一版本的制板包和装配说明。供应商的 PADS 工程与寄存器配置文件从原渠道获取，仓库保留本项目绘制的工程和核对笔记。
