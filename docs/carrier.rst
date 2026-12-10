R3.2 双 HA-816 功放载板
=======================

当前版本 R3.2 是面向双声道 8 Ω 喇叭的四层首板，板框 222 × 130 mm。两块 HA-816 核心板各承担一个声道，ESP32-P4M 负责 USB 音频和板上 DSP。PCB 和原理图已在嘉立创 EDA 专业版通过规则检查，实际模块、线束、供电和带载波形仍需首板验证。R3.2 采用新版采购 BOM，沿用 R3.1 的装配布局，工程装配包络最小净距 1.05 mm。

R3.2 PCB 图
-----------

两张图均从发布的 R3.2 Gerber 渲染。用图上的按钮缩放，放大后拖动查看焊盘和走线。

.. figure:: ../hardware/acm8816-carrier-r3.2-pcb-top.png
   :alt: R3.2 PCB 顶面，左侧电源与 I²C 控制，中间两块 HA-816 的焊盘，右侧两路 LC 与喇叭端子

   顶面。左上是 24 V 输入和 I²C 的 4 V 偏置，中间是两块 HA-816，右侧是两路 BTL 输出。

.. figure:: ../hardware/acm8816-carrier-r3.2-pcb-bottom.png
   :alt: 从焊接侧观察 R3.2 PCB 底面，显示底层走线和四角安装孔

   底面。从焊接侧观察，左右位置与顶面镜像对应。

工程和装配资料
--------------

* :download:`R3.2 制板与采购整包 <../hardware/releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Board-and-Purchase.zip>`。
* :download:`R3.2 Gerber 与钻孔 ZIP <../hardware/releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Gerber.zip>` 可上传裸板订单。FR-4 四层，222 × 130 mm，名义板厚 1.6 mm，外层铜 1 oz，内层铜 0.5 oz。层序为 GTL、G1 地、G2 PVDD、GBL。
* :download:`R3.2 可编辑工程 ZIP <../hardware/releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Project.zip>`，解压后打开 ``.eprj3``。
* :download:`逐位号 BOM <../hardware/acm8816-carrier-r3.2-bom.csv>`、:download:`987 nF 合并采购 <../hardware/releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Purchase-987nF.csv>` 和 :download:`470 nF 合并采购 <../hardware/releases/r3.2/Fornaxxshriker-ACM8816-R3.2-Purchase-470nF.csv>`。470 nF 方案将 C31–C38 留空。
* :download:`候选物料表 <../hardware/releases/r3.2/Fornaxxshriker-ACM8816-R3.2-AVL.csv>` 供缺料时核对。C3、C5 默认装 2220，C53–C58 默认空焊。
* `历史版本与验证记录 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware>`_ 见 :doc:`carrier-notes`。

供电和接线
----------

24 V 先经过 F1 和 PMOS 反接保护，再分到两块功放的 PVDD、12 V Buck 和 3.3 V Buck。F1 首选萨特 S6125-M2-5.0A（C553957），5 A、2410。D1 TVS 是预留位。PS1 用金升阳 K7812-1000R3 输出 12 V／1 A，PS2 用 K7803-1000R3 输出 3.3 V／1 A，两颗均为直脚版。ESP32-P4M 由 USB 供电，与载板共地。接口的两侧分别使用各自的 3.3 V。

.. list-table::
   :header-rows: 1
   :widths: 24 76

   * - 载板接口
     - 接线
   * - J9-1
     - 空脚，旧线束上的 5 V 线退出插壳。
   * - J9-2 / 6
     - 信号地。
   * - J9-3 / 4 / 5
     - BCLK、LRCK、SDIN，接 P4M P1-17 / 18 / 19。
   * - J9-7 / 8
     - SCL、SDA，接 P4M P1-24 / 25。
   * - J11-1 / 2
     - P4M P3-5 / 6 的 ``ESP_3V3`` 和 GND，给缓冲器的 ESP32 侧提供参考电源。
   * - J5 / J6
     - 左、右各一组控制接口，按 GND、MUTE_N、PDN_N、WARN_N、FAULT_N 顺序。
   * - J7 / J8
     - 左、右喇叭端子，各声道的喇叭跨接本声道 P、N 两端。

R3.2 沿用原厂 Demo 的输出结构。每条 BTL 输出腿串联 10 µH，滤波后有 470 nF + 470 nF + 47 nF 对地电容和 10 Ω 串 100 nF 阻尼支路，开关端有 SS58B 钳位。全部输出电容为 MKP。功放高频去耦仍使用 MLCC。

首板上电
--------

#. 对照实物核对 HA-816 版本、针 1、散热间隙和焊盘，检查两块模块是否自带 I²C 上拉。SGM7222 接通后两侧共用总线上拉。ESP32 侧已有上拉，载板的 R63、R64、R67、R68 默认不装。
#. 不接喇叭，保持 PDN_N 为低，用限流的 24 V 电源测试。检查 TP1、TP8、TP2 的启动过程，测量上电浪涌和 Buck 输入尖峰。测量 12 V、3.3 V 和 I²C 开关的 4 V 偏置，分别检查 USB 与 24 V 先上电和任一侧掉电。
#. 接通 J5/J6 的控制线，先让一块模块上电，用 100 kHz I²C 检查地址，再确认左右 ``0x40``、``0x41``。现有 USB 音频应用尚未把这些功放控制 GPIO 接进其启动流程。
#. 用 8 Ω 功率假负载从低电平开始播放。测 BTL 输出时使用差分测量，接地示波器的地夹保持在板地。确认载波残留、温升和故障脚状态后，再连接实际喇叭。

参考 `SGM7222 数据手册 <https://www.sg-micro.com/rect/assets/d63a1778-5bba-4cb4-b375-3bfad1eeaca1/SGM7222.pdf>`_ 和 `TI 的 BTL 测量方法 <https://www.ti.com/lit/an/sloa068a/sloa068a.pdf>`_。
