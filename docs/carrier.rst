双 HA-816 功放载板
==========================

当前版本 R2.9 是面向双声道 8 Ω 喇叭的四层首板，板框 222 × 130 mm。两块 HA-816 核心板各承担一个声道，ESP32-P4M 负责 USB 音频和板上 DSP。PCB 和原理图已在嘉立创 EDA 专业版通过规则检查，实际模块、线束、供电和带载波形仍需首板验证。

工程和装配资料
--------------

* :download:`R2.9 制板与采购整包 <../hardware/releases/r2.9/Fornaxxshriker-ACM8816-R2.9-Board-and-Purchase.zip>`，包含 Gerber、工程、BOM、装配图和下单说明。
* :download:`R2.9 Gerber 与钻孔 ZIP <../hardware/releases/r2.9/Fornaxxshriker-ACM8816-R2.9-Gerber.zip>` 可上传裸板订单。FR-4 四层，222 × 130 mm，名义板厚 1.6 mm，外层铜 1 oz，内层铜 0.5 oz。板厂预览中检查四层铜、板框、孔位。
* :download:`R2.9 可编辑工程 ZIP <../hardware/releases/r2.9/Fornaxxshriker-ACM8816-R2.9-Project.zip>`，解压后打开 ``.eprj3``，保留同目录的 ``pcb/`` 和 ``sch/``。
* :download:`987 nF 主 BOM <../hardware/acm8816-carrier-r2.9-bom.csv>` 和 :download:`470 nF 对照 BOM <../hardware/acm8816-carrier-r2.9-bom-470nf.csv>`。两份 BOM 对应同一块 R2.9 PCB。对照方案只将 C31–C38 设为 DNP。
* :download:`987 nF 首板合并采购清单 <../hardware/releases/r2.9/Fornaxxshriker-ACM8816-R2.9-Purchase-987nF.csv>` 的数量按一块载板计算。采购前确认两块 HA-816 核心板的版本和封装，并按清单核对 F1。
* `历史版本与验证记录 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware>`_ 涵盖 R0 至 R2.9。布局、国产化取舍和仿真见 :doc:`carrier-notes`。

.. figure:: ../hardware/acm8816-carrier-r2.8-assembly.png
   :alt: R2.8 和 R2.9 双 HA-816 载板的装配和布线预览
   :width: 100%

   左侧为 ESP32 线束和接口保护，中间是两块功放核心板，右侧为两路 BTL 输出。

供电和接线
----------

24 V 先进入 F1、PMOS 反接保护、TVS 和 TPS26633，再分到两块功放的 PVDD、12 V Buck 和 3.3 V Buck。K7812 输出 12 V，K7803 输出 3.3 V。ESP32-P4M 由 USB 供电，与载板共地。接口的两侧分别使用各自的 3.3 V。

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

R2.9 沿用原厂 Demo 的输出结构。每条 BTL 输出腿串联 10 µH，滤波后有 470 nF + 470 nF + 47 nF 对地电容和 10 Ω 串 100 nF 阻尼支路，开关端有 SS58B 钳位。全部输出电容为 MKP。功放高频去耦仍使用 MLCC。

首板上电
--------

#. 对照实物核对 HA-816 版本、针 1、散热间隙和焊盘，检查两块模块是否自带 I²C 上拉。TCA9800 的功放侧使用内部电流源。ESP32 侧已有上拉，载板侧的 R63、R64 默认不装。
#. 不接喇叭，保持 PDN_N 为低，用限流的 24 V 电源测试。检查 TP1、TP8、TP2 的启动过程，以及 12 V 和 3.3 V 的启动峰值。TCA9800 的推荐工作上限为 3.6 V。
#. 接通 J5/J6 的控制线，先让一块模块上电，用 100 kHz I²C 检查地址，再确认左右 ``0x40``、``0x41``。现有 USB 音频应用尚未把这些功放控制 GPIO 接进其启动流程。
#. 用 8 Ω 功率假负载从低电平开始播放。测 BTL 输出时使用差分测量，接地示波器的地夹保持在板地。确认载波残留、温升和故障脚状态后，再连接实际喇叭。

参考 `TCA9800 数据手册 <https://www.ti.com/lit/ds/symlink/tca9800.pdf>`_ 和 `TI 的 BTL 测量方法 <https://www.ti.com/lit/an/sloa068a/sloa068a.pdf>`_。
