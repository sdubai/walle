# 科技小白 · 瓦力 ESP32-S3 单板机器人

一个以 ESP32-S3 为核心的瓦力机器人制作项目，将语音交互、PCA9685 舵机、履带电机驱动、OLED、蓝牙手柄和网页控制组合在同一块控制板上。项目仍在迭代；不同固件版本和机械结构的行为可能不同，请先阅读代码和接线文档，并在实物上逐项校验。

## 项目组成

```text
麦克风 / 喇叭 / OLED / 按键 ── ESP32-S3
                                  ├── I²C → PCA9685 → PWM 舵机
                                  ├── GPIO/PWM → L298N → 左右履带电机
                                  ├── BLE → 蓝牙手柄
                                  └── Wi-Fi → 小智语音后台 / MQTT 控制服务
```

- [后台源码与部署说明](backend/README.md)：小智语音服务、管理后台和手机遥控服务。
- [单板固件工程](firmware/walle-single/)：基于小智 ESP32 固件的 ESP-IDF 工程。
- [单板编译与配置](firmware/walle-single/README.md)：环境、编译、烧录及配置步骤。
- [PCB V1.0 接线和装配](hardware/pcb-v1/接线与装配说明.md)：接口、针序与供电。
- [PCB 物料清单](hardware/pcb-v1/购买BOM_每套.csv)及 PCB 工程、Gerber 文件。
- [新板验证顺序](hardware/pcb-v1/瓦力_PCB_V10_新板验证顺序.md)：上电前及分步验证。

## 硬件概览

ESP32-S3 N16R8；PCA9685 的 SDA/SCL 分别接 GPIO10/11，逻辑电源 3.3V；OLED SDA/SCL 分别接 GPIO47/42。PCB V1.0 的 J26 连接 L298N：GND、ENA、IN1、IN2、ENB、IN3、IN4，对应 GPIO4、5、6、7、15、16。电机、舵机和逻辑按实际规格分路供电并正确共地；上电前以板上丝印、原理图和测量为准。

项目展示与原版模型：[walle.kangqing.net](https://walle.kangqing.net/)。模型归原设计者 chillibasket 所有，单板固件与硬件资料不代表 WALL·E 角色版权授权。

## 许可和致谢

固件保留上游 [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) 的 [MIT 许可](firmware/walle-single/LICENSE)，第三方组件和资源遵循各自许可。3D 模型为 chillibasket 设计，未包含在本仓库中。PCB 设计文件随项目提供，具体可复用范围请与项目维护者确认。
