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

编码器左 PB6/PB7、右 PC6/PC7；电机 PWM PE9/PE11、方向 PB12/PB13；MPU6050 PB8/PB9；电磁铁 PB14；蜂鸣器 PB15；预留舵机 PE5。灰度只使用 OUT3–OUT10，依次接 PC2–PC5、PA4–PA7。OUT1、OUT2、OUT11、OUT12 不使用。模块信号电平、驱动板 `3V3` 方向和 `PW/IO` 真值表需按实物核对。详细接线、分压条件和任务状态机见 `docs/智能送货小车B题_项目交接与通信接口.pdf`。

## 验证

在 Keil 中编译工程。`Keil/build.ps1` 的 ARMCC 路径为本机 `D:\Keil5\ARM\ARMCC\bin`，其他电脑需调整。运行 `python OpenMV/Tests/test_openmv.py` 检查脚本结构和串口分包；运行 `python OpenMV/Tests/test_track_filter.py` 检查合成视觉样例，后者需要 NumPy、Pillow、SciPy。合成样例不能代替真实场地验收。
