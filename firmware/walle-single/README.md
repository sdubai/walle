# 瓦力单板固件

基于 ESP-IDF 和小智 ESP32 固件，为 ESP32-S3 N16R8 的 `walle-single-16m` 板型提供语音、运动、BLE 手柄、OLED 和 MQTT 控制。源码基于项目当前工作区整理；并非每个功能都已在你的硬件上验证。

## 编译与烧录

安装并激活 ESP-IDF 6.0.1 或更新的兼容版本（工程开发期间使用 6.0.x），从仓库根目录：

```bash
cd firmware/walle-single
./build-single.sh
idf.py -B /tmp/walle-single-build -p YOUR_SERIAL_PORT flash monitor
```

默认输出在 `/tmp/walle-single-build`。首次烧录请核对板型、16 MB Flash 和 8 MB PSRAM 配置。不要用 `erase-flash` 代替正常烧录，除非确定需要清空设备配置。

## 配置自己的后台和手柄

- `config/walle-single.defaults` 与 `main/boards/walle-single/config.json` 中的 OTA 地址使用 `https://example.com/xiaozhi/ota/` 占位，编译前改成自己的小智后台 OTA 地址；构建脚本会应用这些默认值。
- MQTT 默认地址在 `main/boards/walle-single/config.h` 中，`example.com` 是占位地址。设备联网后可在设备局域网 IP 的 82 端口配置实际 MQTT 地址与账号。
- BLE 默认 MAC `00:00:00:00:00:00` 为占位值；按当前固件的设备发现/连接流程配置手柄，或在默认配置和板型配置中改为自己的地址。实际按键及机械方向须实测。
- 不要提交 Wi-Fi 密码、MQTT 密码、访问令牌或 `secrets.motion.h`。该文件可按需在本机创建：

```cpp
#pragma once
#define MOTION_MQTT_USERNAME "your-username"
#define MOTION_MQTT_PASSWORD "your-password"
```

## 按键和音频资源

K1–K4 默认接 GPIO38–41，按键另一端接 GND。K2、K3、K4 在公开版本中使用自行生成的提示音占位；需要声音或自我介绍时，请使用有权使用的单声道 Ogg/Opus 文件，分别替换 `main/boards/walle-single/k2-dance.ogg`、`k3-birthday.ogg`、`k4-intro.ogg` 后重新编译。提示音不包含原项目中的电影音效或个人介绍。

## 调试与安全

首次只上逻辑电源，确认电压与引脚后连接 ESP32；逐个验证音频、OLED、PCA9685 和舵机，电机测试时架空履带。实际舵机角度、方向、限位和电机接线依机械结构而异。外部电源与 USB 同时连接前请确认供电隔离。详细接线和测试见仓库 `hardware/pcb-v1/`。

上游许可见 [LICENSE](LICENSE)。
