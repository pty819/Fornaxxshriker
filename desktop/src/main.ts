import { invoke } from '@tauri-apps/api/core';
import './style.css';

const types = {
  peak: '参数均衡', low_shelf: '低架', high_shelf: '高架',
  low_pass: '低通', high_pass: '高通',
} as const;
type Band = {type: keyof typeof types; hz: number; q: number; db: number; enabled: boolean};
type Channel = 'left' | 'right';
type Profile = {version: number; name: string; bypass: boolean; preamp_db: number; left: Band[]; right: Band[]};
type Status = {profile: Profile; revision: number; active_revision: number; saved_revision: number; sample_rate: number; storage_available: boolean};
type Port = {path: string; name: string};
type Curve = {hz: number[]; left: number[]; right: number[]};
const byId = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const input = (id: string) => byId<HTMLInputElement>(id);
const button = (id: string) => byId<HTMLButtonElement>(id);
const select = (id: string) => byId<HTMLSelectElement>(id);
const flat = (): Profile => ({version: 1, name: 'Flat', bypass: true, preamp_db: 0, left: [], right: []});
const canvas = byId<HTMLCanvasElement>('plot');

let profile = flat();
let presets: Profile[] = [];
let channel: Channel = 'left';
let board: Status | undefined;
let live = false;
let busy = false;
let response: Curve | undefined;
let previewJob = 0;
let previewTimer: number | undefined;
let liveTimer: number | undefined;
let appliedSignature = '';
const signature = () => JSON.stringify(profile);

function notice(message = '', error = false) {
  byId('notice').textContent = message;
  byId('notice').classList.toggle('error', error);
}

function updateControls() {
  const connection = byId('connection');
  connection.textContent = board ? '已连接' : '未连接';
  connection.classList.toggle('online', !!board);
  button('connect').textContent = board ? '重新连接' : '连接';
  button('connect').disabled = busy || !select('ports').value;
  button('apply').disabled = busy || !board;
  button('live').disabled = !board;
  button('live').setAttribute('aria-pressed', String(live));
  byId('live-state').textContent = live ? '开' : '关';
  button('save').disabled = busy || !board?.storage_available || signature() !== appliedSignature ||
    board.saved_revision === board.revision;
  button('add').disabled = profile[channel].length >= 15;
  if (!board) {
    byId('device-status').textContent = '离线编辑可用';
    return;
  }
  const progress = board.active_revision === board.revision ? '已生效' : '待下个音频块生效';
  const saved = board.saved_revision === board.revision ? '已保存到设备' :
    board.storage_available ? '未保存到设备' : '板载存储不可用';
  byId('device-status').textContent = `${board.sample_rate / 1000} kHz · ${board.profile.name} · ${progress} · ${saved}`;
}

function edited() {
  updateControls();
  requestPreview();
  if (live) {
    window.clearTimeout(liveTimer);
    liveTimer = window.setTimeout(() => void applyCurrent(), 240);
  }
}

function renderEditor() {
  input('name').value = profile.name;
  input('preamp').value = String(profile.preamp_db);
  input('bypass').checked = profile.bypass;
  for (const tab of ['left', 'right'] as const) {
    button(tab).setAttribute('aria-pressed', String(channel === tab));
  }
  button('copy').textContent = channel === 'left' ? '复制到右声道' : '复制到左声道';
  const bands = byId('bands');
  bands.replaceChildren();
  byId('empty').hidden = profile[channel].length !== 0;
  profile[channel].forEach((band, i) => {
    const row = document.createElement('tr');
    function cell(element: HTMLElement) {
      row.insertCell().append(element);
    }
    const enabled = document.createElement('input');
    enabled.type = 'checkbox';
    enabled.checked = band.enabled;
    enabled.setAttribute('aria-label', `启用滤波器 ${i + 1}`);
    enabled.onchange = () => { band.enabled = enabled.checked; edited(); };
    cell(enabled);
    const type = document.createElement('select');
    type.setAttribute('aria-label', `滤波器 ${i + 1} 类型`);
    for (const [value, label] of Object.entries(types)) {
      type.add(new Option(label, value));
    }
    type.value = band.type;
    type.onchange = () => {
      band.type = type.value as Band['type'];
      renderEditor();
      edited();
    };
    cell(type);
    for (const [key, min, max, step, name] of [
      ['hz', 10, 20000, 1, '频率'], ['q', 0.1, 20, 0.01, 'Q'], ['db', -24, 12, 0.1, '增益'],
    ] as const) {
      const value = document.createElement('input');
      value.type = 'number';
      value.min = String(min);
      value.max = String(max);
      value.step = String(step);
      value.value = String(band[key]);
      value.setAttribute('aria-label', `滤波器 ${i + 1} ${name}`);
      value.disabled = key === 'db' && ['low_pass', 'high_pass'].includes(band.type);
      value.oninput = () => {
        band[key] = Number.isFinite(value.valueAsNumber) ? value.valueAsNumber : NaN;
        edited();
      };
      cell(value);
    }
    const remove = document.createElement('button');
    remove.className = 'remove';
    remove.textContent = '删除';
    remove.setAttribute('aria-label', `删除滤波器 ${i + 1}`);
    remove.onclick = () => { profile[channel].splice(i, 1); renderEditor(); edited(); };
    cell(remove);
    bands.append(row);
  });
  updateControls();
  requestPreview();
}

function draw() {
  const {width, height} = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  if (!width || !height) return;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  ctx.scale(ratio, ratio);
  const left = 53, right = width - 20, top = 15, bottom = height - 30;
  const x = (hz: number) => left + Math.log10(hz / 20) / 3 * (right - left);
  const y = (db: number) => top + (18 - db) / 54 * (bottom - top);
  ctx.font = '11px ui-monospace, monospace';
  ctx.textBaseline = 'middle';
  for (const db of [18, 12, 6, 0, -6, -12, -24, -36]) {
    ctx.strokeStyle = db === 0 ? '#586153' : '#2d382f';
    ctx.beginPath(); ctx.moveTo(left, y(db)); ctx.lineTo(right, y(db)); ctx.stroke();
    ctx.fillStyle = '#9aab9e';
    ctx.textAlign = 'right';
    ctx.fillText(`${db > 0 ? '+' : ''}${db}`, left - 10, y(db));
  }
  for (const hz of [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]) {
    ctx.strokeStyle = '#2d382f';
    ctx.beginPath(); ctx.moveTo(x(hz), top); ctx.lineTo(x(hz), bottom); ctx.stroke();
    ctx.fillStyle = '#9aab9e';
    ctx.textAlign = 'center';
    ctx.fillText(hz >= 1000 ? `${hz / 1000}k` : `${hz}`, x(hz), bottom + 15);
  }
  if (!response) return;
  ctx.save();
  ctx.beginPath(); ctx.rect(left - 1, top - 1, right - left + 2, bottom - top + 2); ctx.clip();
  for (const [ch, color] of [['left', '#d4ed91'], ['right', '#8ecbff']] as const) {
    ctx.setLineDash(ch === 'right' ? [5, 4] : []);
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    response.hz.forEach((hz, i) => {
      if (i) ctx.lineTo(x(hz), y(response![ch][i]));
      else ctx.moveTo(x(hz), y(response![ch][i]));
    });
    ctx.stroke();
  }
  ctx.restore();
}

function requestPreview() {
  const job = ++previewJob;
  window.clearTimeout(previewTimer);
  previewTimer = window.setTimeout(async () => {
    try {
      const curve = await invoke<Curve>('preview', {profile, sampleRate: Number(select('rate').value)});
      if (job !== previewJob) return;
      response = curve;
      const peak = Math.max(...curve.left, ...curve.right);
      byId('headroom').textContent = peak > 0.05 ? `最高 +${peak.toFixed(1)} dB，建议留出前置余量` : '含前置增益 · dB';
    } catch {
      if (job !== previewJob) return;
      response = undefined;
      byId('headroom').textContent = '请检查滤波器参数';
    }
    draw();
  }, 70);
}

function setBoard(value: Status) {
  if (!board || board.sample_rate !== value.sample_rate) {
    select('rate').value = String(value.sample_rate);
    requestPreview();
  }
  board = value;
  updateControls();
}

async function applyCurrent() {
  if (!board || busy || signature() === appliedSignature) return;
  const sent = signature();
  busy = true; updateControls();
  let applied = false;
  try {
    setBoard(await invoke<Status>('apply', {profile: JSON.parse(sent)}));
    appliedSignature = sent;
    applied = true;
    notice('配置已下发。');
  } catch (error) {
    notice(String(error), true);
  } finally {
    busy = false;
    updateControls();
  }
  if (applied && live && signature() !== sent) {
    window.clearTimeout(liveTimer);
    liveTimer = window.setTimeout(() => void applyCurrent(), 240);
  }
}

async function scan() {
  const ports = await invoke<Port[]>('devices');
  const field = select('ports');
  const previous = field.value;
  field.replaceChildren(...ports.map(port => new Option(`${port.name} · ${port.path.split('/').pop()}`, port.path)));
  if (ports.length === 0) field.add(new Option('未发现 USB 控制接口', ''));
  if (ports.some(port => port.path === previous)) field.value = previous;
  updateControls();
}

function showPresets() {
  select('presets').replaceChildren(new Option('选择预设', ''), ...presets.map((p,i) => new Option(p.name, String(i))));
}

button('scan').onclick = () => void scan().catch(error => notice(String(error), true));
button('connect').onclick = async () => {
  busy = true; updateControls();
  try {
    const result = await invoke<Status>('connect', {path: select('ports').value});
    profile = result.profile;
    appliedSignature = signature();
    setBoard(result);
    renderEditor();
    notice('已从设备读取当前配置。');
  } catch (error) {
    board = undefined;
    live = false;
    notice(String(error), true);
  } finally { busy = false; updateControls(); }
};
button('apply').onclick = () => void applyCurrent();
button('live').onclick = () => { live = !live; edited(); };
button('save').onclick = async () => {
  if (!board || signature() !== appliedSignature) return;
  busy = true; updateControls();
  try {
    setBoard(await invoke<Status>('save_to_device', {revision: board.revision}));
    notice('已写入板载 Flash，断电后会恢复。');
  } catch (error) { notice(String(error), true); }
  finally { busy = false; updateControls(); }
};
button('local').onclick = async () => {
  try {
    presets = await invoke<Profile[]>('store_preset', {profile});
    showPresets();
    notice('已保存到本机预设。');
  } catch (error) { notice(String(error), true); }
};
button('import').onclick = () => input('preset-file').click();
input('preset-file').onchange = async () => {
  const field = input('preset-file');
  const file = field.files?.[0];
  field.value = '';
  if (!file) return;
  try {
    profile = await invoke<Profile>('import_profile', {contents: await file.text()});
    renderEditor(); edited();
    notice('配置已导入。');
  } catch (error) { notice(String(error), true); }
};
button('flat').onclick = () => { profile = flat(); renderEditor(); edited(); };
select('presets').onchange = () => {
  if (select('presets').value === '') return;
  profile = structuredClone(presets[Number(select('presets').value)]);
  renderEditor(); edited();
};
select('rate').onchange = requestPreview;
select('ports').onchange = updateControls;
input('name').oninput = () => { profile.name = input('name').value; edited(); };
input('preamp').oninput = () => { profile.preamp_db = input('preamp').valueAsNumber; edited(); };
input('bypass').onchange = () => { profile.bypass = input('bypass').checked; edited(); };
button('left').onclick = () => { channel = 'left'; renderEditor(); };
button('right').onclick = () => { channel = 'right'; renderEditor(); };
button('copy').onclick = () => {
  profile[channel === 'left' ? 'right' : 'left'] = structuredClone(profile[channel]); edited();
};
button('add').onclick = () => {
  if (profile[channel].length >= 15) return;
  profile[channel].push({type: 'peak', hz: 1000, q: 1, db: 0, enabled: true});
  profile.bypass = false;
  renderEditor(); edited();
};

new ResizeObserver(draw).observe(canvas);
renderEditor();
void scan().catch(error => notice(String(error), true));
void invoke<Profile[]>('list_presets').then(value => { presets = value; showPresets(); })
  .catch(error => notice(String(error), true));
let polling = false;
window.setInterval(async () => {
  if (!board || busy || polling) return;
  polling = true;
  try {
    const status = await invoke<Status>('status');
    if (!busy) setBoard(status);
  } catch (error) {
    if (!busy) {
      board = undefined;
      live = false;
      appliedSignature = '';
      updateControls();
      notice(String(error), true);
    }
  } finally { polling = false; }
}, 1300);
