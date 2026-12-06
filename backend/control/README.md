# 瓦力遥控台

后台配置按专属 ID 查找设备。持有 ID 即可控制对应设备，应为每台生成独立随机 ID。手机号可以另外作为后台备注。

```sh
node -e "console.log(require('node:crypto').randomBytes(18).toString('base64url'))"
```

把设备清单保存到部署机上的私有文件，权限设为 600。使用实际值替换示例。

```json
[
  {
    "id": "替换为生成的专属ID",
    "name": "客厅瓦力",
    "macAddress": "00:11:22:33:44:55",
    "broker": "wss://example.com/mqtt",
    "username": "walle-livingroom",
    "password": "替换为EMQX密码"
  }
]
```

每台设备使用唯一的 `walle-…` MQTT 账号。升级固件后，在设备的局域网 82 端口设置相同账号和密码。固件和网页使用 `walle/devices/<账号>/motion/` 话题前缀。EMQX 必须为每个账号设置授权，限制它只能发布及订阅自己的前缀，拒绝其他设备话题。

在本目录安装依赖并启动。

```sh
npm install
WALLE_DEVICES_FILE=/绝对路径/devices.json npm start
```

服务默认在 `127.0.0.1:8787`。对外部署时，通过 HTTPS 反向代理到该地址。打开网页后输入专属 ID，设备在线后可以点动底盘或设舵机角度。6、7 号是独立调试行程，试动时先确认另一段机构的姿态。

智控台集成使用设备记录中的 MAC 地址绑定遥控账号。给遥控服务设置
`WALLE_MANAGER_API`，指向智控台管理 API 的基地址，例如
`http://xiaozhi-web:8002/xiaozhi`。在智控台域名上把
`POST /walle-control-admin/link` 转发到遥控服务的
`POST /api/admin/link`。接口用智控台当前登录令牌重新读取该账号的设备列表，
匹配设备 ID 后才返回专属链接。

设置 `WALLE_CONTROL_PUBLIC_URL` 为自己的控制页面 URL（例如 `https://your-domain.example/control/`），用于管理后台生成链接。`example.com` 仅为占位。
