// Interactive SVG & HTML math/informatics lab widgets

export function renderUnitCircleSVG(degRaw) {
  const deg = ((Number(degRaw) || 0) % 360 + 360) % 360;
  const rad = (deg * Math.PI) / 180;
  const cosV = Math.cos(rad);
  const sinV = Math.sin(rad);
  const cx = 170, cy = 128, R = 88;
  const px = cx + R * cosV;
  const py = cy - R * sinV;
  const quadNum = deg === 0 || deg === 90 || deg === 180 || deg === 270
    ? 'на оси'
    : deg < 90 ? 'I четверть' : deg < 180 ? 'II четверть' : deg < 270 ? 'III четверть' : 'IV четверть';
  const cosSign = Math.abs(cosV) < 1e-4 ? '0' : cosV > 0 ? '+' : '−';
  const sinSign = Math.abs(sinV) < 1e-4 ? '0' : sinV > 0 ? '+' : '−';
  const arcFlag = deg > 180 ? 1 : 0;
  const arcEndX = cx + 28 * cosV;
  const arcEndY = cy - 28 * sinV;
  const arcPath = deg > 0 && deg < 360
    ? `<path d="M ${cx + 28} ${cy} A 28 28 0 ${arcFlag} 0 ${arcEndX.toFixed(1)} ${arcEndY.toFixed(1)}" fill="none" stroke="#C5F467" stroke-width="2.4" opacity=".85"/>`
    : '';
  const svg = `<svg viewBox="0 0 340 256" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Тригонометрическая окружность">
    <line x1="28" y1="${cy}" x2="312" y2="${cy}" stroke="#6E7AAE" stroke-width="1.6"/>
    <line x1="${cx}" y1="16" x2="${cx}" y2="240" stroke="#6E7AAE" stroke-width="1.6"/>
    <text x="306" y="${cy - 8}" font-size="11" font-weight="700" fill="#9AA3CE">cos (x)</text>
    <text x="${cx + 8}" y="24" font-size="11" font-weight="700" fill="#9AA3CE">sin (y)</text>
    <circle cx="${cx}" cy="${cy}" r="${R}" fill="rgba(49,92,255,.1)" stroke="#7EA4FF" stroke-width="2.4"/>
    <text x="${cx + 38}" y="${cy - 34}" font-size="11" font-weight="800" fill="${deg > 0 && deg < 90 ? '#C5F467' : '#5E6B9C'}">I</text>
    <text x="${cx - 46}" y="${cy - 34}" font-size="11" font-weight="800" fill="${deg > 90 && deg < 180 ? '#C5F467' : '#5E6B9C'}">II</text>
    <text x="${cx - 48}" y="${cy + 42}" font-size="11" font-weight="800" fill="${deg > 180 && deg < 270 ? '#C5F467' : '#5E6B9C'}">III</text>
    <text x="${cx + 36}" y="${cy + 42}" font-size="11" font-weight="800" fill="${deg > 270 && deg < 360 ? '#C5F467' : '#5E6B9C'}">IV</text>
    ${arcPath}
    <line x1="${px.toFixed(1)}" y1="${py.toFixed(1)}" x2="${px.toFixed(1)}" y2="${cy}" stroke="#12B886" stroke-width="2.2" stroke-dasharray="4 3"/>
    <line x1="${px.toFixed(1)}" y1="${py.toFixed(1)}" x2="${cx}" y2="${py.toFixed(1)}" stroke="#FF9E64" stroke-width="2.2" stroke-dasharray="4 3"/>
    <line x1="${cx}" y1="${cy}" x2="${px.toFixed(1)}" y2="${py.toFixed(1)}" stroke="#C5F467" stroke-width="3"/>
    <circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="6" fill="#C5F467" stroke="#0B1230" stroke-width="2"/>
  </svg>`;
  const fmt = (v) => (Math.abs(v) < 1e-4 ? '0' : v.toFixed(2));
  return {
    svg,
    info: `${quadNum} · cos(${deg}°) = ${fmt(cosV)} (${cosSign}) · sin(${deg}°) = ${fmt(sinV)} (${sinSign})`
  };
}

// =========================================================================
// SVG Geometry & Scaling Widget (for math-4, math-6, oge-math-3)
// =========================================================================
export function renderGeometrySVG(aRaw, bRaw, kRaw) {
  const a = Math.max(1, Number(aRaw) || 3);
  const b = Math.max(1, Number(bRaw) || 4);
  const k = Math.max(1, Number(kRaw) || 2);
  const c = Math.sqrt(a * a + b * b);
  const area = (a * b) / 2;
  const maxLeg = Math.max(a, b, 1);
  const scale = 128 / maxLeg;
  const triW = b * scale;
  const triH = a * scale;
  const x0 = 36, y0 = 198;
  const sinA = a / c;
  const cosA = b / c;
  const tgA = a / b;
  const svg = `<svg viewBox="0 0 380 236" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Треугольник Пифагора и тригонометрия угла A">
    <polygon points="${x0},${y0} ${(x0 + triW).toFixed(1)},${y0} ${x0},${(y0 - triH).toFixed(1)}" fill="rgba(49,92,255,.22)" stroke="#7EA4FF" stroke-width="2.6" stroke-linejoin="round"/>
    <rect x="${x0}" y="${y0 - 12}" width="12" height="12" fill="none" stroke="#C5F467" stroke-width="2"/>
    <path d="M ${(x0 + triW - 22).toFixed(1)} ${y0} A 22 22 0 0 0 ${(x0 + triW - 22 * (b / c)).toFixed(1)} ${(y0 - 22 * (a / c)).toFixed(1)}" fill="rgba(255,180,92,.25)" stroke="#FFB45C" stroke-width="2.4"/>
    <text x="${(x0 + triW - 34).toFixed(1)}" y="${y0 - 6}" font-size="11" font-weight="800" fill="#FFB45C">∠A</text>
    <text x="${x0 - 10}" y="${(y0 - triH / 2 - 4).toFixed(1)}" text-anchor="end" font-size="11.5" font-weight="800" fill="#FF8585">a=${a}</text>
    <text x="${x0 - 10}" y="${(y0 - triH / 2 + 10).toFixed(1)}" text-anchor="end" font-size="8.5" font-weight="700" fill="#FFA8A8">против.</text>
    <text x="${(x0 + triW / 2).toFixed(1)}" y="${y0 + 16}" text-anchor="middle" font-size="11.5" font-weight="800" fill="#4DE2B3">b=${b} (прилеж.)</text>
    <text x="${(x0 + triW / 2 + 14).toFixed(1)}" y="${(y0 - triH / 2 - 4).toFixed(1)}" font-size="11.5" font-weight="800" fill="#C5F467">c=${c % 1 === 0 ? c : c.toFixed(2)}</text>

    <rect x="218" y="20" width="146" height="196" rx="14" fill="rgba(255,255,255,.045)" stroke="rgba(255,255,255,.12)"/>
    <text x="291" y="42" text-anchor="middle" font-size="10.5" font-weight="800" fill="#FFB45C">УГОЛ ∠A И МАСШТАБ k=${k}</text>
    <text x="232" y="66" font-size="11.5" font-weight="700" fill="#E9ECFF">sin A = a/c = <tspan fill="#FF8585">${sinA.toFixed(2)}</tspan></text>
    <text x="232" y="86" font-size="11.5" font-weight="700" fill="#E9ECFF">cos A = b/c = <tspan fill="#4DE2B3">${cosA.toFixed(2)}</tspan></text>
    <text x="232" y="106" font-size="11.5" font-weight="700" fill="#E9ECFF">tg A = a/b = <tspan fill="#C5F467">${tgA.toFixed(2)}</tspan></text>
    <line x1="230" y1="118" x2="352" y2="118" stroke="rgba(255,255,255,.12)"/>
    <text x="232" y="140" font-size="11" font-weight="700" fill="#E9ECFF">Площадь (k²)</text>
    <text x="350" y="140" text-anchor="end" font-size="12" font-weight="800" fill="#12B886">×${k * k}</text>
    <rect x="232" y="148" width="${Math.min(118, 10 + 3 * k * k)}" height="7" rx="3.5" fill="#12B886"/>
    <text x="232" y="176" font-size="11" font-weight="700" fill="#E9ECFF">Объём (k³)</text>
    <text x="350" y="176" text-anchor="end" font-size="12" font-weight="800" fill="#C5F467">×${k * k * k}</text>
    <rect x="232" y="184" width="${Math.min(118, 8 + k * k * k * 0.9)}" height="7" rx="3.5" fill="#C5F467"/>
  </svg>`;
  return {
    svg,
    info: `c = ${c % 1 === 0 ? c : c.toFixed(2)} · sin A = ${sinA.toFixed(2)} · cos A = ${cosA.toFixed(2)} · tg A = ${tgA.toFixed(2)} · S = ${area % 1 === 0 ? area : area.toFixed(1)}`
  };
}

// =========================================================================
// SVG Weighted Graph Shortest-Path Widget (for inf-6, oge-inf-4)
// =========================================================================
export function renderGraphWidgetSVG(wRaw) {
  const w = {
    ab: Math.max(1, Number(wRaw?.ab) || 3),
    bc: Math.max(1, Number(wRaw?.bc) || 2),
    ac: Math.max(1, Number(wRaw?.ac) || 7),
    cd: Math.max(1, Number(wRaw?.cd) || 3),
    bd: Math.max(1, Number(wRaw?.bd) || 6)
  };
  const paths = [
    { label: 'A → B → D', edges: ['ab', 'bd'], cost: w.ab + w.bd },
    { label: 'A → C → D', edges: ['ac', 'cd'], cost: w.ac + w.cd },
    { label: 'A → B → C → D', edges: ['ab', 'bc', 'cd'], cost: w.ab + w.bc + w.cd },
    { label: 'A → C → B → D', edges: ['ac', 'bc', 'bd'], cost: w.ac + w.bc + w.bd }
  ];
  paths.sort((x, y) => x.cost - y.cost);
  const best = paths[0];
  const bestSet = new Set(best.edges);
  const nodes = {
    A: { x: 54, y: 118 },
    B: { x: 190, y: 46 },
    C: { x: 190, y: 190 },
    D: { x: 326, y: 118 }
  };
  const edges = [
    { key: 'ab', u: 'A', v: 'B', lx: 114, ly: 72 },
    { key: 'ac', u: 'A', v: 'C', lx: 114, ly: 164 },
    { key: 'bc', u: 'B', v: 'C', lx: 214, ly: 118 },
    { key: 'bd', u: 'B', v: 'D', lx: 266, ly: 72 },
    { key: 'cd', u: 'C', v: 'D', lx: 266, ly: 164 }
  ];
  const edgeSvg = edges.map((e) => {
    const p1 = nodes[e.u], p2 = nodes[e.v];
    const on = bestSet.has(e.key);
    const stroke = on ? '#C5F467' : '#5E6B9C';
    const sw = on ? 4.2 : 2.2;
    const textCol = on ? '#0B1230' : '#E9ECFF';
    const pillFill = on ? '#C5F467' : '#1A254E';
    return `<line x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}" stroke="${stroke}" stroke-width="${sw}" stroke-linecap="round" ${on ? '' : 'opacity=".78"'}/>`
      + `<rect x="${e.lx - 13}" y="${e.ly - 11}" width="26" height="22" rx="7" fill="${pillFill}" stroke="${on ? '#C5F467' : 'rgba(255,255,255,.18)'}" stroke-width="1"/>`
      + `<text x="${e.lx}" y="${e.ly + 4}" text-anchor="middle" font-size="12" font-weight="800" fill="${textCol}" font-family="monospace">${w[e.key]}</text>`;
  }).join('');
  const nodeSvg = Object.entries(nodes).map(([name, pos]) => {
    const isEnd = name === 'A' || name === 'D';
    const inBest = best.label.includes(name);
    return `<circle cx="${pos.x}" cy="${pos.y}" r="20" fill="${isEnd ? '#315CFF' : '#121C42'}" stroke="${inBest ? '#C5F467' : '#7EA4FF'}" stroke-width="${inBest ? 3 : 2}"/>`
      + `<text x="${pos.x}" y="${pos.y + 5}" text-anchor="middle" font-size="14" font-weight="800" fill="#FFFFFF">${name}</text>`;
  }).join('');
  const svg = `<svg viewBox="0 0 380 236" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Взвешенный граф и кратчайший путь от A до D">
    <text x="190" y="19" text-anchor="middle" font-size="11" font-weight="800" fill="#9AA3CE">КРАТЧАЙШИЙ ПУТЬ A → D</text>
    ${edgeSvg}
    ${nodeSvg}
  </svg>`;
  const alt = paths.slice(1).map((p) => `${p.label.replaceAll(' → ', '')}=${p.cost}`).join(', ');
  return {
    svg,
    info: `Минимум: ${best.label} = ${best.cost} (остальные: ${alt})`,
    bestLabel: `${best.label} = ${best.cost}`
  };
}

// =========================================================================
// SVG Euler / Venn Circles Widget (for oge-inf-7)
// =========================================================================
export function renderVennWidgetSVG(aRaw, bRaw, abRaw) {
  const a = Math.max(20, Math.round(Number(aRaw) || 220));
  const b = Math.max(20, Math.round(Number(bRaw) || 180));
  const ab = Math.max(0, Math.min(a, b, Math.round(Number(abRaw) ?? 60)));
  const onlyA = a - ab;
  const onlyB = b - ab;
  const union = a + b - ab;
  const svg = `<svg viewBox="0 0 380 230" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Круги Эйлера для поисковых запросов">
    <text x="116" y="26" text-anchor="middle" font-size="13" font-weight="800" fill="#7EA4FF">Запрос А (${a})</text>
    <text x="264" y="26" text-anchor="middle" font-size="13" font-weight="800" fill="#4DE2B3">Запрос Б (${b})</text>
    <circle cx="144" cy="112" r="72" fill="rgba(49,92,255,.32)" stroke="#7EA4FF" stroke-width="2.6"/>
    <circle cx="236" cy="112" r="72" fill="rgba(18,184,134,.30)" stroke="#4DE2B3" stroke-width="2.6"/>
    <text x="112" y="106" text-anchor="middle" font-size="10" font-weight="700" fill="#CFD6F8">только А</text>
    <text x="112" y="126" text-anchor="middle" font-size="16" font-weight="800" fill="#FFFFFF" font-family="monospace">${onlyA}</text>
    <text x="190" y="106" text-anchor="middle" font-size="10" font-weight="700" fill="#C5F467">А &amp; Б</text>
    <text x="190" y="126" text-anchor="middle" font-size="16" font-weight="800" fill="#C5F467" font-family="monospace">${ab}</text>
    <text x="268" y="106" text-anchor="middle" font-size="10" font-weight="700" fill="#CFD6F8">только Б</text>
    <text x="268" y="126" text-anchor="middle" font-size="16" font-weight="800" fill="#FFFFFF" font-family="monospace">${onlyB}</text>
    <rect x="64" y="192" width="252" height="28" rx="9" fill="rgba(197,244,103,.12)" stroke="rgba(197,244,103,.45)"/>
    <text x="190" y="211" text-anchor="middle" font-size="12.5" font-weight="800" fill="#C5F467" font-family="monospace">|А | Б| = ${a} + ${b} − ${ab} = ${union}</text>
  </svg>`;
  return {
    svg,
    info: `|А | Б| = ${a} + ${b} − ${ab} = ${union} · только А = ${onlyA} · только Б = ${onlyB}`,
    formula: `|А | Б| = ${union}`,
    abClamped: ab
  };
}

// =========================================================================
// SVG Fano Prefix Tree Widget (for inf-10)
// =========================================================================
export function _fanoCleanSet(codes) {
  const out = [];
  for (const raw of (Array.isArray(codes) ? codes : [])) {
    const c = String(raw || '').trim();
    if (!/^[01]{1,3}$/.test(c)) continue;
    const cleaned = out.filter((x) => !x.startsWith(c) && !c.startsWith(x));
    cleaned.push(c);
    out.length = 0;
    out.push(...cleaned);
  }
  return out;
}

export function renderFanoTreeSVG(usedRaw) {
  const used = _fanoCleanSet(usedRaw);
  const usedSet = new Set(used);
  const pos = {
    '': [190, 26],
    '0': [100, 82], '1': [280, 82],
    '00': [54, 144], '01': [146, 144], '10': [234, 144], '11': [326, 144],
    '000': [30, 206], '001': [78, 206], '010': [122, 206], '011': [170, 206],
    '100': [210, 206], '101': [258, 206], '110': [302, 206], '111': [350, 206]
  };
  const allCodes = Object.keys(pos).filter((k) => k !== '');
  const isBlocked = (c) => used.some((u) => c.length > u.length && c.startsWith(u));
  const hasDesc = (c) => used.some((u) => u.length > c.length && u.startsWith(c));
  const isFreeLeaf = (c) => !usedSet.has(c) && !isBlocked(c) && !hasDesc(c);

  let bestCode = '—';
  for (const len of [1, 2, 3]) {
    const found = allCodes.filter((c) => c.length === len && isFreeLeaf(c)).sort()[0];
    if (found) { bestCode = found; break; }
  }
  const kraftNum = used.reduce((acc, c) => acc + (8 >> c.length), 0);

  const edgeSvg = allCodes.map((c) => {
    const p = c.slice(0, -1);
    const [x1, y1] = pos[p];
    const [x2, y2] = pos[c];
    const dead = isBlocked(c) || isBlocked(p);
    const bit = c[c.length - 1];
    const mx = (x1 + x2) / 2 + (bit === '0' ? -7 : 7);
    const my = (y1 + y2) / 2 - 2;
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${dead ? 'rgba(255,255,255,.16)' : c === bestCode ? '#C5F467' : '#6E7AAE'}" stroke-width="${c === bestCode ? 2.8 : 1.7}" ${dead ? 'stroke-dasharray="3 3"' : ''}/>`
      + `<text x="${mx}" y="${my}" text-anchor="middle" font-size="9.5" font-weight="800" fill="${dead ? '#5A6385' : '#CFD6F8'}" font-family="monospace">${bit}</text>`;
  }).join('');

  const nodeSvg = Object.entries(pos).map(([c, [x, y]]) => {
    if (c === '') {
      return `<circle cx="${x}" cy="${y}" r="11" fill="#1C2957" stroke="#7EA4FF" stroke-width="2"/><text x="${x}" y="${y + 4}" text-anchor="middle" font-size="9" font-weight="800" fill="#fff">★</text>`;
    }
    const u = usedSet.has(c);
    const b = isBlocked(c);
    const d = hasDesc(c);
    const best = c === bestCode;
    const fill = u ? '#FF6B6B' : best ? '#C5F467' : b ? '#1B223D' : d ? '#1A2B5E' : '#122942';
    const stroke = u ? '#FFA8A8' : best ? '#C5F467' : b ? 'rgba(255,255,255,.18)' : d ? '#7EA4FF' : '#4DE2B3';
    const tcol = u ? '#FFFFFF' : best ? '#0B1230' : b ? '#657096' : '#E9ECFF';
    const r = c.length === 3 ? 13 : 15;
    return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${best || u ? 2.4 : 1.6}"/>`
      + `<text x="${x}" y="${y + 3.5}" text-anchor="middle" font-size="${c.length === 3 ? 8.5 : 10}" font-weight="800" fill="${tcol}" font-family="monospace">${c}</text>`;
  }).join('');

  const svg = `<svg viewBox="0 0 380 236" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Двоичное дерево условия Фано">
    ${edgeSvg}
    ${nodeSvg}
  </svg>`;
  const info = used.length
    ? `Заняты: ${used.join(', ')} · Сумма Крафта: ${kraftNum}/8 · Мин. свободный код: ${bestCode}`
    : 'Кодов нет — свободен любой 1-битный код: 0 или 1';
  return { svg, info, bestCode, used };
}

// =========================================================================
// SVG Grid Shape Widget (for oge-math-9, КИМ 18)
// =========================================================================
export function renderGridShapeSVG(gsRaw) {
  const kind = ['tri', 'trap', 'rhomb'].includes(gsRaw?.kind) ? gsRaw.kind : 'tri';
  let a = Math.max(2, Math.min(10, Math.round(Number(gsRaw?.a) || 6)));
  const b = Math.max(2, Math.min(10, Math.round(Number(gsRaw?.b) || 4)));
  let h = Math.max(2, Math.min(6, Math.round(Number(gsRaw?.h) || 4)));
  if (kind === 'rhomb') {
    if (a % 2 !== 0) a = Math.max(2, a - 1);
    if (h % 2 !== 0) h = Math.max(2, h - 1);
  }
  const cols = 12, rows = 8, cell = 28, ox = 22, oy = 12;
  const px = (gx) => ox + gx * cell;
  const py = (gy) => oy + (rows - gy) * cell;
  const lines = [];
  for (let x = 0; x <= cols; x++) {
    lines.push(`<line x1="${px(x)}" y1="${py(0)}" x2="${px(x)}" y2="${py(rows)}" stroke="rgba(255,255,255,.12)" stroke-width="1"/>`);
  }
  for (let y = 0; y <= rows; y++) {
    lines.push(`<line x1="${px(0)}" y1="${py(y)}" x2="${px(cols)}" y2="${py(y)}" stroke="rgba(255,255,255,.12)" stroke-width="1"/>`);
  }

  let shapeSvg = '';
  let info = '';
  let formulaChip = '';
  if (kind === 'tri') {
    const xL = Math.floor((cols - a) / 2);
    const xR = xL + a;
    const xTop = xL + Math.max(1, Math.floor(a * 0.6));
    const y0 = 1, y1 = y0 + h;
    const area = (a * h) / 2;
    shapeSvg = `<polygon points="${px(xL)},${py(y0)} ${px(xR)},${py(y0)} ${px(xTop)},${py(y1)}" fill="rgba(49,92,255,.30)" stroke="#7EA4FF" stroke-width="2.6" stroke-linejoin="round"/>`
      + `<line x1="${px(xTop)}" y1="${py(y1)}" x2="${px(xTop)}" y2="${py(y0)}" stroke="#C5F467" stroke-width="2.2" stroke-dasharray="4 3"/>`
      + `<text x="${px((xL + xR) / 2)}" y="${py(y0) + 17}" text-anchor="middle" font-size="12" font-weight="800" fill="#7EA4FF">a = ${a}</text>`
      + `<text x="${px(xTop) + 8}" y="${py((y0 + y1) / 2) + 4}" font-size="12" font-weight="800" fill="#C5F467">h = ${h}</text>`;
    info = `Треугольник: S = (a · h) / 2 = (${a} · ${h}) / 2 = ${area % 1 === 0 ? area : area.toFixed(1)}`;
    formulaChip = `S = ${area % 1 === 0 ? area : area.toFixed(1)}`;
  } else if (kind === 'trap') {
    const y0 = 1, y1 = y0 + h;
    const axL = Math.floor((cols - a) / 2), axR = axL + a;
    const bxL = Math.floor((cols - b) / 2), bxR = bxL + b;
    const area = ((a + b) * h) / 2;
    shapeSvg = `<polygon points="${px(axL)},${py(y0)} ${px(axR)},${py(y0)} ${px(bxR)},${py(y1)} ${px(bxL)},${py(y1)}" fill="rgba(18,184,134,.28)" stroke="#4DE2B3" stroke-width="2.6" stroke-linejoin="round"/>`
      + `<line x1="${px(bxL)}" y1="${py(y1)}" x2="${px(bxL)}" y2="${py(y0)}" stroke="#C5F467" stroke-width="2.2" stroke-dasharray="4 3"/>`
      + `<text x="${px((axL + axR) / 2)}" y="${py(y0) + 17}" text-anchor="middle" font-size="12" font-weight="800" fill="#4DE2B3">a = ${a}</text>`
      + `<text x="${px((bxL + bxR) / 2)}" y="${py(y1) - 6}" text-anchor="middle" font-size="12" font-weight="800" fill="#4DE2B3">b = ${b}</text>`
      + `<text x="${px(bxL) - 8}" y="${py((y0 + y1) / 2) + 4}" text-anchor="end" font-size="12" font-weight="800" fill="#C5F467">h = ${h}</text>`;
    info = `Трапеция: S = (a + b) · h / 2 = (${a} + ${b}) · ${h} / 2 = ${area % 1 === 0 ? area : area.toFixed(1)}`;
    formulaChip = `S = ${area % 1 === 0 ? area : area.toFixed(1)}`;
  } else {
    const cx = cols / 2, cy = rows / 2;
    const d1 = a, d2 = h;
    const area = (d1 * d2) / 2;
    shapeSvg = `<polygon points="${px(cx)},${py(cy + d2 / 2)} ${px(cx + d1 / 2)},${py(cy)} ${px(cx)},${py(cy - d2 / 2)} ${px(cx - d1 / 2)},${py(cy)}" fill="rgba(197,244,103,.20)" stroke="#C5F467" stroke-width="2.6" stroke-linejoin="round"/>`
      + `<line x1="${px(cx - d1 / 2)}" y1="${py(cy)}" x2="${px(cx + d1 / 2)}" y2="${py(cy)}" stroke="#7EA4FF" stroke-width="2" stroke-dasharray="4 3"/>`
      + `<line x1="${px(cx)}" y1="${py(cy - d2 / 2)}" x2="${px(cx)}" y2="${py(cy + d2 / 2)}" stroke="#FF9E64" stroke-width="2" stroke-dasharray="4 3"/>`
      + `<text x="${px(cx + d1 / 4)}" y="${py(cy) - 6}" text-anchor="middle" font-size="12" font-weight="800" fill="#7EA4FF">d₁ = ${d1}</text>`
      + `<text x="${px(cx) + 8}" y="${py(cy + d2 / 4) + 4}" font-size="12" font-weight="800" fill="#FF9E64">d₂ = ${d2}</text>`;
    info = `Ромб: S = (d₁ · d₂) / 2 = (${d1} · ${d2}) / 2 = ${area % 1 === 0 ? area : area.toFixed(1)}`;
    formulaChip = `S = ${area % 1 === 0 ? area : area.toFixed(1)}`;
  }
  const svg = `<svg viewBox="0 0 380 248" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Фигура на квадратной решётке 1 на 1">
    ${lines.join('')}
    ${shapeSvg}
  </svg>`;
  return { svg, info, formulaChip, kind, a, b, h };
}

// =========================================================================
// SVG Function Fitting Widget (for math-11, КИМ 11)
// =========================================================================
export function renderFuncFitSVG(ffRaw) {
  const kind = ['lin', 'hyp', 'par'].includes(ffRaw?.kind) ? ffRaw.kind : 'lin';
  const k = Number.isFinite(Number(ffRaw?.k)) ? Number(ffRaw.k) : 2;
  const b = Number.isFinite(Number(ffRaw?.b)) ? Number(ffRaw.b) : -1;
  const a = Number.isFinite(Number(ffRaw?.a)) ? Number(ffRaw.a) : 1;
  const xv = Number.isFinite(Number(ffRaw?.xv)) ? Number(ffRaw.xv) : 1;
  const yv = Number.isFinite(Number(ffRaw?.yv)) ? Number(ffRaw.yv) : -2;

  const W = 400, H = 260;
  const xMin = -6, xMax = 6, yMin = -6, yMax = 6;
  const sx = (x) => ((x - xMin) / (xMax - xMin)) * W;
  const sy = (y) => H - ((y - yMin) / (yMax - yMin)) * H;

  const gridLines = [];
  for (let x = -5; x <= 5; x++) {
    gridLines.push(`<line x1="${sx(x).toFixed(1)}" y1="0" x2="${sx(x).toFixed(1)}" y2="${H}" stroke="rgba(255,255,255,.08)" stroke-width="1"/>`);
  }
  for (let y = -5; y <= 5; y++) {
    gridLines.push(`<line x1="0" y1="${sy(y).toFixed(1)}" x2="${W}" y2="${sy(y).toFixed(1)}" stroke="rgba(255,255,255,.08)" stroke-width="1"/>`);
  }

  let curveSvg = '';
  let ptsSvg = '';
  let info = '';
  let formula = '';
  const fmtS = (v) => (v >= 0 ? `+ ${v}` : `− ${Math.abs(v)}`);
  const dot = (x, y, col = '#C5F467') => {
    if (x < xMin || x > xMax || y < yMin || y > yMax) return '';
    return `<circle cx="${sx(x).toFixed(1)}" cy="${sy(y).toFixed(1)}" r="5" fill="${col}" stroke="#0B1230" stroke-width="1.6"/>`
      + `<text x="${(sx(x) + 8).toFixed(1)}" y="${(sy(y) - 6).toFixed(1)}" font-size="10.5" font-weight="800" fill="${col}" font-family="monospace">(${x};${y})</text>`;
  };

  if (kind === 'lin') {
    const pts = [];
    for (let x = xMin; x <= xMax; x += 0.2) {
      const y = k * x + b;
      if (y >= yMin - 3 && y <= yMax + 3) pts.push(`${sx(x).toFixed(1)},${sy(y).toFixed(1)}`);
    }
    curveSvg = `<polyline points="${pts.join(' ')}" fill="none" stroke="#7EA4FF" stroke-width="3" stroke-linecap="round"/>`;
    ptsSvg = dot(0, b, '#FF9E64') + dot(1, k + b, '#C5F467') + dot(2, 2 * k + b, '#C5F467');
    formula = `f(x) = ${k}x ${fmtS(b)}`;
    info = `Прямая: угловой коэффициент k = ${k}, пересечение с осью Y в (0; ${b}) · f(3) = ${3 * k + b}`;
  } else if (kind === 'hyp') {
    const kSafe = Math.abs(k) < 0.1 ? 2 : k;
    const drawBranch = (from, to) => {
      const seg = [];
      for (let x = from; x <= to; x += 0.08) {
        const y = kSafe / x + a;
        if (y >= yMin - 2 && y <= yMax + 2) seg.push(`${sx(x).toFixed(1)},${sy(y).toFixed(1)}`);
      }
      return seg.length > 1 ? `<polyline points="${seg.join(' ')}" fill="none" stroke="#4DE2B3" stroke-width="3" stroke-linecap="round"/>` : '';
    };
    const asym = `<line x1="0" y1="${sy(a).toFixed(1)}" x2="${W}" y2="${sy(a).toFixed(1)}" stroke="#FF9E64" stroke-dasharray="5 4" stroke-width="1.6" opacity=".85"/>`;
    curveSvg = asym + drawBranch(xMin, -0.25) + drawBranch(0.25, xMax);
    ptsSvg = dot(1, Number((kSafe + a).toFixed(1)), '#C5F467') + dot(-1, Number((-kSafe + a).toFixed(1)), '#C5F467');
    formula = `f(x) = ${kSafe}/x ${fmtS(a)}`;
    info = `Гипербола: асимптота y = ${a} (оранжевый пунктир) · f(1) = ${kSafe + a}, f(−1) = ${-kSafe + a}`;
  } else {
    const aSafe = Math.abs(a) < 0.1 ? 1 : a;
    const pts = [];
    for (let x = xMin; x <= xMax; x += 0.1) {
      const y = aSafe * (x - xv) * (x - xv) + yv;
      if (y >= yMin - 3 && y <= yMax + 3) pts.push(`${sx(x).toFixed(1)},${sy(y).toFixed(1)}`);
    }
    curveSvg = `<polyline points="${pts.join(' ')}" fill="none" stroke="#C5F467" stroke-width="3" stroke-linecap="round"/>`;
    ptsSvg = dot(xv, yv, '#FF9E64') + dot(xv + 1, aSafe + yv, '#C5F467');
    formula = `f(x) = ${aSafe}(x ${xv >= 0 ? '− ' + xv : '+ ' + Math.abs(xv)})² ${fmtS(yv)}`;
    info = `Парабола: вершина (${xv}; ${yv}) · при сдвиге +1 по X значение меняется на ${aSafe >= 0 ? '+' + aSafe : aSafe}`;
  }

  const svg = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Восстановление графика функции по коэффициентам">
    ${gridLines.join('')}
    <line x1="0" y1="${sy(0).toFixed(1)}" x2="${W}" y2="${sy(0).toFixed(1)}" stroke="rgba(255,255,255,.35)" stroke-width="1.6"/>
    <line x1="${sx(0).toFixed(1)}" y1="0" x2="${sx(0).toFixed(1)}" y2="${H}" stroke="rgba(255,255,255,.35)" stroke-width="1.6"/>
    ${curveSvg}
    ${ptsSvg}
    <text x="${W - 14}" y="${sy(0) - 6}" fill="#9AA3CE" font-size="11" font-family="monospace">x</text>
    <text x="${sx(0) + 6}" y="14" fill="#9AA3CE" font-size="11" font-family="monospace">y</text>
  </svg>`;
  return { svg, info, formula, kind, k, b, a, xv, yv };
}

// SVG Quadratic Graph Widget (for Math lectures)
// =========================================================================
export function renderQuadraticSVG(a, b, c) {
  const W = 400, H = 260;
  const xMin = -6, xMax = 6, yMin = -6, yMax = 10;
  const sx = (x) => ((x - xMin) / (xMax - xMin)) * W;
  const sy = (y) => H - ((y - yMin) / (yMax - yMin)) * H;

  const gridLines = [];
  for (let x = -5; x <= 5; x++) {
    gridLines.push(`<line x1="${sx(x).toFixed(1)}" y1="0" x2="${sx(x).toFixed(1)}" y2="${H}" stroke="rgba(255,255,255,.07)" stroke-width="1"/>`);
  }
  for (let y = -5; y <= 9; y += 2) {
    gridLines.push(`<line x1="0" y1="${sy(y).toFixed(1)}" x2="${W}" y2="${sy(y).toFixed(1)}" stroke="rgba(255,255,255,.07)" stroke-width="1"/>`);
  }

  const pts = [];
  for (let x = xMin; x <= xMax; x += 0.1) {
    const y = a * x * x + b * x + c;
    if (y >= yMin - 4 && y <= yMax + 4) {
      pts.push(`${sx(x).toFixed(1)},${sy(y).toFixed(1)}`);
    }
  }

  const disc = b * b - 4 * a * c;
  let rootsHtml = '';
  let infoText = '';
  if (Math.abs(a) < 1e-6) {
    if (Math.abs(b) > 1e-6) {
      const rx = -c / b;
      rootsHtml = `<circle cx="${sx(rx).toFixed(1)}" cy="${sy(0).toFixed(1)}" r="5" fill="#FF5C5C" stroke="#fff" stroke-width="1.5"/>`;
      infoText = `Линейная функция · корень x = ${rx.toFixed(2)}`;
    } else {
      infoText = `Константа y = ${c}`;
    }
  } else {
    const vx = -b / (2 * a);
    const vy = a * vx * vx + b * vx + c;
    if (vy >= yMin - 1 && vy <= yMax + 1) {
      rootsHtml += `<circle cx="${sx(vx).toFixed(1)}" cy="${sy(vy).toFixed(1)}" r="5" fill="#FFB45C" stroke="#0B1230" stroke-width="1.5"/>`;
      rootsHtml += `<line x1="${sx(vx).toFixed(1)}" y1="0" x2="${sx(vx).toFixed(1)}" y2="${H}" stroke="#FFB45C" stroke-dasharray="4 4" stroke-width="1.2" opacity=".65"/>`;
    }
    if (disc > 0) {
      const r1 = (-b - Math.sqrt(disc)) / (2 * a);
      const r2 = (-b + Math.sqrt(disc)) / (2 * a);
      [r1, r2].forEach((r) => {
        if (r >= xMin && r <= xMax) {
          rootsHtml += `<circle cx="${sx(r).toFixed(1)}" cy="${sy(0).toFixed(1)}" r="5" fill="#C5F467" stroke="#0B1230" stroke-width="1.5"/>`;
        }
      });
      infoText = `D = ${disc.toFixed(1)} · корни: ${r1.toFixed(2)} и ${r2.toFixed(2)} · вершина (${vx.toFixed(1)}; ${vy.toFixed(1)})`;
    } else if (Math.abs(disc) < 1e-6) {
      rootsHtml += `<circle cx="${sx(vx).toFixed(1)}" cy="${sy(0).toFixed(1)}" r="5.5" fill="#C5F467" stroke="#0B1230" stroke-width="1.5"/>`;
      infoText = `D = 0 · один корень x = ${vx.toFixed(2)} · вершина (${vx.toFixed(1)}; 0)`;
    } else {
      infoText = `D = ${disc.toFixed(1)} < 0 · действительных корней нет · вершина (${vx.toFixed(1)}; ${vy.toFixed(1)})`;
    }
  }

  return {
    svg: `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="График квадратичной функции">
      ${gridLines.join('')}
      <line x1="0" y1="${sy(0).toFixed(1)}" x2="${W}" y2="${sy(0).toFixed(1)}" stroke="rgba(255,255,255,.35)" stroke-width="1.5"/>
      <line x1="${sx(0).toFixed(1)}" y1="0" x2="${sx(0).toFixed(1)}" y2="${H}" stroke="rgba(255,255,255,.35)" stroke-width="1.5"/>
      <polyline points="${pts.join(' ')}" fill="none" stroke="#C5F467" stroke-width="3" stroke-linecap="round"/>
      ${rootsHtml}
      <text x="${W - 14}" y="${sy(0) - 6}" fill="#9AA3CE" font-size="11" font-family="monospace">x</text>
      <text x="${sx(0) + 6}" y="14" fill="#9AA3CE" font-size="11" font-family="monospace">y</text>
    </svg>`,
    info: infoText,
    formula: `y = ${a}x² ${b >= 0 ? '+ ' + b : '− ' + Math.abs(b)}x ${c >= 0 ? '+ ' + c : '− ' + Math.abs(c)}`
  };
}

// 5 New Interactive Labs (Sprint A)
export function renderDerivSVG(x0) {
  const W = 340, H = 210;
  const f = (x) => x * x - 4 * x + 3;
  const df = (x) => 2 * x - 4;
  const sx = (x) => 30 + ((x + 1.5) / 7) * (W - 50);
  const sy = (y) => H - 30 - ((y + 2) / 10) * (H - 45);
  const pts = [];
  for (let x = -1.2; x <= 5.2; x += 0.15) pts.push(`${sx(x).toFixed(1)},${sy(f(x)).toFixed(1)}`);
  const y0 = f(x0), k = df(x0);
  const xL = Math.max(-1.2, x0 - 1.8), xR = Math.min(5.2, x0 + 1.8);
  const status = Math.abs(k) < 0.01 ? '★ Экстремум (минимум!)' : k > 0 ? '↗ Функция растёт (f\' > 0)' : '↘ Функция убывает (f\' < 0)';
  return {
    svg: `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Касательная и производная">
      <line x1="20" y1="${sy(0).toFixed(1)}" x2="${W - 10}" y2="${sy(0).toFixed(1)}" stroke="rgba(255,255,255,.3)" stroke-width="1.2"/>
      <line x1="${sx(0).toFixed(1)}" y1="12" x2="${sx(0).toFixed(1)}" y2="${H - 18}" stroke="rgba(255,255,255,.3)" stroke-width="1.2"/>
      <polyline points="${pts.join(' ')}" fill="none" stroke="#60A5FA" stroke-width="2.8"/>
      <line x1="${sx(xL).toFixed(1)}" y1="${sy(y0 + k * (xL - x0)).toFixed(1)}" x2="${sx(xR).toFixed(1)}" y2="${sy(y0 + k * (xR - x0)).toFixed(1)}" stroke="#C5F467" stroke-width="2.6" stroke-dasharray="6 3"/>
      <circle cx="${sx(x0).toFixed(1)}" cy="${sy(y0).toFixed(1)}" r="5.5" fill="#FF9E64" stroke="#fff" stroke-width="1.8"/>
      <text x="${sx(x0) + 9}" y="${Math.max(18, sy(y0) - 8)}" fill="#C5F467" font-size="11" font-family="monospace">x₀=${x0.toFixed(2)}</text>
    </svg>`,
    k: k.toFixed(2),
    y0: y0.toFixed(2),
    status
  };
}

export function renderStereoSVG(angleDeg, k) {
  const W = 340, H = 200;
  const rad = (angleDeg * Math.PI) / 180;
  const scale = 28 + k * 9;
  const dx = Math.cos(rad) * scale * 0.72;
  const dy = -Math.sin(rad) * scale * 0.45;
  const x0 = 115, y0 = 148, w = scale * 1.4, h = scale * 1.15;
  const f = [[x0, y0], [x0 + w, y0], [x0 + w, y0 - h], [x0, y0 - h]];
  const b = f.map(([x, y]) => [x + dx, y + dy]);
  const poly = (pts) => pts.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
  return {
    svg: `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="3D призма и масштабирование">
      <polygon points="${poly([b[0], b[1], b[2], b[3]])}" fill="rgba(112,84,246,.22)" stroke="#A78BFA" stroke-width="1.8" stroke-dasharray="4 3"/>
      <polygon points="${poly([f[1], b[1], b[2], f[2]])}" fill="rgba(197,244,103,.24)" stroke="#C5F467" stroke-width="1.8"/>
      <polygon points="${poly([f[3], f[2], b[2], b[3]])}" fill="rgba(96,165,250,.28)" stroke="#60A5FA" stroke-width="1.8"/>
      <polygon points="${poly(f)}" fill="rgba(49,92,255,.32)" stroke="#93C5FD" stroke-width="2.2"/>
      <line x1="${f[0][0]}" y1="${f[0][1]}" x2="${b[0][0].toFixed(1)}" y2="${b[0][1].toFixed(1)}" stroke="#94A3B8" stroke-dasharray="3 3"/>
      <text x="16" y="24" fill="#C5F467" font-size="11" font-family="monospace">k = ${k} · V = ${k ** 3}·V₀</text>
    </svg>`,
    lin: `×${k}`,
    area: `×${k * k}`,
    vol: `×${k * k * k}`
  };
}

export function renderProbTreeSVG(p1, p2) {
  const q1 = +(1 - p1).toFixed(2), q2 = +(1 - p2).toFixed(2);
  const both = +(p1 * p2).toFixed(3);
  const none = +(q1 * q2).toFixed(3);
  const atLeast = +(1 - none).toFixed(3);
  return {
    svg: `<svg viewBox="0 0 340 190" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Дерево вероятностей">
      <line x1="40" y1="95" x2="140" y2="50" stroke="#C5F467" stroke-width="2.5"/>
      <line x1="40" y1="95" x2="140" y2="140" stroke="#94A3B8" stroke-width="2"/>
      <line x1="140" y1="50" x2="265" y2="28" stroke="#C5F467" stroke-width="2.5"/>
      <line x1="140" y1="50" x2="265" y2="74" stroke="#60A5FA" stroke-width="2"/>
      <line x1="140" y1="140" x2="265" y2="116" stroke="#60A5FA" stroke-width="2"/>
      <line x1="140" y1="140" x2="265" y2="162" stroke="#94A3B8" stroke-width="2"/>
      <circle cx="40" cy="95" r="7" fill="#315CFF" stroke="#fff" stroke-width="2"/>
      <circle cx="140" cy="50" r="6" fill="#12B886"/><circle cx="140" cy="140" r="6" fill="#64748B"/>
      <text x="80" y="64" fill="#C5F467" font-size="11" font-family="monospace">p₁=${p1}</text>
      <text x="78" y="132" fill="#CBD5E1" font-size="11" font-family="monospace">q₁=${q1}</text>
      <text x="273" y="32" fill="#C5F467" font-size="10.5" font-family="monospace">${both}</text>
      <text x="273" y="78" fill="#93C5FD" font-size="10.5" font-family="monospace">${(p1 * q2).toFixed(3)}</text>
      <text x="273" y="120" fill="#93C5FD" font-size="10.5" font-family="monospace">${(q1 * p2).toFixed(3)}</text>
      <text x="273" y="166" fill="#94A3B8" font-size="10.5" font-family="monospace">${none}</text>
    </svg>`,
    both,
    atLeast,
    none
  };
}

export function evalTruthOp(op, a, b) {
  if (op === 'and') return a && b ? 1 : 0;
  if (op === 'or') return a || b ? 1 : 0;
  if (op === 'imp') return !a || b ? 1 : 0;
  if (op === 'eq') return a === b ? 1 : 0;
  if (op === 'nand') return !(a && b) ? 1 : 0;
  return 0;
}

export function renderTruthTableHTML(tw) {
  const opLabels = { and: 'A ∧ B', or: 'A ∨ B', imp: 'A → B', eq: 'A ≡ B', nand: '¬(A ∧ B)' };
  const rows = [[0, 0], [0, 1], [1, 0], [1, 1]];
  return `<table class="truth-tbl">
    <thead><tr><th>A</th><th>B</th><th>${opLabels[tw.op] || 'F'}</th></tr></thead>
    <tbody>${rows.map(([a, b]) => {
      const r = evalTruthOp(tw.op, a, b);
      const cur = a === Number(tw.a) && b === Number(tw.b);
      return `<tr class="${cur ? 'is-cur' : ''}"><td>${a}</td><td>${b}</td><td>${r}</td></tr>`;
    }).join('')}</tbody>
  </table>`;
}

export const ROBOT_WALLS = new Set(['0,3', '1,3', '2,3', '2,4', '2,5']);
export function renderRobotGridHTML(rw) {
  const cells = [];
  const pSet = new Set(rw.painted || []);
  for (let r = 0; r < 5; r++) {
    for (let c = 0; c < 6; c++) {
      const k = `${r},${c}`;
      const isWall = ROBOT_WALLS.has(k);
      const isBot = rw.r === r && rw.c === c;
      const isPainted = pSet.has(k);
      cells.push(`<div class="robot-cell ${isWall ? 'wall' : ''} ${isPainted ? 'painted' : ''} ${isBot ? 'has-bot' : ''}">${isWall ? '🧱' : isBot ? '🤖' : isPainted ? '✓' : ''}</div>`);
    }
  }
  return `<div class="robot-grid">${cells.join('')}</div>`;
}



// =========================================================================
// Rich Context-Aware Board Visual Diagrams (SVG + HTML tables)
// Displayed inside the widened lecture board workspace beside step lines.
// =========================================================================
export function renderBoardVisualDiagram(seg, topic, focusIdx = 0) {
  const wType = String(seg?.widget?.type || '').toLowerCase();
  const params = seg?.widget?.params || {};
  const tid = String(topic?.id || '').toLowerCase();
  const txt = `${tid} ${wType} ${seg?.title || ''} ${seg?.formula_or_code || ''}`.toLowerCase();

  // 1. Right triangle with angle arc, opposite / adjacent / hypotenuse & sin/cos/tg
  if (wType === 'right_triangle_trig') {
    const opp = Number(params.opp) || 3;
    const adj = Number(params.adj) || 4;
    const hyp = Number(params.hyp) || 5;
    return `<div class="vb-diagram-card" data-vb-diagram="right_triangle_trig">
      <div class="vb-diag-title">Прямоугольный △ABC · угол ∠A</div>
      <svg viewBox="0 0 280 185" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Прямоугольный треугольник с прилежащим и противолежащим катетами">
        <polygon points="48,142 222,142 48,38" fill="rgba(49,92,255,.20)" stroke="#7EA4FF" stroke-width="2.5" stroke-linejoin="round"/>
        <rect x="48" y="130" width="12" height="12" fill="none" stroke="#C5F467" stroke-width="2"/>
        <!-- Yellow arc for angle A -->
        <path d="M 192 142 A 30 30 0 0 0 196.4 126.4" fill="rgba(255,180,92,.32)" stroke="#FFB45C" stroke-width="2.6"/>
        <text x="176" y="135" font-size="11" font-weight="800" fill="#FFB45C">∠A</text>
        <!-- Highlighted opposite leg BC -->
        <line x1="48" y1="38" x2="48" y2="142" stroke="#FF6B6B" stroke-width="4" stroke-linecap="round"/>
        <!-- Highlighted adjacent leg AC -->
        <line x1="48" y1="142" x2="222" y2="142" stroke="#4DE2B3" stroke-width="4" stroke-linecap="round"/>
        <!-- Highlighted hypotenuse AB -->
        <line x1="48" y1="38" x2="222" y2="142" stroke="#C5F467" stroke-width="3.2" stroke-linecap="round"/>
        <!-- Vertices -->
        <text x="36" y="34" font-size="12" font-weight="800" fill="#fff">B</text>
        <text x="34" y="150" font-size="12" font-weight="800" fill="#fff">C</text>
        <text x="228" y="148" font-size="12" font-weight="800" fill="#FFB45C">A</text>
        <!-- Side labels -->
        <text x="42" y="88" text-anchor="end" font-size="10.5" font-weight="800" fill="#FF8585">BC = ${opp}</text>
        <text x="42" y="102" text-anchor="end" font-size="8.5" font-weight="700" fill="#FFA8A8">против.</text>
        <text x="135" y="159" text-anchor="middle" font-size="10.5" font-weight="800" fill="#4DE2B3">AC = ${adj} (прилеж.)</text>
        <text x="148" y="76" font-size="10.5" font-weight="800" fill="#C5F467">AB = ${hyp} (гип.)</text>
        <!-- Mini legend -->
        <rect x="64" y="166" width="206" height="16" rx="5" fill="rgba(255,255,255,.06)"/>
        <text x="167" y="177.5" text-anchor="middle" font-size="9" font-weight="700" fill="#E9ECFF">sin = ${opp}/${hyp} · cos = ${adj}/${hyp} · tg = ${opp}/${adj}</text>
      </svg>
    </div>`;
  }

  // 2. General / isosceles triangle angles
  if (wType === 'triangle_angles') {
    const isIso = Boolean(params.isosceles);
    const isRight = Boolean(params.right);
    if (isRight) {
      return `<div class="vb-diagram-card" data-vb-diagram="triangle_angles">
        <div class="vb-diag-title">Теорема Пифагора · a² + b² = c²</div>
        <svg viewBox="0 0 260 175" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Прямоугольный треугольник Пифагора">
          <polygon points="48,142 210,142 48,34" fill="rgba(49,92,255,.22)" stroke="#7EA4FF" stroke-width="2.5"/>
          <rect x="48" y="128" width="14" height="14" fill="none" stroke="#C5F467" stroke-width="2"/>
          <text x="38" y="92" text-anchor="end" font-size="11.5" font-weight="800" fill="#4DE2B3">a=${params.a || 6}</text>
          <text x="130" y="160" text-anchor="middle" font-size="11.5" font-weight="800" fill="#4DE2B3">b=${params.b || 8}</text>
          <text x="142" y="76" font-size="12" font-weight="800" fill="#C5F467">c=${params.c || 10}</text>
          <text x="68" y="124" font-size="9.5" font-weight="700" fill="#C5F467">90°</text>
        </svg>
      </div>`;
    }
    const angB = Number(params.angleB) || 40;
    const angA = Number(params.angleA) || 70;
    return `<div class="vb-diagram-card" data-vb-diagram="triangle_angles">
      <div class="vb-diag-title">Углы треугольника · сумма 180°</div>
      <svg viewBox="0 0 260 175" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Треугольник с отмеченными углами">
        <polygon points="44,145 216,145 130,30" fill="rgba(49,92,255,.22)" stroke="#7EA4FF" stroke-width="2.5" stroke-linejoin="round"/>
        ${isIso ? '<line x1="80" y1="86" x2="94" y2="94" stroke="#C5F467" stroke-width="2.4"/><line x1="180" y1="86" x2="166" y2="94" stroke="#C5F467" stroke-width="2.4"/>' : ''}
        <path d="M 116 49 A 24 24 0 0 0 144 49" fill="rgba(255,180,92,.28)" stroke="#FFB45C" stroke-width="2.2"/>
        <path d="M 68 145 A 24 24 0 0 0 58 126" fill="rgba(77,226,179,.28)" stroke="#4DE2B3" stroke-width="2.2"/>
        <path d="M 202 126 A 24 24 0 0 0 192 145" fill="rgba(77,226,179,.28)" stroke="#4DE2B3" stroke-width="2.2"/>
        <text x="130" y="21" text-anchor="middle" font-size="11" font-weight="800" fill="#FFB45C">B (${angB}°)</text>
        <text x="34" y="156" font-size="11" font-weight="800" fill="#4DE2B3">A (${angA}°)</text>
        <text x="200" y="156" font-size="11" font-weight="800" fill="#4DE2B3">C (${angA}°)</text>
        <text x="130" y="168" text-anchor="middle" font-size="9.5" font-weight="700" fill="#CFD6F8">${angA}° + ${angB}° + ${angA}° = 180°</text>
      </svg>
    </div>`;
  }

  // 3. Coordinate plane & quadrants circle (I, II, III, IV)
  if (wType === 'coord_quadrants') {
    const mode = params.mode || 'quadrants';
    const k = Number(params.k) || 2;
    const b = Number(params.b) || 0;
    const cx = 135, cy = 94, R = 64;
    let curveSvg = '';
    if (mode === 'hyperbola') {
      const s = k > 0 ? 1 : -1;
      const p1 = [], p2 = [];
      for (let i = 1; i <= 16; i++) {
        const xv = 0.35 + i * 0.25;
        const yv = (1.6 * Math.abs(k)) / xv;
        const sx = cx + xv * 22;
        const sy = cy - s * yv * 18;
        if (sx < 252 && sy > 14 && sy < 174) p1.push(`${sx.toFixed(1)},${sy.toFixed(1)}`);
        const sx2 = cx - xv * 22;
        const sy2 = cy + s * yv * 18;
        if (sx2 > 18 && sy2 > 14 && sy2 < 174) p2.push(`${sx2.toFixed(1)},${sy2.toFixed(1)}`);
      }
      curveSvg = `<polyline points="${p1.join(' ')}" fill="none" stroke="#C5F467" stroke-width="3" stroke-linecap="round"/>`
        + `<polyline points="${p2.join(' ')}" fill="none" stroke="#C5F467" stroke-width="3" stroke-linecap="round"/>`;
    } else if (mode === 'line') {
      const x1 = -3.8, x2 = 3.8;
      const y1 = k * x1 + b, y2 = k * x2 + b;
      curveSvg = `<line x1="${(cx + x1 * 24).toFixed(1)}" y1="${(cy - y1 * 18).toFixed(1)}" x2="${(cx + x2 * 24).toFixed(1)}" y2="${(cy - y2 * 18).toFixed(1)}" stroke="#C5F467" stroke-width="3"/>`;
    } else if (mode === 'parabola') {
      const pts = [];
      for (let xv = -2.6; xv <= 3.6; xv += 0.25) {
        const yv = 0.5 * (xv - 1) * (xv - 1) - 1.6;
        const sy = cy - yv * 20;
        if (sy > 12 && sy < 176) pts.push(`${(cx + xv * 24).toFixed(1)},${sy.toFixed(1)}`);
      }
      curveSvg = `<polyline points="${pts.join(' ')}" fill="none" stroke="#C5F467" stroke-width="3"/>`;
    } else if (mode === 'sqrt') {
      const pts = [];
      for (let xv = 0; xv <= 4.5; xv += 0.25) {
        pts.push(`${(cx + xv * 24).toFixed(1)},${(cy - Math.sqrt(xv) * 28).toFixed(1)}`);
      }
      curveSvg = `<polyline points="${pts.join(' ')}" fill="none" stroke="#C5F467" stroke-width="3"/><circle cx="${cx}" cy="${cy}" r="4" fill="#FFB45C"/>`;
    }
    const qFill = (q) => {
      if (mode === 'hyperbola') return (k > 0 ? (q === 1 || q === 3) : (q === 2 || q === 4)) ? 'rgba(197,244,103,.15)' : 'rgba(255,255,255,.02)';
      if (mode === 'sqrt') return q === 1 ? 'rgba(197,244,103,.15)' : 'rgba(255,255,255,.02)';
      return 'rgba(49,92,255,.07)';
    };
    return `<div class="vb-diagram-card" data-vb-diagram="coord_quadrants">
      <div class="vb-diag-title">Координатный круг · четверти I–IV</div>
      <svg viewBox="0 0 270 186" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Координатная плоскость с четырьмя четвертями I, II, III, IV">
        <!-- Quadrant shading -->
        <rect x="${cx}" y="16" width="112" height="${cy - 16}" fill="${qFill(1)}"/>
        <rect x="23" y="16" width="${cx - 23}" height="${cy - 16}" fill="${qFill(2)}"/>
        <rect x="23" y="${cy}" width="${cx - 23}" height="${172 - cy}" fill="${qFill(3)}"/>
        <rect x="${cx}" y="${cy}" width="112" height="${172 - cy}" fill="${qFill(4)}"/>
        <!-- Circle guide showing counterclockwise order -->
        <circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="rgba(126,164,255,.45)" stroke-width="1.6" stroke-dasharray="4 3"/>
        <!-- Axes -->
        <line x1="18" y1="${cy}" x2="256" y2="${cy}" stroke="#9AA3CE" stroke-width="1.8"/>
        <line x1="${cx}" y1="12" x2="${cx}" y2="176" stroke="#9AA3CE" stroke-width="1.8"/>
        <text x="252" y="${cy - 6}" font-size="11" font-weight="800" fill="#fff">x</text>
        <text x="${cx + 7}" y="22" font-size="11" font-weight="800" fill="#fff">y</text>
        <!-- Quadrant labels with signs -->
        <text x="${cx + 52}" y="${cy - 44}" text-anchor="middle" font-size="13" font-weight="800" fill="#C5F467">I</text>
        <text x="${cx + 52}" y="${cy - 30}" text-anchor="middle" font-size="9" font-weight="700" fill="#CFD6F8">(+; +)</text>
        <text x="${cx - 52}" y="${cy - 44}" text-anchor="middle" font-size="13" font-weight="800" fill="#7EA4FF">II</text>
        <text x="${cx - 52}" y="${cy - 30}" text-anchor="middle" font-size="9" font-weight="700" fill="#CFD6F8">(−; +)</text>
        <text x="${cx - 52}" y="${cy + 38}" text-anchor="middle" font-size="13" font-weight="800" fill="#C5F467">III</text>
        <text x="${cx - 52}" y="${cy + 52}" text-anchor="middle" font-size="9" font-weight="700" fill="#CFD6F8">(−; −)</text>
        <text x="${cx + 52}" y="${cy + 38}" text-anchor="middle" font-size="13" font-weight="800" fill="#FFB45C">IV</text>
        <text x="${cx + 52}" y="${cy + 52}" text-anchor="middle" font-size="9" font-weight="700" fill="#CFD6F8">(+; −)</text>
        ${curveSvg}
      </svg>
    </div>`;
  }

  // 4. Temperature °F ⇄ °C visual thermometer
  if (wType === 'temp_formula') {
    const cVal = params.c ?? 10;
    const fVal = params.f ?? 50;
    return `<div class="vb-diagram-card" data-vb-diagram="temp_formula">
      <div class="vb-diag-title">Шкалы температур °C ⇄ °F</div>
      <div class="vb-temp-grid">
        <div class="vb-temp-col">
          <b>°C (Цельсий)</b>
          <div><span>0°C</span><small>лёд</small></div>
          <div class="hi"><span>${cVal}°C</span><small>пример</small></div>
          <div><span>100°C</span><small>кипение</small></div>
        </div>
        <div class="vb-temp-arrows">
          <span>→ × 9/5 + 32 →</span>
          <span>← (F − 32) × 5/9 ←</span>
        </div>
        <div class="vb-temp-col">
          <b>°F (Фаренгейт)</b>
          <div><span>32°F</span><small>лёд</small></div>
          <div class="hi"><span>${fVal}°F</span><small>пример</small></div>
          <div><span>212°F</span><small>кипение</small></div>
        </div>
      </div>
    </div>`;
  }

  // 5. Square grid OGE №18 visual
  if (wType === 'grid_oge_task' || wType === 'grid_area' || wType === 'rhombus_grid') {
    const kind = params.kind || (wType === 'rhombus_grid' ? 'rhomb' : 'trap');
    const cols = 10, rows = 7, cell = 22, ox = 20, oy = 12;
    const px = (gx) => ox + gx * cell;
    const py = (gy) => oy + (rows - gy) * cell;
    const gridLines = [];
    for (let x = 0; x <= cols; x++) gridLines.push(`<line x1="${px(x)}" y1="${py(0)}" x2="${px(x)}" y2="${py(rows)}" stroke="rgba(255,255,255,.16)" stroke-width="1"/>`);
    for (let y = 0; y <= rows; y++) gridLines.push(`<line x1="${px(0)}" y1="${py(y)}" x2="${px(cols)}" y2="${py(y)}" stroke="rgba(255,255,255,.16)" stroke-width="1"/>`);
    let body = '';
    let cap = 'Клетчатая бумага 1×1';
    if (kind === 'diag_seg') {
      cap = 'Наклонный отрезок A(2;1) → B(5;5)';
      body = `<line x1="${px(2)}" y1="${py(1)}" x2="${px(5)}" y2="${py(1)}" stroke="#4DE2B3" stroke-width="2.5" stroke-dasharray="4 3"/>
        <line x1="${px(5)}" y1="${py(1)}" x2="${px(5)}" y2="${py(5)}" stroke="#FF8585" stroke-width="2.5" stroke-dasharray="4 3"/>
        <line x1="${px(2)}" y1="${py(1)}" x2="${px(5)}" y2="${py(5)}" stroke="#C5F467" stroke-width="3.2"/>
        <circle cx="${px(2)}" cy="${py(1)}" r="4" fill="#C5F467"/><circle cx="${px(5)}" cy="${py(5)}" r="4" fill="#C5F467"/>
        <text x="${px(3.5)}" y="${py(1) + 14}" text-anchor="middle" font-size="10" font-weight="800" fill="#4DE2B3">Δx = 3</text>
        <text x="${px(5) + 8}" y="${py(3) + 3}" font-size="10" font-weight="800" fill="#FF8585">Δy = 4</text>
        <text x="${px(2.6)}" y="${py(3.5)}" font-size="10.5" font-weight="800" fill="#C5F467">5</text>`;
    } else if (kind === 'rhomb') {
      cap = 'Ромб на решётке · d₁ = 6, d₂ = 4';
      body = `<polygon points="${px(5)},${py(5.5)} ${px(8)},${py(3.5)} ${px(5)},${py(1.5)} ${px(2)},${py(3.5)}" fill="rgba(197,244,103,.20)" stroke="#C5F467" stroke-width="2.5"/>
        <line x1="${px(2)}" y1="${py(3.5)}" x2="${px(8)}" y2="${py(3.5)}" stroke="#7EA4FF" stroke-width="2" stroke-dasharray="4 2"/>
        <line x1="${px(5)}" y1="${py(1.5)}" x2="${px(5)}" y2="${py(5.5)}" stroke="#FFB45C" stroke-width="2" stroke-dasharray="4 2"/>
        <text x="${px(6.5)}" y="${py(3.5) - 5}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#7EA4FF">d₁=6</text>
        <text x="${px(5) + 6}" y="${py(2.4)}" font-size="9.5" font-weight="800" fill="#FFB45C">d₂=4</text>`;
    } else if (kind === 'box_subtract') {
      cap = 'Описанный прямоугольник 6×5';
      body = `<rect x="${px(2)}" y="${py(6)}" width="${6 * cell}" height="${5 * cell}" fill="rgba(255,107,107,.16)" stroke="#FF8585" stroke-width="1.8" stroke-dasharray="4 3"/>
        <polygon points="${px(2)},${py(1)} ${px(8)},${py(3)} ${px(4)},${py(6)}" fill="rgba(197,244,103,.32)" stroke="#C5F467" stroke-width="2.6"/>
        <text x="${px(5)}" y="${py(3.2)}" text-anchor="middle" font-size="10.5" font-weight="800" fill="#fff">S=13</text>
        <text x="${px(6.4)}" y="${py(1.6)}" text-anchor="middle" font-size="9" font-weight="800" fill="#FFA8A8">S₁=6</text>
        <text x="${px(6.4)}" y="${py(5.2)}" text-anchor="middle" font-size="9" font-weight="800" fill="#FFA8A8">S₂=6</text>
        <text x="${px(2.8)}" y="${py(4.8)}" text-anchor="middle" font-size="9" font-weight="800" fill="#FFA8A8">S₃=5</text>`;
    } else {
      cap = `Трапеция 1×1 · a=${params.a || 7}, b=${params.b || 3}, h=${params.h || 4}`;
      body = `<polygon points="${px(1.5)},${py(1.5)} ${px(8.5)},${py(1.5)} ${px(6.5)},${py(5.5)} ${px(3.5)},${py(5.5)}" fill="rgba(77,226,179,.24)" stroke="#4DE2B3" stroke-width="2.5"/>
        <line x1="${px(3.5)}" y1="${py(5.5)}" x2="${px(3.5)}" y2="${py(1.5)}" stroke="#C5F467" stroke-width="2.2" stroke-dasharray="4 2"/>
        <text x="${px(5)}" y="${py(1.5) + 14}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#4DE2B3">a = ${params.a || 7}</text>
        <text x="${px(5)}" y="${py(5.5) - 6}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#4DE2B3">b = ${params.b || 3}</text>
        <text x="${px(3.5) - 6}" y="${py(3.5)}" text-anchor="end" font-size="9.5" font-weight="800" fill="#C5F467">h=${params.h || 4}</text>`;
    }
    return `<div class="vb-diagram-card" data-vb-diagram="grid_oge_task">
      <div class="vb-diag-title">${cap}</div>
      <svg viewBox="0 0 260 176" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${cap}">
        ${gridLines.join('')}${body}
      </svg>
    </div>`;
  }

  // 6. Word problem column table (ОГЭ №21)
  if (wType === 'word_problem_table' || wType === 'oge_motion' || wType === 'oge_mix') {
    const kind = params.kind || 'template_motion';
    if (kind === 'work_pipes') {
      return `<div class="vb-diagram-card" data-vb-diagram="word_problem_table">
        <div class="vb-diag-title">Таблица столбцов · Работа</div>
        <table class="vb-table">
          <thead><tr><th>Труба</th><th>p (часть/ч)</th><th>t (ч)</th><th>A</th></tr></thead>
          <tbody>
            <tr><td>1-я</td><td class="vb-hi-cell">1/4</td><td>4</td><td>1</td></tr>
            <tr><td>2-я</td><td class="vb-hi-cell">1/12</td><td>12</td><td>1</td></tr>
            <tr class="sum"><td>Вместе</td><td><b>1/4+1/12=1/3</b></td><td><b>3 ч</b></td><td>1</td></tr>
          </tbody>
        </table>
      </div>`;
    }
    if (kind === 'river_full' || kind === 'river') {
      return `<div class="vb-diagram-card" data-vb-diagram="word_problem_table">
        <div class="vb-diag-title">Таблица столбцов · Катер по реке</div>
        <table class="vb-table">
          <thead><tr><th>Путь</th><th>v (км/ч)</th><th>t (ч)</th><th>S (км)</th></tr></thead>
          <tbody>
            <tr><td>По теч.</td><td>x + 5</td><td class="vb-hi-cell">60/(x+5)</td><td>60</td></tr>
            <tr><td>Против</td><td>x − 5</td><td class="vb-hi-cell">60/(x−5)</td><td>60</td></tr>
            <tr class="sum"><td>Движение</td><td colspan="3">t<sub>по</sub> + t<sub>против</sub> = 6 − 1 = <b>5 ч</b></td></tr>
          </tbody>
        </table>
      </div>`;
    }
    return `<div class="vb-diagram-card" data-vb-diagram="word_problem_table">
      <div class="vb-diag-title">Как заполнить столбцы задачи №21</div>
      <table class="vb-table">
        <thead><tr><th>Объект</th><th>v (км/ч)</th><th>t (ч)</th><th>S (км)</th></tr></thead>
        <tbody>
          <tr><td>1. Туда</td><td>x</td><td class="vb-hi-cell">S / x</td><td>S</td></tr>
          <tr><td>2. Обратно</td><td>x + Δ</td><td class="vb-hi-cell">S / (x+Δ)</td><td>S</td></tr>
          <tr class="sum"><td colspan="4">① Задать x → ② Из условия → ③ Дробь → Уравнение</td></tr>
        </tbody>
      </table>
    </div>`;
  }

  // 7. Balance scales (oge-math-2, R12)
  if (wType === 'balance_scales' || wType === 'linear_balance') {
    return `<div class="vb-diagram-card" data-vb-diagram="balance_scales">
      <div class="vb-diag-title">Чаши весов в равновесии</div>
      <svg viewBox="0 0 260 156" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Чаши весов для линейного уравнения">
        <polygon points="130,52 114,132 146,132" fill="rgba(126,164,255,.28)" stroke="#7EA4FF" stroke-width="2"/>
        <line x1="36" y1="54" x2="224" y2="54" stroke="#C5F467" stroke-width="3.6" stroke-linecap="round"/>
        <line x1="56" y1="54" x2="56" y2="88" stroke="#9AA3CE" stroke-width="1.6"/>
        <line x1="204" y1="54" x2="204" y2="88" stroke="#9AA3CE" stroke-width="1.6"/>
        <rect x="20" y="88" width="76" height="32" rx="8" fill="rgba(49,92,255,.28)" stroke="#7EA4FF" stroke-width="2"/>
        <rect x="164" y="88" width="76" height="32" rx="8" fill="rgba(77,226,179,.22)" stroke="#4DE2B3" stroke-width="2"/>
        <text x="58" y="109" text-anchor="middle" font-size="12" font-weight="800" fill="#fff">${focusIdx >= 2 ? '3x' : params.left || '4x − 5'}</text>
        <text x="202" y="109" text-anchor="middle" font-size="12" font-weight="800" fill="#fff">${focusIdx >= 2 ? '12' : params.right || 'x + 7'}</text>
        <text x="130" y="34" text-anchor="middle" font-size="10.5" font-weight="800" fill="#C5F467">${focusIdx >= 2 ? 'Делим обе чаши на 3 → x = 4' : 'Одинаково меняем ОБЕ чаши'}</text>
        <text x="130" y="148" text-anchor="middle" font-size="9.5" font-weight="700" fill="#CFD6F8">Проверка: 11 = 11 ✓</text>
      </svg>
    </div>`;
  }

  // 8. Price tags (oge-math-1 percentages)
  if (wType === 'price_tags') {
    return `<div class="vb-diagram-card" data-vb-diagram="price_tags">
      <div class="vb-diag-title">База процента · два ценника</div>
      <div class="vb-price-row">
        <div class="vb-tag"><span>Старт</span><b>100 ₽</b></div>
        <span class="vb-tag-arr">+20%<small>от 100</small></span>
        <div class="vb-tag hi"><span>Стало</span><b>120 ₽</b></div>
        <span class="vb-tag-arr warn">−20%<small>от 120</small></span>
        <div class="vb-tag end"><span>Итог</span><b>96 ₽</b></div>
      </div>
    </div>`;
  }

  // 9. Number line (oge-math-6, oge-math-12)
  if (wType === 'number_line') {
    const hasRange = Array.isArray(params.range);
    return `<div class="vb-diagram-card" data-vb-diagram="number_line">
      <div class="vb-diag-title">Числовая прямая и точки</div>
      <svg viewBox="0 0 260 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Числовая прямая с решением неравенства">
        <line x1="20" y1="64" x2="242" y2="64" stroke="#9AA3CE" stroke-width="2.2"/>
        <path d="M236 58 L244 64 L236 70" fill="none" stroke="#9AA3CE" stroke-width="2"/>
        ${hasRange
          ? `<rect x="78" y="54" width="104" height="10" fill="rgba(197,244,103,.32)"/>
             <circle cx="78" cy="64" r="6" fill="${params.leftClosed ? '#C5F467' : '#0B1230'}" stroke="#C5F467" stroke-width="2.5"/>
             <circle cx="182" cy="64" r="6" fill="${params.rightClosed ? '#C5F467' : '#0B1230'}" stroke="#C5F467" stroke-width="2.5"/>
             <text x="78" y="88" text-anchor="middle" font-size="11" font-weight="800" fill="#fff">${params.range[0]}</text>
             <text x="182" y="88" text-anchor="middle" font-size="11" font-weight="800" fill="#fff">${params.range[1]}</text>`
          : (params.dir === 'left'
            ? `<rect x="24" y="54" width="118" height="10" fill="rgba(197,244,103,.32)"/>
               <circle cx="142" cy="64" r="6" fill="${params.closed ? '#C5F467' : '#0B1230'}" stroke="#C5F467" stroke-width="2.5"/>
               <text x="142" y="88" text-anchor="middle" font-size="11" font-weight="800" fill="#fff">${params.bound ?? 5}</text>`
            : `<rect x="118" y="54" width="118" height="10" fill="rgba(197,244,103,.32)"/>
               <circle cx="118" cy="64" r="6" fill="${params.closed ? '#C5F467' : '#0B1230'}" stroke="#C5F467" stroke-width="2.5"/>
               <text x="118" y="88" text-anchor="middle" font-size="11" font-weight="800" fill="#fff">${params.bound ?? -5}</text>`)
        }
        <text x="130" y="32" text-anchor="middle" font-size="9.5" font-weight="700" fill="#CFD6F8">○ выколотая (&lt;, &gt;) · ● закрашенная (≤, ≥)</text>
      </svg>
    </div>`;
  }

  // 10. Kite counterexample (oge-math-10 P0 R02)
  if (wType === 'kite_counterexample') {
    return `<div class="vb-diagram-card" data-vb-diagram="kite_counterexample">
      <div class="vb-diag-title">Контрпример: d₁ = d₂ = 4, d₁ ⊥ d₂, но НЕ квадрат!</div>
      <svg viewBox="0 0 260 176" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Контрпример дельтоида с равными перпендикулярными диагоналями">
        <line x1="28" y1="62" x2="232" y2="62" stroke="rgba(255,255,255,.15)" stroke-width="1"/>
        <line x1="130" y1="18" x2="130" y2="162" stroke="rgba(255,255,255,.15)" stroke-width="1"/>
        <polygon points="74,62 130,34 186,62 130,146" fill="rgba(255,107,107,.18)" stroke="#FF8585" stroke-width="2.5"/>
        <line x1="74" y1="62" x2="186" y2="62" stroke="#C5F467" stroke-width="2.4" stroke-dasharray="4 2"/>
        <line x1="130" y1="34" x2="130" y2="146" stroke="#7EA4FF" stroke-width="2.4" stroke-dasharray="4 2"/>
        <rect x="130" y="54" width="8" height="8" fill="none" stroke="#FFB45C" stroke-width="1.6"/>
        <text x="130" y="26" text-anchor="middle" font-size="9" font-weight="700" fill="#fff">(0; 1)</text>
        <text x="130" y="160" text-anchor="middle" font-size="9" font-weight="700" fill="#fff">(0; −3)</text>
        <text x="58" y="65" text-anchor="end" font-size="9" font-weight="700" fill="#fff">(−2; 0)</text>
        <text x="200" y="65" font-size="9" font-weight="700" fill="#fff">(2; 0)</text>
        <text x="196" y="116" font-size="9.5" font-weight="800" fill="#FFA8A8">не пополам!</text>
      </svg>
    </div>`;
  }

  // 11. Loop trace table (inf-1, R12)
  if (wType === 'loop_trace' || wType === 'break_continue') {
    return `<div class="vb-diagram-card" data-vb-diagram="loop_trace">
      <div class="vb-diag-title">Трассировка цикла (break при x == 5)</div>
      <table class="vb-table">
        <thead><tr><th>x</th><th>x == 5?</th><th>Действие</th><th>Вывод</th></tr></thead>
        <tbody>
          <tr><td>1..3</td><td>False</td><td>print(x)</td><td>1, 2, 3</td></tr>
          <tr class="${focusIdx <= 1 ? 'sum' : ''}"><td>4</td><td>False</td><td>print(4)</td><td><b>4</b></td></tr>
          <tr class="${focusIdx >= 2 ? 'sum' : ''}"><td>5</td><td><b>True</b></td><td>break (стоп)</td><td>—</td></tr>
        </tbody>
      </table>
    </div>`;
  }

  // 12. Robot corridor grid (oge-inf-12, R12)
  if (wType === 'robot_corridor' || wType === 'robot_grid') {
    return `<div class="vb-diagram-card" data-vb-diagram="robot_corridor">
      <div class="vb-diag-title">Сетка Робота · ОГЭ №15 (стена сверху)</div>
      <svg viewBox="0 0 240 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Сетка исполнителя Робот вдоль стены">
        ${[0, 1, 2, 3, 4, 5].map((i) => `<rect x="${20 + i * 32}" y="44" width="32" height="32" fill="${i < 4 ? 'rgba(197,244,103,.32)' : 'rgba(255,255,255,.04)'}" stroke="rgba(255,255,255,.22)"/>`).join('')}
        <line x1="20" y1="44" x2="148" y2="44" stroke="#FF6B6B" stroke-width="5" stroke-linecap="round"/>
        <circle cx="36" cy="60" r="8" fill="#7054F6" stroke="#fff" stroke-width="2"/>
        <text x="36" y="63" text-anchor="middle" font-size="8" font-weight="800" fill="#fff">R</text>
        <text x="84" y="34" text-anchor="middle" font-size="9.5" font-weight="800" fill="#FFA8A8">стена сверху</text>
        <text x="120" y="96" text-anchor="middle" font-size="9.5" font-weight="700" fill="#CFD6F8">Цикл идёт до конца любой длины стены</text>
      </svg>
    </div>`;
  }

  // 13. Credit table (math-13, R12)
  if (tid === 'math-13' || wType === 'credit_table') {
    return `<div class="vb-diagram-card" data-vb-diagram="credit_table">
      <div class="vb-diag-title">Таблица долга · 210 тыс. под 10%</div>
      <table class="vb-table">
        <thead><tr><th>Год</th><th>Долг до %</th><th>После %</th><th>Взнос</th><th>Остаток</th></tr></thead>
        <tbody>
          <tr><td>1</td><td>210</td><td>231</td><td>121</td><td>110</td></tr>
          <tr class="sum"><td>2</td><td>110</td><td>121</td><td>121</td><td><b>0</b></td></tr>
        </tbody>
      </table>
    </div>`;
  }

  // 14. Compact fallback mini-SVG for other topics
  if (txt.includes('граф') || txt.includes('путь') || txt.includes('dag')) {
    return `<div class="vb-diagram-card"><div class="vb-diag-title">Схема графа</div><svg viewBox="0 0 180 110" style="width:100%;max-height:110px" aria-hidden="true">
      <path d="M24 55 L86 22 L156 55 L86 88 Z" fill="none" stroke="rgba(197,244,103,.4)" stroke-width="2.2"/>
      <path d="M24 55 L86 88 L156 55" fill="none" stroke="#C5F467" stroke-width="2.8"/>
      <circle cx="24" cy="55" r="11" fill="#7054F6" stroke="#fff" stroke-width="1.5"/>
      <circle cx="86" cy="22" r="10" fill="#18224A" stroke="#9AA3CE" stroke-width="1.5"/>
      <circle cx="86" cy="88" r="10" fill="#12B886" stroke="#fff" stroke-width="1.5"/>
      <circle cx="156" cy="55" r="11" fill="#C5F467" stroke="#0B1230" stroke-width="1.5"/>
      <text x="24" y="59" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">A</text>
      <text x="86" y="26" text-anchor="middle" font-size="9" font-weight="800" fill="#fff">B</text>
      <text x="86" y="92" text-anchor="middle" font-size="9" font-weight="800" fill="#0B1230">C</text>
      <text x="156" y="59" text-anchor="middle" font-size="10" font-weight="800" fill="#0B1230">F</text>
    </svg></div>`;
  }
  return '';
}
