# Fornaxxshriker 双 ACM8816 载板 R1

- [嘉立创原理图与四层 PCB 工程](Fornaxxshriker-ACM8816-R1/Fornaxxshriker-ACM8816-R1.eprj3)
- [BOM 与装配选项](acm8816-carrier-r1-bom.csv)
- [PCB 布线预览](acm8816-carrier-r1-pcb.png)
- [R0 引脚和参考资料](acm8816-carrier-r0.md)

板框 150 × 112 mm，左右各接 8 Ω BTL 扬声器，额定 24 V／5 A 输入，连续输出按每声道不超过 10 W。喇叭的两根线均回本声道端子。USB 高速接线仍直接到独立 DNESP32P4M，载板 J9 接 5 V、双地、I²S 和 I²C，J5、J6 分别引出两块模块的控制和诊断信号。

## 元件选择与板级验证

| 功能 | R1 选择 |
| --- | --- |
| 12 V 偏置 | TRACO TSR 2-24120，SIP-3，2 A |
| 5 V 系统 | TRACO TSR 2-2450，SIP-3，2 A |
| 3.3 V 数字电源 | Diodes AP7361C-33E-13，SOT-223，输入和输出各 10 µF。按实际负载核算热耗散 |
| 电源入口 | 3 A 延时保险丝试装、60 V 肖特基串联反接保护、220 µF 输入电解。TVS 留位，电源输入浪涌实测后确定 |
| 输出滤波 | 每声道两只 Coilcraft XAL6060-103MEC 10 µH 和两只 KEMET 470 nF／100 V X7R。阻尼和钳位默认不装 |
| I²C | 左右分支各有 0 Ω 连接位和上拉位。先逐块确认 7 位地址，确认两个地址可区分后直连，只装一组上拉作为起点 |

TRACO 两款模块的输入上限为 36 V。原型使用受控的 24 V 电源，开关电源、线束与插拔条件下的峰值需实测。3 A 保险丝的选型需核对三颗功率储能电容加 Buck 输入电容的上电浪涌。24 V／5 A 是外部电源额定值。

输出 LC 取 ACM8816 手册测试条件里的 10 µH／0.47 µF 作为首轮上电和频响测试的起点。陶瓷电容的有效容量随电压变化，最终用功放实际调制模式、8 Ω 假负载、目标喇叭与线缆核对频响和开关残留。模块供货版本的 24 V PVDD、12 V 偏置电流、上电时序、机械定位和 21 针焊盘仍需与实物核对。参考焊盘来自附件的 PADS ASC。

## PCB 层叠

L1 放元件并连接输出功率段，L2 为连续 GND，L3 分配 PVDD 和部分低压供电走线，L4 辅助布线。两路扬声器滤波在模块的输出侧。板框、安装孔和连接器方向需要与机箱确认，最终叠层和铜厚以制板厂的叠层单为准。

嘉立创已重建两层覆铜并同步原理图与 PCB。原理图规则检查和 PCB DRC 均为 0 项，导出的两份网表有 175 个引脚连接完全一致。这是基于参考模块封装的可编辑样机工程。制板前需用实物复核模块针脚和机械，并审查电源瞬态与布线电流设计。首板上电后，用假负载测温升和 BTL 输出。BOM 的 FIT 表示设计拟装，VERIFY 表示需验证后确定，OPTION 是装配选项，DNP 默认不装，MECH 表示 PCB 加工孔。

## 数据手册

- [TRACO TSR 2 降压模块](https://www.tracopower.com/sites/default/files/products/datasheets/tsr2_datasheet.pdf)
- [Diodes AP7361C LDO](https://www.diodes.com/datasheet/download/AP7361C.pdf)
- [ACM8816 电气测试条件](https://www.ftelectronic.com/en/Public/Upload/news/20250316/67d6b073eaddc.pdf#page=5)
- [Coilcraft XAL6060-103MEC](https://www.coilcraft.com/en-us/products/power/high-voltage-inductors/xal/xal60xx/xal6060-103/)
- [KEMET C1210C474K1RACTU](https://www.digikey.com/en/products/detail/kemet/C1210C474K1RACTU/2216906)

## 采购核对

没有核实这套 BOM 的全部料号都能从淘宝买到。下面是可核对的商品页和采购备选，库存以结算页为准。嘉立创工程中的原设计料号保留。

| 位号 | 原设计料及采购渠道 | 备选及审核点 |
| --- | --- | --- |
| PS1、PS2 | [TSR 2-24120](https://www.digikey.cn/zh/products/detail/traco-power/TSR-2-24120/9383646) 和 [TSR 2-2450](https://www.digikey.cn/zh/products/detail/traco-power/TSR-2-2450/9383726) 在 DigiKey 中国站有单件报价 | 易成 [K7812-2000R3，C46641461](https://www.lcsc.com/product-detail/C46641461.html) 和 [K7805-2000R3，C46641460](https://www.lcsc.com/product-detail/C46641460.html) 为国产候选。替换前逐个核对所购厂牌的实际引脚、孔径、外廓和推荐输入输出电容 |
| PS3 | [AP7361C-33E-13，C500795](https://www.lcsc.com/zh-CN/product-detail/Diodes-Incorporated-AP7361C-33E-13_C500795.html) | 同厂旧款 [AP7361-33E-13，C150719](https://www.lcsc.com/product-detail/C150719.html) 可作样机备选。核对普通 SOT-223 的 1=IN、2=GND、3=OUT，排除 SOT-223R 的 ER 后缀 |
| Q1 | [B560C-13-F，C85100](https://www.lcsc.com/product-detail/Schottky-Diodes_DIODES-B560C-13-F_C85100.html) | [MDD SS56C，C24138](https://item.szlcsc.com/24878.html)，60 V／5 A、SMC（DO-214AB）。按板图让阴极色环朝 2 脚 |
| L11、L12、L21、L22 | [XAL6060-103MEC，C5329540](https://item.szlcsc.com/6087551.html) | 换品牌要重新核对焊盘间距、饱和电流和直流电阻 |
| C13、C14、C23、C24 | [KEMET C1210C474K1RACTU](https://www.digikey.com/en/products/detail/kemet/C1210C474K1RACTU/2216906) | [Venkel C1210X7R101-474KNE，C3844799](https://item.szlcsc.com/4413282.html) 可作为同规格备选，替换后复测频响 |

HA-816 仍以给出 21 针模块资料的卖家为准。淘宝上其他标 ACM8816 的整块双声道功放板，接口和模块外形须另行核对。D1 和输出钳位、阻尼位均标 DNP，首版不采购。
