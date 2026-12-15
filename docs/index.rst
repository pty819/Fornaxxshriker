Fornaxxshriker
==============

Fornaxxshriker 将电脑发来的 USB 音频送入 ESP32‑P4。固件可以在板上执行双声道参数均衡、压缩和极性反转，再通过 I²S 把数字音频送给外接功率级。macOS 调音器负责编辑、预览和下发滤波器配置。

当前硬件为 :doc:`native-amp`，即 R4.3 双 ACM8816 原生功放板，采用共用控制和 GPIO 反馈，提供 Gerber、钢网、装配文件和专用固件构建说明。实际功放尚未通电验证。

.. toctree::
   :maxdepth: 2

   build
   usage
   architecture
   dsp-theory
   protocol
   validation
   native-amp
