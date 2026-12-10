# 双 HA-816／ACM8816 功放载板

**当前版本为 R3.2，待首板上电验证。** 载板为 222 × 130 mm、FR-4 四层、24 V 输入和双 8 Ω BTL 输出。R3.2 沿用 R3.1 布局，采用新版采购 BOM。按工程装配包络计算，全板最小净距 1.05 mm。ESP32-P4M 独立 USB 供电。

| 文件 | 用途 |
| --- | --- |
| [R3.2 制板与采购整包](releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Board-and-Purchase.zip) · [下单说明](releases/r3.2/) | Gerber、可编辑工程和采购资料 |
| [R3.2 Gerber 与钻孔 ZIP](releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Gerber.zip) · [嘉立创工程](Fornaxxshriker-ACM8816-R3.2/) | 上传 Gerber ZIP 订裸板，打开工程可继续编辑 |
| [R3.2 PCB 顶面图](acm8816-carrier-r3.2-pcb-top.png) · [底面图](acm8816-carrier-r3.2-pcb-bottom.png) | 从 R3.2 Gerber 渲染，显示焊盘、走线及钻孔 |
| [逐位号 BOM](acm8816-carrier-r3.2-bom.csv) · [987 nF 采购](releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Purchase-987nF.csv) · [470 nF 采购](releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Purchase-470nF.csv) | 按所选装配数量采购 |
| [R3.2 料号与间距核对](releases/r3.2/) · [R3.0 选型与电路变更](acm8816-carrier-r3.0-sourcing.md) · [R2.9 LC 仿真](simulation/r2.9/README.md) | 最新改版说明与上一版 LC 对照数据 |
| [Sphinx 载板文档](../docs/carrier.rst) · [设计历程与经验](../docs/carrier-notes.rst) | 接线、首板验证和版本取舍 |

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
| R3.2 | [采购标准化与新版制板包](releases/r3.2/) |

首板应使用同一版本的制板包和装配说明。供应商的 PADS 工程与寄存器配置文件从原渠道获取，仓库保留本项目绘制的工程和核对笔记。
