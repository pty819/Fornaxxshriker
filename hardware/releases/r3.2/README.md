# R3.2 制板与采购

R3.2 以 R3.1 的 PCB 为基线，按 R3.2 采购评审表发布。C3、C5 默认装信昌 2220 的 22 µF、50 V X7R，C53–C58 为默认空焊的备选位。每腿 987 nF 主装配和 470 nF 对照装配分别需要 115、107 件物料。

- [制板 Gerber ZIP](Fornaxxshriker-ACM8816-R3.2-Gerber.zip)。FR-4 四层，222 × 130 mm，1.6 mm，外层铜 1 oz，内层铜 0.5 oz。依次为 GTL、G1 地、G2 PVDD、GBL。
- [可编辑嘉立创工程](Fornaxxshriker-ACM8816-R3.2-Project.zip)。解压后打开工程文件。
- [逐位号 BOM](../../acm8816-carrier-r3.2-bom.csv) · [987 nF 采购](Fornaxxshriker-ACM8816-R3.2-Purchase-987nF.csv) · [470 nF 采购](Fornaxxshriker-ACM8816-R3.2-Purchase-470nF.csv) · [候选物料表](Fornaxxshriker-ACM8816-R3.2-AVL.csv)。

R70 正式料号为厚声 TC0525B8060T5G（C2989389），806 Ω、±0.1%、125 mW。厂商 0805 本体标称 2.00 × 1.25 mm，最大尺寸 2.15 × 1.40 mm，适配原 R70 焊盘和装配包络。厚声 C17834 是同阻值的 ±1% 备选。R69 用 C17609，C61 用 C57112，其余候选按 BOM 注释核验后使用。[厚声规格](https://www.lcsc.com/product-detail/C2989389.html)

F1 首选萨特 S6125-M2-5.0A（C553957），5 A、2410、典型熔化 I²t 为 27.5 A²s。厂商规格给出 50 A @ 125 VDC 的直流分断额定。沿用现有 FUSE_2410 焊盘，首板核对电源限流和冷启动浪涌。[萨特原厂规格](https://www.sartfuse.com/page12?product_category=40&product_id=4)

PS1 使用金升阳 K7812-1000R3（12 V／1 A），PS2 使用 K7803-1000R3（3.3 V／1 A），均为直脚 SIP-3，脚距 2.54 mm、推荐孔径 Ø1.0 mm，正输出脚位为 VIN、GND、VOUT。厂商在 20%–100% 负载下给出 20 mVpp 典型纹波、75 mVpp 最大值，轻载指标另列。首板测实际启动电流和轻载纹波；C3/C5 和 C6/C7 现有装配保留。[金升阳规格书](https://www.mornsun-power.com/public/uploads/pdf/K78xx-1000R3%28L%29.pdf)

逐项核对了 136 个器件的位置、角度、层别及足迹，均与 R3.1 一致。网表的 383 个引脚映射一致，铜线、过孔、焊盘和覆铜形状与 R3.1 相同。沿用 R3.1 的装配包络结果，最小净距为 1.05 mm，C3 与 PS2 为 1.25 mm，C5 与 PS1 为 1.35 mm。嘉立创严格原理图检查和 PCB DRC 均为 0 项。

Gerber 核对了四层铜、闭合板框、445 个金属化孔及四角 4 个非金属化孔，PTH 表包含 374 个过孔。下单前按实际采购数量核对库存、起订量和器件版本。
