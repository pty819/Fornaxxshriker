# R3.1 元件间距改版

在 R3.0 上移动了 14 个器件或备选位。板框仍为 222 × 130 mm，HA-816 模块、喇叭端子、24 V 入口端子和四角安装孔的位置沿用 R3.0，两种 LC 装配的物料数量也沿用 R3.0。

[Gerber ZIP](Fornaxxshriker-ACM8816-R3.1-Gerber.zip) · [可编辑工程 ZIP](Fornaxxshriker-ACM8816-R3.1-Project.zip) · [逐位号 BOM](../acm8816-carrier-r3.1-bom.csv) · [987 nF 采购](Fornaxxshriker-ACM8816-R3.1-Purchase-987nF.csv) · [470 nF 采购](Fornaxxshriker-ACM8816-R3.1-Purchase-470nF.csv) · [PCB 顶面](../acm8816-carrier-r3.1-pcb-top.png) · [PCB 底面](../acm8816-carrier-r3.1-pcb-bottom.png)

采购编码已按嘉立创工程核对。R69 用 C17609（3.24 kΩ），R70 用 C17834（806 Ω），C61 用 C57112（10 nF）。此前下载的 R3.1 表格需以这里的新版为准。

## 装配间距

间距按 CAD 元件装配包络边缘计算。两种 LC 装配以及 Buck 输入的 2220、并联 1210 选项均纳入核对。审查共 128 个器件位置、8,128 对组合，包含默认空焊的备选器件位置。裸铜测试点未作为实体器件计算。

| 核对位置 | 最小边缘净距 |
| --- | ---: |
| 全板，U6/C46、U7/C47、U8/C48 | 1.05 mm |
| C3 与 PS2 | 1.25 mm |
| C5 与 PS1 | 1.35 mm |
| C3 与 C7 | 1.15 mm |
| C5 与 C6 | 1.25 mm |
| U5 与 C45 | 1.14 mm |

间距基于工程封装和现选元件。接线端子的进线空间、线束插拔和机壳高度需按实物结构预留。

## 制板核对

严格原理图检查和 PCB DRC 均为 0 项。R3.0 与 R3.1 的原理图和 PCB 网表完全匹配，包含 136 个器件、383 个引脚映射。Gerber 核对了闭合板框、四层铜、445 个金属化孔（含 374 个过孔）及四角 4 个 Ø3.2 mm 非金属化安装孔。

裸板选 FR-4 四层、1.6 mm，外层铜 1 oz、内层铜 0.5 oz。层序从顶到底为 GTL、G1 地、G2 PVDD、GBL。Buck 输入按一套验证过的装配方案焊接。首板上电步骤沿用 [R3.0 上电与采购说明](../../r3.0/release/README.md)。
