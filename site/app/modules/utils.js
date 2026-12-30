// Pure UI constants and stateless helpers

export const ICONS = {
  zap: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2 3 14h9l-1 8 10-12h-9z"/></svg>`,
  home: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/></svg>`,
  play: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m10 8 6 4-6 4z" fill="currentColor" stroke="none"/></svg>`,
  book: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`,
  bot: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="12" rx="3"/><path d="M12 8V4M8 4h8"/><circle cx="9" cy="14" r="1.2" fill="currentColor"/><circle cx="15" cy="14" r="1.2" fill="currentColor"/></svg>`,
  chart: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/></svg>`,
  award: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="5"/><path d="M8.5 13 7 22l5-3 5 3-1.5-9"/></svg>`,
  wallet: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20M16 14h2"/></svg>`,
  user: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>`,
  users: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  shield: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
  menu: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M3 6h18M3 12h18M3 18h18"/></svg>`,
  x: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>`,
  logout: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5M21 12H9"/></svg>`,
  send: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg>`,
  copy: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>`,
  arrowL: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>`,
  arrowR: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M12 5l7 7-7 7"/></svg>`,
  volume: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>`,
  stop: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/></svg>`,
  sparkles: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/></svg>`,
  timer: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2.5"/><path d="M9 2h6"/><path d="m19 5-1.5 1.5"/></svg>`,
  bell: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>`
};

export const EXAM_TRACKS = [
  { exam_type: 'ege', subject: 'math', title: 'ЕГЭ · Математика (профиль)', mascot: 'pifagor', mascotName: 'Кот Пифагор' },
  { exam_type: 'ege', subject: 'inf', title: 'ЕГЭ · Информатика', mascot: 'bayt', mascotName: 'Бобёр Байт' },
  { exam_type: 'oge', subject: 'math', title: 'ОГЭ · Математика', mascot: 'pifagor', mascotName: 'Кот Пифагор' },
  { exam_type: 'oge', subject: 'inf', title: 'ОГЭ · Информатика', mascot: 'bayt', mascotName: 'Бобёр Байт' }
];

export function ruPlural(n, f1, f2, f5) {
  const a = Math.abs(Math.floor(Number(n) || 0));
  if (a % 100 >= 11 && a % 100 <= 14) return f5;
  const r = a % 10;
  if (r === 1) return f1;
  if (r >= 2 && r <= 4) return f2;
  return f5;
}

export function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}


function _convertSqrtBalanced(input) {
  let s = String(input || '');
  let idx = s.indexOf('√(');
  let safety = 0;
  while (idx !== -1 && safety < 40) {
    safety += 1;
    let depth = 0;
    let end = -1;
    for (let i = idx + 1; i < s.length; i++) {
      if (s[i] === '(') depth += 1;
      else if (s[i] === ')') {
        depth -= 1;
        if (depth === 0) { end = i; break; }
      }
    }
    if (end === -1) break;
    const inner = s.slice(idx + 2, end);
    s = `${s.slice(0, idx)}\\sqrt{${inner}}${s.slice(end + 1)}`;
    idx = s.indexOf('√(');
  }
  return s;
}

export function _toLatexSimple(expr) {
  let s = String(expr || '')
    .replace(/²/g, '^2')
    .replace(/³/g, '^3')
    .replace(/⁴/g, '^4')
    .replace(/⁵/g, '^5')
    .replace(/⁶/g, '^6')
    .replace(/₁/g, '_1').replace(/₂/g, '_2').replace(/₃/g, '_3').replace(/₄/g, '_4')
    .replace(/₀/g, '_0').replace(/ₙ/g, '_n').replace(/ₘ/g, '_m');
  s = _convertSqrtBalanced(s);
  s = s.replace(/√([A-Za-z0-9]+)/g, '\\sqrt{$1}');
  // Convert parenthesized and simple numeric/variable fractions into vertical \dfrac
  s = s.replace(/\(([^()]+)\)\s*\/\s*\(([^()]+)\)/g, '\\dfrac{$1}{$2}');
  s = s.replace(/\(([^()]+)\)\s*\/\s*([A-Za-z0-9_^{}]+)/g, '\\dfrac{$1}{$2}');
  s = s.replace(/([A-Za-z0-9_^{}]+)\s*\/\s*\(([^()]+)\)/g, '\\dfrac{$1}{$2}');
  s = s.replace(/\b(\d+[A-Za-z]?|[A-Za-z])\s*\/\s*(\d+[A-Za-z]?|[A-Za-z])\b/g, '\\dfrac{$1}{$2}');
  return s
    .replace(/±/g, '\\pm ')
    .replace(/≠/g, '\\ne ')
    .replace(/≤/g, '\\le ')
    .replace(/≥/g, '\\ge ')
    .replace(/−/g, '-')
    .replace(/·/g, '\\cdot ')
    .replace(/⇒/g, '\\Rightarrow ')
    .replace(/⇔/g, '\\Leftrightarrow ')
    .replace(/∈/g, '\\in ')
    .replace(/∪/g, '\\cup ')
    .replace(/∩/g, '\\cap ')
    .replace(/π/g, '\\pi ')
    .replace(/∞/g, '\\infty ')
    .replace(/α/g, '\\alpha ').replace(/β/g, '\\beta ')
    .replace(/∠/g, '\\angle ')
    .replace(/△/g, '\\triangle ')
    .replace(/½/g, '\\dfrac{1}{2}')
    .replace(/⊥/g, '\\perp ');
}


export function renderMathHTML(raw, { displayMode = false, auto = false } = {}) {
  const txt = String(raw ?? '');
  if (!txt) return '';
  if (typeof window === 'undefined' || !window.katex) return esc(txt);

  if (txt.includes('$')) {
    const mathRe = /\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$/g;
    let out = '';
    let lastIdx = 0;
    let m;
    while ((m = mathRe.exec(txt)) !== null) {
      if (m.index > lastIdx) out += esc(txt.slice(lastIdx, m.index));
      const blk = m[1];
      const inl = m[2];
      // Upgrade \frac to vertical \dfrac for readable board rendering
      const code = (blk ?? inl).replace(/\\frac\{/g, '\\dfrac{');
      try {
        out += window.katex.renderToString(code, { throwOnError: false, displayMode: Boolean(blk) });
      } catch {
        out += esc(m[0]);
      }
      lastIdx = mathRe.lastIndex;
    }
    if (lastIdx < txt.length) out += esc(txt.slice(lastIdx));
    return out;
  }

  if (!auto) return esc(txt);

  const hasMath = /[=²³⁴⁵⁶₀₁₂₃√±≠≤≥⇒⇔·∈π∞α∠△½⊥]|\b\d+\s*\/\s*\d+\b/.test(txt);
  if (!hasMath) return esc(txt);

  const cyrCount = (txt.match(/[А-Яа-яЁё]/g) || []).length;
  const ratio = cyrCount / Math.max(1, txt.replace(/\s+/g, '').length);
  if (ratio > 0.45) {
    // Mixed Russian text with inline roots or simple fractions: render just those tokens cleanly
    const inlineTokenRe = /√\([^)]+\)|√[A-Za-z0-9]+|\b\d+\s*\/\s*\d+\b|½/g;
    let out = '';
    let lastIdx = 0;
    let m;
    while ((m = inlineTokenRe.exec(txt)) !== null) {
      if (m.index > lastIdx) out += esc(txt.slice(lastIdx, m.index));
      try {
        out += window.katex.renderToString(_toLatexSimple(m[0]), { throwOnError: false, displayMode: false });
      } catch {
        out += esc(m[0]);
      }
      lastIdx = inlineTokenRe.lastIndex;
    }
    if (lastIdx < txt.length) out += esc(txt.slice(lastIdx));
    return out;
  }

  try {
    return window.katex.renderToString(_toLatexSimple(txt), { throwOnError: false, displayMode });
  } catch {
    return esc(txt);
  }
}

// Unified typed answer checker matching backend evaluate_typed_answer (G01–G04)
function _gcdBig(a, b) {
  let x = a < 0n ? -a : a;
  let y = b < 0n ? -b : b;
  while (y !== 0n) {
    const t = x % y;
    x = y;
    y = t;
  }
  return x || 1n;
}

function _parseExactFrac(raw) {
  let s = String(raw ?? '').trim().replace(/,/g, '.').replace(/\s+/g, '').replace(/[−–—]/g, '-');
  if (!s || s.length > 4096) return null;
  const fm = s.match(/^([+-]?\d+)\/([+-]?\d+)$/);
  if (fm) {
    let n = BigInt(fm[1]);
    let d = BigInt(fm[2]);
    if (d === 0n) return null;
    if (d < 0n) { n = -n; d = -d; }
    const g = _gcdBig(n, d);
    return { n: n / g, d: d / g };
  }
  const dm = s.match(/^([+-]?)(\d+)(?:\.(\d+))?$/);
  if (dm) {
    const sign = dm[1] === '-' ? -1n : 1n;
    const intPart = dm[2];
    const fracPart = dm[3] || '';
    const scale = 10n ** BigInt(fracPart.length);
    let n = sign * BigInt(intPart + fracPart);
    let d = scale;
    const g = _gcdBig(n, d);
    return { n: n / g, d: d / g };
  }
  return null;
}

function _normAnsToken(raw) {
  let s = String(raw ?? '').trim().toLowerCase().replace(/,/g, '.').replace(/\s+/g, '');
  s = s.replace(/[−–—]/g, '-').replace(/ё/g, 'е');
  if (!s) return '';
  if (/^0\d+$/.test(s)) return s;
  const fr = _parseExactFrac(s);
  if (fr) return fr.d === 1n ? String(fr.n) : `${fr.n}/${fr.d}`;
  return s;
}

function _splitTupleJS(raw) {
  let s = String(raw ?? '').trim();
  if ((s.startsWith('(') && s.endsWith(')')) || (s.startsWith('[') && s.endsWith(']'))) {
    s = s.slice(1, -1).trim();
  }
  if (s.includes(';')) return s.split(';').map((x) => x.trim()).filter(Boolean);
  if (/^-?\d+(?:\.\d+)?\s*,\s*-?\d+(?:\.\d+)?(?:\s*,\s*-?\d+(?:\.\d+)?)*$/.test(s)) {
    return s.split(',').map((x) => x.trim()).filter(Boolean);
  }
  return s ? [s] : [];
}

export function checkTypedAnswer(userAns, expectedAns, answerType = null) {
  const uRaw = String(userAns ?? '').trim().replace(/[−–—]/g, '-');
  if (!uRaw) return { ok: false, formatHint: 'Введите ответ перед проверкой.' };
  const rawType = String(answerType || '').trim().toLowerCase();
  const atype = rawType === 'ordered_pair' ? 'ordered_tuple' : (rawType === 'code' ? 'digit_string' : rawType);
  const alts = String(expectedAns ?? '').split('|').map((x) => x.trim()).filter(Boolean);
  let lastHint = null;
  for (const eRawRaw of alts) {
    const eRaw = eRawRaw.replace(/[−–—]/g, '-');
    if (atype === 'digit_string' || /^0\d+$/.test(eRaw)) {
      if (uRaw === eRaw) return { ok: true, formatHint: null };
      lastHint = /^\d+$/.test(uRaw) && uRaw.length === eRaw.length
        ? null : 'Введи последовательность цифр без пробелов. Сохрани ведущие нули.';
      continue;
    }
    if (atype === 'ordered_tuple' || (eRaw.startsWith('(') && eRaw.endsWith(')') && eRaw.includes(';'))) {
      const up = _splitTupleJS(uRaw).map(_normAnsToken);
      const ep = _splitTupleJS(eRaw).map(_normAnsToken);
      if (up.length !== ep.length) {
        lastHint = `Ожидается упорядоченная пара из ${ep.length} чисел (через точку с запятой).`;
        continue;
      }
      if (up.every((v, i) => v === ep[i])) return { ok: true, formatHint: null };
      continue;
    }
    if (atype === 'boolean' || /^(true|false)$/i.test(eRaw)) {
      if (uRaw.toLowerCase() === eRaw.toLowerCase()) return { ok: true, formatHint: null };
      lastHint = /^(true|false)$/i.test(uRaw) ? null : 'Введите True или False.';
      continue;
    }
    if (atype === 'integer') {
      const ufr = _parseExactFrac(uRaw);
      const efr = _parseExactFrac(eRaw);
      if (!ufr || ufr.d !== 1n) { lastHint = 'Ожидается целое число.'; continue; }
      if (efr && ufr.n === efr.n && ufr.d === efr.d) return { ok: true, formatHint: null };
      continue;
    }
    if (atype === 'exact_fraction' || atype === 'fraction' || atype === 'decimal') {
      const ufr = _parseExactFrac(uRaw);
      const efr = _parseExactFrac(eRaw);
      if (!ufr) { lastHint = atype === 'exact_fraction' ? 'Введи точную дробь в виде числитель/знаменатель.' : 'Ожидается число.'; continue; }
      if (efr && ufr.n === efr.n && ufr.d === efr.d) return { ok: true, formatHint: null };
      continue;
    }
    if (atype === 'set' || eRaw.includes(';')) {
      const up = uRaw.split(';').map(_normAnsToken).filter(Boolean);
      const ep = eRaw.split(';').map(_normAnsToken).filter(Boolean);
      if (new Set(up).size !== up.length) { lastHint = 'В ответе не должно быть повторяющихся элементов.'; continue; }
      if (up.length !== ep.length) { lastHint = `Ожидается ровно ${ep.length} знач. через точку с запятой.`; continue; }
      const su = [...up].sort();
      const se = [...ep].sort();
      if (su.every((v, i) => v === se[i])) return { ok: true, formatHint: null };
      continue;
    }
    const uTok = _normAnsToken(uRaw);
    const eTok = _normAnsToken(eRaw);
    if (uTok === eTok) return { ok: true, formatHint: null };
    const ufr = _parseExactFrac(uRaw);
    const efr = _parseExactFrac(eRaw);
    if (ufr && efr && ufr.n === efr.n && ufr.d === efr.d) return { ok: true, formatHint: null };
  }
  return { ok: false, formatHint: lastHint };
}


export function fireConfetti() {
  if (typeof document === 'undefined') return;
  const layer = document.createElement('div');
  layer.className = 'confetti-layer';
  const colors = ['#315CFF', '#C5F467', '#7054F6', '#12B886', '#FFB45C', '#FF5C5C'];
  for (let i = 0; i < 26; i++) {
    const p = document.createElement('i');
    p.className = 'confetti-p';
    p.style.left = `${(Math.random() * 100).toFixed(1)}%`;
    p.style.background = colors[i % colors.length];
    p.style.animationDelay = `${(Math.random() * 0.35).toFixed(2)}s`;
    p.style.animationDuration = `${(1.2 + Math.random() * 0.7).toFixed(2)}s`;
    layer.appendChild(p);
  }
  document.body.appendChild(layer);
  setTimeout(() => { try { layer.remove(); } catch { /* ignore */ } }, 2100);
}


export function fmtMd(str) {
  const src = String(str ?? '');
  if (!src) return '';
  const tokens = [];
  const stash = (html) => {
    const idx = tokens.length;
    tokens.push(html);
    return `@@MDTOK_${idx}@@`;
  };

  // 1. Fenced code blocks
  let out = src.replace(/```(?:[a-zA-Z0-9_+-]+)?\s*\n?([\s\S]*?)```/g, (_, code) =>
    stash(`<pre style="background:#0B1230;color:#E9ECFF;padding:10px 12px;border-radius:10px;overflow-x:auto;font-family:var(--fm);font-size:.82rem;line-height:1.5;margin:8px 0"><code>${esc(code.trim())}</code></pre>`)
  );
  // 2. Inline code
  out = out.replace(/`([^`\n]+)`/g, (_, code) =>
    stash(`<code style="background:rgba(49,92,255,.12);padding:1px 5px;border-radius:5px;font-family:var(--fm);font-size:.88em">${esc(code)}</code>`)
  );
  // 3. KaTeX display & inline math ($$...$$ and $...$)
  out = out.replace(/\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$/g, (full, blk, inl) => {
    const tex = blk ?? inl;
    if (typeof window !== 'undefined' && window.katex) {
      try {
        return stash(window.katex.renderToString(tex, { throwOnError: false, displayMode: Boolean(blk) }));
      } catch {
        return stash(esc(full));
      }
    }
    return stash(esc(full));
  });
  // 4. Escape all remaining text and format bold
  out = esc(out).replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
  // 5. Restore stashed HTML tokens (iterate in reverse so nested placeholders never collide)
  for (let i = tokens.length - 1; i >= 0; i--) {
    out = out.replace(`@@MDTOK_${i}@@`, tokens[i]);
  }
  return out;
}


export const ACH_ICON_MAP = {
  rocket: '🚀',
  book: '📘',
  check: '✅',
  brain: '🧠',
  trophy: '🏆',
  flame: '🔥',
  fire: '🔥',
  target: '🎯',
  star: '⭐',
  zap: '⚡',
  sparkles: '✨',
  code: '💻',
  graduation: '🎓'
};


export function achIcon(iconName, on) {
  const key = String(iconName || '').trim().toLowerCase();
  if (ACH_ICON_MAP[key]) return ACH_ICON_MAP[key];
  if (iconName && String(iconName).length <= 3 && !/^[a-z]+$/i.test(String(iconName))) return String(iconName);
  return on ? '🏆' : '🔒';
}


export function fmtMoney(n) {
  return `${Math.round(Number(n) || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0')} ₽`;
}


export function fmtDate(val) {
  if (!val) return '—';
  const d = new Date(val);
  if (Number.isNaN(d.getTime())) return String(val);
  return d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });
}


export function fmtDateTime(val) {
  if (!val) return '—';
  const d = new Date(val);
  if (Number.isNaN(d.getTime())) return String(val);
  return d.toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
}


export function initials(name) {
  return String(name || 'БШ')
    .trim()
    .split(/\s+/)
    .map((w) => w[0] || '')
    .join('')
    .slice(0, 2)
    .toUpperCase() || 'БШ';
}


export function subjLabel(s) {
  const k = String(s || '').toLowerCase();
  if (k === 'inf' || k === 'informatics' || k === 'cs') return 'Информатика';
  if (k === 'math' || k === 'mathematics') return 'Математика';
  return s || 'Предмет';
}


export function isInf(s) {
  const k = String(s || '').toLowerCase();
  return k === 'inf' || k === 'informatics' || k === 'cs' || k === 'bayt';
}


export function examTypeLabel(et) {
  const k = String(et || '').toLowerCase();
  if (k === 'oge') return 'ОГЭ';
  if (k === 'ege') return 'ЕГЭ';
  return 'ЕГЭ/ОГЭ';
}


export function fmtTimer(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  const mm = String(Math.floor(s / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}


export function roleLabel(role) {
  const r = String(role || 'student').toLowerCase();
  if (r === 'parent') return 'Родитель';
  if (r === 'admin' || r === 'methodist') return 'Методист';
  return 'Ученик';
}


export function diffStars(d) {
  const n = Math.max(1, Math.min(3, Number(d) || 1));
  return '★'.repeat(n);
}


export function extractRefParam() {
  try {
    const sp = new URLSearchParams(window.location.search);
    return sp.get('ref') || '';
  } catch {
    return '';
  }
}

