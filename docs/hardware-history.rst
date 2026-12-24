硬件版本与仿真
==================

按板号查工程
------------

先看 PCB 的版本和尺寸。同为 60 × 56 mm 的 A4、A5 要再核对电感型号。同为 98 × 98 mm 的 R4.2、R4.3 要核对控制方式。

.. list-table::
   :header-rows: 1

   * - 板号
     - 识别方法
     - 工程与制板文件
   * - R5.2
     - 背面 R5.2 丝印，更新控制线、PVDD 和地孔
     - :doc:`amp-r52`
   * - R5.1
     - 背面 R5.1 丝印，沿用汇磁版布线
     - :doc:`amp-r51`
   * - R5.0 A5
     - 汇磁 EPC0650，六层
     - :doc:`amp-r50`
   * - R5.0 A4
     - Coilcraft XAL7050，六层
     - `A4 工程与钢网 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r5.0-a4>`_
   * - R4.3
     - 共用静音、关断，GPIO12 和 GPIO13 输入
     - :doc:`native-amp`
   * - R4.2
     - 分声道控制，GPIO12 和 GPIO13 输出
     - `R4.2 工程与固件 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r4.2-98>`_
   * - R3.3 IDC20
     - 175 × 175 mm，双 HA-816 模块
     - `R3.3 制板与接线 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r3.3-idc20>`_

`在用板型和 R5.0 历次修订 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews>`_ 保留了相邻版本之间的复跑依赖。R0 至 R3.2 和 R4.0 的三种布局可查 `历史归档与旧路径对照 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/archive>`_。

R5.0 缩板与供电阻抗
------------------------

对 A2、A3 两路各施加同相 1 A，取两路中较大的电压幅值除以单路电流。以下结果取自 0.10 mm 网格，480 kHz 仅作对比频点。

.. list-table::
   :header-rows: 1

   * - 方案
     - 480 kHz
     - 1 MHz
     - 5 MHz
     - 脉冲最大跌落
   * - A2
     - 19.37 mΩ
     - 4.60 mΩ
     - 42.05 mΩ
     - 48.06 mV
   * - A3
     - 19.53 mΩ
     - 4.45 mΩ
     - 36.80 mΩ
     - 47.72 mV

A3 的 5 MHz 阻抗降低约 12.5%，480 kHz 阻抗略升，脉冲最大跌落相差约 0.34 mV。模型含上游电源和铜路寄生参数假设，结果只适用于这批布局的比较。A5 更换电感后的温升和失真仍待实测。

.. figure:: ../hardware/reviews/r5.0-a3/review.png
   :alt: R5.0 A2 与 A3 的缩板方案及供电分析图

   `模型和复跑说明 <https://github.com/pty819/Fornaxxshriker/tree/main/hardware/reviews/r5.0-a3>`_ · :download:`阻抗和压降 <../hardware/reviews/r5.0-a3/results.csv>` · :download:`参数扫描 <../hardware/reviews/r5.0-a3/sweep.csv>` · :download:`信号时序 <../hardware/reviews/r5.0-a3/si.csv>`

R4.3 供电与输出滤波
------------------------

供电网络（PDN）扫描比较了 A 至 G 七组方案。下载 :download:`供电仿真报告 HTML <../hardware/reviews/r4.3-98/pdn/R43-PDN.html>` 后在浏览器打开，按频率和负载查看差异。复核计算可用 :download:`标称结果 <../hardware/reviews/r4.3-98/pdn/nominal.csv>`、:download:`分位数汇总 <../hardware/reviews/r4.3-98/pdn/summary.csv>` 和 :download:`完整扫描数据 ZIP <../hardware/reviews/r4.3-98/pdn/results.zip>`。

扬声器端的 470 nF 输出级另见 :ref:`R4.3 输出级仿真 <r43-output>`。供电阻抗描述电源对负载电流的响应。要看扬声器端的频响，请按实际负载选择输出级曲线。
