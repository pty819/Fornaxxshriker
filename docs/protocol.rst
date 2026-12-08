USB 配置协议
============

设备通过同一根 USB 线暴露音频和 CDC-ACM 控制接口。调音器使用的 USB ID 是 VID ``0x303A``、PID ``0x8000``。通信采用 UTF‑8 的逐行 JSON，每条消息以换行结束。请求带 ``id``，响应回显该 ID。

.. list-table::
   :header-rows: 1

   * - 操作
     - 请求示意
     - 行为
   * - 读取
     - ``{"id":1,"op":"status"}``
     - 读取当前 profile、采样率和版本号。
   * - 应用
     - ``{"id":2,"op":"apply","profile":{...}}``
     - 校验 profile，生成四档采样率的系数，再排队启用。
   * - 持久化
     - ``{"id":3,"op":"save","revision":2}``
     - 版本匹配后将当前 profile 提交到 NVS。

回复含 ``ok``、``device`` 和 ``protocol``。当前协议版本为 ``1``。成功时，``revision`` 表示设备已接受的配置版本，``active_revision`` 表示播放任务已生效的版本，``saved_revision`` 表示本次启动期间对应的持久化版本。失败时返回 ``error``。

下面是可导入的 JSON 配置。

.. code-block:: json

   {
     "version": 1,
     "name": "Small Room",
     "bypass": false,
     "preamp_db": -4.0,
     "left": [
       {"type": "peak", "hz": 50.0, "q": 0.707, "db": 3.0, "enabled": true}
     ],
     "right": []
   }

每声道最多 15 行和 15 个启用的二阶节。普通滤波器的频率范围为 10–20,000 Hz，Q 为 0.1–20，滤波器增益为 −24 到 +12 dB，前置增益为 −36 到 0 dB。滤波类型使用 ``peak``、``low_shelf``、``high_shelf``、``low_pass`` 和 ``high_pass``。


IIR 扩展
--------

现有普通配置继续使用原来的格式。新增的参数滤波类型为 ``notch``、``band_pass`` 和 ``all_pass``。

分频模板类型为 ``butterworth_low_pass``、``butterworth_high_pass``、``linkwitz_riley_low_pass`` 和 ``linkwitz_riley_high_pass``，使用 ``hz`` 与整数 ``order``。Butterworth 接受 1–8 阶，Linkwitz–Riley 接受 2、4、8 阶。两类仍使用布尔字段 ``enabled``。

自定义节使用 ``raw`` 类型。示例中的系数为单位增益直通。

.. code-block:: json

   {
     "type": "raw",
     "enabled": true,
     "design_rate": 48000,
     "coefficients": [1, 0, 0, 0, 0]
   }

原始系数顺序为 b0、b1、b2、a1、a2，a0 归一为 1。每个系数须在 −32 到 32 之间，量化成 float32 后还会检查分母稳定性。启用的原始节必须绑定同一采样率。成功的状态响应会报告 ``iir_design: 2`` 和 ``required_sample_rate``。当后者非零且与 ``sample_rate`` 不符时，设备静音。

读取已保存配置时会兼容旧版 NVS 字符串。新版保存使用独立的 NVS blob，容纳含多组原始系数的较长配置。


动态和极性
----------

profile 可以增加两个可选对象。不存在时默认关闭相应功能。

.. code-block:: json

   {
     "polarity": {"left": true, "right": false},
     "compressor": {
       "enabled": true,
       "threshold_db": -18,
       "ratio": 4,
       "attack_ms": 10,
       "release_ms": 100,
       "makeup_db": 0
     }
   }

支持这些扩展的固件在状态回复中返回 ``dynamics: true`` 和以 dB 表示的 ``gain_reduction_db``。
