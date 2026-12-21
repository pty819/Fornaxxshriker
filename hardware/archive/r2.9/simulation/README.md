# 双 HA-816 载板 R2.9 输出 LC 仿真

本版复用 [R2.7 的 SPICE 运行函数](../../r2.7/simulation/run.py) 和相邻的模型文件。复跑时请保留仓库目录结构。

按 [R2.9 PCB](../Fornaxxshriker-ACM8816-R2.9/pcb/Carrier%204L.epcb2) 的焊盘网络和 [主 BOM](../acm8816-carrier-r2.9-bom.csv)、[470 nF 装配 BOM](../acm8816-carrier-r2.9-bom-470nf.csv) 核对了两个声道的四条输出支路。每腿串联 10 µH，电感后接对地的主电容和独立的 10 Ω 串 100 nF 支路。8 Ω 负载跨接 SPK+ 和 SPK−。987 nF 装配每腿装 470 + 470 + 47 nF，470 nF 装配将 C31–C38 留空，两种装配都保留 RC 支路。

## 仿真结果

增益参考差模开关节点，表中均取标称元件。480 kHz 是本次沿用的对比频点。

| 指标 | 470 nF／腿 | 987 nF／腿 |
| --- | ---: | ---: |
| 8 Ω，1 kHz | −0.09 dB | −0.09 dB |
| 8 Ω，20 kHz | +0.22 dB | +0.93 dB |
| 8 Ω，480 kHz | −33.62 dB | −39.88 dB |
| 8 Ω，24 V 固定 55%／45% PWM 的差模纹波 | 220 mVpp | 106 mVpp |
| 8 Ω，约 10 W 正弦波峰值对应的固定 PWM 占空比，差模纹波 | 628 mVpp | 306 mVpp |
| 上一行对应的单腿电感峰值 | 2.02 A | 2.02 A |
| 8 Ω 串 150 µH，超声峰值 | +20.0 dB @ 71.6 kHz | +24.0 dB @ 51.7 kHz |
| 空载，超声峰值 | +22.7 dB @ 67.0 kHz | +28.8 dB @ 48.3 kHz |

8 Ω 纯阻时，987 nF 在 480 kHz 多衰减约 6.3 dB，20 kHz 多起峰约 0.71 dB。在本次 L ±20%、主电容组合 ±10% 的四个角点，8 Ω 下的 20 kHz 增益范围分别为 +0.10 至 +0.29 dB、+0.70 至 +1.16 dB。串联 150 µH 或 300 µH 只用于观察音圈感性负载如何削弱阻尼，实际喇叭的阻抗曲线仍需实测。

[频响图](results/lc-response.png) · [PWM 波形](results/lc-pwm.png) · [AC 数据](results/lc-ac.csv) · [PWM 数据](results/lc-pwm.csv)

## 模型与复跑

AC 计算了 40 组装配、负载和容差组合。瞬态计算了 4 组固定占空比工作点。所谓约 10 W 对应的是 8 Ω 正弦输出的目标峰值电压，用该时刻的固定占空比计算载波纹波。两种装配的 1 kHz、20 kHz 和 480 kHz 结果与独立的戴维南等效计算相差小于 0.002 dB。

电感采用厂商标称 DCR 27 mΩ。铜线 R 采用 R2.8 同走线路径的 P／N 腿估算值 16.7／17.9 mΩ，走线 L 采用每腿 30 nH，电容 ESR／ESL 也采用估算值。电路模型使用理想 24 V 开关节点和 10 ns 边沿。网表未包含 8816 内部反馈、开关器件和钳位二极管的非线性模型，也未提取整板电磁寄生。所得纹波和峰值是模型中装配对照结果，整机的 EMI、失真、实物谐振幅度和温升要上板验证。[Coilcraft 型号规格](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal60xx/xal6060-103/)

```sh
uv run --no-project --script hardware/archive/r2.9/simulation/run.py
```

[复跑脚本](run.py) · [470 nF ngspice 网表](results/r29-470nf-8ohm.cir) · [987 nF ngspice 网表](results/r29-987nf-8ohm.cir)
