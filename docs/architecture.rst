系统架构
========

.. image:: _static/audio-flow.svg
   :alt: USB 音频与调音配置进入 ESP32-P4 的两条数据路径

用图上方的按钮或在图内滚动来缩放。放大后可以用鼠标或手指拖动，点「复位」回到全图。

播放和配置
----------

* USB 音频使用原生 Full-Speed USB。固件将 ESP32‑P4 的 FS OTG PHY 路由到板上的 ``GPIO24/25``。播放端点采用异步等时 OUT，并通过显式反馈向主机报告发送节奏。
* 音频流经过环形缓冲，播放任务按 96 帧取块。主音量在浮点域先于 EQ 生效。DSP 使用 ESP-DSP 的 float32 biquad，左右声道各保留滤波器状态。之后可选立体声联动压缩，再按声道反转极性。压缩器检测的是调节音量后的信号。新旧配置交叉淡化后，预留逐声道 DPD 的接入位置（尚未实现），再限幅并按当前位深量化。旁路时主音量通过定点乘法生效，0 dB 原样透传。静音在输出端清零。算法细节见 :doc:`dsp-theory`。
* 配置任务通过 CDC-ACM 接收并校验 profile，为四档采样率预先生成系数。协议解析、系数生成和 Flash 写入均在控制任务执行。
* 切换采样率或位宽时，固件先给旧格式填入静音，再停用 I²S。从停用成功后等待至少 10 ms，然后重配时钟和槽宽、预填静音并启动。

I²S 接线
--------

这组引脚是项目固件为 DNESP32P4M 选定的输出分配。

.. list-table::
   :header-rows: 1

   * - 信号
     - GPIO
     - 排针
   * - BCLK
     - 16
     - P1-17
   * - LRCLK / WS
     - 17
     - P1-18
   * - DOUT
     - 18
     - P1-19
   * - MCLK
     - 19
     - P1-20

目标功放
--------

ACM8816 的 I²S 输入使用 BCLK、LRCLK 和 SDIN，并取 BCLK 作为内部 PLL 的参考时钟。双声道方案规划使用两颗 ACM8816，由 I²C 分别配置输入混音、DSP 和受控静音。仓库里的 ACM8816 组件目前已在模拟总线上测试。实际地址、IO 电平和独立控制双路功放输出的接线仍待确定。

当前可编辑的 EQ 在 ESP32‑P4 执行。ACM8816 的 I²C 写入和输出控制尚未挂到应用入口。

参考 `ACM8816 数据手册 §8.3 <https://www.ftelectronic.com/en/Public/Upload/news/20250316/67d6b073eaddc.pdf#page=12>`_ 和 `ESP32‑P4 I²S 驱动文档 <https://docs.espressif.com/projects/esp-idf/en/v5.5.5/esp32p4/api-reference/peripherals/i2s.html>`_。
