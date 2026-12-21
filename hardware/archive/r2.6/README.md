# Fornaxxshriker 双 HA-816 载板 R2.6

R2.6 仍用 K7812、K7803 提供 12 V 和 3.3 V。ESP32-P4M 由 USB 供电，两板共地。J9-1 保持空脚，J11 从 P4M 的 P3-5/6 取得接口侧的 3.3 V 和地。原有掉电高阻缓冲和双电源监控保留。板框由 250 × 112 mm 缩为 222 × 112 mm。

[嘉立创工程](Fornaxxshriker-ACM8816-R2.6/Fornaxxshriker-ACM8816-R2.6.eprj3) · [原理图 SVG](acm8816-carrier-r2.6-schematic.svg) · [PCB 预览](acm8816-carrier-r2.6-pcb.png) · [装配预览](acm8816-carrier-r2.6-assembly.png) · [完整 Demo BOM](acm8816-carrier-r2.6-bom.csv) · [470 nF 对照装配 BOM](acm8816-carrier-r2.6-bom-470nf.csv)

## 输出和 I²S

- 47 nF 电容移到电感输出旁边，主 MKP 电容集中布置。滤波后的主铜线加至 2.10 mm，在通向喇叭端子的平行段上 P/N 中心间距为 5 mm。开关节点保持短小。四个 SS58B 的地端各有两个就近过孔，两块 HA-816 的 Pin 16 各有四个就近地过孔，通过 L2 为钳位回路提供回流。
- 完整 Demo BOM 默认装 16 颗 MKP。单腿规格为 10 µH、2 × 470 nF + 47 nF、10 Ω 串 100 nF 阻尼及电感前的 SS58B 钳位。对照 BOM 只将 C31–C38 设为 DNP，每腿保留一颗 470 nF 主电容、RC 阻尼和钳位。两套 BOM 用同一块 PCB。
- R60/R61/R62 是 U3 输出侧的 BCLK/LRCK/SDIN 串联阻尼位，默认 22 Ω。BCLK 与 LRCK 全走顶层。SDIN 的底层段比 R2.5 显著缩短，首板仍需在两块模块接收端查看过冲、边沿和时序。三条信号的阻尼可按波形调整。

## I²C 与 3.3 V

- 保留 TCA9800。A 侧使用 P4M 已有的 1 kΩ 上拉，R63/R64 的 4.7 kΩ 上拉只作为没有上拉的主板的备选，默认 DNP。B 侧使用 TCA9800 的内部电流源，载板保持无外加上拉。
- 现有 R11/R12 及 R21/R22 允许单独断开任一模块的 SCL/SDA，TP6/TP7 用于功放侧总线测量。HA-816 到货后先确认两个模块自身没有将 SDA/SCL 上拉到 3.3 V。若模块自带上拉，先确认能否去除或重新选择适配方案，再接入 TCA9800。首测在 100 kHz 下确认两个地址 0x40 和 0x41 均能应答。
- K7803 输出端保留 22 µF。FB3 默认装 0 Ω，滤波位后有 10 µF 和两块核心板的局部去耦。只有实测表明有高频噪声时才比较磁珠方案。量测 K7803 轻载纹波和上电峰值时，注意 TCA9800 的推荐供电上限为 3.6 V。

[TI TCA9800 手册](https://www.ti.com/lit/ds/symlink/tca9800.pdf) · [易成模块手册](https://www.lcsc.com/datasheet/C46641459.pdf)

## 24 V 输入及首板验证

- 保留 3 A 慢熔 F1 和 Q1 PMOS 反接保护。D1 选 SMCJ28A，放在 Q1 后、TPS26633 输入侧。SMCJ28A 在规定脉冲电流下的钳位最高为 45.4 V，由后级电子保险丝限制进入 Buck 的电压。Q1 按反接保护使用。
- TPS26633 使用内部约 32.8 V 标称过压钳位（手册规定测试条件为 32–35 V），设 2 A 标称持续限流，MODE 置低使用自动重试，瞬时允许电流依器件模式。220 nF 的软启动电容按典型关系对应约 106 ms 的 24 V 空载斜坡，1,940 µF 标称储能电容的理想充电电流约 0.44 A，均为计算值，未计负载、器件公差或电源线阻抗。该限流设置按目前连续输出不超过 10 W 的目标选定。
- 电源型号和线缆尚未提供。首板在 TP1／TP8／TP2 分别检查外部输入、TVS 后和受保护 PVDD，实测冷启动电流、启动兼容性及 Buck 输入峰值。若更换电源或提高连续输出功率，重新核算 F1、电子保险丝和浪涌条件。模块实物、热焊盘钢网及机械间隙仍需按实际来料核对。

[TI TPS2663x 手册](https://www.ti.com/lit/ds/symlink/tps2663.pdf) · [Littelfuse SMCJ28A](https://www.digikey.com/en/products/detail/littelfuse-inc/SMCJ28A/762398) · [F1 规格](https://www.digikey.com/en/products/detail/littelfuse-inc/0454003-MR/552285)

## 工程检查

嘉立创原理图严格检查和 PCB DRC 均为 0 项。两层内层覆铜已重新生成，原理图与 PCB 的 120 个器件和 361 个引脚记录一致，按封装焊盘间区域检查无异网穿越。滤波后每声道正负两条支路的走线总长约为 112 mm 和 114 mm，包含电容分支。SDIN 的底层累计走线约为 50 mm，R2.5 约为 115 mm。本次没有运行仿真或首板实测。
