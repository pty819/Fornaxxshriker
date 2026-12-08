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

每声道最多 15 段，频率范围为 10–20,000 Hz，Q 为 0.1–20，滤波器增益为 −24 到 +12 dB，前置增益为 −36 到 0 dB。滤波类型使用 ``peak``、``low_shelf``、``high_shelf``、``low_pass`` 和 ``high_pass``。
