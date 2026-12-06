import {readFileSync, writeFileSync} from 'node:fs';

const [input, vue, output] = process.argv.slice(2);
let bundle = readFileSync(input, 'utf8');
const source = readFileSync(vue, 'utf8');
const method = source.match(/    async handleRemoteControl\(row, copy\) \{[\s\S]*?(?=    handleUnbind\()/)?.[0];
if (!method) throw new Error('Cannot locate source remote control handler');

function insertBefore(anchor, code) {
  const index = bundle.indexOf(anchor);
  if (index < 0 || bundle.indexOf(anchor, index + anchor.length) >= 0)
    throw new Error('Unexpected production device component');
  bundle = bundle.slice(0, index) + code + bundle.slice(index);
}

insertBefore('handleUnbind(e){this.$confirm', method.trim());
const slot = 'key:"operations",fn:function(i){return[';
const unbind = 't("el-button",{attrs:{size:"mini",type:"text"},on:{click:function(t){return e.handleUnbind(i.row.device_id)}}}';
const buttons = [['打开遥控', false], ['复制链接', true]].map(([label, copy]) =>
  `t("el-button",{attrs:{size:"mini",type:"text"},on:{click:function(){return e.handleRemoteControl(i.row,${copy})}}},[e._v(${JSON.stringify(label)})]),`).join('');
if (!bundle.includes(slot + unbind)) throw new Error('Unexpected operations slot');
insertBefore(unbind, buttons);
writeFileSync(output, bundle);
