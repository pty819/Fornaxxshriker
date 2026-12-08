type Root = {re: number; im: number};
export type IirAnalysis = {
  sample_rate: number;
  poles: Root[];
  zeros: Root[];
  max_pole_radius: number;
  hz: number[];
  delay_ms: (number | null)[];
  impulse: number[];
};
export type AnalysisMode = 'poles' | 'delay' | 'impulse';

function line(ctx: CanvasRenderingContext2D, x1: number, y1: number, x2: number, y2: number) {
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
}

function plotRoots(ctx: CanvasRenderingContext2D, result: IirAnalysis, width: number, height: number) {
  const mx = width / 2, my = height / 2;
  const scale = Math.min(width, height) / 2.65;
  ctx.strokeStyle = '#4c5f52';
  line(ctx, mx - 1.28 * scale, my, mx + 1.28 * scale, my);
  line(ctx, mx, my - 1.28 * scale, mx, my + 1.28 * scale);
  ctx.setLineDash([4, 4]);
  ctx.beginPath();
  ctx.arc(mx, my, scale, 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#a9b9aa';
  ctx.textAlign = 'center';
  ctx.fillText('−1', mx - scale, my + 15);
  ctx.fillText('+1', mx + scale, my + 15);
  ctx.fillText('实轴', mx + 1.25 * scale + 15, my - 8);
  ctx.fillText('虚轴', mx + 28, my - 1.17 * scale);
  const inside = (root: Root) => Math.abs(root.re) <= 1.25 && Math.abs(root.im) <= 1.25;
  ctx.lineWidth = 2;
  for (const root of result.zeros.filter(inside)) {
    ctx.strokeStyle = '#8ecbff';
    ctx.beginPath();
    ctx.arc(mx + root.re * scale, my - root.im * scale, 6, 0, Math.PI * 2);
    ctx.stroke();
  }
  for (const root of result.poles.filter(inside)) {
    ctx.strokeStyle = '#f2ad78';
    const x = mx + root.re * scale, y = my - root.im * scale;
    line(ctx, x - 5, y - 5, x + 5, y + 5);
    line(ctx, x + 5, y - 5, x - 5, y + 5);
  }
  const outside = [...result.poles, ...result.zeros].filter(root => !inside(root)).length;
  ctx.textAlign = 'left';
  ctx.fillStyle = '#8ecbff';
  ctx.fillText(`○ 零点 ${result.zeros.length}`, 18, 30);
  ctx.fillStyle = '#f2ad78';
  ctx.fillText(`× 极点 ${result.poles.length}`, 18, 50);
  ctx.fillStyle = '#a9b9aa';
  if (outside) ctx.fillText(`${outside} 个点超出视野`, 18, 70);
}

export function paintIirAnalysis(ctx: CanvasRenderingContext2D, result: IirAnalysis,
  mode: AnalysisMode, width: number, height: number) {
  ctx.font = '11px ui-monospace, monospace';
  ctx.textBaseline = 'middle';
  if (mode === 'poles') {
    plotRoots(ctx, result, width, height);
    return;
  }
  const left = 60, right = width - 25, top = 14, bottom = height - 31;
  const impulse = mode === 'impulse';
  const values = impulse ? result.impulse : result.delay_ms;
  const extent = Math.max(impulse ? 0.1 : 0.05, ...values.map(value => Math.abs(value ?? 0)));
  const y = (value: number) => top + (1 - value / extent) * (bottom - top) / 2;
  const x = (value: number) => impulse ? left + value / 50 * (right - left) :
    left + Math.log10(value / 10) / Math.log10(2000) * (right - left);
  ctx.textAlign = 'right';
  ctx.fillStyle = '#a9b9aa';
  for (const value of [-extent, -extent / 2, 0, extent / 2, extent]) {
    const precision = extent < 0.1 ? 3 : extent < 10 ? 2 : 1;
    const mark = value.toFixed(precision);
    ctx.strokeStyle = value === 0 ? '#586153' : '#2d382f';
    line(ctx, left, y(value), right, y(value));
    ctx.fillText(mark, left - 8, y(value));
  }
  ctx.textAlign = 'center';
  const ticks = impulse ? [0, 10, 20, 30, 40, 50] : [10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000];
  for (const tick of ticks) {
    ctx.strokeStyle = '#2d382f';
    line(ctx, x(tick), top, x(tick), bottom);
    const label = impulse ? `${tick} ms` : tick >= 1000 ? `${tick / 1000}k` : String(tick);
    ctx.fillText(label, x(tick), bottom + 15);
  }
  ctx.strokeStyle = '#f2ad78';
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  let started = false;
  values.forEach((value, i) => {
    if (value === null || !Number.isFinite(value)) {
      started = false;
      return;
    }
    const position = impulse ? i * 1000 / result.sample_rate : result.hz[i];
    if (started) ctx.lineTo(x(position), y(value));
    else ctx.moveTo(x(position), y(value));
    started = true;
  });
  ctx.stroke();
}
