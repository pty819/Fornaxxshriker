# 双 HA-816／ACM8816 功放载板

**当前版本为 R2.9，待首板验证。** 板框 222 × 130 mm，四层，24 V 输入，双 8 Ω BTL 输出。ESP32-P4M 通过 USB 单独供电，和载板共地。R2.9 沿用 R2.8 的 Placement V2 布线，更新了 64 个位号的采购料号。

| 文件 | 用途 |
| --- | --- |
| [R2.9 制板与采购整包](releases/r2.9/Fornaxxshriker-ACM8816-R2.9-Board-and-Purchase.zip) · [下单参数与说明](releases/r2.9/) | 下载同一版本的制板、工程和采购文件 |
| [R2.9 Gerber 与钻孔 ZIP](releases/r2.9/Fornaxxshriker-ACM8816-R2.9-Gerber.zip) · [987 nF 合并采购清单](releases/r2.9/Fornaxxshriker-ACM8816-R2.9-Purchase-987nF.csv) | Gerber ZIP 可直接上传裸板订单。采购数量按单板计算 |
| [R2.9 可编辑工程 ZIP](releases/r2.9/Fornaxxshriker-ACM8816-R2.9-Project.zip) · [嘉立创 EDA 专业版工程目录](Fornaxxshriker-ACM8816-R2.9/) | 解压后打开 `.eprj3`，同目录保留 `pcb/` 和 `sch/` |
| [R2.9 PCB 源文件](Fornaxxshriker-ACM8816-R2.9/pcb/Carrier%204L.epcb2) · [装配与铜层预览](acm8816-carrier-r2.8.md) | R2.8 的布局和布线预览也适用于 R2.9 |
| [987 nF 主 BOM](acm8816-carrier-r2.9-bom.csv) · [470 nF 对照 BOM](acm8816-carrier-r2.9-bom-470nf.csv) | 两份 BOM 对应同一块 PCB，两种装配均保留 RC 阻尼和钳位 |
| [R2.9 国产化说明](acm8816-carrier-r2.9.md) · [LC 仿真、图和 SPICE 网表](simulation/r2.9/README.md) | 采购料号、首板保留项、频响、纹波和容差扫描 |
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
| R2.7 | [左侧线束、器件位置和铜箔间距](acm8816-carrier-r2.7.md) · [222 × 112 mm 历史制板包](releases/r2.7/) · [电源与 LC 仿真](simulation/r2.7/README.md) |
| R2.8 | [Placement V2、222 × 130 mm 与四层布线](acm8816-carrier-r2.8.md) |
| R2.9 | [国产化工程和装配选型](acm8816-carrier-r2.9.md) · [输出 LC 仿真](simulation/r2.9/README.md) |

首板应使用同一版本的制板包和装配说明。供应商的 PADS 工程与寄存器配置文件从原渠道获取，仓库保留本项目绘制的工程和核对笔记。
