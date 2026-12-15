R4.3 双 ACM8816 原生功放板
================================

.. warning::

   **先核对板上版本。** J9 第 17、18 芯由功放板输出，ESP 的 GPIO12、13 必须是输入。R4.2 固件会驱动这两脚，存在输出冲突。更换固件时先断开 J9。原来两路独立控制的板子请使用 :doc:`native-amp-r42`。

.. important::

   **EVT 首板验证版。** 98 × 98 mm 四层 PCB，24 V 输入，每声道接独立 8 Ω BTL 负载。尚未完成板厂 DFM、贴装、实板上电与 EMC 验证。请先做少量样板。HA-816 模块请用 :doc:`carrier`，旧版静音逻辑与本版不兼容。

工程与制板下载
--------------

* **裸板打样** 只上传 :download:`R4.3 Gerber ZIP <../hardware/reviews/r4.3-98/Fornaxxshriker-ACM8816-R4.3-98-EVT-Gerber.zip>`。建议 FR-4、1.6 mm、外铜 1 oz、内铜 0.5 oz、普通通孔盖油、沉金。层序为 GTL、G1 地、G2 主电源及少量控制线、GBL。
* **贴装** 使用 :download:`BOM <../hardware/reviews/r4.3-98/R4.3-BOM.csv>`、:download:`CPL 坐标 <../hardware/reviews/r4.3-98/R4.3-CPL.csv>`、:download:`逐位号装配状态 <../hardware/reviews/r4.3-98/R4.3-references.csv>` 和 :download:`专用钢网 <../hardware/reviews/r4.3-98/Fornaxxshriker-ACM8816-R4.3-98-EVT-Stencil.zip>`。已剔除空焊位与测试点，保留 333 个锡膏图元。贴片厂须按料带核实方向和旋转角。
* **设计资料** 包括 :download:`完整硬件包 <../hardware/reviews/r4.3-98/Fornaxxshriker-ACM8816-R4.3-98-EVT-Full.zip>`、:download:`嘉立创工程 <../hardware/reviews/r4.3-98/Fornaxxshriker-ACM8816-R4.3-98-EVT-Project.zip>`、:download:`1∶1 装配图 <../hardware/reviews/r4.3-98/assembly.svg>` 和 :download:`J9 接线图 <../hardware/reviews/r4.3-98/ESP32-harness.html>`。解压完整包后打开 ``review.html`` 可查看每个芯片引脚的网络。历史版见 :doc:`carrier-notes`。

.. figure:: ../hardware/reviews/r4.3-98/R4.3-preview.png
   :alt: R4.3 功放板顶层和底层走线

   元件面朝上，J9 在左。上边 J1 从左到右为 GND、+24 V，J7 为 L−、L+。下边 J8 为 R+、R−。安装孔中心距 92 × 92 mm。

方案 B 的 J9 接线和上电握手
-----------------------------

20 芯插头方向、P1 针位和线束导通关系不变，重标第 12、13、17、18 芯。下表的方向相对 ESP，完整针序可下载 :download:`J9 线束 CSV <../hardware/reviews/r4.3-98/R4.3-J9.csv>`。

.. csv-table::
   :file: ../hardware/reviews/r4.3-98/R4.3-J9.csv
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 7 17 14 13 16 33

U3 和 U4 继续使用 CJ74LVC8T245BHN。U3 的 A1–A3 传数字音频，A4/B4 传共用 MUTE，A5/B5 传共用 PDN_N。U1、U2 的控制输入分别并接到同一个输出，A6–A8 接 GND，B6–B8 悬空。保留 R19、R44 上拉与 R16、R45 下拉，删除 R29、R46、R26、R47。10 kΩ 电阻由 16 颗减至 12 颗。U5–U8、主电源、功率级和输出滤波沿用 R4.2。

1. GPIO8 置高保持两片静音，GPIO9 先置低再置高请求释放关断。U3 未使能时，R16 仍将芯片端 PDN_N 拉低。
2. 两颗 CN809S 仍各自完成硬件复位延时。GPIO12 读取 U6 的 ESP_PGOOD，GPIO13 读取 U8 的 LINK_OE_N。当 GPIO12 为 1 且 GPIO13 为 0 时，U3/U4 和 U5 的使能条件满足。
3. 从首个有效样本开始等待至少 10 ms，期间采到无效电平则重新计时。总超时为 1 s。成功后直接进入 ``acm8816_start_r42_muted()``，双地址读取 DIE_ID。R4.3 启动不调用 ``i2c_master_probe()``，正常配置、寄存器回读和故障监测仍走 I²C。
4. 超时、运行中采到链路丢失或 I²C 失败会锁定静音和关断。ESP_PGOOD 为低时排查 ESP 供电、U6 和线束；ESP_PGOOD 为高且 LINK_OE_N 为高时排查功放电源、U7/U8 和线束。不能仅凭合成信号判定某个器件故障。

封装与布线
----------

依据 ACM8816 V1.1 和裸芯片 Demo，独立 0 号焊盘接模拟地，另外三组金属区分别接 OUTP、PGND 和 OUTN。模拟与功率回流分别就近接入同一连续地层。未装外部 NTC，12 脚就近接模拟地。每片芯片 1、13、15 脚的稳压旁路分别使用 1、1、10 µF。**C100、C101、C200、C201 的自举电容用 4.7 µF，C13、C14、C23、C24 的滤波电容用 470 nF。**

.. figure:: ../hardware/reviews/r4.3-98/R4.3-QFN48.png
   :alt: 芯片底部焊盘分区和六窗钢网

   0 号热焊盘每片开六个 1.20 × 1.08 mm 窗口，覆盖约 69.4%。地过孔位于锡膏窗口外。首件建议用 X 光检查。

.. figure:: ../hardware/reviews/r4.3-98/R4.3-detail.png
   :alt: 左声道自举和功率级局部走线

   自举回路改为顶层直连，U8 至 C48 的供电路径不再换层。

.. figure:: ../hardware/reviews/r4.3-98/R4.3-return.png
   :alt: 左侧时钟信号与内层走线的投影核查

   底层 I²S 与第三层控制线的直接投影交叉已消除。仍需实测两片芯片接收端的时钟、数据、过冲与串扰。

嘉立创重开后原理图、PCB 的 DRC 均为零。115 个位号、408 个逻辑引脚映射一致，Gerber 四层铜与钻孔的独立连通性检查未见开路、短路。元件包络最小间距为 1.52 mm，同层异网显式走线铜边最小间距为 0.265 mm，不含焊盘、过孔和铺铜。

固件与首板验收
--------------

默认 USB 固件不控制功放。按 :doc:`build` 准备 ESP-IDF 5.5.5，另从原厂取得左右配置表，使用独立构建目录。原厂工程和寄存器表均未公开。

.. code-block:: sh

   idf.py -B build/r43 -D SDKCONFIG="$PWD/build/r43/sdkconfig" \
     -D ACM8816_R43_LEFT="/path/to/ACM8816_80-L_db.c" \
     -D ACM8816_R43_RIGHT="/path/to/ACM8816_82-R_db.c" build

* 本版用 ``ACM8816_R43_LEFT``、``ACM8816_R43_RIGHT`` 和独立目录 ``build/r43``。R4.2 继续用 ``ACM8816_R42_LEFT``、``ACM8816_R42_RIGHT`` 和 ``build/r42``，保留 ``fc840b2`` 里的双地址探测逻辑。构建时不能混用两套变量。见 :download:`R4.3 固件与接线说明 <../hardware/reviews/r4.3-98/firmware.md>`。
* 左右地址分别为 0x40、0x41。GPIO10/11、14/15 分别接左右 WARN_N 和 FAULT_N。两片的第 6、7 脚低有效，启动后明确配置并回读。共用静音不改变左右声道选择。
* 首板先检查焊接和短路。保持关断、静音，在限流条件下确认供电，确保 24 V 已稳定后再启动专用固件。AVCC 与 PVDD 共用 24 V，区别于原厂 Demo 的独立 12 V。实测启动浪涌、17 脚纹波、温升及掉电反灌。
* 核实双地址、左右声道与故障响应，再从低电平和 8 Ω 假负载开始差分测量。喇叭两端必须浮地。测试动态切换、失真和持续输出后再验证实际扬声器与 EMI。

470 nF 输出级仿真
------------------

只计算本页的 98 mm 版本。每腿 10 µH、470 nF，另有 10 Ω 串 100 nF 的阻尼支路。以实际 PCB 走线估算串联电阻和电感，用 ngspice 对 8 Ω 纯电阻负载作差模扫描。结果仅覆盖无源输出网络。

.. figure:: ../hardware/reviews/r4.3-98/simulation/results/response.png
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

.. figure:: ../hardware/reviews/r4.3-98/simulation/results/field.png
   :alt: 1 kHz 时底面喇叭输出走线在板下 5 mm 的局部磁场贡献

   单独激励一个声道时，在底铜下方 5 mm 处，两路底层喇叭走线的局部贡献峰值分别约 40.7 和 40.5 µT RMS。未计电感磁芯、其余回流、外部线束、开关谐波与机壳，不能用来判定整机 EMI。

:download:`完整扫频 CSV <../hardware/reviews/r4.3-98/simulation/results/sweep.csv>` · :download:`瞬态统计 <../hardware/reviews/r4.3-98/simulation/results/pwm.csv>` · :download:`磁场统计 <../hardware/reviews/r4.3-98/simulation/results/field.csv>` · `模型参数、左右网表和重跑脚本 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r4.3-98/simulation>`_

单板装配清单
------------

95 个拟装位包括 74 个贴片位、20 个插件位和 J10 机壳连接点。另有 13 个默认空焊位和 7 个测试点。R17、R18、R27、R28 为耐脉冲电阻，采购前复核脉冲曲线和散热。

.. csv-table::
   :file: ../hardware/reviews/r4.3-98/R4.3-BOM.csv
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 19 7 27 15 12 20
