# R4.3 供电网络仿真

[下载独立 HTML 报告](R43-PDN.html) · [基准结果](nominal.csv) · [分位数](summary.csv) · [完整扫描与波形](results.zip)

首板保留 A。下一版可先试 G，C1、C17、C27 各 470 µF，合计 1410 µF。G 和 C 使用相同的单颗电容假设（45 mΩ、11 nH），仅增加 C1。与 C 相比，512 组配对扫描的 10 kHz 供电转移阻抗比中位数为 0.714，双音母线纹波比为 0.916，480 kHz 右侧自阻抗比为 1.049。相对于 A，G 的 10 kHz 转移阻抗仍高约 41%。这些量不能直接推断音频串扰或 THD。

| 方案 | 铝电解 | 1 A 压降 mV | 10 kHz 转移 mΩ | 480 kHz 右侧 mΩ |
|---|---|---:|---:|---:|
| A | 3×680 | 89.16 | 12.25 | 10.99 |
| B | 2×1000 | 88.95 | 14.12 | 9.84 |
| C | 2×470 | 95.36 | 24.46 | 8.57 |
| D | 2×220 聚合物 | 108.66 | 32.98 | 10.47 |
| E | 无 | 144.75 | 149.76 | 6.82 |
| F | 无，另加 RC | 138.84 | 139.75 | 6.91 |
| G | 3×470 | 91.74 | 17.31 | 9.42 |

单位 µF。模型按 Gerber G2 主覆铜与实际供电过孔估计几何阻抗。电感、偏压容量、ESR 和电源响应是扫描假设。未建模实际限流、芯片控制环路、热与保护动作。原板为直插焊盘，G 的贴片版需要改封装。详见报告。

## 复跑

在本目录使用独立 Python 环境，prepare.py 从上级目录复制三份输入并检查哈希。建议在本目录执行以下命令。

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python prepare.py
python plane.py
python run.py
python extra.py
python report.py
```

scan.csv 每种方案 id=0 为基准，1–512 为同组条件。burst 两列仅基准计算。Zr/Zx 单位 mΩ，Vpp 单位 mV，后缀为母线 Hz。peak 是 1–200 kHz 带内最大右端阻抗，可能出现在边界。source_test 为额外 105 次启动测试。AC、time、caps、burst 为各方案基准明细。sheet5/10 为网格单位方块数矩阵，端口依 ports.csv 顺序。run.py 的 ranges 为低、基准、高。改参数后需同步更新报告中的解释文字。
