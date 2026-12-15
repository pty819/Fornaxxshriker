Fornaxxshriker
==============

Fornaxxshriker 将电脑发来的 USB 音频送入 ESP32‑P4。固件可以在板上执行双声道参数均衡、压缩和极性反转，再通过 I²S 把数字音频送给外接功率级。macOS 调音器负责编辑、预览和下发滤波器配置。

当前 :doc:`native-amp` 为 98 mm 四层首板验证版，提供 Gerber、钢网、装配文件和专用固件构建说明。实际功放尚未通电验证。双 HA-816 模块请使用 :doc:`carrier`。

.. toctree::
   :maxdepth: 2

   build
   usage
   architecture
   dsp-theory
   protocol
   validation
   native-amp
   carrier
   carrier-notes
