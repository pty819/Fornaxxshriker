R4.0 双 ACM8816 原生功放板
================================

.. warning::

   **98 × 98 mm 四层工程仅供评审，暂缓制板、贴装与采购。** U1、U2 底部异形金属区目前只有机械轮廓。现有 DRC 无法验证尚未画出的焊盘。本版不提供 Gerber。使用 HA-816 模块时请转到 :doc:`carrier`。

本版直接搭载两颗 ACM8816，保留 24 V 主电源、12 V 和 3.3 V 两路降压。ESP32-P4M 由 USB 供电，经 J9 送入 I²S 和控制信号。每个声道驱动独立的 8 Ω BTL 负载，喇叭负端不可接地。

工程与装配
----------

* :download:`下载 98 mm 完整评审包 <../hardware/reviews/r4.0-98/Fornaxxshriker-ACM8816-R4.0-98-REVIEW.zip>`。解压后打开 ``review.html`` 查看 48 脚对照表。编辑工程请从子目录打开 ``.eprj3``。
* :download:`1∶1 装配图 <../hardware/reviews/r4.0-98/assembly.svg>` 与 :download:`J9 线束图 <../hardware/reviews/r4.0-98/ESP32-harness.html>`。打印时按实际大小输出并核对 50 mm 标尺。
* :download:`候选 BOM CSV <../hardware/reviews/r4.0-98/R4.0-98-BOM-review.csv>` 与 `GitHub 待核清单 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r4.0-98>`_。历史尺寸见 :doc:`carrier-notes`。

.. figure:: ../hardware/reviews/r4.0-98/preview.png
   :alt: 98 mm 版正面和底面走线，右图从焊接侧观察

   元件面朝上，J9 在左。上边 J1 从左到右为 GND、+24 V，J7 为 L−、L+。下边 J8 为 R+、R−。四个 Ø3.2 mm 安装孔的中心距为 92 × 92 mm。

原理图和 PCB 重开后通过嘉立创 DRC，129 个位号和 434 个引脚映射一致。当前器件包络最小间距 1.52 mm，同层异网显式走线铜边最小间距约 0.275 mm。该线距统计不含焊盘、过孔和铺铜。第 2 层为地，第 3 层有 24 V 电源铜面、控制线和部分 3.3 V 支路。三个 I²S 信号及 12 V 走外层。

制板前还缺什么
--------------

以 `ACM8816 Datasheet V0.1 <https://www.ftelectronic.com/en/Public/Upload/news/20250316/67d6b073eaddc.pdf>`_ 为依据。优先向原厂索取与实物修订一致的裸芯片 EVB 工程、BOM 和勘误。现有 HA-816 资料只说明模块外部接口。

.. list-table::
   :header-rows: 1
   :widths: 22 40 38

   * - 项目
     - 现有资料
     - 定版条件
   * - QFN48 底部金属区
     - 第 2、43 页给出外形和底视尺寸。带切角的大矩形没有明确网络标注。
     - 确认每块金属区的电位、焊盘、阻焊、钢网和散热孔设计。不能把所有裸露金属连成地。
   * - 6 颗稳压输出旁路电容
     - 第 15、22 页说明用途，未给有效容量和 ESR。C102/C202 接 DIG，C103/C203 接 AVDD，C104/C204 接 GVDD。
     - 分别确认所需有效容量、偏压和 ESR。第 15 页的 470 nF 是自举电容规格。
   * - RT100、RT200
     - 第 6、17 页分别给出 1.20 V 和 1.68 V 外部过温关断阈值。第 36 页选择的是预警阈值。
     - 确认 NTC 的 R25、B 值、检测方向、分压电源和实际阈值。
   * - 状态与控制
     - 第 2–3、22、29、37 页的 GPIO1/2 描述不一致。第 22 页标 MUTEZ，模块参考资料写高有效。
     - 确认裸芯片静音极性和寄存器映射。固件须明确配置并回读状态功能，验证故障联锁。

.. figure:: ../hardware/reviews/r4.0-98/detail.png
   :alt: U1 的扇出、自举和电源走线，中心裸露金属区待定

   左声道局部。自举电容分别跨接 BSTP 与 OUTP、BSTN 与 OUTN。中心区域待原厂确认后补铜。

完成封装后要重新铺铜、比对网表和 DRC，再检查钻孔、钢网与散热回路。首板需验证独立供电的上电与掉电、I²C 上拉和双地址、左右声道选择、静音及故障联锁。先用 8 Ω 假负载作差分测量，再验证真实扬声器、温升和电磁兼容性。

470 nF 输出级仿真
------------------

只计算本页的 98 mm 版本。每腿 10 µH、470 nF，另有 10 Ω 串 100 nF 的阻尼支路。以实际 PCB 走线估算串联电阻和电感，用 ngspice 对 8 Ω 纯电阻负载作差模扫描。结果仅覆盖无源输出网络。

.. figure:: ../hardware/simulation/r4.0-98/results/response.png
   :alt: 左右声道的音频与超声电压增益曲线

   20 kHz 相对 1 kHz 抬升约 0.32 dB。标称器件下，音频带内左右声道差约 0.006 dB，未计器件公差和真实阻抗。

.. list-table::
   :header-rows: 1

   * - 频响指标
     - 左声道
     - 右声道
   * - 1 kHz 增益
     - −0.052 dB
     - −0.046 dB
   * - 20 kHz 增益
     - +0.268 dB
     - +0.273 dB
   * - 41.5 kHz 附近峰值
     - +0.765 dB
     - +0.770 dB
   * - 相对 1 kHz 下降 3 dB
     - 79.95 kHz
     - 79.92 kHz
   * - 480 kHz 增益
     - −33.91 dB
     - −33.86 dB

用 24 V 理想桥、480 kHz BD PWM、相同调制幅度模拟 10 W 目标。1 kHz 时两声道基波分别为 9.88 W、9.89 W，20 kHz 时为 10.59 W、10.60 W。10 W 在此是输入参考值，未实现功率限制。四颗电感中最大峰值约 2.15 A，单颗阻尼电阻最高平均功耗约 36.53 mW。实际功率上限和耐脉冲能力仍要复核。

.. figure:: ../hardware/simulation/r4.0-98/results/field.png
   :alt: 1 kHz 时底面喇叭输出走线在板下 5 mm 的局部磁场贡献

   单独激励一个声道时，在底铜下方 5 mm 处，两路底层喇叭走线的局部贡献峰值分别约 40.7 和 40.5 µT RMS。未计电感磁芯、其余回流、外部线束、开关谐波与机壳，不能用来判定整机 EMI。

:download:`完整扫频 CSV <../hardware/simulation/r4.0-98/results/sweep.csv>` · :download:`瞬态统计 <../hardware/simulation/r4.0-98/results/pwm.csv>` · :download:`磁场统计 <../hardware/simulation/r4.0-98/results/field.csv>` · `模型参数、左右网表和重跑脚本 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/simulation/r4.0-98>`_

候选装配清单
------------

108 个拟装位置中含 6 颗稳压旁路和 2 颗热敏电阻待核。自举电容与 2512 耐脉冲电阻还需落实具体型号。D1、C8、R2、C53–C58、R63、R64、R67、R68 共 13 位默认空焊，另有 8 个测试点。下表仅列拟装位。

.. csv-table::
   :file: ../hardware/reviews/r4.0-98/R4.0-98-BOM-review.csv
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 19 7 27 15 12 20
