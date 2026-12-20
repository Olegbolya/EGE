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
  const svg = `<svg viewBox="0 0 380 236" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Треугольник Пифагора и масштаб">
    <polygon points="${x0},${y0} ${(x0 + triW).toFixed(1)},${y0} ${x0},${(y0 - triH).toFixed(1)}" fill="rgba(49,92,255,.22)" stroke="#7EA4FF" stroke-width="2.6" stroke-linejoin="round"/>
    <rect x="${x0}" y="${y0 - 12}" width="12" height="12" fill="none" stroke="#C5F467" stroke-width="2"/>
    <text x="${x0 - 12}" y="${(y0 - triH / 2).toFixed(1)}" text-anchor="end" font-size="12" font-weight="800" fill="#C5F467">a=${a}</text>
    <text x="${(x0 + triW / 2).toFixed(1)}" y="${y0 + 18}" text-anchor="middle" font-size="12" font-weight="800" fill="#C5F467">b=${b}</text>
    <text x="${(x0 + triW / 2 + 16).toFixed(1)}" y="${(y0 - triH / 2 - 4).toFixed(1)}" font-size="12" font-weight="800" fill="#FF9E64">c=${c % 1 === 0 ? c : c.toFixed(2)}</text>

    <rect x="218" y="28" width="144" height="176" rx="14" fill="rgba(255,255,255,.045)" stroke="rgba(255,255,255,.12)"/>
    <text x="290" y="54" text-anchor="middle" font-size="11" font-weight="800" fill="#9AA3CE">МАСШТАБ k = ${k}</text>
    <text x="234" y="88" font-size="12" font-weight="700" fill="#E9ECFF">Длина</text>
    <text x="346" y="88" text-anchor="end" font-size="13" font-weight="800" fill="#7EA4FF">×${k}</text>
    <rect x="234" y="96" width="${Math.min(112, 18 * k)}" height="8" rx="4" fill="#7EA4FF"/>
    <text x="234" y="130" font-size="12" font-weight="700" fill="#E9ECFF">Площадь (k²)</text>
    <text x="346" y="130" text-anchor="end" font-size="13" font-weight="800" fill="#12B886">×${k * k}</text>
    <rect x="234" y="138" width="${Math.min(112, 10 + 3 * k * k)}" height="8" rx="4" fill="#12B886"/>
    <text x="234" y="172" font-size="12" font-weight="700" fill="#E9ECFF">Объём (k³)</text>
    <text x="346" y="172" text-anchor="end" font-size="13" font-weight="800" fill="#C5F467">×${k * k * k}</text>
    <rect x="234" y="180" width="${Math.min(112, 8 + k * k * k * 0.9)}" height="8" rx="4" fill="#C5F467"/>
  </svg>`;
  return {
    svg,
    info: `c = √(${a}² + ${b}²) = ${c % 1 === 0 ? c : c.toFixed(2)} · S = ${area % 1 === 0 ? area : area.toFixed(1)} · при k=${k}: S ×${k * k}, V ×${k * k * k}`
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

