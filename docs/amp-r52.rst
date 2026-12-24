R5.2 双 ACM8816 功放板
================================

**60 × 56 mm · 六层 · 24 V 直流 · 汇磁 EPC0650**。R5.2 沿用 :doc:`amp-r51` 电路和 BOM，调整背面 7 个位号，更新正面 PVDD 与回流孔。请配套使用本版钢网和坐标。首板未通电。

.. _r52-sim:

供电与局部电磁仿真
------------------------

过孔由 222 降至 212，线段由 743 减至 677。PVDD 主支路从 1.10 加宽至 1.25 mm。一个地孔同时缩短 LRCK 与 SDIN 两处回流。另一处 SDIN 距最近地孔仍有 2.27 mm。

.. figure:: ../hardware/reviews/r5.2/sim/PI-EM.png
   :alt: 阻抗、近邻走线互容和六处回流距离的对照

   标称模型下 5 MHz 阻抗降低约 4.15%，384 kHz 几乎不变，768 kHz 略升。局部互容变化主要来自 Y 版控制线调整。

双声道各取 1 A 的同相激励下，100 kHz 到 10 MHz 的标称峰值由 157.74 降至 153.04 mΩ。81 组供电参数对比均显示带内峰值下降。约 8.91 MHz 的峰值依赖有效容量、寄生和线缆。首板需测纹波、开关频谱与近场。局部准静态计算不能给出整机辐射或 THD+N 结论。

:download:`模型说明 <../hardware/reviews/r5.2/sim/README.md>` · :download:`阻抗曲线 <../hardware/reviews/r5.2/sim/Z.csv>` · :download:`参数扫描 <../hardware/reviews/r5.2/sim/sweep.csv>` · :download:`回流环路 <../hardware/reviews/r5.2/sim/loops.csv>` · :download:`位移表 <../hardware/reviews/r5.2/R52-moves.csv>`


.. _r52-checks:

独立原理图与引脚对照
------------------------

* :download:`原理图 PDF <../hardware/reviews/r5.2/schematic/R52.pdf>` · :download:`KiCad 工程包 <../hardware/reviews/r5.2/R52-KiCad.zip>` · :download:`ERC 报告 <../hardware/reviews/r5.2/schematic/erc.txt>`
* :download:`逐引脚对照 CSV <../hardware/reviews/r5.2/schematic/pins.csv>` · :download:`网表与故障测试结果 <../hardware/reviews/r5.2/schematic/comparison.txt>` · :download:`首板记录表 <../hardware/reviews/r5.2/bench.csv>`

解压后，根目录为 PCB 工程，``schematic/`` 为独立电气原理图。二者通过位号和引脚号交叉检查，封装保留在板文件内。请勿直接用原理图更新 PCB。

ERC 为 0 错误、0 警告。R4.3 旧电感的 8 个空脚移除后，原理图与 A5、R5.2 的 400 个逻辑引脚一致，包含 15 个独立空脚。故障注入时，ERC 拦住了稳压输出误接 24 V。对调 BCLK 与 LRCK 后，逐脚检查识别了两个错误的输入脚。

.. important::

   **U6 和 U7 请按如韵 CONSONANCE CN809S，C246435 采购。** 1 脚为地，2 脚为低有效复位输出，3 脚为电源。同名器件可能把 2、3 脚互换，焊前核对厂牌和手册。

制板与采购
----------

* **打裸板** 只上传 :download:`R5.2 Gerber 与钻孔 ZIP <../hardware/reviews/r5.2/R52-PCB.zip>`，按六层板下单。
* **备料** 下载 :download:`单板 BOM <../hardware/reviews/r5.2/R52-BOM.csv>` 和 :download:`逐位号装配状态 <../hardware/reviews/r5.2/R52-parts.csv>`。用 :download:`1∶1 校样 PDF <../hardware/reviews/r5.2/R52-proof.pdf>` 核对电解底座和端子壳体。打印时选实际大小，先量图上的 50 mm 标尺。
* **手工装配** 选 :download:`正面手焊钢网 ZIP <../hardware/reviews/r5.2/R52-Hand-Stencil.zip>`。220 个开口覆盖 45 件，包含四颗电感，跳过三颗铝电解。
* **双面回流** 选 :download:`双面钢网 ZIP <../hardware/reviews/r5.2/R52-SMT-Stencils.zip>`。正面 232 个开口、背面 146 个开口。正面包含电解，先核对所购型号允许的回流曲线。
* **改板** 下载 :download:`KiCad PCB <../hardware/reviews/r5.2/R52.kicad_pcb>` 与 :download:`项目规则 <../hardware/reviews/r5.2/R52.kicad_pro>`，保留原文件名并放在同一目录，用 KiCad 10 打开。

双面装配顺序
------------

.. figure:: ../hardware/reviews/r5.2/R52-assembly.png
   :alt: R5.2 正面和背面元件位号、电解极性与接线端子位置

   :download:`下载双面装配原图 <../hardware/reviews/r5.2/R52-assembly.png>`。手焊按以下顺序装 89 件贴片和 5 件插件。

1. 用正面手焊钢网印锡膏，贴装并回流 45 件。左声道 L11、L12，右声道 L21、L22，均用汇磁 **EPC0650-100M-TK**，10 µH ±20%，丝印 100。
2. 冷却后用夹具支撑板边，给已装器件留出空间。翻面用烙铁焊 41 件。13 个空焊位和 7 个测试点均无钢网开口。
3. 回到正面，按图核对极性后手焊 C17、C1、C27。三颗均为 470 µF / 50 V，标称直径 10 mm、高 12.5 mm。最后装 5 个插件。

:download:`焊盘坐标 <../hardware/reviews/r5.2/R52-pads.csv>` 与 :download:`贴片中心和 1 脚坐标 <../hardware/reviews/r5.2/R52-SMD-anchors.csv>` 均从正视图左上角量起，向下为正，单位为 mm。文件未定义料带零度，交给贴片厂前要核对旋转角和背面方向。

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

下表直接读取 R5.2 采购清单。空焊选项和测试点请查逐位号装配状态。

.. csv-table::
   :file: ../hardware/reviews/r5.2/R52-BOM.csv
   :encoding: utf-8-sig
   :header-rows: 1
   :widths: 19 6 9 22 26 18

.. _r52-physical:

检查记录与待测项
----------------

:download:`保存态 DRC <../hardware/reviews/r5.2/check-saved.txt>` 和 :download:`重铺铜 DRC <../hardware/reviews/r5.2/DRC.txt>` 均为 0 违规、0 未连接。:download:`Gerber 与网络检查 <../hardware/reviews/r5.2/audit.txt>` 覆盖了四颗电感的八个焊盘，重建后的 61 个具名网络未发现开路或跨网短接。可用 :download:`SHA256 校验清单 <../hardware/reviews/r5.2/SHA256SUMS.txt>` 核对同名文件。

板厂 CAM 和实物测试待完成。首件需验证电感焊点锡量、空载与带载温升、开关纹波和 THD+N。:doc:`hardware-history` 中的缩板仿真对应 A2、A3，不能据此判断 R5.2 的实测音频性能。
