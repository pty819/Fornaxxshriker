# Fornaxxshriker 功放硬件

**当前工程定稿为 [R5.2](reviews/r5.2/)**，双 ACM8816，60 × 56 mm，六层，24 V 直流输入。四颗输出电感使用汇磁 **EPC0650-100M-TK**（10 µH，丝印 100）。R5.2 调整了背面 7 个位号，请按板上版本配套使用钢网和坐标。

独立原理图 ERC 和 400 个逻辑引脚的交叉检查已通过。尚未通电。U6/U7 按如韵 C246435 采购，核对脚序。

## R5.2 常用文件

| 要做的事 | 打开文件 |
| --- | --- |
| 查电路 | [原理图 PDF](reviews/r5.2/schematic/R52.pdf) · [KiCad 工程包](reviews/r5.2/R52-KiCad.zip) · [ERC](reviews/r5.2/schematic/erc.txt) · [逐脚表](reviews/r5.2/schematic/pins.csv) · [首板记录](reviews/r5.2/bench.csv) |
| 采购、核对空焊位 | [单板 BOM](reviews/r5.2/R52-BOM.csv) · [逐位状态](reviews/r5.2/R52-parts.csv) |
| 打裸板 | [六层 Gerber 和钻孔 ZIP](reviews/r5.2/R52-PCB.zip) |
| 手工装配 | [正面钢网](reviews/r5.2/R52-Hand-Stencil.zip) · [双面位号图](reviews/r5.2/R52-assembly.png) · [1∶1 校样](reviews/r5.2/R52-proof.pdf) |
| 双面回流 | [双面钢网](reviews/r5.2/R52-SMT-Stencils.zip)，含三颗电解，先确认实料耐回流条件 |
| 编辑 PCB | [KiCad 板文件](reviews/r5.2/R52.kicad_pcb) · [项目规则](reviews/r5.2/R52.kicad_pro) |
| 接 ESP32-P4M | [J9 逐芯表](reviews/r4.3-98/R4.3-J9.csv) · [GPIO 握手](reviews/r4.3-98/firmware.md) · [接线与上电](reviews/r5.2/README.md#首件装配与上电) |
| 查验证结果 | [DRC](reviews/r5.2/DRC.txt) · [网络和焊盘检查](reviews/r5.2/audit.txt) · [文件校验值](reviews/r5.2/SHA256SUMS.txt) |

手焊版先回流正面 45 件，背面 41 件用烙铁焊，再装 3 颗电解和 5 个插件。[R5.2 说明](reviews/r5.2/README.md) 记录了检查范围及尚未完成的实物验证。

![R5.2 双面装配图](reviews/r5.2/R52-assembly.png)

## 按手上的板子找资料

| 板型 | 识别方法 | 入口 |
| --- | --- | --- |
| R5.1 | 60 × 56 mm，独立原理图，沿用 A5 布线 | [制板与采购](reviews/r5.1/) |
| R5.0 A5 | 60 × 56 mm，汇磁版，R5.1 的布线基线 | [制板与采购](reviews/r5.0-a5/) |
| R5.0 A4 | 60 × 56 mm，Coilcraft XAL7050 | [工程与钢网](reviews/r5.0-a4/) · [BOM](reviews/r5.0-a4/R50-A4-BOM.csv) |
| R4.3 | 98 × 98 mm，共用静音和关断 | [嘉立创工程与制板](reviews/r4.3-98/) · [BOM](reviews/r4.3-98/R4.3-BOM.csv) · [固件](reviews/r4.3-98/firmware.md) |
| R4.2 | 98 × 98 mm，分声道控制 | [工程与制板](reviews/r4.2-98/) · [专用固件](reviews/r4.2-98/firmware.md) |
| R3.3 IDC20 | 175 × 175 mm，双 HA-816 模块 | [制板、采购与接线](reviews/r3.3-idc20/) · [J9 线束图](reviews/r3.3-idc20/ESP32-harness.html) |

**R4.2 与 R4.3 的固件不能混用。** R4.3、R5.0 A5、R5.1 和 R5.2 上的 J9 第 17、18 脚由功放板驱动，ESP 的 GPIO12、13 应配置为输入。

## 仿真和版本记录

- [R5.2 供电与局部电磁仿真](reviews/r5.2/sim/) 对比 R5.1、Y、中间方案与最终版。

- [R5.0 缩板、供电阻抗和 I²S 时序对比](reviews/r5.0-a3/) 使用 A2、A3 模型，未实测 A5。
- [R4.3 供电网络扫描](reviews/r4.3-98/pdn/) · [R4.3 输出级](reviews/r4.3-98/simulation/) · [R3.3 模块载板输出级](reviews/r3.3-idc20/simulation/)
- [在用板型和 R5.0 演进记录](reviews/) · [早期工程、制板包与仿真归档](archive/)

新增硬件版本时，在 `reviews/` 下为整版建一个目录，工程、物料、制板包、装配图和复跑说明放在一起。更新本页入口，并保留被后续版本引用的基线目录。
