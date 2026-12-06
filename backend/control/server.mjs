import {createServer} from 'node:http';
import {readFileSync} from 'node:fs';
import {randomBytes} from 'node:crypto';
import mqtt from 'mqtt';

const html = readFileSync(new URL('./index.html', import.meta.url));
const records = JSON.parse(readFileSync(process.env.WALLE_DEVICES_FILE, 'utf8'));
const devices = new Map();
const devicesByMac = new Map();
const managerApi = process.env.WALLE_MANAGER_API;
const publicControlUrl = (process.env.WALLE_CONTROL_PUBLIC_URL || "https://example.com/control/").replace(/\/?$/, "/");
const names = new Set();
for (const record of records) {
  const {id, username, password, broker} = record;
  if (typeof id !== 'string' || !/^[a-zA-Z0-9_-]{24,40}$/.test(id) ||
      typeof username !== 'string' || !/^walle-[a-zA-Z0-9_-]{1,64}$/.test(username) ||
      typeof password !== 'string' || !password ||
      !['mqtts:', 'wss:'].includes(new URL(broker).protocol) ||
      devices.has(id) || names.has(username)) {
    throw new Error('Invalid or duplicate device configuration');
  }
  names.add(username);
  devices.set(id, record);
  if (record.macAddress !== undefined) {
    const mac = String(record.macAddress).toLowerCase();
    if (!/^([0-9a-f]{2}:){5}[0-9a-f]{2}$/.test(mac) || devicesByMac.has(mac))
      throw new Error('Invalid or duplicate device MAC address');
    devicesByMac.set(mac, record);
  }
}

const drive = {forward: [100, 100], back: [-100, -100],
  left: [-100, 100], right: [100, -100]};
const ranges = new Map([[1,[10,170]],[2,[10,170]],[3,[40,80]],
  [4,[100,140]],[5,[10,170]],[6,[40,100]],[7,[85,170]]]);
const sessions = new Map();
const connections = new Map();
let attempts = 0;
setInterval(() => { attempts = 0; }, 60000).unref();
setInterval(() => {
  for (const [token, session] of sessions)
    if (session.expires < Date.now()) sessions.delete(token);
}, 60000).unref();

function connect(device) {
  if (connections.has(device.id)) return connections.get(device.id);
  const prefix = `walle/devices/${device.username}/motion/`;
  const client = mqtt.connect(device.broker, {
    username: device.username, password: device.password, connectTimeout: 5000,
    queueQoSZero: false, rejectUnauthorized: true
  });
  const state = {client, prefix, online: false};
  client.on('connect', () => client.subscribe(prefix + 'status'));
  client.on('close', () => { state.online = false; });
  client.on('error', () => { state.online = false; });
  client.on('message', (topic, body) => {
    if (topic === prefix + 'status') state.online = body.toString() === 'online';
  });
  connections.set(device.id, state);
  return state;
}

async function readJson(request) {
  let length = 0;
  const chunks = [];
  for await (const chunk of request) {
    length += chunk.length;
    if (length > 1024) throw new Error('Request too large');
    chunks.push(chunk);
  }
  const value = JSON.parse(Buffer.concat(chunks));
  if (!value || Array.isArray(value) || typeof value !== 'object') throw new Error('Invalid body');
  return value;
}

createServer(async (request, response) => {
  response.setHeader('Cache-Control', 'no-store');
  response.setHeader('X-Content-Type-Options', 'nosniff');
  const json = (status, data) => {
    response.writeHead(status, {'Content-Type': 'application/json; charset=utf-8'});
    response.end(JSON.stringify(data));
  };
  if (request.method === 'GET' && request.url === '/') {
    response.writeHead(200, {'Content-Type':'text/html; charset=utf-8'});
    return response.end(html);
  }
  if (request.method !== 'POST' ||
      !['/api/connect','/api/status','/api/control','/api/admin/link'].includes(request.url))
    return json(404, {error:'页面不存在'});
  if (request.headers['content-type'] !== 'application/json')
    return json(415, {error:'请求格式错误'});
  try {
    const body = await readJson(request);
    if (request.url === '/api/admin/link') {
      if (!managerApi) return json(503, {error:'遥控绑定服务未配置'});
      const authorization = request.headers.authorization;
      if (!authorization?.startsWith('Bearer ')) return json(401, {error:'请登录智控台'});
      if (typeof body.agentId !== 'string' || !/^[A-Za-z0-9_:-]{1,128}$/.test(body.agentId))
        return json(400, {error:'智能体 ID 无效'});
      if (typeof body.deviceId !== 'string' || !body.deviceId.trim() || body.deviceId.length > 128)
        return json(400, {error:'设备记录 ID 无效'});
      let result;
      try {
        const upstream = await fetch(managerApi.replace(/\/$/, '') + '/device/bind/' + encodeURIComponent(body.agentId),
          {headers:{Authorization:authorization}, redirect:'error', signal:AbortSignal.timeout(4000)});
        result = await upstream.json();
      } catch {
        return json(502, {error:'无法核对智控台设备权限'});
      }
      if (result.code !== 0 || !Array.isArray(result.data))
        return json(403, {error:'无法读取当前账号的设备'});
      const owned = result.data.find(row => String(row.id) === body.deviceId);
      if (!owned) return json(403, {error:'无权访问此设备'});
      const rawMac = String(owned.macAddress ?? '').trim().replace(/[:-]/g, '').toLowerCase();
      if (!/^[0-9a-f]{12}$/.test(rawMac))
        return json(400, {error:'后台设备记录缺少有效 MAC 地址'});
      const mac = rawMac.match(/../g).join(':');
      const device = devicesByMac.get(mac);
      if (!device) return json(404, {error:'此瓦力尚未绑定遥控账号'});
      return json(200, {url:publicControlUrl + '#id=' + encodeURIComponent(device.id)});
    }
    if (request.url === '/api/connect') {
      if (++attempts > 30) return json(429, {error:'尝试次数过多，请稍后再试'});
      const device = devices.get(body.id);
      if (!device) return json(401, {error:'专属 ID 无效'});
      const token = randomBytes(32).toString('hex');
      connect(device);
      sessions.set(token, {device, expires: Date.now() + 3600000, lastCommand: 0});
      return json(200, {token, name: device.name || '瓦力'});
    }
    const session = sessions.get(request.headers.authorization?.slice(7));
    if (!session || session.expires < Date.now())
      return json(401, {error:'请重新连接'});
    const {client, prefix, online} = connect(session.device);
    if (request.url === '/api/status') return json(200, {online: client.connected && online});
    if (!client.connected || !online) return json(503, {error:'设备离线'});
    let topic, payload;
    if (body.action === 'stop') {
      topic = 'stop';
      payload = {};
    } else {
      const now = Date.now();
      if (now - session.lastCommand < 100) return json(429, {error:'操作太快'});
      if (Object.hasOwn(drive, body.action)) {
        const [left, right] = drive[body.action];
        topic = 'drive/set';
        payload = {left, right, duration: 350};
      } else if (body.action === 'servo') {
        const range = ranges.get(body.id);
        if (!range || !Number.isInteger(body.angle) ||
            body.angle < range[0] || body.angle > range[1])
          return json(400, {error:'舵机编号或角度超出范围'});
        topic = 'servo/set';
        payload = {id: body.id, angle: body.angle};
      } else return json(400, {error:'未知操作'});
      session.lastCommand = now;
    }
    client.publish(prefix + topic, JSON.stringify(payload), {qos:0, retain:false},
      (error) => {
        if (topic === 'drive/set')
          console.info('Drive publish', session.device.username, body.action,
            payload.left, payload.right, payload.duration, error ? 'failed' : 'sent');
        json(error ? 503 : 200, error ? {error:'发送失败'} : {sent:true});
      });
  } catch {
    if (!response.headersSent) json(400, {error:'请求处理失败'});
  }
}).listen(Number(process.env.PORT || 8787), process.env.BIND_HOST || '127.0.0.1');
