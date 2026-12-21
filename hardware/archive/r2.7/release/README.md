# R2.7 首板制板文件

- [可编辑工程 ZIP](Fornaxxshriker-ACM8816-R2.7-Project.zip) 内含完整的嘉立创 EDA 专业版文件夹。解压后打开其中的工程索引文件。
- [Gerber 与钻孔 ZIP](Fornaxxshriker-ACM8816-R2.7-Gerber.zip) 由嘉立创 EDA 专业版导出，含顶层、两层内层、底层铜及板框、阻焊、丝印、顶层钢网、装配层、金属化孔、非金属化孔和过孔钻孔。
- 板框 222 × 112 mm，四层。层序从上至下为顶层信号、L2 GND、L3 PVDD、底层信号。工程叠层的外层为 35 µm、内层为 17.5 µm 铜厚。下单时按板厂提供的四层叠层确认，并检查 Gerber 预览中的层序、板框和钻孔。
- 装配用 [987 nF 完整 BOM](../acm8816-carrier-r2.7-bom.csv) 或 [470 nF 对照 BOM](../../r2.6/acm8816-carrier-r2.6-bom-470nf.csv)。DNP、直插件和 HA-816 实物封装需按所选装配核对。首板的验证状态及上电步骤见 [R3.3 载板说明](../../../reviews/r3.3-idc20/README.md)。
