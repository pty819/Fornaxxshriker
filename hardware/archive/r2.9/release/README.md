# R2.9 首板制板与采购

这套文件对应 Fornaxxshriker 双 HA-816 载板 R2.9，单板尺寸 **222 × 130 mm**。首板装配采用每腿 **987 nF**。

## 裸板下单

将 [Gerber ZIP](Fornaxxshriker-ACM8816-R2.9-Gerber.zip) 上传到板厂。板材选 FR-4，四层，名义板厚 1.6 mm，外层铜 1 oz、内层铜 0.5 oz。层序从上至下为顶层信号、L2 GND、L3 PVDD、底层信号。在下单预览确认 222 × 130 mm 板框、四层铜、阻焊和四角 Ø3.2 mm 非金属化安装孔。[嘉立创 Gerber 文件要求](https://jlcpcb.com/help/article/gerber-files-preparation)

Gerber 由嘉立创 EDA 专业版从 R2.9 工程导出，含板框、四层铜、双面阻焊与丝印、顶层锡膏与装配层、钻孔图和两份 Excellon 钻孔文件。完整 PTH 文件包含 363 个金属化孔，其中 292 个是过孔。四个 NPTH 安装孔单列。校对了 292 个过孔坐标，原生导出的独立过孔表与 PTH 表重复，上传 ZIP 采用完整 PTH 表。

## 采购和装配

- [987 nF 合并采购清单](Fornaxxshriker-ACM8816-R2.9-Purchase-987nF.csv) 每行合并相同料号，数量按一块载板计算。立创编号空白时，按制造商料号或连接器规格询价。清单有 105 件装配物料，另有 3 件标记为 `VERIFY`。
- `VERIFY` 包括两块 HA-816 21 针核心板和一个 F1。核心板先核对卖家提供的实物照片、焊盘和 24 V PVDD 版本。F1 使用指定的 3 A 慢熔料号，通电时检查启动浪涌。
- 焊接时使用 [987 nF 位号 BOM](../acm8816-carrier-r2.9-bom.csv) 和 [装配图](../../r2.8/acm8816-carrier-r2.8-assembly.png)。如选择对照方案，使用 [470 nF 位号 BOM](../acm8816-carrier-r2.9-bom-470nf.csv)，C31–C38 留空。两种装配均保留输出 RC 支路与钳位。
- `DNP` 位留空。露铜测试点和裸板上的安装孔已包含在制板数据里。连接器配套线端、机壳安装紧固件按实物采购。

[完整制板与采购包](Fornaxxshriker-ACM8816-R2.9-Board-and-Purchase.zip) 内有可直接上传的 Gerber ZIP、可编辑工程 ZIP、两份位号 BOM、合并采购清单和装配图。首板接线与上电见 [R3.3 载板说明](../../../reviews/r3.3-idc20/README.md)。
