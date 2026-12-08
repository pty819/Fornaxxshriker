构建和烧录
==========

固件
----

固件针对正点原子 DNESP32P4M V1.0，使用 ESP-IDF v5.5.5。已测开发板是 ESP32‑P4 v1.3，外接 16 MB Flash。项目默认选择 v3.0 以前的芯片系列。若你的板是 v3.x，先按照实际芯片修订版调整配置。

在 macOS 上安装 Xcode Command Line Tools、CMake、Ninja 和 ESP-IDF 支持的 Python。将 ESP-IDF 放在仓库旁边，以下命令从 Fornaxxshriker 仓库根目录运行。

.. code-block:: sh

   git clone --branch v5.5.5 --depth 1 --recurse-submodules \
       https://github.com/espressif/esp-idf.git ../esp-idf-v5.5.5
   ../esp-idf-v5.5.5/install.sh esp32p4
   . ../esp-idf-v5.5.5/export.sh
   idf.py build

目标芯片由 ``sdkconfig.defaults`` 设为 ``esp32p4``。构建按 ``dependencies.lock`` 获取 ESP-DSP 1.8.2 和乐鑫 TinyUSB 0.19.0~3。若已有 ``sdkconfig``，其中的配置优先于默认值。

把数据线接到板上标 ``UART`` 的口，查出实际串口路径，再烧录。

.. code-block:: sh

   ls /dev/cu.*
   idf.py -p /dev/cu.usbmodemXXXXXXXX flash monitor

烧录后用 ``Ctrl-]`` 退出串口监视器。日常使用时将能传数据的线接到板上标 ``USB`` 的口。

调音器
------

桌面端使用 Rust、Node.js 和 npm，按锁文件安装依赖。项目已在 Apple Silicon macOS 上完成构建和应用启动检查。

.. code-block:: sh

   cd desktop
   npm ci
   npm run tauri dev

生成 macOS 应用包。

.. code-block:: sh

   npm run tauri build -- --bundles app

应用包位于 ``desktop/src-tauri/target/release/bundle/macos/Fornaxxshriker.app``。本机测试可以临时签名。面向其他 Mac 分发时需要另行处理正式签名和公证。

.. code-block:: sh

   codesign --force --sign - src-tauri/target/release/bundle/macos/Fornaxxshriker.app

文档
----

从仓库根目录安装依赖并执行严格构建，然后打开 ``docs/_build/html/index.html``。

.. code-block:: sh

   python3 -m venv .venv
   . .venv/bin/activate
   python -m pip install -r docs/requirements.txt
   sphinx-build -W -n -b html docs docs/_build/html

构建文档时直接使用提交的 SVG。编辑流程图后，可以用 Mermaid CLI 11.12.0 重新生成静态图。

.. code-block:: sh

   npx --yes --package @mermaid-js/mermaid-cli@11.12.0 mmdc \
       -i docs/diagrams/audio-flow.mmd -o docs/_static/audio-flow.svg -b transparent
