Fornaxxshriker
==============

Fornaxxshriker 将电脑发来的 USB 音频送入 ESP32‑P4。固件可以在板上执行双声道参数均衡、压缩和极性反转，再通过 I²S 把数字音频送给外接功率级。macOS 调音器负责编辑、预览和下发滤波器配置。

功放板选版
----------

* **新做 60 × 56 mm 六层板** 可从 :doc:`amp-r51` 查看原理图、采购和制板文件。R5.1 沿用 :doc:`amp-r50` 布线，新增独立电气检查。首板尚未通电。
* **已有 98 × 98 mm 四层板** 请先看版本号。共用静音和关断的 :doc:`native-amp` 提供 J9 接线表和固件构建步骤。分声道控制的 R4.2 另有固件。
* **查旧版工程或对比仿真** 见 :doc:`hardware-history`，包含 R4.3 供电网络扫描和 R5.0 缩板前后的对比。

.. toctree::
   :caption: 功放硬件
   :maxdepth: 2

   amp-r51
   amp-r50
   native-amp
   hardware-history

.. toctree::
   :caption: 固件与调音器
   :maxdepth: 2

   build
   usage
   architecture
   dsp-theory
   protocol
   validation
