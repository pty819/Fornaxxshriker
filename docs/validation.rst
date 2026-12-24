验证状态
========

.. list-table::
   :header-rows: 1
   :widths: 27 34 39

   * - 功能
     - 对应源码和验证方式
     - 验证结论
   * - 固件构建与启动
     - ESP-IDF v5.5.5，UART 烧录校验及启动日志
     - 已实测 ESP32‑P4 v1.3，固件正常启动。
   * - UAC2 + CDC 单线调参
     - ``components/usb_device_uac/tusb/usb_descriptors.c``，链接产物描述符检查
     - 已检查固件描述符。Mac 侧复合设备枚举及同时播放和调参仍待验证。
   * - DSP 与采样率切换
     - ``components/audio_dsp/audio_dsp.c``，在主机运行乐鑫 ESP-DSP ANSI 内核
     - 已验证四档采样率、左右隔离、旁路和切换时的状态更新。新增测试验证分频截止点、全通相位、节数预算、量化稳定性和自定义系数的采样率保护。P4 优化实现已链接，实时性能待实测。
   * - 极零图和动态处理
     - ``desktop/src-tauri/src/iir_analysis.rs`` 与 ``tests/host/dsp.c``，数值回归和界面模拟
     - 已验证共轭极点、单样本延时的群延时与冲激响应，以及双声道联动压缩、释放、独立极性和总旁路。实际播放时的压缩效果和实时性能待实测。
   * - 应用与断电保存
     - ``main/profile_usb.c``，使用模拟 NVS 的协议测试
     - 已覆盖写入失败、过期版本、重复保存和重启恢复逻辑。板载 Flash 的实际断电恢复待实测。
   * - macOS 调音器
     - ``desktop/``，Rust 单元测试、应用打包与启动
     - 本机应用可启动，界面的扫描、编辑、应用和保存流程用模拟设备验证。
   * - ACM8816 控制
     - ``components/acm8816/``，模拟 I²C 声道配置和故障注入
     - 通用路径通过 1,828 个模拟 I²C 失败场景，专用路径通过 1,868 个故障注入场景、GPIO 角色回读和 12 种输入格式测试。实际功放硬件尚未联调。
   * - R5.2 六层功放板
     - :ref:`R5.2 供电与回流 <r52-sim>`、:ref:`电气检查 <r52-checks>`
     - ERC、DRC 与 400 脚对照通过。81 组参数与局部准静态仿真用于选版，尚无实板及 EMC 数据。
   * - R5.1 工程定稿
     - :ref:`R5.1 原理图与检查记录 <r51-checks>`，KiCad ERC、逐脚比对和故障注入
     - ERC 0 错误、0 警告。400 个逻辑引脚一致，两个故障样例均被识别。未测上电、温升、纹波和音频性能。
   * - R5.0 A5 六层功放板
     - :ref:`A5 检查记录 <a5-checks>`，KiCad DRC、Gerber 回读与铜层连通性检查
     - 保存态和重铺铜后均为 0 违规、0 未连接。61 个具名网络未发现开路或跨网短接。板厂 CAM、实物装配、上电和音频测试待完成。
   * - R4.3 共享控制板
     - :doc:`native-amp`，原理图、PCB、Gerber 及启动状态机
     - 115 个位号与 408 个逻辑引脚一致，未见开短路。启动链路 13 个主机测试场景通过，覆盖反馈延迟、抖动、超时、NACK 和运行中掉线。实物握手电平和启动时间待验证。

复跑测试
--------

完成 :doc:`build` 的固件构建后，在仓库根目录运行 DSP 和协议测试。它们编译并执行实际的固件源码，用乐鑫 ANSI biquad 替代 P4 汇编，并模拟 FreeRTOS 队列、CDC 和 NVS。

.. code-block:: sh

   sh tests/run-host.sh
   sh tests/run-amp-link.sh

调音器的 Rust 测试需要已生成的前端资源。

.. code-block:: sh

   cd desktop
   npm ci
   npm run build
   cargo test --manifest-path src-tauri/Cargo.toml

ACM8816 测试接受两份参考寄存器配置的本机路径。

.. code-block:: sh

   python3 components/acm8816/tests/run.py /path/to/left.c /path/to/right.c

首次联机验收
------------

先确认同一根线上同时出现 USB 声卡和 CDC 控制口。在双声道 96 kHz 播放时连续切换 EQ，观察是否有掉样或断开。然后保存一个容易识别的配置，拔线断电再接回原生 USB，通过调音器读回设备报告的 profile。I²S 停钟时间和功放实际输出需要用相应硬件分别验证。
