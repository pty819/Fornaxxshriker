# R3.0 首板制板与采购

这套文件对应 Fornaxxshriker 双 HA-816 载板 R3.0。默认装配为每腿 987 nF。

- [Gerber 与钻孔 ZIP](Fornaxxshriker-ACM8816-R3.0-Gerber.zip) 直接交板厂。FR-4，4 层，222 × 130 mm，名义板厚 1.6 mm，外层铜 1 oz，内层铜 0.5 oz。层压顺序为 GTL 顶层、G1 地、G2 PVDD、GBL 底层。采用通孔工艺，阻抗无要求。
- [可编辑工程 ZIP](Fornaxxshriker-ACM8816-R3.0-Project.zip)。解压后打开工程文件，保留同目录的 PCB 和原理图。
- [987 nF 合并采购](Fornaxxshriker-ACM8816-R3.0-Purchase-987nF.csv) · [470 nF 合并采购](Fornaxxshriker-ACM8816-R3.0-Purchase-470nF.csv) · [逐位号 BOM](../../acm8816-carrier-r3.0-bom.csv)。数量按一块载板。采购前确认 HA-816 模块版本、标注需复核的器件和实际库存。

Gerber 已核对四层铜、闭合板框、436 个金属化钻孔和四角 Ø3.2 mm 非金属化孔。PTH 文件包含 365 个过孔。嘉立创原理图严格检查和布线规则检查均为 0 项。

首板使用可靠的 24 V 稳压电源，接好直流线后再上电。先测 Buck 输入尖峰、母线冷启动电流和 U5 的 4 V 偏置，确认 USB、24 V 任一侧先上电时总线保持预期状态。D1、R67/R68 及并联输入电容备选位默认空焊。C3/C5 的 2220 供货或偏压容量不足时，采用 BOM 所列备选焊盘并复测。两颗 HA-816 的左右地址为 0x40、0x41。

[完整制板与采购包](Fornaxxshriker-ACM8816-R3.0-Board-and-Purchase.zip) · [选型与 PCB 检查](../../acm8816-carrier-r3.0-sourcing.md)
