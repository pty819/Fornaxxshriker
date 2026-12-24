# 双 ACM8816 功放板 · R5.2

**工程版，首板未通电。** 60 × 56 mm，六层，24 V 直流输入，双声道 BTL。沿用 [R5.1](../r5.1/) 的原理图连接、BOM、连接器和四颗汇磁 EPC0650-100M-TK。背面 [7 个位号](R52-moves.csv) 调整，走线由 743 段减至 677 段，过孔 222 → 212。请配套使用 R5.2 铜层、钢网和坐标。

**[供电与局部电磁仿真](sim/)** 覆盖四组 PVDD 加宽、LRCK 与 SDIN 共用回流孔、控制线耦合和两路 3.3 V 供电平面。标称模型的 5 MHz 等效阻抗下降约 4.15%，384 kHz 基本不变。布线与模型通过复核，尚待板厂 CAM 和实物验证。

## 文件怎么选

| 任务 | 对应文件 |
| --- | --- |
| 看电路 | [原理图 PDF](schematic/R52.pdf) · [KiCad 原理图](schematic/R52.kicad_sch) · [逐引脚对照](schematic/pins.csv) |
| 打开工程 | [两套 KiCad 工程及检查记录](R52-KiCad.zip) · [PCB](R52.kicad_pcb) · [项目规则](R52.kicad_pro) |
| 采购、装配 | [单板 BOM](R52-BOM.csv) · [逐位状态](R52-parts.csv) · [双面位号图](R52-assembly.png) · [1∶1 校样](R52-proof.pdf) |
| 打裸板 | 只上传 [Gerber 和钻孔 ZIP](R52-PCB.zip) |
| 手工装配 | [正面钢网](R52-Hand-Stencil.zip)，45 件 220 窗。冷却后背面手焊 41 件，再焊 C17、C1、C27 和 5 件插件 |
| 双面回流 | [双面钢网](R52-SMT-Stencils.zip)，正面 232 窗、背面 146 窗。含铝电解，先核对耐回流条件 |
| 坐标复核 | [焊盘](R52-pads.csv) · [中心和 1 脚](R52-SMD-anchors.csv)，正视图左上原点，向下为正。料带零度未定义，不能直接作贴片机程序 |
| 上电前 | [J9 针序](../r4.3-98/R4.3-J9.csv) · [控制与握手](../r4.3-98/firmware.md) · [首板测试表](bench.csv) |

![R5.2 双面位号图](R52-assembly.png)

## 首件装配与上电

- **U6、U7 指定如韵 CONSONANCE CN809S，SOT-23，C246435。** 引脚 1 为 GND、2 为低有效 RESET、3 为 VCC。核对 [如韵资料](https://consonance-elec.com/44.html) 和 [对应订货号](https://www.lcsc.com/zh-CN/product-detail/C246435.html)。[HXY 同名器件](https://hxymos.com/web/userfiles/productfile/Adatasheet/Other/SOT_23_CN809S.pdf) 第 3 页表格把 2、3 脚列为 VIN、RESET，不能按同名直接替换。Q1、F1 及 PS2 替代料也要按实物核对。F1 按 BOM 的 M2 校核直流分断和启动浪涌，未放行 H2 替代。
- 装配校样按实际大小打印，量 50 mm 标尺后核对电解底座和端子。电解 470 µF / 50 V，直径 10 mm、高 12.5 mm，1 脚为正。D2 及四颗 SS58B 的 1 脚为阴极。
- 正面朝上、J9 在左。右侧自上而下是 J7（上 L−、下 L+）、J1（上 GND、下 +24 V）、J8（上 R−、下 R+）。两个声道都要独立浮接负载，任何喇叭端都不能接地或接示波器地夹。断电后接线，只用隔离的 24 V 直流电源。
- J9 方焊盘为 1 脚，9 脚取 ESP 侧 3.3 V，不并到 AMP_3V3。17、18 脚由功放板驱动，GPIO12、13 必须配置成输入。禁止用 R4.2 的输出配置。R63、R64、R67、R68 默认不装。核心板及线束若无上拉，先在 R63、R64 各装 4.7 kΩ 至 ESP_IO_3V3，100 kHz 起步，实测两侧上升沿。
- 不接喇叭，先断电检查短路与极性，再限流上电。保持关断和静音，核对 TP1、TP2、TP8 和 TP4。按握手时序启动，确认 GPIO12 高、GPIO13 低后继续检查 0x40、0x41 的 DIE_ID 和各稳压输出。异常限流、发热或电压不对时立即断电。先用独立 8 Ω 功率假负载和差分测量，按 [测试表](bench.csv) 记录数据。

## 检查范围

1. 以 R4.3 嘉立创原理图、ACM8816 V1.1 的引脚定义、地址表和电源要求、R5 选型为依据，在 [design.py](schematic/design.py) 独立声明引脚、电气类型和连接。生成器不读 PCB 和焊盘表。该设计沿用 R4.3 拓扑，不能消除共同继承的设计错误。未公开的厂商附件没有随包分发。
2. [ERC](schematic/erc.txt) 以 KiCad 10.0.8 的默认项目规则运行，0 错误、0 警告。使用板级接口方向，J1 和 J9 的外部电源入口视为供电源，Q1 源极代表保护后供电。U3、U4 按固定 DIR 定向。每组并联桥臂输出以一个驱动和其余同节点触点表示。U5 的模拟通道为无源连接端。ERC 不模拟开关、上电时序、电压、热或失真。
3. [check.py](schematic/check.py) 对比 KiCad 导出的 XML、R5.2 与 A5 板文件的全部编号焊盘、R4.3 压缩包内的原理图导线与符号。剔除旧电感 8 个未使用端子，保留 115 个电气位号、400 个逻辑引脚，含 15 个独立空脚。416 个编号铜焊盘中的同号焊盘逐一核对，H1–H3 为纯机械孔。另核对 94 件实装位号、13 个 DNP、7 个测试点及 J10。详见 [结果](schematic/comparison.txt)。故障注入在临时副本进行。
4. [保存态 DRC](check-saved.txt) · [重铺铜 DRC](DRC.txt) · [Gerber、钻孔、钢网和物理连通性](audit.txt) · [文件哈希](SHA256SUMS.txt)。两次 DRC 均为 0 违规、0 未连。对导出六层铜和金属化孔重建后未发现开短路。未取得板厂 CAM 确认，未测启动、温升、纹波、EMI、THD+N。AVCC 与 PVDD 同用 24 V，须实测稳压损耗。
5. I²S 保留 R60–R62 各 22 Ω 和 L2/L5 地参考。新增地孔位于 (21.80, 10.80) mm。BCLK 和 SDIN 仍各有一处最近地孔距离超过 2 mm，实测时关注边沿和振铃。双面坐标按旋转后的焊盘中心复核。

## 复核或修改

使用 KiCad 10。打开根目录 R52.kicad_pro 查看 PCB，打开 schematic/R52.kicad_pro 查看电气原理图。两套工程独立维护。原理图使用项目符号库及 BoardFootprint 字段追溯板内封装，未关联可替换的外部封装库。不要直接执行“从原理图更新 PCB”。逐引脚比对使用脚本，并非 KiCad 原生双向同步。

在完整仓库的本目录执行下列命令。需要 Python 3、KiCad CLI 10.0.8、GEOS C、Matplotlib、Noto Sans CJK。复跑会覆盖输出，请在干净副本操作。

- 核对发布文件用 `sha256sum -c SHA256SUMS.txt`。解压工程包后可在 schematic 目录运行 `kicad-cli sch erc --severity-all --exit-code-violations -o local-erc.txt R52.kicad_sch`。
- 在仓库执行 `sh schematic/run.sh` 检查磁盘原理图，并生成 PDF、逐脚表和故障注入结果。依赖相邻 R4.3 和 A5。原理图设计源为 schematic/design.py，改源后在 schematic 内运行 `python3 design.py` 会重建并覆盖图纸与符号库。
- 在干净副本执行 `sh run.sh`，从本目录 PCB 导出和核对制板资料，还依赖 A1、A3、A5 和 R4.3。该命令会校验冻结的装配数据，修改器件后需同步重导坐标。导出日期和软件版本会改变哈希。
- 单独执行 `sh sim/run.sh` 复跑仿真，依赖 R5.1，详见[模型说明](sim/README.md)。工程 ZIP 提供离线结果，脚本及跨版本输入在仓库中。
