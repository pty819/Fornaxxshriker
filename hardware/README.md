# 双 HA-816／ACM8816 功放载板

**当前版本是 R2.7，状态为首板验证。** 板框 222 × 112 mm，四层，24 V 输入，双 8 Ω BTL 输出。ESP32-P4M 通过 USB 单独供电，和载板共地。

| 文件 | 用途 |
| --- | --- |
| [R2.7 嘉立创 EDA 专业版工程](Fornaxxshriker-ACM8816-R2.7/Fornaxxshriker-ACM8816-R2.7.eprj3) | 打开前保留同目录的 `pcb/` 和 `sch/` |
| [可编辑工程 ZIP](releases/r2.7/Fornaxxshriker-ACM8816-R2.7-Project.zip) | 解压后打开 `.eprj3`，包含原理图与 PCB |
| [Gerber 与钻孔 ZIP](releases/r2.7/Fornaxxshriker-ACM8816-R2.7-Gerber.zip) | 四层首板制板，板框 222 × 112 mm |
| [PCB 源文件](Fornaxxshriker-ACM8816-R2.7/pcb/Carrier%204L.epcb2) · [原理图预览](acm8816-carrier-r2.7-schematic.svg) · [装配图](acm8816-carrier-r2.7-assembly.png) | 查看布线、拓扑和封装 |
| [987 nF 完整 BOM](acm8816-carrier-r2.7-bom.csv) · [470 nF 对照 BOM](acm8816-carrier-r2.6-bom-470nf.csv) | 两张表用于同一块 PCB。两种配置均保留 RC 阻尼和钳位 |
| [R2.7 改版说明](acm8816-carrier-r2.7.md) · [仿真参数、波形和 CSV](simulation/r2.7/README.md) | 复核设计取舍与模型边界 |
| [Sphinx 载板文档](../docs/carrier.rst) · [设计历程与经验](../docs/carrier-notes.rst) | 线束、上电和几轮改版的依据 |

## 版本记录

| 版本 | 记录 |
| --- | --- |
| R0 | [参考板网络、模块针脚和原理图草案](acm8816-carrier-r0.md) |
| R1 | [第一版四层载板及 BOM](acm8816-carrier-r1.md) |
| R2–R2.3 | [国产稳压模块、走线和装配布局迭代](acm8816-carrier-r2.md) |
| R2.4 | [完整 Demo 输出、MKP、供电和控制补全](acm8816-carrier-r2.4.md) |
| R2.5 | [双 Buck、USB 独立供电和掉电接口保护](acm8816-carrier-r2.5.md) |
| R2.6 | [输出区收紧、U3 阻尼和 24 V 入口保护](acm8816-carrier-r2.6.md) |
| R2.7 | [左侧线束、器件位置和铜箔间距](acm8816-carrier-r2.7.md) |

旧版工程用于追溯。首板应使用同一版本的 PCB、原理图和装配说明。供应商的 PADS 工程与寄存器配置文件从原渠道获取，仓库保留本项目绘制的工程和核对笔记。
