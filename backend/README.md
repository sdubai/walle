# 瓦力后台源码

本目录包含项目使用的小智语音服务、管理后台和网页遥控服务。配置文件只提供示例；数据库、设备记录、音频/视频、模型文件、Wi-Fi / MQTT 密码和云密钥不包含在仓库中。

## 目录

- `xiaozhi-server/`：Python 语音服务，包含项目的华为云 SIS TTS、摄像头、模型调用和插件代码。主体来自服务器项目目录，`core/` 与 `plugins_func/` 取自运行中容器的代码快照；不包含运行数据和容器配置。
- `admin/manager-api/`：小智管理后台 Java API。
- `admin/manager-web/`：小智管理后台 Vue 前端，包含设备管理的“打开遥控”和“复制链接”。
- `control/`：Node.js 手机遥控服务，通过 MQTT 将控制指令发给设备。

小智管理后台源码取自本地 `xiaozhi-esp32-server` 工作副本，基于提交 `242a701`；本仓库不保证它与当前线上镜像的所有文件完全一致。源码与部署配置的差异请自行核对。

## 工作流程

语音：ESP32 → WebSocket → 小智语音服务 → ASR / 大模型 / TTS → ESP32。知识库：小智智能体按配置调用 RAGFlow，RAGFlow 和嵌入模型为独立服务，未包含在本仓库。遥控：浏览器 → 遥控服务 → MQTT/EMQX → ESP32。管理后台负责设备和智能体配置。

## 部署前配置

1. 根据上游 [xiaozhi-esp32-server 部署文档](https://github.com/xinnan-tech/xiaozhi-esp32-server)部署小智服务、管理 API、管理网页、MySQL 和 Redis；不同组件版本须相互匹配。
2. 参考 `xiaozhi-server/config.example.yaml` 与 `.env.example`，在部署环境配置数据库、模型、华为云 TTS 与设备连接。`YOUR_VALUE`、`example.com` 和示例账号均是占位符。
3. 在 RAGFlow 创建知识库并生成 API Key，在小智后台配置知识库连接；不要将密钥提交到 Git。
4. 在 `control/` 安装依赖，参考其 README 配置私有设备文件、EMQX 凭据、`WALLE_MANAGER_API` 和 `WALLE_CONTROL_PUBLIC_URL`。控制链接需要配合授权与 HTTPS；MQTT 授权按设备隔离。
5. 前端可将 `manager-web/env.development.example`、`env.production.example` 复制为对应的 `.env.*` 文件，并按本地代理配置修改；管理 API 和服务端按各自的依赖与构建流程操作；仓库提供源码，不包含生产数据库或自动一键部署所需的私有配置。

## 来源与许可

小智服务及管理后台基于 [xiaozhi-esp32-server](https://github.com/xinnan-tech/xiaozhi-esp32-server)，保留各目录内的上游许可和第三方许可。项目定制代码与私有配置按实际需要配置；请勿把生产密钥放入版本库。
