Fornaxxshriker
==============

Fornaxxshriker 将电脑发来的 USB 音频送入 ESP32‑P4。固件可以在板上执行双声道参数均衡、压缩和极性反转，再通过 I²S 把数字音频送给外接功率级。macOS 调音器负责编辑、预览和下发滤波器配置。

硬件进度见 :doc:`native-amp`。98 mm 版尚待确认裸芯片底部焊盘，暂缓制板。双模块试装资料见 :doc:`carrier`。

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
