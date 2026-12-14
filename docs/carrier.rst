R3.3 IDC20 双 HA-816 功放载板
===============================

本页文件仅适用于两块 HA-816 模块。直接焊接 ACM8816 芯片的 98 mm 工程见 :doc:`native-amp`。

R3.3 IDC20 为 175 × 175 mm 四层试装板。24 V 输入，两块 HA-816 各驱动一只 8 Ω 喇叭，ESP32-P4M 由 USB 独立供电。J9 合并音频、控制、状态和 ESP 侧逻辑电源，采用 20 针简牛座。已下单的 222 × 130 mm 旧板请使用 `R3.2 归档 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/releases/r3.2>`_ 的制板资料及下方旧版接线说明。

工程与制板
----------

* :download:`制板与采购整包 <../hardware/releases/r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20-Board-and-Purchase.zip>`。解压后打开 BOM-review.html 查看各项规格，ESP32-harness.html 提供线束加工图。
* :download:`裸板 Gerber ZIP <../hardware/releases/r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20-Gerber.zip>`。建议 FR-4 四层，1.6 mm，外铜 1 oz，内铜 0.5 oz。层序为 GTL、G1 地、G2 PVDD 和少量信号、GBL。
* :download:`嘉立创工程 ZIP <../hardware/releases/r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20-Project.zip>`。解压后打开 .eprj3。另见 :doc:`carrier-notes`。

.. figure:: ../hardware/reviews/r3.3-idc20/overview.png
   :alt: 左图为顶层铜线和元件包络，右图为从焊接侧观察的底层走线

   左侧为电源及 J9 主机接口，中央为两块功放模块，右侧为两组浮地输出。

单板物料
--------

共 26 种、86 件，其中 18 种有立创编号，外部线束另配。:download:`合并采购 CSV <../hardware/reviews/r3.3-idc20/R3.3-IDC20-BOM.csv>` 和 :download:`全部位号与装配状态 <../hardware/releases/r3.3-idc20/Fornaxxshriker-ACM8816-R3.3-IDC20-References.csv>`。

.. csv-table::
   :file: ../hardware/reviews/r3.3-idc20/R3.3-IDC20-BOM.csv
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 20 7 24 14 35

D1、C8、R2、C53–C58、R63、R64、R67、R68 默认空焊。TP1–TP8 为测试焊盘。J10 按机壳连接点计 1 件。R17、R18、R27、R28 使用 10 Ω、2512 耐重复脉冲电阻，最终型号待确认。

J9 接线
-------

元件面朝上，喇叭端子朝右，J9 缺口朝左，左上角方形焊盘是 1 脚 BCLK，右下角为 20 脚。排线红边接 1 脚。按 :download:`20 芯线束加工图 <../hardware/reviews/r3.3-idc20/ESP32-harness.html>` 核对板端与压线端方向。P4M 两个 Type-C 朝右时，P1 在上，右端 TX 为 1 脚。下表方向从 P4M 看向载板。

.. list-table::
   :header-rows: 1

   * - J9
     - 信号
     - P4M 针号
     - 丝印
     - 方向
     - 用途
   * - 1
     - BCLK
     - P1-17
     - 16
     - →
     - 位时钟
   * - 2
     - GND
     - P2-2
     - GND
     - —
     - 位时钟回流
   * - 3
     - LRCK
     - P1-18
     - 17
     - →
     - 左右帧时钟
   * - 4
     - GND
     - P2-2
     - GND
     - —
     - 帧时钟回流
   * - 5
     - SDIN
     - P1-19
     - 18
     - →
     - P4 的 DOUT
   * - 6
     - GND
     - P2-2
     - GND
     - —
     - 数据回流
   * - 7
     - SCL
     - P1-24
     - 32
     - →
     - I²C 时钟
   * - 8
     - SDA
     - P1-25
     - 33
     - ↔
     - I²C 数据
   * - 9
     - 3V3
     - P3-5
     - 3V3
     - →
     - 仅供 ESP 侧接口
   * - 10
     - GND
     - P3-6
     - GND
     - —
     - 3V3 回流
   * - 11
     - GND
     - P3-6
     - GND
     - —
     - 控制回流
   * - 12
     - L MUTE_N
     - P1-9
     - 8
     - →
     - 左静音 · 低有效
   * - 13
     - L PDN_N
     - P1-10
     - 9
     - →
     - 左关断 · 低有效
   * - 14
     - L WARN_N
     - P1-11
     - 10
     - ←
     - 左告警 · 低有效
   * - 15
     - L FAULT_N
     - P1-12
     - 11
     - ←
     - 左故障 · 低有效
   * - 16
     - GND
     - P3-6
     - GND
     - —
     - 控制回流
   * - 17
     - R MUTE_N
     - P1-13
     - 12
     - →
     - 右静音 · 低有效
   * - 18
     - R PDN_N
     - P1-14
     - 13
     - →
     - 右关断 · 低有效
   * - 19
     - R WARN_N
     - P1-15
     - 14
     - ←
     - 右告警 · 低有效
   * - 20
     - R FAULT_N
     - P1-16
     - 15
     - ←
     - 右故障 · 低有效

J9-9 只接 P3-5 的 ESP_3V3，用于隔离接口的 ESP 侧。多根地线在 P4M 端按表汇接。板载 I²C 已有 1 kΩ 上拉，首板核查两块模块自带上拉和总线低电平。左、右通道使用 4.7 kΩ、15 kΩ 地址电阻，对应七位地址 0x40、0x41。固件已配置 GPIO16–18 的 I²S 输出，GPIO8–15 的控制与状态、GPIO32 和 GPIO33 的实际功放 I²C 仍待接入。

输出级仿真
----------

ngspice 47 根据新版 PCB 焊盘网络、走线长度与线宽生成两声道差分模型。每条输出腿为 10 µH、470 nF 对地和 10 Ω 串 100 nF 阻尼。模型包括估算的铜阻及寄生电感，开关级使用理想 PWM。电源、芯片内部反馈、磁芯损耗和实际扬声器的阻抗曲线需要另行验证。

.. figure:: ../hardware/simulation/r3.3-idc20/results/lc-response.png
   :alt: 四种负载下的音频和超声差模频响

   8 Ω 纯阻时，20 kHz 增益约 +0.26 dB，480 kHz 衰减约 33.62 dB。空载约 67.3 kHz 处出现 +23.0 dB 的小信号峰值。

.. figure:: ../hardware/simulation/r3.3-idc20/results/lc-pwm.png
   :alt: 三种 PWM 频率下的高频差分残波和单颗阻尼电阻功耗

   24 V 输入、8 Ω 纯阻、10 W 目标下，18 组瞬态含静音工况。电感峰值电流最高约 2.27 A，单颗阻尼电阻的最大平均功耗约 41.5 mW。

:download:`交流扫频数据 <../hardware/simulation/r3.3-idc20/results/lc-ac.csv>`、:download:`PWM 瞬态结果 <../hardware/simulation/r3.3-idc20/results/lc-pwm.csv>` 和 `模型、计算假设与复现方法 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/simulation/r3.3-idc20>`_。

首板验证
--------

#. 断电核对模块针脚、PD17A 的槽孔与定位柱、接线端子方向和两路 Buck 的引脚朝向。按线束表检查 3.3 V 与地的通断。
#. 限流上电，保持两边 PDN_N 为低。测量 24 V 入口浪涌、12 V 和 3.3 V。检查 USB 与 24 V 不同上电、掉电顺序下的使能和回灌。两只 CN809S 监控两路 3.3 V，另测 12 V 和 PVDD 的时序。
#. 接通功放控制后先分别确认模块地址和静音，再接 8 Ω 功率假负载，从小信号逐步升至目标功率。J7 和 J8 均为浮地 BTL 输出，用差分探头测量。重点观察轻载、实际扬声器负载和关断时的超声振铃，以及阻尼电阻温升。

R3.2 旧板接线
-------------

已制板的 R3.2 使用四个接口。J9-1 留空，2、6 接地，3–5 分别接 P1-17、18、19，7、8 分别接 P1-24、25。J11-1、2 分别接 P3-5 的 ESP_3V3 和 P3-6 的 GND。J5、J6 分别为左右声道控制，依次接地、MUTE_N、PDN_N、WARN_N、FAULT_N。请按板上版本选择对应的 :download:`R3.2 原制板与采购包 <../hardware/releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Board-and-Purchase.zip>`。
