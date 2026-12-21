# Fornaxxshriker 双 HA-816 载板 R2.7

R2.7 调整左侧接插件、接口芯片和测试点的位置，并重布控制及数字音频走线。电路连接、器件选型、装配方案和 222 × 112 mm 板框沿用 R2.6。J5、J6、J9 和 J11 的引脚定义不变。

[嘉立创工程](Fornaxxshriker-ACM8816-R2.7/Fornaxxshriker-ACM8816-R2.7.eprj3) · [左侧近照](acm8816-carrier-r2.7-left.png) · [装配预览](acm8816-carrier-r2.7-assembly.png) · [PCB 预览](acm8816-carrier-r2.7-pcb.png) · [原理图](acm8816-carrier-r2.7-schematic.svg) · [完整 BOM](acm8816-carrier-r2.7-bom.csv) · [470 nF 对照装配 BOM](../r2.6/acm8816-carrier-r2.6-bom-470nf.csv)

## 机械和走线结果

- 按 PCB 封装装配外框，J9 到 J5 与 J6 的间隔原为各 5.0 mm，本版分别为 9.0 mm、12.5 mm。实际插头和出线弯折仍以线束实物为准。U3、U4、U5、电源监控器件和测试点按功能拉开。
- 左侧 4–74.5 mm 区域内，同层异网走线同时满足“并行投影至少 3 mm、铜边间距小于 0.25 mm”的记录由 9 处降至 0。按显式铜线、焊盘和过孔的几何模型，左侧未检出小于 0.16 mm 的异网间距。细间距芯片引出区仍保留局部密度。
- BCLK 和 LRCK 仍全在顶层。BCLK 分支累计长度由 116.15 mm 降至 111.05 mm，LRCK 从 159.15 mm 降至 145.35 mm。SDIN 底层累计长度由 49.8 mm 变为 51.6 mm，因此仍需在两块核心板输入端实测边沿。
- 嘉立创原理图严格检查与 PCB DRC 均为 0 项。两层覆铜已重新生成，120 个器件、361 个引脚的网表记录一致。几何复核也未发现电容两焊盘间的异网穿线。此轮未做实板、信号完整性或机箱线束验证。

后续已完成 [R2.7 输出 LC 和 24 V 供电仿真](simulation/README.md)。
