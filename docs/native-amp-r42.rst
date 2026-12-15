R4.2 双 ACM8816 原生功放板
================================

.. warning::

   本页只适用于 **R4.2**。J9 第 17、18 芯为右声道控制输出。使用启动反馈的新版请转到 :doc:`native-amp`，禁止混刷固件。旧版硬件 ZIP 中若有更早的说明，启动时序以本页和仓库内的 firmware.md 为准。

.. important::

   **EVT 首板验证版。** 98 × 98 mm 四层 PCB，24 V 输入，每声道接独立 8 Ω BTL 负载。尚未完成板厂 DFM、贴装、实板上电与 EMC 验证。请先做少量样板。HA-816 模块请用 :doc:`carrier`，旧版静音逻辑与本版不兼容。

工程与制板下载
--------------

* **裸板打样** 只上传 :download:`R4.2 Gerber ZIP <../hardware/reviews/r4.2-98/Fornaxxshriker-ACM8816-R4.2-98-EVT-Gerber.zip>`。建议 FR-4、1.6 mm、外铜 1 oz、内铜 0.5 oz、普通通孔盖油、沉金。层序为 GTL、G1 地、G2 主电源及少量控制线、GBL。
* **贴装** 使用 :download:`BOM <../hardware/reviews/r4.2-98/R4.2-BOM.csv>`、:download:`CPL 坐标 <../hardware/reviews/r4.2-98/R4.2-CPL.csv>`、:download:`逐位号装配状态 <../hardware/reviews/r4.2-98/R4.2-references.csv>` 和 :download:`专用钢网 <../hardware/reviews/r4.2-98/Fornaxxshriker-ACM8816-R4.2-98-EVT-Stencil.zip>`。已剔除空焊位与测试点，保留 341 个锡膏图元。贴片厂须按料带核实方向和旋转角。
* **设计资料** 包括 :download:`完整硬件包 <../hardware/reviews/r4.2-98/Fornaxxshriker-ACM8816-R4.2-98-EVT-Full.zip>`、:download:`嘉立创工程 <../hardware/reviews/r4.2-98/Fornaxxshriker-ACM8816-R4.2-98-EVT-Project.zip>`、:download:`1∶1 装配图 <../hardware/reviews/r4.2-98/assembly.svg>` 和 :download:`J9 接线图 <../hardware/reviews/r4.2-98/ESP32-harness.html>`。解压完整包后打开 ``review.html`` 可查看每个芯片引脚的网络。历史版见 :doc:`carrier-notes`。

.. figure:: ../hardware/reviews/r4.2-98/preview.png
   :alt: R4.2 功放板顶层和底层走线

   元件面朝上，J9 在左。上边 J1 从左到右为 GND、+24 V，J7 为 L−、L+。下边 J8 为 R+、R−。安装孔中心距 92 × 92 mm。

封装与布线
----------

依据 ACM8816 V1.1 和裸芯片 Demo，独立 0 号焊盘接模拟地，另外三组金属区分别接 OUTP、PGND 和 OUTN。模拟与功率回流分别就近接入同一连续地层。未装外部 NTC，12 脚就近接模拟地。每片芯片 1、13、15 脚的稳压旁路分别使用 1、1、10 µF。**C100、C101、C200、C201 的自举电容用 4.7 µF，C13、C14、C23、C24 的滤波电容用 470 nF。**

.. figure:: ../hardware/reviews/r4.2-98/QFN48.png
   :alt: 芯片底部焊盘分区和六窗钢网

   0 号热焊盘每片开六个 1.20 × 1.08 mm 窗口，覆盖约 69.4%。地过孔位于锡膏窗口外。首件建议用 X 光检查。

.. figure:: ../hardware/reviews/r4.2-98/detail.png
   :alt: 左声道自举和功率级局部走线

   自举回路改为顶层直连，U8 至 C48 的供电路径不再换层。

.. figure:: ../hardware/reviews/r4.2-98/return.png
   :alt: 左侧时钟信号与内层走线的投影核查

   底层 I²S 与第三层控制线的直接投影交叉已消除。仍需实测两片芯片接收端的时钟、数据、过冲与串扰。

嘉立创重开后原理图、PCB 的 DRC 均为零。119 个位号、416 个逻辑引脚映射一致，Gerber 四层铜与钻孔的独立连通性检查未见开路、短路。元件包络最小间距为 1.52 mm，同层异网显式走线铜边最小间距为 0.265 mm，不含焊盘、过孔和铺铜。

固件与首板验收
--------------

默认 USB 固件不控制功放。按 :doc:`build` 准备 ESP-IDF 5.5.5，另从原厂取得左右配置表，使用独立构建目录。原厂工程和寄存器表均未公开。

.. code-block:: sh

   idf.py -B build/r42 -D SDKCONFIG="$PWD/build/r42/sdkconfig" \
     -D ACM8816_R42_LEFT="/path/to/ACM8816_80-L_db.c" \
     -D ACM8816_R42_RIGHT="/path/to/ACM8816_82-R_db.c" build

* J9 第 12、17 芯 MUTE **高有效**，第 13、18 芯 PDN_N 低有效。左右地址为 0x40、0x41。芯片 6 脚 WARN、7 脚 FAULT 均低有效。两颗 CN809S 监控两路 3.3 V，复位释放至少 140 ms，之后 U8 才使能电平转换和 I²C 开关；固件会轮询两片应答后再初始化。专用固件配置并回读 GPIO 角色和音频格式。通信或硬件故障锁定关断，检查原因后再复位。详见 `构建和接线说明 <https://github.com/pty819/Fornaxxshriker/blob/main/hardware/reviews/r4.2-98/firmware.md>`_。
* 首板先检查焊接和短路。保持关断、静音，在限流条件下确认供电，确保 24 V 已稳定后再启动专用固件。AVCC 与 PVDD 共用 24 V，区别于原厂 Demo 的独立 12 V。实测启动浪涌、17 脚纹波、温升及掉电反灌。
* 核实双地址、左右声道与故障响应，再从低电平和 8 Ω 假负载开始差分测量。喇叭两端必须浮地。测试动态切换、失真和持续输出后再验证实际扬声器与 EMI。

470 nF 输出级仿真
------------------

只计算本页的 98 mm 版本。每腿 10 µH、470 nF，另有 10 Ω 串 100 nF 的阻尼支路。以实际 PCB 走线估算串联电阻和电感，用 ngspice 对 8 Ω 纯电阻负载作差模扫描。结果仅覆盖无源输出网络。

.. figure:: ../hardware/reviews/r4.2-98/simulation/results/response.png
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

.. figure:: ../hardware/reviews/r4.2-98/simulation/results/field.png
   :alt: 1 kHz 时底面喇叭输出走线在板下 5 mm 的局部磁场贡献

   单独激励一个声道时，在底铜下方 5 mm 处，两路底层喇叭走线的局部贡献峰值分别约 40.7 和 40.5 µT RMS。未计电感磁芯、其余回流、外部线束、开关谐波与机壳，不能用来判定整机 EMI。

:download:`完整扫频 CSV <../hardware/reviews/r4.2-98/simulation/results/sweep.csv>` · :download:`瞬态统计 <../hardware/reviews/r4.2-98/simulation/results/pwm.csv>` · :download:`磁场统计 <../hardware/reviews/r4.2-98/simulation/results/field.csv>` · `模型参数、左右网表和重跑脚本 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r4.2-98/simulation>`_

单板装配清单
------------

99 个拟装位包括 78 个贴片位、20 个插件位和 J10 机壳连接点。另有 13 个默认空焊位和 7 个测试点。R17、R18、R27、R28 为耐脉冲电阻，采购前复核脉冲曲线和散热。

.. csv-table::
   :file: ../hardware/reviews/r4.2-98/R4.2-BOM.csv
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 19 7 27 15 12 20
