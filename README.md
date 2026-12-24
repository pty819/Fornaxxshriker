# Fornaxxshriker

Fornaxxshriker 是面向正点原子 DNESP32P4M V1.0 的 USB 数字音频前端和 macOS 调音器。ESP32‑P4 用 ESP-DSP 处理双声道 IIR，再从 I²S 输出。设计目标是一根 USB 线同时播放和调参，并让设备断电后恢复保存在板上的配置。

| 部分 | 入口 |
| --- | --- |
| ESP-IDF 固件 | [main/](main/)、[components/](components/) |
| Rust + Tauri 调音器 | [desktop/](desktop/) |
| Sphinx 文档 | [构建与烧录](docs/build.rst)、[调音器使用](docs/usage.rst)、[架构](docs/architecture.rst)、[DSP 理论](docs/dsp-theory.rst)、[USB 配置协议](docs/protocol.rst)、[验证状态](docs/validation.rst) |
| **R5.2 双 ACM8816** | [硬件导航](hardware/) · [KiCad 工程](hardware/reviews/r5.2/R52-KiCad.zip) · [原理图](hardware/reviews/r5.2/schematic/R52.pdf) · [BOM](hardware/reviews/r5.2/R52-BOM.csv) · [制板与验收指南](https://pty819.github.io/Fornaxxshriker/amp-r52.html) · [供电与局部电磁仿真](hardware/reviews/r5.2/sim/) · [R5.1](hardware/reviews/r5.1/) |
| R4.3 双 ACM8816 裸芯片 | [共用控制与 GPIO 握手](hardware/reviews/r4.3-98/) · [在线制板文件与 BOM](https://pty819.github.io/Fornaxxshriker/native-amp.html) · [专用固件构建](hardware/reviews/r4.3-98/firmware.md) · [470 nF 仿真](hardware/reviews/r4.3-98/simulation/) |
| R4.2 双 ACM8816 裸芯片 | [旧版独立控制与 I²C 探测](hardware/reviews/r4.2-98/) · [专用固件构建](hardware/reviews/r4.2-98/firmware.md) · [470 nF 仿真](hardware/reviews/r4.2-98/simulation/) |
| 双 HA-816 模块载板 | [R3.3 IDC20 制板与采购](hardware/reviews/r3.3-idc20/)、[输出级仿真](hardware/reviews/r3.3-idc20/simulation/) |
| 离线回归 | [tests/run-host.sh](tests/run-host.sh)、[ACM8816 模拟 I²C](components/acm8816/tests/run.py) |

固件描述符支持异步 UAC2，声明双声道 44.1、48、88.2 和 96 kHz，以及 16、24 和 32-bit PCM。配置通过同一 USB 口的 CDC-ACM 接口传输。调音器支持每声道最多 15 个二阶节、在图上建点和拖点、分频模板、原始系数、极零图和群延时分析，以及立体声联动压缩和独立极性反转。配置支持 REW 或 JSON 导入和板载保存。

已验证固件烧录与启动、桌面应用构建、DSP 数值和 profile 保存恢复逻辑。原生 USB 的 UAC2 + CDC 联机、实机断电恢复、I²S 波形和功放实板仍待验证。详见[验证状态](docs/validation.rst)。

## 阅读和构建文档

[在线文档](https://pty819.github.io/Fornaxxshriker/) 由 GitHub Actions 构建并发布。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r docs/requirements.txt
sphinx-build -W -n -b html docs docs/_build/html
```

打开 `docs/_build/html/index.html`。架构图的 SVG 随源码提供。

## 第三方代码

`main/i2s_usb_example_main.c` 基于乐鑫 ESP-IDF 的 I²S USB 示例，保留文件内的 CC0-1.0 声明。`components/usb_device_uac/` 保留了乐鑫组件的许可文件和源文件声明。ESP-DSP、TinyUSB 和其他下载依赖遵循各自的上游许可。
