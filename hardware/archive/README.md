# 历史硬件归档

[当前硬件首页](../) · [R3.3、R4.2、R4.3 和 R5.0](../reviews/)

这里保存早期工程及当时的制板、采购和仿真记录。旧版文档中的装配和接线说明只适用于对应板型。原嘉立创工程内部文件名和目录结构保留，已有的制板压缩包放在各版的 `release/`，仿真放在 `simulation/`。

## 版本索引

| 版本 | 记录 |
| --- | --- |
| R0 | [参考板网络、模块针脚和原理图草案](r0/README.md) |
| R1 | [第一版四层载板及 BOM](r1/README.md) |
| R2–R2.3 | [共用说明和 R2 BOM](r2/) · [R2.1](r2.1/) · [R2.2](r2.2/) · [R2.3](r2.3/) |
| R2.4 | [完整 Demo 输出、MKP、供电和控制补全](r2.4/README.md) |
| R2.5 | [双 Buck、USB 独立供电和掉电接口保护](r2.5/README.md) |
| R2.6 | [输出区收紧、U3 阻尼和 24 V 入口保护](r2.6/README.md) |
| R2.7 | [左侧线束、器件位置和铜箔间距](r2.7/README.md) · [222 × 112 mm 历史制板包](r2.7/release/) · [电源与 LC 仿真](r2.7/simulation/README.md) |
| R2.8 | [Placement V2、222 × 130 mm 与四层布线](r2.8/README.md) |
| R2.9 | [国产化工程和装配选型](r2.9/README.md) · [历史制板包](r2.9/release/) · [输出 LC 仿真](r2.9/simulation/README.md) |
| R3.0 | [国产输出 LC、I²C 开关和 24 V 入口精简](r3.0/README.md) · [历史制板包](r3.0/release/) |
| R3.1 | [工程和图片](r3.1/) · [元件间距改版与制板包](r3.1/release/) |
| R3.2 | [工程和图片](r3.2/) · [222 × 130 mm 首板、四组线束接口及原采购资料](r3.2/release/) |
| R3.3 IDC20 | [方形四层板、20 针线束和单颗 470 nF 输出](../reviews/r3.3-idc20/) |
| R4.0 原生版 | [175 mm 初版](r4.0-native/) → [100 mm 试排](r4.0-100/) → [98 mm 历史评审版](r4.0-98/) · [输出级仿真](r4.0-98/simulation/) |

## 从旧路径找文件

| 原来的位置 | 现在的位置 |
| --- | --- |
| 硬件根目录的嘉立创工程、BOM、原理图和预览 | 对应版本目录，如 [R2.8](r2.8/) 和 [分层图](r2.8/layers/) |
| `hardware/releases/r2.9/` 等早期制板资料 | [R2.9 制板包](r2.9/release/) 等对应版本的 `release/` |
| `hardware/simulation/` | 各板的 `simulation/`。R2.9 和 R3.3 复用 [R2.7 模型](r2.7/simulation/) |
| `hardware/releases/r3.3-idc20/` | [R3.3 模块载板](../reviews/r3.3-idc20/)，与可编辑工程及仿真同目录 |
| `hardware/reviews/r4.0-*/` | 本目录下的三个 R4.0 评审版 |

供应商的 PADS 工程和寄存器配置从原渠道获取。这里保留项目绘制的工程和核对笔记。
