# 功放板版本与复跑入口

[返回硬件首页](../) · [历史工程](../archive/)

## R5.2 供电与回流改版

[制板与装配](r5.2/) · [原理图 PDF](r5.2/schematic/R52.pdf) · [单板 BOM](r5.2/R52-BOM.csv) · [仿真和复跑](r5.2/sim/) · [首板记录](r5.2/bench.csv)

保留电路和 BOM，移位 7 件，缩短控制走线，加宽四组 PVDD 并补一处回流地孔。首板待测。

## R5.1 工程定稿

[制板与装配](r5.1/) · [原理图 PDF](r5.1/schematic/R51.pdf) · [单板 BOM](r5.1/R51-BOM.csv) · [逐脚检查](r5.1/schematic/pins.csv) · [首板记录](r5.1/bench.csv)

沿用 A5 布线，更新版本丝印。原理图和物理连通性已检查，实板未通电。复跑保留 R4.3、A1、A3 和 A5 目录。

## R5.0 迷你六层板

| 版本 | 主要变化 | 资料 |
| --- | --- | --- |
| **[A5](r5.0-a5/)** | 60 × 56 mm，汇磁 EPC0650，更新焊盘和钢网 | [BOM](r5.0-a5/R50-A5-BOM.csv) · [装配图](r5.0-a5/R50-A5-assembly.png) · [复核](r5.0-a5/audit.txt) |
| [A4](r5.0-a4/) | Coilcraft XAL7050，连续散热铜、分窗钢网和端子极性 | [装配图](r5.0-a4/R50-A4-assembly.png) · [手焊与调试](r5.0-a4/README.md) |
| [A3](r5.0-a3/) | 顶边缩短 4 mm，加宽供电走线 | [阻抗对比](r5.0-a3/review.png) · [供电扫描](r5.0-a3/sweep.csv) · [I²S 扫描](r5.0-a3/si.csv) |
| [A2](r5.0-a2/) | 60 × 60 mm 布线基线 | [六层铜图](r5.0-a2/R50-A2-layers.png) |
| [A1](r5.0-a1/) | 初始布局和 R4.3 引脚基线，尚未完成布线 | [A0 与 A1 布局对比](r5.0-a1/R50-A0-A1.png) |

A5 的重建脚本会读取相邻的 A1、A3、A4 目录，A3 重建还需要 A2。复跑请保留完整目录，并在干净副本中执行。制板和手焊只取所选版本的文件。

## 其他板型

| 版本 | 硬件资料 | 仿真 |
| --- | --- | --- |
| [R4.3](r4.3-98/) | [完整硬件包](r4.3-98/Fornaxxshriker-ACM8816-R4.3-98-EVT-Full.zip) · [Gerber](r4.3-98/Fornaxxshriker-ACM8816-R4.3-98-EVT-Gerber.zip) · [固件](r4.3-98/firmware.md) | [PDN](r4.3-98/pdn/) · [输出级](r4.3-98/simulation/) |
| [R4.2](r4.2-98/) | [完整硬件包](r4.2-98/Fornaxxshriker-ACM8816-R4.2-98-EVT-Full.zip) · [Gerber](r4.2-98/Fornaxxshriker-ACM8816-R4.2-98-EVT-Gerber.zip) · [固件](r4.2-98/firmware.md) | [输出级](r4.2-98/simulation/) |
| [R3.3 IDC20](r3.3-idc20/) | [制板与采购整包](r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20-Board-and-Purchase.zip) · [嘉立创工程](r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20/) · [BOM](r3.3-idc20/R3.3-IDC20-BOM.csv) | [输出级](r3.3-idc20/simulation/) |
