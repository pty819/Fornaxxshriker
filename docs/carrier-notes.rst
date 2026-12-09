载板设计历程与经验
==================

从参考板到 R2.7
---------------

.. list-table::
   :header-rows: 1
   :widths: 16 84

   * - 版本
     - 设计变化
   * - R0
     - 从供货方 Demo 网表确定 HA-816 的 21 针映射和 BTL 输出结构，明确 24 V、12 V 和 3.3 V 的供电边界。
   * - R1、R2
     - 形成第一版四层载板，再换成国产电源模块，核对不同 LDO 封装的电源、地和散热片连接。
   * - R2.1–R2.3
     - 分轮修正输出和小信号走线，校对元件体积及装配层。源文件复查找到了电容下面的异网走线和个别功率过孔瓶颈。
   * - R2.4
     - 从简化 LC 恢复双声道 Demo 的滤波、阻尼和钳位。输出用 16 颗 MKP，24 V 路径增加 MOSFET 防反接和并联过孔。
   * - R2.5
     - ESP32 独立使用 USB 供电，功放载板改用 12 V、3.3 V 两颗 Buck。信号线增加硬件掉电高阻保护。
   * - R2.6
     - 压缩 BTL 输出区，增加钳位回流过孔、U3 源端阻尼、24 V 电子保险丝和 I²C 测量点。板宽从 250 mm 收到 222 mm。
   * - R2.7
     - 拉开左侧排针、接口芯片和测试点，重布控制和数字音频线路。板框和网表沿用 R2.6。

版本工程和各轮笔记见 `硬件目录 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware>`_。

电源和掉电保护
--------------

* USB 独立供电解决了 ESP32 的 5 V 来源，但两个电源域可以任一侧先断电。R2.7 让双电源缓冲器负责 I²S 和控制脚，TCA9800 负责双向 I²C。两侧 3.3 V 监控都有效后才允许接口通信。接口关断时，功放侧本地下拉让 PDN_N 回到关断状态。
* 24 V 的电源铭牌额定 5 A，eFuse 的 2 A 是目前低连续功率用途的限流设定，F1 是 3 A 慢熔。TVS 放在耐压较高的 eFuse 输入侧，eFuse 的固定过压钳位负责保护后级 Buck。实际电源和线束的浪涌仍需测量。
* K7803 输出端保留模块要求的电容，后级和核心板就近去耦。FB3 默认装 0 Ω。磁珠可用于需要衰减的高频尖峰，400 kHz 纹波要按实际频率下的阻抗判断。换件后复查滤波网络的谐振和负载阶跃。

参考 `TPS2663x 手册 <https://www.ti.com/lit/ds/symlink/tps2663.pdf>`_ 和 `磁珠滤波应用说明 <https://www.analog.com/en/resources/app-notes/an-1368.html>`_。

PCB 布线经验
------------

* 输出区先缩短 SW 到电感和钳位的回路，给钳位地安排就近过孔。滤波后再加宽铜线，让 BTL 正负线靠近。普通接地示波器的地夹保持在板地。
* 判断电容下方穿线，要看具体网络和铜层。R2.7 用封装几何复核了两焊盘之间的走线，并把低速和电源支路从拥挤区域分开。单看截图里的红蓝投影无法判断是否短路。
* I²S 的串联电阻靠近实际驱动器 U3 放置，初值 22 Ω。BCLK 和 LRCK 全走顶层并参考 L2 GND。SDIN 仍有约 52 mm 在底层，首板应验证接收端边沿。左侧同层异网走线中，平行投影至少 3 mm 且铜边间距小于 0.25 mm 的记录由 9 处降到 0 处。
* 原生 DRC 可检查规则、覆铜和连通性。装配公差、线束弯折、过孔瞬态回流和高频串扰仍需要机械检查或实测。

仿真和选件
----------

在 Apple Silicon Mac 上用 ngspice 47 跑了 144 组频响扫描、2 组 PWM 瞬态和 8 组电源瞬态。按 8 Ω 纯阻和每腿 10 µH，470 nF 和 987 nF 的 20 kHz 增益分别约 +0.22 dB 和 +0.93 dB。987 nF 的 480 kHz 差模衰减约多 6.3 dB，空载超声谐振也更明显。实际喇叭阻抗会改变结果。

24 V 行为模型下，冷启动输入峰值约 0.60 A，两声道合计 10 W、20 W 的阶跃分别约需 0.59 A 和 1.06 A，均低于 2 A 标称限流。模型没有运行 TI 的加密 PSpice 库，结果不用于验收 eFuse 自动重试、浪涌钳位、结温或整机 EMI。

.. figure:: ../hardware/simulation/r2.7/results/lc-response.png
   :alt: 470 nF 和 987 nF 在 8 Ω 及空载时的差模频响和相位
   :width: 100%

   AC 扫描可比较两种装配在 8 Ω 和空载下的超声谐振。

* :download:`AC 扫描 CSV <../hardware/simulation/r2.7/results/lc-ac.csv>`
* :download:`PWM 瞬态图 <../hardware/simulation/r2.7/results/lc-pwm.png>`
* :download:`电源瞬态图 <../hardware/simulation/r2.7/results/power-transient.png>`
* :download:`电源场景 CSV <../hardware/simulation/r2.7/results/power-summary.csv>`
* `Python 批量脚本、SPICE 网表和假设 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/simulation/r2.7>`_
