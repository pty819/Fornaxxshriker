import { invoke } from '@tauri-apps/api/core';
import {paintIirAnalysis, type AnalysisMode, type IirAnalysis} from './analysis_plot';
import './style.css';

const types = {
  peak: '参数均衡', low_shelf: '低架', high_shelf: '高架',
  low_pass: '二阶低通', high_pass: '二阶高通',
  notch: '陷波', band_pass: '带通', all_pass: '全通',
  butterworth_low_pass: 'Butterworth 低通', butterworth_high_pass: 'Butterworth 高通',
  linkwitz_riley_low_pass: 'Linkwitz–Riley 低通', linkwitz_riley_high_pass: 'Linkwitz–Riley 高通',
  raw: '自定义 biquad',
} as const;
type Band = {
  type: keyof typeof types; hz: number; q: number; db: number; enabled: boolean;
  order?: number; design_rate?: number; coefficients?: number[];
};
type Channel = 'left' | 'right';
type Compressor = {enabled: boolean; threshold_db: number; ratio: number; attack_ms: number; release_ms: number; makeup_db: number};
type Polarity = {left: boolean; right: boolean};
type Profile = {version: number; name: string; bypass: boolean; preamp_db: number; left: Band[]; right: Band[];
  compressor?: Compressor; polarity?: Polarity};
type Status = {profile: Profile; revision: number; active_revision: number; saved_revision: number; sample_rate: number; required_sample_rate: number; iir_design: number; dynamics: boolean; gain_reduction_db: number; storage_available: boolean};
type Port = {path: string; name: string};
type Curve = {
  hz: number[]; left: number[]; right: number[]; left_phase: number[]; right_phase: number[];
  sections: [number, number]; required_sample_rate: number | null; rate_mismatch: boolean;
  isolated: {magnitude: number[]; phase: number[]} | null;
};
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
let responseBand: Band | undefined;
let iirAnalysis: IirAnalysis | undefined;
let selected: Band | undefined;
let drag: {band: Band; pointer: number; dx: number; dy: number} | undefined;
let previewJob = 0;
let previewTimer: number | undefined;
let liveTimer: number | undefined;
let appliedSignature = '';
const signature = () => JSON.stringify(profile);

const isButterworth = (band: Band) => band.type.startsWith('butterworth');
const isLinkwitzRiley = (band: Band) => band.type.startsWith('linkwitz');
const sections = (band: Band) => isButterworth(band) ? Math.ceil((band.order ?? 2) / 2) :
  isLinkwitzRiley(band) ? 2 * Math.ceil((band.order ?? 4) / 4) : 1;
const sectionCount = (bands: Band[]) => bands.reduce((total, band) => total + (band.enabled ? sections(band) : 0), 0);
const needsFirmwareUpdate = () => !!board && (
  board.iir_design < 2 && [...profile.left, ...profile.right].some(band =>
    !['peak', 'low_shelf', 'high_shelf', 'low_pass', 'high_pass'].includes(band.type)) ||
  !board.dynamics && !!(profile.compressor?.enabled || profile.polarity?.left || profile.polarity?.right)
);
const signalRates = [44100, 48000, 88200, 96000];
const canChangeGain = (band: Band) => ['peak', 'low_shelf', 'high_shelf'].includes(band.type);
const canChangeQ = (band: Band) => band.type !== 'raw' && !isButterworth(band) && !isLinkwitzRiley(band);
const selectedBand = () => selected && profile[channel].includes(selected) ? selected : undefined;
const amplitudeMode = () => select('plot-mode').value === 'magnitude';
function analysisMode(): AnalysisMode | undefined {
  const mode = select('plot-mode').value;
  return mode === 'poles' || mode === 'delay' || mode === 'impulse' ? mode : undefined;
}
const defaultCompressor = (): Compressor => ({
  enabled: false, threshold_db: -18, ratio: 4, attack_ms: 10, release_ms: 100, makeup_db: 0,
});
const compressorFields = {
  'comp-threshold': 'threshold_db', 'comp-ratio': 'ratio', 'comp-attack': 'attack_ms',
  'comp-release': 'release_ms', 'comp-makeup': 'makeup_db',
} as const;

function renderDynamics() {
  const comp = profile.compressor ?? defaultCompressor();
  input('compressor-enabled').checked = comp.enabled;
  for (const [id, key] of Object.entries(compressorFields)) {
    input(id).value = String(comp[key]);
    input(id).disabled = !comp.enabled;
  }
  input('invert-left').checked = profile.polarity?.left ?? false;
  input('invert-right').checked = profile.polarity?.right ?? false;
}

function updateSelection() {
  const band = selectedBand();
  const index = band ? profile[channel].indexOf(band) : -1;
  for (const row of byId('bands').querySelectorAll<HTMLTableRowElement>('tr[data-index]')) {
    row.classList.toggle('picked', Number(row.dataset.index) === index);
  }
  button('whole-chain').hidden = !analysisMode() || !band;
  byId('picked-band').textContent = band
    ? `${channel === 'left' ? '左' : '右'} #${index + 1} · ${types[band.type]}${band.type === 'raw' ? '' : ` · ${band.hz} Hz`}${canChangeGain(band) ? ` · ${band.db} dB` : ''}${canChangeQ(band) ? ` · Q ${band.q}` : ''}${band.enabled ? '' : ' · 已停用'}${analysisMode() ? '' : ' · 橙色虚线'}`
    : '';
}

function pick(band?: Band) {
  if (band === selected) return;
  selected = band;
  updateSelection();
  draw();
  requestPreview();
}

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
  button('apply').disabled = busy || !board || needsFirmwareUpdate();
  button('live').disabled = !board;
  button('live').setAttribute('aria-pressed', String(live));
  byId('live-state').textContent = live ? '开' : '关';
  button('save').disabled = busy || !board?.storage_available || signature() !== appliedSignature ||
    board.saved_revision === board.revision;
  button('add').disabled = profile[channel].length >= 15;
  const usage = [sectionCount(profile.left), sectionCount(profile.right)];
  byId('section-count').textContent = `左 ${usage[0]}/15 · 右 ${usage[1]}/15 节`;
  byId('section-count').classList.toggle('error', usage.some(count => count > 15));
  if (!board) {
      byId('reduction').textContent = '增益衰减 · 未连接';
    byId('device-status').textContent = '离线编辑可用';
    return;
  }
  byId('reduction').textContent = board.dynamics ?
    `增益衰减 ${board.gain_reduction_db.toFixed(1)} dB` : '增益衰减 · 需新版固件';
  const progress = needsFirmwareUpdate() ? '当前配置需要新版固件' :
    board.required_sample_rate && board.required_sample_rate !== board.sample_rate ?
      `已静音 · 自定义系数需 ${board.required_sample_rate / 1000} kHz` :
      board.active_revision === board.revision ? '已生效' : '待下个音频块生效';
  const saved = board.saved_revision === board.revision ? '已保存到设备' :
    board.storage_available ? '未保存到设备' : '板载存储不可用';
  byId('device-status').textContent = `${board.sample_rate / 1000} kHz · ${board.profile.name} · ${progress} · ${saved}`;
}

function edited() {
  updateControls();
  updateSelection();
  draw();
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
  renderDynamics();
  for (const tab of ['left', 'right'] as const) {
    button(tab).setAttribute('aria-pressed', String(channel === tab));
  }
  button('copy').textContent = channel === 'left' ? '复制到右声道' : '复制到左声道';
  const bands = byId('bands');
  bands.replaceChildren();
  byId('empty').hidden = profile[channel].length !== 0;
  profile[channel].forEach((band, i) => {
    const row = document.createElement('tr');
    row.dataset.index = String(i);
    row.addEventListener('focusin', () => pick(band));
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
      if (isButterworth(band)) band.order = 2;
      else if (isLinkwitzRiley(band)) band.order = 4;
      else delete band.order;
      if (band.type === 'raw') {
        band.design_rate = Number(select('rate').value);
        band.coefficients = [1, 0, 0, 0, 0];
      } else {
        delete band.design_rate;
        delete band.coefficients;
      }
      renderEditor();
      edited();
    };
    cell(type);
    function numberField(key: 'hz' | 'q' | 'db', min: number, max: number, step: number, name: string) {
      const value = document.createElement('input');
      value.type = 'number';
      value.min = String(min);
      value.max = String(max);
      value.step = String(step);
      value.value = String(band[key]);
      value.dataset.param = key;
      value.setAttribute('aria-label', `滤波器 ${i + 1} ${name}`);
      value.oninput = () => { band[key] = value.valueAsNumber; edited(); };
      cell(value);
    }
    function placeholder(label = '—') {
      const value = document.createElement('span');
      value.className = 'dim';
      value.textContent = label;
      cell(value);
    }
    if (band.type === 'raw') {
      const rate = document.createElement('select');
      rate.setAttribute('aria-label', `滤波器 ${i + 1} 设计采样率`);
      for (const value of signalRates) rate.add(new Option(`${value / 1000} kHz`, String(value)));
      rate.value = String(band.design_rate);
      rate.onchange = () => { band.design_rate = Number(rate.value); edited(); };
      cell(rate);
      placeholder();
      placeholder('1 节');
    } else {
      numberField('hz', 10, 20000, 1, '频率');
      if (isButterworth(band) || isLinkwitzRiley(band)) {
        const order = document.createElement('select');
        order.setAttribute('aria-label', `滤波器 ${i + 1} 阶数`);
        const orders = isButterworth(band) ? [1, 2, 3, 4, 5, 6, 7, 8] : [2, 4, 8];
        for (const value of orders) order.add(new Option(`${value} 阶 · ${6 * value} dB/oct`, String(value)));
        order.value = String(band.order);
        const cost = document.createElement('span');
        cost.className = 'dim';
        cost.textContent = `${sections(band)} 节`;
        order.onchange = () => {
          band.order = Number(order.value);
          cost.textContent = `${sections(band)} 节`;
          edited();
        };
        cell(order);
        cell(cost);
      } else {
        numberField('q', 0.1, 20, 0.01, 'Q');
        if (['peak', 'low_shelf', 'high_shelf'].includes(band.type)) numberField('db', -24, 12, 0.1, '增益');
        else placeholder();
      }
    }
    const remove = document.createElement('button');
    remove.className = 'remove';
    remove.textContent = '删除';
    remove.setAttribute('aria-label', `删除滤波器 ${i + 1}`);
    remove.onclick = () => { profile[channel].splice(i, 1); renderEditor(); edited(); };
    cell(remove);
    bands.append(row);
    if (band.type === 'raw' && band.coefficients) {
      const detail = document.createElement('tr');
      detail.addEventListener('focusin', () => pick(band));
      const fields = detail.insertCell();
      fields.colSpan = 6;
      const strip = document.createElement('div');
      strip.className = 'biquad-fields';
      const names = ['b0', 'b1', 'b2', 'a1', 'a2'];
      const coefficients = band.coefficients;
      names.forEach((name, index) => {
        const label = document.createElement('label');
        label.textContent = name;
        const value = document.createElement('input');
        value.type = 'number';
        value.step = 'any';
        value.min = '-32';
        value.max = '32';
        value.value = String(coefficients[index]);
        value.setAttribute('aria-label', `滤波器 ${i + 1} ${name}`);
        value.oninput = () => { coefficients[index] = value.valueAsNumber; edited(); };
        label.append(value);
        strip.append(label);
      });
      const denominator = document.createElement('span');
      denominator.className = 'dim';
      denominator.textContent = '分母 1 + a1·z⁻¹ + a2·z⁻²';
      strip.append(denominator);
      fields.append(strip);
      bands.append(detail);
    }
  });
  updateControls();
  updateSelection();
  draw();
  requestPreview();
}

function plotGeometry() {
  const rect = canvas.getBoundingClientRect();
  const {width, height} = rect;
  const left = 53, right = width - 20, top = 15, bottom = height - 30;
  const phase = !amplitudeMode();
  const span = Math.log10(2000);
  return {
    rect, width, height, left, right, top, bottom,
    x: (hz: number) => left + Math.log10(hz / 10) / span * (right - left),
    y: (value: number) => top + (phase ? (180 - value) / 360 : (18 - value) / 54) * (bottom - top),
    hz: (x: number) => Math.round(clamp(10 * 10 ** ((x - left) / (right - left) * span), 10, 20000) * 10) / 10,
    db: (y: number) => Math.round(clamp(18 - 54 * (y - top) / (bottom - top), -24, 12) * 10) / 10,
  };
}

function clamp(value: number, min: number, max: number) {
  return Math.max(min, Math.min(max, value));
}

function graphNodes(plot: ReturnType<typeof plotGeometry>) {
  return profile[channel].flatMap((band, index) => {
    const db = canChangeGain(band) ? band.db : 0;
    return band.type !== 'raw' && Number.isFinite(band.hz) && band.hz >= 10 && band.hz <= 20000 &&
      Number.isFinite(db) && db >= -36 && db <= 18
      ? [{band, index, x: plot.x(band.hz), y: plot.y(db)}] : [];
  });
}

function hitNode(plot: ReturnType<typeof plotGeometry>, x: number, y: number) {
  const hits = graphNodes(plot).map(node => ({...node, distance: Math.hypot(x - node.x, y - node.y)}));
  return hits.filter(node => node.distance <= 12)
    .sort((a, b) => a.distance - b.distance || Number(b.band === selected) - Number(a.band === selected))[0];
}

function setBandValue(band: Band, field: 'hz' | 'db' | 'q', value: number) {
  if (band[field] === value) return false;
  band[field] = value;
  const index = profile[channel].indexOf(band);
  const control = byId('bands').querySelector<HTMLInputElement>(`[data-index="${index}"] [data-param="${field}"]`);
  if (control) control.value = String(value);
  return true;
}

canvas.addEventListener('pointerdown', event => {
  if (!amplitudeMode() || event.button !== 0 || drag) return;
  const plot = plotGeometry();
  const x = event.clientX - plot.rect.left, y = event.clientY - plot.rect.top;
  const node = hitNode(plot, x, y);
  if (!node) return;
  pick(node.band);
  drag = {band: node.band, pointer: event.pointerId, dx: node.x - x, dy: node.y - y};
  canvas.setPointerCapture(event.pointerId);
  canvas.style.cursor = 'grabbing';
});

canvas.addEventListener('pointermove', event => {
  if (!amplitudeMode()) return;
  const plot = plotGeometry();
  const x = event.clientX - plot.rect.left, y = event.clientY - plot.rect.top;
  if (!drag) {
    canvas.style.cursor = hitNode(plot, x, y) ? 'grab' : 'crosshair';
    return;
  }
  if (drag.pointer !== event.pointerId || !profile[channel].includes(drag.band)) return;
  const band = drag.band;
  const moved = setBandValue(band, 'hz', plot.hz(x + drag.dx));
  const adjusted = canChangeGain(band) && setBandValue(band, 'db', plot.db(y + drag.dy));
  if (moved || adjusted) edited();
});

canvas.addEventListener('lostpointercapture', event => {
  if (drag?.pointer !== event.pointerId) return;
  drag = undefined;
  canvas.style.cursor = amplitudeMode() ? 'crosshair' : 'default';
});

canvas.addEventListener('dblclick', event => {
  if (!amplitudeMode() || event.button !== 0) return;
  const plot = plotGeometry();
  const x = event.clientX - plot.rect.left, y = event.clientY - plot.rect.top;
  if (x < plot.left || x > plot.right || y < plot.top || y > plot.bottom || hitNode(plot, x, y)) return;
  addPeak(plot.hz(x), plot.db(y));
});

canvas.addEventListener('wheel', event => {
  if (!amplitudeMode()) return;
  const plot = plotGeometry();
  const node = hitNode(plot, event.clientX - plot.rect.left, event.clientY - plot.rect.top);
  if (!node || !canChangeQ(node.band)) return;
  event.preventDefault();
  pick(node.band);
  const scale = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? 80 : 1;
  const q = Number.isFinite(node.band.q) ? node.band.q : 1;
  const next = clamp(q * Math.exp(-event.deltaY * scale / 400), 0.1, 20);
  if (setBandValue(node.band, 'q', Math.round(next * 1000) / 1000)) edited();
}, {passive: false});

function draw() {
  const plot = plotGeometry();
  const {width, height, left, right, top, bottom, x, y} = plot;
  const ratio = window.devicePixelRatio || 1;
  if (!width || !height) return;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  const context = canvas.getContext('2d');
  if (!context) return;
  const ctx = context;
  ctx.scale(ratio, ratio);
  const mode = analysisMode();
  if (mode) {
    if (iirAnalysis) paintIirAnalysis(ctx, iirAnalysis, mode, width, height);
    return;
  }
  const phase = !amplitudeMode();
  ctx.font = '11px ui-monospace, monospace';
  ctx.textBaseline = 'middle';
  for (const db of phase ? [180, 90, 0, -90, -180] : [18, 12, 6, 0, -6, -12, -24, -36]) {
    ctx.strokeStyle = db === 0 ? '#586153' : '#2d382f';
    ctx.beginPath(); ctx.moveTo(left, y(db)); ctx.lineTo(right, y(db)); ctx.stroke();
    ctx.fillStyle = '#9aab9e';
    ctx.textAlign = 'right';
    ctx.fillText(`${db > 0 ? '+' : ''}${db}${phase ? '°' : ''}`, left - 10, y(db));
  }
  for (const hz of [10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]) {
    ctx.strokeStyle = '#2d382f';
    ctx.beginPath(); ctx.moveTo(x(hz), top); ctx.lineTo(x(hz), bottom); ctx.stroke();
    ctx.fillStyle = '#9aab9e';
    ctx.textAlign = 'center';
    ctx.fillText(hz >= 1000 ? `${hz / 1000}k` : `${hz}`, x(hz), bottom + 15);
  }
  ctx.save();
  ctx.beginPath();
  ctx.rect(left - 1, top - 1, right - left + 2, bottom - top + 2);
  ctx.clip();
  if (response) {
    const curve = response;
    function trace(values: number[], color: string, dash: number[]) {
      if (!values.length) return;
      ctx.setLineDash(dash);
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      curve.hz.forEach((hz, i) => {
        const value = values[i];
        if (!i || (phase && Math.abs(value - values[i - 1]) > 180)) ctx.moveTo(x(hz), y(value));
        else ctx.lineTo(x(hz), y(value));
      });
      ctx.stroke();
    }
    const band = selectedBand();
    if (band && responseBand === band && curve.isolated) {
      trace(phase ? curve.isolated.phase : curve.isolated.magnitude, '#f2ad78', [3, 5]);
    }
    if (!curve.rate_mismatch) {
      trace(phase ? curve.left_phase : curve.left, '#d4ed91', []);
      trace(phase ? curve.right_phase : curve.right, '#8ecbff', [5, 4]);
    }
  }
  ctx.restore();

  if (!phase) {
    const band = selectedBand();
    for (const node of graphNodes(plot)) {
      const current = node.band === band;
      const color = current ? '#f2ad78' : channel === 'left' ? '#d4ed91' : '#8ecbff';
      ctx.beginPath();
      ctx.arc(node.x, node.y, current ? 10 : 8, 0, Math.PI * 2);
      ctx.fillStyle = current ? color : '#18221c';
      ctx.fill();
      ctx.strokeStyle = node.band.enabled ? color : '#829187';
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.fillStyle = current ? '#172015' : color;
      ctx.textAlign = 'center';
      ctx.fillText(String(node.index + 1), node.x, node.y);
    }
  }
}

function requestPreview() {
  if (previewTimer !== undefined) return;
  previewTimer = window.setTimeout(async () => {
    previewTimer = undefined;
    const job = ++previewJob;
    const band = selectedBand();
    const selected = band ? {channel: channel === 'left' ? 0 : 1, index: profile[channel].indexOf(band)} : null;
    try {
      const mode = analysisMode();
      if (mode) {
        const channelIndex = channel === 'left' ? 0 : 1;
        const result = await invoke<IirAnalysis>('analyze_iir', {
          profile, sampleRate: Number(select('rate').value), channel: channelIndex, selected,
        });
        if (job !== previewJob || mode !== analysisMode()) return;
        iirAnalysis = result;
        const scope = selected ? `第 ${selected.index + 1} 段` : `${channelIndex ? '右' : '左'}声道整链`;
        byId('headroom').textContent = mode === 'poles'
          ? `${scope} · 最大极点半径 ${result.max_pole_radius.toFixed(7)}`
          : `${scope} · ${mode === 'delay' ? '群延时（ms）' : '冲激响应（前 50 ms）'}`;
        draw();
        return;
      }
      const curve = await invoke<Curve>('preview', {profile, sampleRate: Number(select('rate').value), selected});
      if (job !== previewJob || analysisMode()) return;
      response = curve;
      responseBand = band;
      const peak = Math.max(...curve.left, ...curve.right);
      byId('headroom').textContent = curve.rate_mismatch ?
        `自定义系数需要 ${(curve.required_sample_rate ?? 0) / 1000} kHz；以当前采样率播放会静音` :
        peak > 0.05 ? `最高 +${peak.toFixed(1)} dB，建议留出前置余量` : '线性响应 · 含前置增益和极性';
    } catch (error) {
      if (job !== previewJob) return;
      response = undefined;
      iirAnalysis = undefined;
      byId('headroom').textContent = String(error);
    }
    draw();
  }, 35);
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
  if (!board || busy || needsFirmwareUpdate() || signature() === appliedSignature) return;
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
select('plot-mode').onchange = () => {
  iirAnalysis = undefined;
  byId('plot-hint').textContent = amplitudeMode() ? '双击建点 · 横拖频率 · 竖拖增益 · 滚轮调 Q' :
    analysisMode() ? '在表格选择滤波器，或查看整个声道的 IIR 链。' : '切回幅度图编辑滤波器';
  updateSelection();
  requestPreview();
  canvas.style.cursor = amplitudeMode() ? 'crosshair' : 'default';
  draw();
};
button('whole-chain').onclick = () => pick();
select('ports').onchange = updateControls;
input('name').oninput = () => { profile.name = input('name').value; edited(); };
input('preamp').oninput = () => { profile.preamp_db = input('preamp').valueAsNumber; edited(); };
input('bypass').onchange = () => { profile.bypass = input('bypass').checked; edited(); };
function togglePolarity(channel: Channel, value: boolean) {
  profile.polarity = {...(profile.polarity ?? {left: false, right: false}), [channel]: value};
  edited();
}
input('invert-left').onchange = () => togglePolarity('left', input('invert-left').checked);
input('invert-right').onchange = () => togglePolarity('right', input('invert-right').checked);
input('compressor-enabled').onchange = () => {
  profile.compressor = {...(profile.compressor ?? defaultCompressor()), enabled: input('compressor-enabled').checked};
  renderDynamics();
  edited();
};
for (const [id, key] of Object.entries(compressorFields)) {
  input(id).oninput = () => {
    profile.compressor = {...(profile.compressor ?? defaultCompressor()), [key]: input(id).valueAsNumber};
    edited();
  };
}
button('left').onclick = () => { channel = 'left'; renderEditor(); };
button('right').onclick = () => { channel = 'right'; renderEditor(); };
button('copy').onclick = () => {
  profile[channel === 'left' ? 'right' : 'left'] = structuredClone(profile[channel]); edited();
};
function addPeak(hz = 1000, db = 0) {
  if (profile[channel].length >= 15 || sectionCount(profile[channel]) >= 15) {
    notice('当前声道已达到 15 个滤波器或二阶节的上限。', true);
    return;
  }
  const band: Band = {type: 'peak', hz, q: 1, db, enabled: true};
  profile[channel].push(band);
  profile.bypass = false;
  selected = band;
  renderEditor();
  edited();
}
button('add').onclick = () => addPeak();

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
