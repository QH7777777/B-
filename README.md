# 智能送货小车 B 题工程

本仓库包含 STM32F407VET6 Keil 工程、OpenMV4 H7 Plus 脚本与 TJC 串口触摸屏工程。

| 目录 | 用途 |
| --- | --- |
| `Keil/` | 用 Keil MDK 打开 `STM32F407_Link.uvprojx`，目标 STM32F407VET6、ARM Compiler 5。 |
| `OpenMV/` | 用 OpenMV IDE 打开 `main.py`；脱机时保存到相机 `/flash/main.py`。 |
| `HMI/` | 用 USART HMI 打开 `触摸屏_大字母.HMI`；`触摸屏_大字母.tft` 用于下载。 |

## 当前功能

触摸屏 ID 0–5 的选择和停止事件已接入 STM32。任务 2 会请求 OpenMV 识别并把结果写到屏幕 `t1`。任务 1、3、4、5 目前仅更新所选编号并取消旧识别请求，底盘、取放和完整任务状态机尚待开发。OpenMV 内置 A–D 字模，现场模板目录为 `/flash/templates_v2`。屏幕显示文字识别结果，未实现实时画面传输。

## 接线与协议

| 链路 | 接线 | 参数 |
| --- | --- | --- |
| HMI ↔ STM32 | 屏 TX → PA3，PA2 → 屏 RX，共地 | USART2，115200 8N1 |
| OpenMV ↔ STM32 | OpenMV P4 TX → PC11，PC10 → P5 RX，共地 | USART3，115200 8N1，3.3 V |

屏幕按钮发 `A5 ID FF FF FF`，ID 0 为停止，1–5 为任务。STM32 向 OpenMV 发送以 LF 结尾的 `STOP`、`MODE,TOP`、`READ,n`。OpenMV 回 `RESULT,n,B,92,161,104` 或 `FAIL,n,原因`，STM32 校验请求号后向屏幕发送 `t1.txt="B"` 并追加三个原始 0xFF 字节。

## 后续控制引脚规划

2026-12-12 硬件改版采用 TB6612 双路板，A 通道为左轮、B 通道为右轮。

| 功能 | STM32 引脚 | 板卡/传感器端 |
| --- | --- | --- |
| 左轮 PWM、方向 | PE9、PB12、PD0 | PWMA、AIN1、AIN2 |
| 右轮 PWM、方向 | PE11、PB13、PD1 | PWMB、BIN1、BIN2 |
| 两路待机 | PD2 | STBY，低电平待机 |
| 左/右编码器 | PB6/PB7、PC6/PC7 | E1A/E1B、E2A/E2B，核实板卡直通与电平 |
| 灰度 OUT1-OUT6 | PC0-PC5 | ADC1_IN10-IN15 或数字输入 |
| 灰度 OUT7-OUT10 | PA4-PA7 | ADC1_IN4-IN7 或数字输入 |
| 灰度 OUT11、OUT12 | PB0、PB1 | ADC1_IN8、IN9 或数字输入 |
| MPU6050、电磁铁、蜂鸣器、预留升降 | PB8/PB9、PB14、PB15、PE5 | 按模块规格连接 |

全部 12 路灰度均纳入接线和采样方案。当前固件尚无电机与灰度驱动，需要按接线说明实现 12 路采样和 TB6612 控制后进行实机验证。板上编码器供电脚标为 3V3，原电机标为 5V，须核实兼容性。TB6612FNG 的 VM 工作上限为 13.5V，电机启动/堵转电流和板卡散热须核对；3.2A 是规定条件下的单脉冲限值。芯片逻辑 VCC 若为 5V，需要匹配的电平转换。

补充的模块说明书确认 Vout 为电源输入的并联输出，5V 和 3V3 排针为板载稳压输出。12V 输入时 Vout 按约 12V 处理。外部 5V 负载由 BP25 供电，板载稳压输出与外部电源输出分别布线。说明书标注的 4.5-15V 整板输入范围需同时满足芯片 VM 的工作限制。说明书的短路保护仅覆盖其标注的 3.3V 对地场景，电机回路和电源端短路/反接需另行保护。芯片逻辑 VCC 与编码器 3.3V 兼容性仍需核实。

逐线接法、供电条件、真值表和 ADC 顺序见 [硬件接线说明](docs/硬件接线_TB6612_12路灰度.md) 与 [硬件连接设计表](docs/智能送货小车_硬件连接设计表.pdf)。任务与通信交接见 [项目交接 PDF](docs/智能送货小车B题_项目交接与通信接口.pdf)。

## 验证

在 Keil 中编译工程。`Keil/build.ps1` 的 ARMCC 路径为本机 `D:\Keil5\ARM\ARMCC\bin`，其他电脑需调整。运行 `python OpenMV/Tests/test_openmv.py` 检查脚本结构和串口分包；运行 `python OpenMV/Tests/test_track_filter.py` 检查合成视觉样例，后者需要 NumPy、Pillow、SciPy。合成样例不能代替真实场地验收。
