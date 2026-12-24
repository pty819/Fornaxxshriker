R5.0 A5 双 ACM8816 功放板
================================

当前版本为 :doc:`amp-r52`。本页保留 A5 制板文件。U6、U7 也按如韵 C246435 核对脚序。

**60 × 56 mm · 六层 · 24 V 直流 · 汇磁 EPC0650**。本版为工程样板，尚未上电验证。先核对板号，再按同一版本备料、制板和开钢网。

.. important::

   同尺寸的 `R5.0 A4 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r5.0-a4>`_ 使用 Coilcraft XAL7050。A5 更换了四颗输出电感的焊盘和钢网开口。两版电感均为 10 µH，仅凭电感量无法选对文件。

制板与采购
----------

* **打裸板** 只上传 :download:`A5 Gerber 与钻孔 ZIP <../hardware/reviews/r5.0-a5/R50-A5-PCB.zip>`，按六层板下单。
* **备料** 下载 :download:`单板 BOM <../hardware/reviews/r5.0-a5/R50-A5-BOM.csv>` 和 :download:`逐位号装配状态 <../hardware/reviews/r5.0-a5/R50-A5-parts.csv>`。用 :download:`1∶1 校样 PDF <../hardware/reviews/r5.0-a5/R50-A5-proof.pdf>` 核对电解底座和端子壳体。打印时选实际大小，先量图上的 50 mm 标尺。
* **手工装配** 选 :download:`正面手焊钢网 ZIP <../hardware/reviews/r5.0-a5/R50-A5-Hand-Stencil.zip>`。220 个开口覆盖 45 件，包含四颗电感，跳过三颗铝电解。
* **双面回流** 选 :download:`双面钢网 ZIP <../hardware/reviews/r5.0-a5/R50-A5-SMT-Stencils.zip>`。正面 232 个开口、背面 146 个开口。正面包含电解，先核对所购型号允许的回流曲线。
* **改板** 下载 :download:`KiCad PCB <../hardware/reviews/r5.0-a5/R50-A5.kicad_pcb>` 与 :download:`项目规则 <../hardware/reviews/r5.0-a5/R50-A5.kicad_pro>`，保留原文件名并放在同一目录，用 KiCad 10 打开。

双面装配顺序
------------

.. figure:: ../hardware/reviews/r5.0-a5/R50-A5-assembly.png
   :alt: R5.0 A5 正面和背面元件位号、电解极性与接线端子位置

   :download:`下载双面装配原图 <../hardware/reviews/r5.0-a5/R50-A5-assembly.png>`。手焊按以下顺序装 89 件贴片和 5 件插件。

1. 用正面手焊钢网印锡膏，贴装并回流 45 件。左声道 L11、L12，右声道 L21、L22，均用汇磁 **EPC0650-100M-TK**，10 µH ±20%，丝印 100。
2. 冷却后用夹具支撑板边，给已装器件留出空间。翻面用烙铁焊 41 件。13 个空焊位和 7 个测试点均无钢网开口。
3. 回到正面，按图核对极性后手焊 C17、C1、C27。三颗均为 470 µF / 50 V，标称直径 10 mm、高 12.5 mm。最后装 5 个插件。

:download:`焊盘坐标 <../hardware/reviews/r5.0-a5/R50-A5-pads.csv>` 与 :download:`贴片中心和 1 脚坐标 <../hardware/reviews/r5.0-a5/R50-A5-SMD-anchors.csv>` 均从正视图左上角量起，向下为正，单位为 mm。文件未定义料带零度，交给贴片厂前要核对旋转角和背面方向。

接线与首次上电
--------------

.. warning::

   只接 24 V 直流。两个声道均为 BTL 桥接输出，**L− 和 R− 不能接地，也不能相连**。接地示波器的地夹不能夹到任何喇叭输出端。

正面朝上、J9 在左时，右边三个端子从上到下排列如下。

.. list-table::
   :header-rows: 1

   * - 位置
     - 端子
     - 上端
     - 下端
   * - 上
     - J7 左声道
     - L−
     - L+
   * - 中
     - J1 电源
     - GND
     - +24 V
   * - 下
     - J8 右声道
     - R−
     - R+

**接 ESP32-P4M** 时，先断电，按 J9 方焊盘找 1 脚。两端都是公针时用母对母线，逐芯核对 :download:`共用的 J9 针序 CSV <../hardware/reviews/r4.3-98/R4.3-J9.csv>`。9 脚取 ESP 侧 3.3 V，勿与 ``AMP_3V3`` 短接。

* **控制与反馈** 沿用 :ref:`R4.3 的 J9 握手 <r43-j9>`。12、13 脚接 GPIO8、9，分别控制静音和关断。17、18 脚由功放板驱动，GPIO12、13 必须设为输入。接线前断开 J9，核对 :ref:`R4.3 固件构建说明 <r43-firmware>`。默认 USB 固件不控制功放，R4.2 的输出配置会造成引脚冲突。
* **I²C 上拉** 默认空焊 R63、R64、R67、R68。若核心板和线束均无外部上拉，在 R63、R64 各补一颗 0805 的 4.7 kΩ 至 ``ESP_IO_3V3``，保留 R67、R68 空焊。从 100 kHz 起步，U5 导通后在 TP6、TP7 检查上升沿。

首次调试先断开喇叭。保持 GPIO8 高、GPIO9 低，限流上电，以 TP5 为地检查 TP1 输入、TP2 和 TP8 保护后的 24 V，以及 TP4 的 3.3 V。按握手时序释放关断，保持静音，确认 GPIO12 为高、GPIO13 为低，检查两个 7 位地址 ``0x40`` 和 ``0x41``。电源、通信和片内稳压输出正常后，用 8 Ω 功率假负载从小信号开始做差分测量。

单板 BOM
--------

下表直接读取 A5 采购清单。空焊选项和测试点请查逐位号装配状态。

.. csv-table::
   :file: ../hardware/reviews/r5.0-a5/R50-A5-BOM.csv
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 19 6 9 22 26 18

.. _a5-checks:

检查记录与待测项
----------------

:download:`保存态 DRC <../hardware/reviews/r5.0-a5/check-saved.txt>` 和 :download:`重铺铜 DRC <../hardware/reviews/r5.0-a5/DRC.txt>` 均为 0 违规、0 未连接。:download:`Gerber 与网络检查 <../hardware/reviews/r5.0-a5/audit.txt>` 覆盖了四颗电感的八个焊盘，重建后的 61 个具名网络未发现开路或跨网短接。可用 :download:`SHA256 校验清单 <../hardware/reviews/r5.0-a5/SHA256SUMS.txt>` 核对同名文件。

尚未完成独立原理图 ERC、板厂 CAM 和实物测试。首件需验证电感焊点锡量、空载与带载温升、开关纹波和 THD+N。:doc:`hardware-history` 中的缩板仿真对应 A2、A3，不能据此判断 A5 的实测音频性能。
