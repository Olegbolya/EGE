import { MASCOTS, mascotSVG, normalizeMascot, mascotQuote } from './mascots.js';

// =========================================================================
// Constants & Icons
// =========================================================================
const TOKEN_KEY = 'bezshpor_token';

const ICONS = {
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

const EXAM_TRACKS = [
  { exam_type: 'ege', subject: 'math', title: 'ЕГЭ · Математика', mascot: 'pifagor', mascotName: 'Кот Пифагор' },
  { exam_type: 'ege', subject: 'inf', title: 'ЕГЭ · Информатика', mascot: 'bayt', mascotName: 'Бобёр Байт' },
  { exam_type: 'oge', subject: 'math', title: 'ОГЭ · Математика', mascot: 'pifagor', mascotName: 'Кот Пифагор' },
  { exam_type: 'oge', subject: 'inf', title: 'ОГЭ · Информатика', mascot: 'bayt', mascotName: 'Бобёр Байт' }
];

const BILLING_PLANS = [
  {
    id: 'math_1m',
    code: 'math_1m',
    title: 'Математика · 1 мес',
    subtitle: 'Кот Пифагор · ЕГЭ/ОГЭ',
    basePrice: 890,
    oneTime: false,
    features: ['Интерактивные лекции и FAQ-кэш', 'Банк заданий и контрольные', '300 сообщений маскоту/мес', '30 проверок ч.2 · 25 мин голоса'],
    pro: false
  },
  {
    id: 'inf_1m',
    code: 'inf_1m',
    title: 'Информатика · 1 мес',
    subtitle: 'Бобёр Байт · ЕГЭ/ОГЭ',
    basePrice: 890,
    oneTime: false,
    features: ['Интерактивные лекции и FAQ-кэш', 'Python-тренажёр и контрольные', '300 сообщений маскоту/мес', '30 проверок ч.2 · 25 мин голоса'],
    pro: false
  },
  {
    id: 'bundle_1m',
    code: 'bundle_1m',
    title: 'PRO · 2 предмета',
    subtitle: 'Математика + Информатика',
    basePrice: 1490,
    oneTime: false,
    features: ['Оба предмета: ЕГЭ и ОГЭ', 'Кот Пифагор и Бобёр Байт', '550 сообщений маскотам/мес', '55 проверок ч.2 · 45 мин голоса'],
    pro: true
  },
  {
    id: 'bundle_3m',
    code: 'bundle_3m',
    title: 'PRO · 3 мес (−10%)',
    subtitle: 'Математика + Информатика',
    basePrice: 4020,
    oneTime: false,
    features: ['90 дней доступа к двум предметам', 'Квоты обновляются каждый месяц', 'Экономия 10% от помесячной цены'],
    pro: true
  },
  {
    id: 'bundle_12m',
    code: 'bundle_12m',
    title: 'PRO · 12 мес (−20%)',
    subtitle: 'Весь учебный год до экзамена',
    basePrice: 14300,
    oneTime: false,
    features: ['365 дней доступа к двум предметам', 'Квоты обновляются каждый месяц', 'Максимальная выгода −20%'],
    pro: true
  },
  {
    id: 'booster',
    code: 'booster',
    title: 'Бустер',
    subtitle: 'Разовый микро-пакет',
    basePrice: 190,
    oneTime: true,
    features: ['+30 проверок 2-й части', '+30 минут живого голоса', 'Добавляется к текущей подписке'],
    pro: false
  }
];

const DEFAULT_PYTHON_SNIPPETS = [
  {
    label: 'range() цикл',
    code: 'total = 0\nfor i in range(1, 6):\n    total = total + i\n    print(i, "-> сумма", total)'
  },
  {
    label: 'Перевод в 2-ичную',
    code: 'n = 25\nprint("10 -> 2:", bin(n))\nprint("обратно:", int("11001", 2))\nprint("единиц:", bin(n).count("1"))'
  },
  {
    label: '// и %',
    code: 'for x in range(10, 16):\n    print(x, "// 4 =", x // 4, "ост =", x % 4)'
  },
  {
    label: 'Теория игр (@lru_cache)',
    code: 'from functools import lru_cache\n\nT = 30\n@lru_cache(None)\ndef f(s):\n    if s >= T: return 0\n    nxt = [f(s + 1), f(s * 2)]\n    if any(x == 0 for x in nxt): return 1\n    if all(x == 1 for x in nxt): return -1\n    if any(x == -1 for x in nxt): return 2\n    return -2 if all(x in (1, 2) for x in nxt) else 0\n\nprint("L1:", [s for s in range(1, T) if f(s) == -1])\nprint("W2:", [s for s in range(1, T) if f(s) == 2])'
  }
];

// =========================================================================
// State
// =========================================================================
const state = {
  token: localStorage.getItem(TOKEN_KEY) || '',
  user: null,
  tab: 'today',
  authMode: 'login',
  menuOpen: false,
  loading: false,
  // Data caches
  dashboard: null,
  topics: [],
  activeTopic: null,
  activeSegmentIdx: 0,
  speaking: false,
  lecturePlaying: false,
  lecturePausedAt: 0,
  lectureSpeed: 1,
  lectureSpeedOpen: false,
  lectureFinished: false,
  lectureMuted: false,
  lectureLoadingAudio: false,
  lectureAutoplayBlocked: false,
  lectureSubtitles: false,
  lectureDurations: [],
  lectureBoardStep: 0,
  mascotState: 'idle',
  qaOpen: false,
  qaAnswer: null,
  qaLoading: false,
  segCheckResult: null,
  // Math widgets
  quad: { a: 1, b: -5, c: 6 },
  trigDeg: 150,
  geom: { a: 3, b: 4, k: 2 },
  funcFit: { kind: 'lin', k: 2, b: -1, a: 1, xv: 1, yv: -2 },
  derivX: 1,
  stereo: { angle: 28, k: 2 },
  probW: { p1: 0.4, p2: 0.5 },
  // Informatics widgets
  graphW: { ab: 3, bc: 2, ac: 7, cd: 3, bd: 6 },
  venn: { a: 220, b: 180, ab: 60 },
  fanoUsed: ['0', '10', '110'],
  gridShape: { kind: 'tri', a: 6, b: 4, h: 4 },
  truthW: { op: 'imp', a: 1, b: 0 },
  robotW: { r: 1, c: 1, painted: [], err: '' },
  // CS widget
  pyCode: DEFAULT_PYTHON_SNIPPETS[0].code,
  pyOutput: '',
  pyError: false,
  // Lectures filter
  lectureFilters: { exam_type: '', subject: '' },
  lectureViewMode: 'map',
  // Weak-spot sprint & exam memo
  activeSprint: null,
  sprintAnswers: {},
  sprintResult: null,
  sprintLoading: false,
  examMode: 'quick',
  examMemo: null,
  part2PhotoB64: null,
  part2PhotoName: '',
  // Control work / test
  activeTest: null,
  testAnswers: {},
  testResult: null,
  // Mock exams
  examHistory: [],
  activeExam: null,
  examAnswers: {},
  examCurrentIdx: 0,
  examElapsedSec: 0,
  examSubmitting: false,
  examResult: null,
  // Bank
  bankFilters: { exam_type: '', subject: '', topic_id: '', difficulty: '' },
  bankTasks: [],
  bankHints: {},
  bankAttempts: {},
  // Tutor
  tutorSubject: 'math',
  tutorHistory: [],
  tutorQuota: null,
  tutorSending: false,
  part2Kim: '13',
  part2Loading: false,
  part2Result: null,
  qaListening: false,
  // Achievements / bonuses / referrals
  achievements: null,
  bonuses: null,
  referrals: null,
  // Billing
  billingPlanId: 'bundle_1m',
  billingMethod: 'sbp',
  billingBonusUse: 0,
  billingTargetChildId: null,
  activeSub: null,
  orders: [],
  // Parent
  children: [],
  // Notifications & Entrance Diagnostic
  notifications: [],
  unreadNotifs: 0,
  notifOpen: false,
  activeDiag: null,
  diagAnswers: {},
  diagSubmitting: false,
  diagResult: null,
  diagExamType: 'ege',
  diagTarget: 80,
  diagHours: 4,
  // Admin
  adminOverview: null,
  adminFunnel: null,
  adminTasks: [],
  adminLeads: [],
  // Assistant widget
  assistantOpen: false,
  assistantMsgs: [
    { role: 'bot', text: 'Привет! Я помощник по сайту «без Шпор». Подскажу про тарифы 890/1 490 ₽, лекции с маскотами, оплату по СБП или отмену подписки.' }
  ],
  assistantBusy: false,
  assistantHandoffOpen: false
};

// =========================================================================
// Utilities
// =========================================================================
function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function _toLatexSimple(expr) {
  return String(expr || '')
    .replace(/²/g, '^2')
    .replace(/³/g, '^3')
    .replace(/⁴/g, '^4')
    .replace(/⁵/g, '^5')
    .replace(/⁶/g, '^6')
    .replace(/₁/g, '_1').replace(/₂/g, '_2').replace(/₃/g, '_3').replace(/₄/g, '_4')
    .replace(/₀/g, '_0').replace(/ₙ/g, '_n').replace(/ₘ/g, '_m')
    .replace(/√\(([^)]+)\)/g, '\\sqrt{$1}')
    .replace(/√([A-Za-z0-9]+)/g, '\\sqrt{$1}')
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
    .replace(/½/g, '\\frac{1}{2}')
    .replace(/⊥/g, '\\perp ');
}

function renderMathHTML(raw, { displayMode = false, auto = false } = {}) {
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
      const code = blk ?? inl;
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

  const hasMath = /[=²³⁴₀₁₂₃√±≠≤≥⇒⇔·∈π∞α∠△½⊥/]/.test(txt);
  const cyrCount = (txt.match(/[А-Яа-яЁё]/g) || []).length;
  const ratio = cyrCount / Math.max(1, txt.replace(/\s+/g, '').length);
  if (!hasMath || ratio > 0.45) return esc(txt);

  try {
    return window.katex.renderToString(_toLatexSimple(txt), { throwOnError: false, displayMode });
  } catch {
    return esc(txt);
  }
}

function fireConfetti() {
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

let _lipCtx = null;
let _lipRaf = 0;
let _lipSourceMap = typeof WeakMap !== 'undefined' ? new WeakMap() : null;

function _stopLipSync() {
  if (_lipRaf) {
    try { cancelAnimationFrame(_lipRaf); } catch { /* ignore */ }
    _lipRaf = 0;
  }
  document.querySelectorAll('.mascot-avatar[data-lipsync]').forEach((el) => {
    el.removeAttribute('data-lipsync');
    el.style.removeProperty('--mouth-open');
    el.style.removeProperty('--head-bob');
  });
}

function _attachLipSync(audioEl) {
  _stopLipSync();
  if (!audioEl) return;
  try {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    if (!_lipCtx) _lipCtx = new AC();
    if (_lipCtx.state === 'suspended') _lipCtx.resume().catch(() => {});
    let src = _lipSourceMap ? _lipSourceMap.get(audioEl) : null;
    if (!src) {
      src = _lipCtx.createMediaElementSource(audioEl);
      if (_lipSourceMap) _lipSourceMap.set(audioEl, src);
    }
    const analyser = _lipCtx.createAnalyser();
    analyser.fftSize = 64;
    src.connect(analyser);
    analyser.connect(_lipCtx.destination);
    const buf = new Uint8Array(analyser.frequencyBinCount);

    const tick = () => {
      if (!audioEl || audioEl.paused || audioEl.ended) {
        _stopLipSync();
        return;
      }
      analyser.getByteTimeDomainData(buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i++) {
        const d = (buf[i] - 128) / 128;
        sum += d * d;
      }
      const rms = Math.sqrt(sum / buf.length);
      const amp = Math.min(1, rms * 5.2);
      const mouthOpen = (0.35 + amp * 1.45).toFixed(2);
      const bob = (-amp * 4.5).toFixed(1) + 'px';
      document.querySelectorAll('.mascot-avatar.state-speaking').forEach((el) => {
        el.setAttribute('data-lipsync', 'live');
        el.style.setProperty('--mouth-open', mouthOpen);
        el.style.setProperty('--head-bob', bob);
      });
      _lipRaf = requestAnimationFrame(tick);
    };
    _lipRaf = requestAnimationFrame(tick);
  } catch {
    // Graceful fallback to CSS talking animation
  }
}

function fmtMd(str) {
  const escaped = esc(str);
  const blocks = [];
  const withPlaceholders = escaped.replace(/```(?:[a-zA-Z0-9_+-]+)?\s*\n?([\s\S]*?)```/g, (_, code) => {
    const idx = blocks.length;
    blocks.push(`<pre style="background:#0B1230;color:#E9ECFF;padding:10px 12px;border-radius:10px;overflow-x:auto;font-family:var(--fm);font-size:.82rem;line-height:1.5;margin:8px 0"><code>${code.trim()}</code></pre>`);
    return `@@CODEBLOCK_${idx}@@`;
  });
  const formatted = withPlaceholders
    .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
    .replace(/`([^`]+)`/g, '<code style="background:rgba(49,92,255,.12);padding:1px 5px;border-radius:5px">$1</code>');
  return formatted.replace(/@@CODEBLOCK_(\d+)@@/g, (_, i) => blocks[Number(i)] || '');
}

const ACH_ICON_MAP = {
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

function achIcon(iconName, on) {
  const key = String(iconName || '').trim().toLowerCase();
  if (ACH_ICON_MAP[key]) return ACH_ICON_MAP[key];
  if (iconName && String(iconName).length <= 3 && !/^[a-z]+$/i.test(String(iconName))) return String(iconName);
  return on ? '🏆' : '🔒';
}

function fmtMoney(n) {
  return `${Math.round(Number(n) || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0')} ₽`;
}

function fmtDate(val) {
  if (!val) return '—';
  const d = new Date(val);
  if (Number.isNaN(d.getTime())) return String(val);
  return d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });
}

function fmtDateTime(val) {
  if (!val) return '—';
  const d = new Date(val);
  if (Number.isNaN(d.getTime())) return String(val);
  return d.toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
}

function initials(name) {
  return String(name || 'БШ')
    .trim()
    .split(/\s+/)
    .map((w) => w[0] || '')
    .join('')
    .slice(0, 2)
    .toUpperCase() || 'БШ';
}

function subjLabel(s) {
  const k = String(s || '').toLowerCase();
  if (k === 'inf' || k === 'informatics' || k === 'cs') return 'Информатика';
  if (k === 'math' || k === 'mathematics') return 'Математика';
  return s || 'Предмет';
}

function isInf(s) {
  const k = String(s || '').toLowerCase();
  return k === 'inf' || k === 'informatics' || k === 'cs' || k === 'bayt';
}

function examTypeLabel(et) {
  const k = String(et || '').toLowerCase();
  if (k === 'oge') return 'ОГЭ';
  if (k === 'ege') return 'ЕГЭ';
  return 'ЕГЭ/ОГЭ';
}

function fmtTimer(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  const mm = String(Math.floor(s / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}

let examTimerId = null;

function stopExamTimer() {
  if (examTimerId !== null) {
    clearInterval(examTimerId);
    examTimerId = null;
  }
}

function updateExamTimerDOM() {
  if (!state.activeExam) return;
  const limit = Number(state.activeExam.time_limit_sec) || 1800;
  const remaining = Math.max(0, limit - state.examElapsedSec);
  const valEl = document.getElementById('exam-timer-val');
  if (valEl) valEl.textContent = fmtTimer(remaining);
  const box = document.getElementById('exam-timer-box');
  if (box) {
    box.classList.toggle('warn', remaining > 60 && remaining <= 300);
    box.classList.toggle('danger', remaining <= 60);
  }
}

function startExamTimer() {
  stopExamTimer();
  examTimerId = setInterval(() => {
    if (!state.activeExam || state.examResult || state.tab !== 'exams') {
      stopExamTimer();
      return;
    }
    const limit = Number(state.activeExam.time_limit_sec) || 1800;
    state.examElapsedSec = Math.min(limit, state.examElapsedSec + 1);
    updateExamTimerDOM();
    if (limit - state.examElapsedSec <= 0) {
      stopExamTimer();
      submitActiveExam(true);
    }
  }, 1000);
}

function roleLabel(role) {
  const r = String(role || 'student').toLowerCase();
  if (r === 'parent') return 'Родитель';
  if (r === 'admin' || r === 'methodist') return 'Методист';
  return 'Ученик';
}

function diffStars(d) {
  const n = Math.max(1, Math.min(3, Number(d) || 1));
  return '★'.repeat(n);
}

function getBonusBalance() {
  const b = state.bonuses?.bonus_points
    ?? state.dashboard?.stats?.bonus_points
    ?? state.dashboard?.bonus_points
    ?? state.user?.bonus_points
    ?? 0;
  return Number(b) || 0;
}

function toast(msg, kind = 'info') {
  const root = document.getElementById('toast-root');
  if (!root) return;
  const el = document.createElement('div');
  el.className = `toast ${kind}`;
  el.innerHTML = `<span>${esc(msg)}</span><button type="button" aria-label="Закрыть" style="opacity:.6;font-weight:800">×</button>`;
  el.querySelector('button').addEventListener('click', () => el.remove());
  root.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function copyText(text, label = 'Скопировано') {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(
      () => toast(label, 'success'),
      () => fallbackCopy(text, label)
    );
  } else {
    fallbackCopy(text, label);
  }
}

function fallbackCopy(text, label) {
  const ta = document.createElement('textarea');
  ta.value = text;
  document.body.appendChild(ta);
  ta.select();
  try {
    document.execCommand('copy');
    toast(label, 'success');
  } catch {
    toast('Не удалось скопировать — выделите текст вручную', 'warning');
  }
  ta.remove();
}

function extractRefParam() {
  try {
    const sp = new URLSearchParams(window.location.search);
    return sp.get('ref') || '';
  } catch {
    return '';
  }
}

// =========================================================================
// Safe API client
// =========================================================================
async function api(path, options = {}) {
  const headers = Object.assign({}, options.headers || {});
  if (state.token && !headers.Authorization) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  if (options.body && typeof options.body !== 'string' && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    options = Object.assign({}, options, { body: JSON.stringify(options.body) });
  }
  let res;
  try {
    res = await fetch(path, Object.assign({}, options, { headers }));
  } catch {
    throw new Error('Нет связи с сервером /api. Проверьте подключение.');
  }

  let data = null;
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    try {
      data = await res.json();
    } catch {
      data = null;
    }
  } else {
    try {
      const txt = await res.text();
      data = txt ? { message: txt } : null;
    } catch {
      data = null;
    }
  }

  if (res.status === 401 && !options.ignoreAuth) {
    clearSession();
    render();
    throw new Error(data?.detail || data?.message || 'Сессия истекла — войдите снова.');
  }

  if (!res.ok) {
    const detail = data?.detail;
    let msg = data?.error || data?.message || `Ошибка ${res.status}`;
    if (typeof detail === 'string') msg = detail;
    else if (Array.isArray(detail)) msg = detail.map((d) => d.msg || JSON.stringify(d)).join('; ');
    const err = new Error(msg);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

function saveSession(token, user) {
  state.token = token;
  if (user) state.user = user;
  localStorage.setItem(TOKEN_KEY, token);
}

function clearSession() {
  stopSpeech();
  stopExamTimer();
  state.token = '';
  state.user = null;
  state.dashboard = null;
  state.activeTopic = null;
  state.activeTest = null;
  state.testResult = null;
  state.activeExam = null;
  state.examAnswers = {};
  state.examCurrentIdx = 0;
  state.examElapsedSec = 0;
  state.examSubmitting = false;
  state.examResult = null;
  state.examHistory = [];
  localStorage.removeItem(TOKEN_KEY);
}

// =========================================================================
// Continuous Lecture Player Engine (Yandex SpeechKit TTS + YouTube controls)
// =========================================================================
const LEC_SPEED_MIN = 0.5;
const LEC_SPEED_MAX = 2.0;
const LEC_SPEED_STEP = 0.05;
const LEC_SPEED_PRESETS = [0.75, 1.0, 1.25, 1.5, 1.75];

function _clampSpeed(raw) {
  const n = Number(raw);
  const safe = Number.isFinite(n) ? n : 1;
  const clamped = Math.max(LEC_SPEED_MIN, Math.min(LEC_SPEED_MAX, safe));
  return Math.round(clamped * 20) / 20;
}

function _fmtSpeed(v) {
  return `${_clampSpeed(v).toFixed(2)}×`;
}

function _setLectureSpeed(nextRaw) {
  const speed = _clampSpeed(nextRaw);
  state.lectureSpeed = speed;
  if (currentAudio) currentAudio.playbackRate = speed;
  const label = _fmtSpeed(speed);
  const btn = document.getElementById('btn-lec-speed');
  if (btn) btn.textContent = label;
  const valEl = document.getElementById('lec-speed-val');
  if (valEl) valEl.textContent = label;
  const slider = document.getElementById('lec-speed-slider');
  if (slider) slider.value = speed.toFixed(2);
  document.querySelectorAll('[data-lec-speed-set]').forEach((el) => {
    const pv = _clampSpeed(el.getAttribute('data-lec-speed-set'));
    el.classList.toggle('active', Math.abs(pv - speed) < 0.001);
  });
  return speed;
}

function _splitLongCue(sentence, maxLen = 88) {
  const trimmed = String(sentence || '').trim();
  if (!trimmed) return [];
  if (trimmed.length <= maxLen) return [trimmed];
  const clauses = trimmed.split(/(?<=[,:;—–])\s+/).map((p) => p.trim()).filter(Boolean);
  const out = [];
  let cur = '';
  const pushWordWrapped = (piece) => {
    const words = piece.split(/\s+/).filter(Boolean);
    let buf = '';
    for (const w of words) {
      if (!buf) buf = w;
      else if (buf.length + 1 + w.length <= maxLen) buf += ` ${w}`;
      else { out.push(buf); buf = w; }
    }
    if (buf) out.push(buf);
  };
  for (const cl of clauses) {
    if (cl.length > maxLen) {
      if (cur) { out.push(cur); cur = ''; }
      pushWordWrapped(cl);
    } else if (!cur) {
      cur = cl;
    } else if (cur.length + 1 + cl.length <= maxLen) {
      cur += ` ${cl}`;
    } else {
      out.push(cur);
      cur = cl;
    }
  }
  if (cur) out.push(cur);
  return out;
}

function _buildSubtitleCues(text) {
  const clean = String(text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
  if (!clean) return [];
  const sentences = clean.split(/(?<=[.!?…])\s+/).map((s) => s.trim()).filter(Boolean);
  const pieces = [];
  for (const sent of sentences) {
    if (sent.length <= 96) pieces.push(sent);
    else pieces.push(..._splitLongCue(sent, 88));
  }
  const totalLen = Math.max(1, pieces.reduce((sum, p) => sum + Math.max(1, p.length), 0));
  let acc = 0;
  return pieces.map((p, i) => {
    const startPct = (acc / totalLen) * 100;
    acc += Math.max(1, p.length);
    const endPct = i === pieces.length - 1 ? 100 : (acc / totalLen) * 100;
    return { text: p, startPct, endPct };
  });
}

function _getActiveSubtitleCue(seg, segPct) {
  const cues = _buildSubtitleCues(_segSpeechText(seg));
  if (!cues.length) return { text: '', idx: 0, total: 0 };
  const pct = Math.max(0, Math.min(100, Number(segPct) || 0));
  for (let i = 0; i < cues.length; i++) {
    if (pct <= cues[i].endPct || i === cues.length - 1) {
      return { text: cues[i].text, idx: i, total: cues.length };
    }
  }
  return { text: cues[0].text, idx: 0, total: cues.length };
}
const ttsBlobCache = new Map();
let currentAudio = null;
let currentAudioSegKey = null;
let qaAudio = null;
let speechAbort = null;
let qaAbort = null;

function _fmtTime(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${m}:${String(r).padStart(2, '0')}`;
}

function _segSpeechText(seg) {
  return String(seg?.speech || seg?.text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
}

function _segMascot(topic) {
  return topic && isInf(topic.subject) ? 'bayt' : 'pifagor';
}

function _stopQaAudio() {
  if (qaAbort) {
    try { qaAbort.abort(); } catch { /* ignore */ }
    qaAbort = null;
  }
  if (qaAudio) {
    try {
      qaAudio.pause();
      qaAudio.onended = null;
      qaAudio.onerror = null;
      qaAudio.src = '';
    } catch { /* ignore */ }
    qaAudio = null;
  }
}

function stopSpeech() {
  if (speechAbort) {
    try { speechAbort.abort(); } catch { /* ignore */ }
    speechAbort = null;
  }
  _stopQaAudio();
  if (currentAudio) {
    try {
      currentAudio.pause();
      currentAudio.onended = null;
      currentAudio.onerror = null;
      currentAudio.ontimeupdate = null;
      currentAudio.onloadedmetadata = null;
      currentAudio.src = '';
    } catch { /* ignore */ }
    currentAudio = null;
  }
  currentAudioSegKey = null;
  try {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  } catch { /* ignore */ }
  state.speaking = false;
  state.lecturePlaying = false;
  state.lectureLoadingAudio = false;
  state.lecturePausedAt = 0;
  if (state.mascotState === 'speaking') state.mascotState = 'idle';
  updateMascotDOM();
}

async function fetchSegmentAudioUrl(text, mascot, signal) {
  const clean = String(text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 1500);
  if (!clean) return null;
  const key = `${mascot}:${clean}`;
  if (ttsBlobCache.has(key)) return ttsBlobCache.get(key);
  if (!state.token) return null;
  const resp = await fetch('/api/tts', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${state.token}`
    },
    body: JSON.stringify({ text: clean, mascot }),
    signal
  });
  if (!resp.ok) return null;
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  ttsBlobCache.set(key, url);
  return url;
}

function prefetchNextSegment(topic, currentIdx) {
  if (!topic || !state.token) return;
  const segs = getSegments(topic);
  const next = segs[currentIdx + 1];
  if (!next) return;
  const text = _segSpeechText(next);
  const mascot = _segMascot(topic);
  fetchSegmentAudioUrl(text, mascot).catch(() => { /* silent prefetch */ });
}

function _speakBrowserFallback(clean, onDone) {
  if (!('speechSynthesis' in window)) {
    state.speaking = false;
    state.lecturePlaying = false;
    state.lectureLoadingAudio = false;
    state.mascotState = 'idle';
    updateMascotDOM();
    toast('Озвучка speechSynthesis не поддерживается вашим браузером', 'warning');
    return;
  }
  const utter = new SpeechSynthesisUtterance(clean);
  utter.lang = 'ru-RU';
  utter.rate = state.lectureSpeed || 1;
  try {
    const voices = window.speechSynthesis.getVoices() || [];
    const ru = voices.find((v) => v.lang && v.lang.toLowerCase().startsWith('ru'));
    if (ru) utter.voice = ru;
  } catch { /* ignore */ }
  utter.onstart = () => {
    state.speaking = true;
    state.lecturePlaying = true;
    state.lectureLoadingAudio = false;
    state.mascotState = 'speaking';
    updateMascotDOM();
  };
  utter.onend = () => {
    state.speaking = false;
    state.mascotState = 'idle';
    updateMascotDOM();
    if (typeof onDone === 'function') onDone();
  };
  utter.onerror = () => {
    state.speaking = false;
    state.lecturePlaying = false;
    state.lectureLoadingAudio = false;
    state.mascotState = 'idle';
    updateMascotDOM();
  };
  state.speaking = true;
  state.lecturePlaying = true;
  state.lectureLoadingAudio = false;
  state.mascotState = 'speaking';
  updateMascotDOM();
  window.speechSynthesis.speak(utter);
}

function getLectureTimeline() {
  if (!state.activeTopic) return { durs: [1], offsets: [0], total: 1, segTime: 0, segDur: 1, segPct: 0, globalSec: 0, globalPct: 0 };
  const segs = getSegments(state.activeTopic);
  const durs = segs.map((s, i) => {
    const known = Number(state.lectureDurations[i]);
    if (Number.isFinite(known) && known > 0.5) return known;
    return Math.max(6, Math.round(_segSpeechText(s).length / 13.5));
  });
  const offsets = [];
  let total = 0;
  for (let i = 0; i < durs.length; i++) {
    offsets.push(total);
    total += durs[i];
  }
  total = Math.max(1, total);
  const idx = Math.max(0, Math.min(state.activeSegmentIdx, segs.length - 1));
  const liveDur = currentAudio && Number.isFinite(currentAudio.duration) && currentAudio.duration > 0.5
    ? currentAudio.duration
    : durs[idx];
  const segTime = currentAudio
    ? Math.max(0, Math.min(liveDur, currentAudio.currentTime || 0))
    : Math.max(0, Math.min(liveDur, state.lecturePausedAt || 0));
  const segPct = liveDur ? Math.max(0, Math.min(100, (segTime / liveDur) * 100)) : 0;
  const globalSec = Math.max(0, Math.min(total, (offsets[idx] || 0) + segTime));
  const globalPct = Math.max(0, Math.min(100, (globalSec / total) * 100));
  return { durs, offsets, total, segTime, segDur: liveDur, segPct, globalSec, globalPct };
}

function updateBoardStepDOM(stepIdx) {
  const board = document.getElementById('lecture-visual-board');
  if (!board) return;
  const lines = board.querySelectorAll('.vb-line');
  const count = lines.length;
  const focusIdx = count > 0 ? Math.min(count - 1, Math.floor((stepIdx / 3) * count)) : 0;
  board.dataset.step = String(stepIdx);
  board.dataset.focus = String(focusIdx);
  lines.forEach((el, i) => {
    el.classList.toggle('is-focus', i === focusIdx);
    el.classList.toggle('is-done', i < focusIdx);
  });
  const dots = board.querySelectorAll('[data-vb-step]');
  dots.forEach((d) => {
    d.classList.toggle('on', Number(d.getAttribute('data-vb-step')) === stepIdx);
  });
  const arrow = board.querySelector('.vb-arrow-wrap');
  const targetLine = lines[focusIdx];
  if (arrow && targetLine) {
    const top = targetLine.offsetTop + (targetLine.offsetHeight / 2) - 18;
    arrow.style.transform = `translateY(${Math.max(0, top)}px)`;
  }
  const callout = document.getElementById('vb-callout-text');
  const tips = board.dataset.tips ? JSON.parse(board.dataset.tips) : [];
  if (callout && tips[stepIdx]) {
    callout.textContent = tips[stepIdx];
  }
}

function updateLectureProgressDOM() {
  if (!state.activeTopic) return;
  const tl = getLectureTimeline();
  const seekEl = document.getElementById('lec-seek');
  const curEl = document.getElementById('lec-time-cur');
  const durEl = document.getElementById('lec-time-dur');
  if (seekEl) {
    seekEl.value = tl.globalPct.toFixed(2);
    seekEl.style.setProperty('--seek-pct', `${tl.globalPct.toFixed(2)}%`);
  }
  if (curEl) curEl.textContent = _fmtTime(tl.globalSec);
  if (durEl) durEl.textContent = _fmtTime(tl.total);

  const segs = getSegments(state.activeTopic);
  const idx = Math.max(0, Math.min(state.activeSegmentIdx, segs.length - 1));
  const chapters = document.querySelectorAll('.yt-chapter');
  chapters.forEach((ch, i) => {
    const fill = ch.querySelector('.yt-ch-fill');
    ch.style.flexGrow = String(Math.max(1, Math.round(tl.durs[i] || 10)));
    ch.classList.toggle('active', i === idx);
    ch.classList.toggle('done', i < idx);
    if (fill) {
      fill.style.width = i < idx ? '100%' : i === idx ? `${tl.segPct.toFixed(2)}%` : '0%';
    }
  });

  if (currentAudio && !currentAudio.paused) {
    const nextStep = Math.min(2, Math.floor((tl.segPct / 100) * 3));
    if (nextStep !== state.lectureBoardStep) {
      state.lectureBoardStep = nextStep;
      updateBoardStepDOM(nextStep);
    }
  }

  if (state.lectureSubtitles) {
    const capEl = document.getElementById('lec-captions-text');
    if (capEl && segs[idx]) {
      const cue = _getActiveSubtitleCue(segs[idx], tl.segPct);
      if (capEl.textContent !== cue.text) {
        capEl.textContent = cue.text;
      }
    }
  }
}

function _handleSegmentEnded(idx) {
  if (!state.activeTopic) return;
  const segs = getSegments(state.activeTopic);
  if (idx + 1 < segs.length) {
    playSegment(idx + 1, 0);
  } else {
    state.lecturePlaying = false;
    state.speaking = false;
    state.lectureLoadingAudio = false;
    state.lectureFinished = true;
    state.lecturePausedAt = 0;
    state.mascotState = 'celebrate';
    render();
  }
}

async function playSegment(idx, resumeSec = 0) {
  if (!state.activeTopic) return;
  const segs = getSegments(state.activeTopic);
  const clamped = Math.max(0, Math.min(idx, segs.length - 1));
  const seg = segs[clamped];
  const clean = _segSpeechText(seg);
  const mascot = _segMascot(state.activeTopic);
  const segKey = `${state.activeTopic.id}:${clamped}:${mascot}`;

  // Stop any previous audio cleanly without wiping ttsBlobCache
  if (speechAbort) {
    try { speechAbort.abort(); } catch { /* ignore */ }
    speechAbort = null;
  }
  _stopQaAudio();
  if (currentAudio) {
    try {
      currentAudio.pause();
      currentAudio.onended = null;
      currentAudio.onerror = null;
      currentAudio.ontimeupdate = null;
      currentAudio.onloadedmetadata = null;
      currentAudio.src = '';
    } catch { /* ignore */ }
    currentAudio = null;
  }
  try {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  } catch { /* ignore */ }

  state.activeSegmentIdx = clamped;
  state.lectureFinished = false;
  state.qaOpen = false;
  state.qaAnswer = null;
  state.segCheckResult = null;
  state.lecturePausedAt = resumeSec;
  state.lectureAutoplayBlocked = false;
  state.lectureLoadingAudio = true;
  state.lecturePlaying = true;
  state.speaking = false;
  state.lectureBoardStep = 0;
  state.mascotState = 'thinking';
  render();

  if (!clean) {
    state.lectureLoadingAudio = false;
    state.lecturePlaying = false;
    updateMascotDOM();
    return;
  }

  prefetchNextSegment(state.activeTopic, clamped);

  const ac = new AbortController();
  speechAbort = ac;
  let url = null;
  try {
    url = await fetchSegmentAudioUrl(clean, mascot, ac.signal);
  } catch (err) {
    if (err && err.name === 'AbortError') return;
    url = null;
  }
  if (ac.signal.aborted) return;
  speechAbort = null;

  if (!url) {
    _speakBrowserFallback(clean, () => _handleSegmentEnded(clamped));
    return;
  }

  const audio = new Audio(url);
  audio.playbackRate = state.lectureSpeed || 1;
  audio.muted = Boolean(state.lectureMuted);
  currentAudio = audio;
  currentAudioSegKey = segKey;

  audio.onloadedmetadata = () => {
    if (currentAudio !== audio) return;
    if (Number.isFinite(audio.duration) && audio.duration > 0.5) {
      state.lectureDurations[clamped] = audio.duration;
    }
    if (resumeSec > 0 && Number.isFinite(audio.duration) && audio.duration > 0) {
      audio.currentTime = Math.min(resumeSec, Math.max(0, audio.duration - 0.3));
    }
    updateLectureProgressDOM();
    updateBoardStepDOM(state.lectureBoardStep);
  };
  audio.ontimeupdate = () => {
    if (currentAudio !== audio) return;
    state.lecturePausedAt = audio.currentTime || 0;
    updateLectureProgressDOM();
  };
  audio.onplay = () => {
    if (currentAudio !== audio) return;
    state.speaking = true;
    state.lecturePlaying = true;
    state.lectureLoadingAudio = false;
    state.lectureAutoplayBlocked = false;
    state.mascotState = 'speaking';
    updateMascotDOM();
    _attachLipSync(audio);
  };
  audio.onpause = () => {
    if (currentAudio !== audio) return;
    _stopLipSync();
    if (!audio.ended) {
      state.speaking = false;
      state.lecturePlaying = false;
      if (state.mascotState === 'speaking') state.mascotState = 'idle';
      updateMascotDOM();
    }
  };
  audio.onended = () => {
    if (currentAudio !== audio) return;
    state.lecturePausedAt = 0;
    _handleSegmentEnded(clamped);
  };
  audio.onerror = () => {
    if (currentAudio !== audio) return;
    state.lectureLoadingAudio = false;
    state.speaking = false;
    state.lecturePlaying = false;
    updateMascotDOM();
    _speakBrowserFallback(clean, () => _handleSegmentEnded(clamped));
  };

  try {
    await audio.play();
  } catch (err) {
    if (currentAudio !== audio) return;
    state.lectureLoadingAudio = false;
    state.speaking = false;
    state.lecturePlaying = false;
    if (err && err.name === 'NotAllowedError') {
      state.lectureAutoplayBlocked = true;
      state.mascotState = 'idle';
      render();
    } else {
      _speakBrowserFallback(clean, () => _handleSegmentEnded(clamped));
    }
  }
}

function pauseLecture() {
  _stopLipSync();
  if (currentAudio && !currentAudio.paused) {
    state.lecturePausedAt = currentAudio.currentTime || state.lecturePausedAt || 0;
    try { currentAudio.pause(); } catch { /* ignore */ }
  }
  try {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  } catch { /* ignore */ }
  state.lecturePlaying = false;
  state.speaking = false;
  state.lectureLoadingAudio = false;
  if (state.mascotState === 'speaking') state.mascotState = 'idle';
  updateMascotDOM();
}

async function resumeLecture() {
  if (!state.activeTopic) return;
  const mascot = _segMascot(state.activeTopic);
  const segKey = `${state.activeTopic.id}:${state.activeSegmentIdx}:${mascot}`;
  _stopQaAudio();
  if (currentAudio && currentAudioSegKey === segKey && !currentAudio.ended) {
    currentAudio.playbackRate = state.lectureSpeed || 1;
    currentAudio.muted = Boolean(state.lectureMuted);
    state.lectureAutoplayBlocked = false;
    try {
      await currentAudio.play();
      state.lecturePlaying = true;
      state.speaking = true;
      state.mascotState = 'speaking';
      updateMascotDOM();
      return;
    } catch (err) {
      if (err && err.name === 'NotAllowedError') {
        state.lectureAutoplayBlocked = true;
        render();
        return;
      }
    }
  }
  await playSegment(state.activeSegmentIdx, state.lecturePausedAt || 0);
}

function seekLectureToGlobalSec(targetSec) {
  if (!state.activeTopic) return;
  const tl = getLectureTimeline();
  const clamped = Math.max(0, Math.min(tl.total - 0.15, Number(targetSec) || 0));
  let targetIdx = 0;
  for (let i = 0; i < tl.offsets.length; i++) {
    if (clamped >= tl.offsets[i]) targetIdx = i;
  }
  const offsetInSeg = Math.max(0, clamped - (tl.offsets[targetIdx] || 0));
  if (targetIdx === state.activeSegmentIdx && currentAudio && Number.isFinite(currentAudio.duration) && currentAudio.duration > 0) {
    currentAudio.currentTime = Math.min(offsetInSeg, Math.max(0, currentAudio.duration - 0.15));
    state.lecturePausedAt = currentAudio.currentTime;
    const step = Math.min(2, Math.floor((currentAudio.currentTime / currentAudio.duration) * 3));
    state.lectureBoardStep = step;
    updateLectureProgressDOM();
    updateBoardStepDOM(step);
  } else {
    playSegment(targetIdx, offsetInSeg);
  }
}

function seekLectureBy(deltaSec) {
  if (!state.activeTopic) return;
  const tl = getLectureTimeline();
  seekLectureToGlobalSec(tl.globalSec + deltaSec);
}

function seekLectureToPct(pct) {
  if (!state.activeTopic) return;
  const tl = getLectureTimeline();
  const clamped = Math.max(0, Math.min(100, Number(pct) || 0));
  seekLectureToGlobalSec((clamped / 100) * tl.total);
}

async function speakQaText(text) {
  const clean = String(text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
  if (!clean || !state.activeTopic) return;
  pauseLecture();
  _stopQaAudio();
  const mascot = _segMascot(state.activeTopic);
  const ac = new AbortController();
  qaAbort = ac;
  try {
    const url = await fetchSegmentAudioUrl(clean, mascot, ac.signal);
    if (ac.signal.aborted || !url) return;
    qaAbort = null;
    const audio = new Audio(url);
    audio.playbackRate = state.lectureSpeed || 1;
    audio.muted = Boolean(state.lectureMuted);
    qaAudio = audio;
    audio.onended = () => {
      _stopLipSync();
      if (qaAudio === audio) qaAudio = null;
      if (state.mascotState === 'speaking') state.mascotState = 'happy';
      updateMascotDOM();
    };
    audio.onerror = () => {
      _stopLipSync();
      if (qaAudio === audio) qaAudio = null;
    };
    state.mascotState = 'speaking';
    updateMascotDOM();
    await audio.play();
    _attachLipSync(audio);
  } catch (err) {
    if (err && err.name === 'AbortError') return;
    _speakBrowserFallback(clean);
  }
}

function updateMascotDOM() {
  const wrap = document.getElementById('stage-mascot-slot');
  const eq = document.getElementById('stage-eq');
  const playBtn = document.getElementById('btn-lec-play');
  const statusEl = document.getElementById('lec-status-pill');
  if (wrap && state.activeTopic) {
    const kind = isInf(state.activeTopic.subject) ? 'bayt' : 'pifagor';
    wrap.innerHTML = mascotSVG(kind, state.mascotState, 120);
  }
  if (eq) eq.classList.toggle('on', state.speaking);
  if (playBtn) {
    playBtn.innerHTML = state.lectureLoadingAudio
      ? '…'
      : state.lecturePlaying ? '⏸' : '▶';
    playBtn.setAttribute('aria-label', state.lecturePlaying ? 'Пауза' : 'Продолжить');
  }
  if (statusEl) {
    statusEl.textContent = state.lectureLoadingAudio
      ? 'Готовим озвучку…'
      : state.lecturePlaying
        ? 'Идёт лекция'
        : state.qaOpen
          ? 'Пауза · вопрос'
          : state.lectureFinished
            ? 'Лекция завершена'
            : 'Пауза';
  }
  updateLectureProgressDOM();
}

// =========================================================================
// Safe Built-in Mini-Python Interpreter (NO eval / NO new Function)
// Supports assignments, print(...), for i in range(...):, bin(), int(x, base),
// arithmetic (+ - * / // % **), string methods .count()/.replace(), comparisons
// =========================================================================
function tokenizeExpr(expr) {
  const tokens = [];
  let i = 0;
  while (i < expr.length) {
    const ch = expr[i];
    if (/\s/.test(ch)) { i++; continue; }
    if (ch === '"' || ch === "'") {
      const q = ch;
      let s = '';
      i++;
      while (i < expr.length && expr[i] !== q) {
        if (expr[i] === '\\' && i + 1 < expr.length) { s += expr[i + 1]; i += 2; }
        else { s += expr[i++]; }
      }
      i++;
      tokens.push({ t: 'str', v: s });
      continue;
    }
    if (/\d/.test(ch) || (ch === '.' && /\d/.test(expr[i + 1] || ''))) {
      let num = '';
      while (i < expr.length && /[\d.]/.test(expr[i])) num += expr[i++];
      tokens.push({ t: 'num', v: Number(num) });
      continue;
    }
    const two = expr.slice(i, i + 2);
    if (['//', '**', '==', '!=', '<=', '>='].includes(two)) {
      tokens.push({ t: 'op', v: two });
      i += 2;
      continue;
    }
    if ('+-*/%()[].,<>='.includes(ch)) {
      tokens.push({ t: ch === '.' ? 'dot' : 'op', v: ch });
      i++;
      continue;
    }
    if (/[a-zA-Z_а-яА-Я]/.test(ch)) {
      let id = '';
      while (i < expr.length && /[a-zA-Z0-9_а-яА-Я]/.test(expr[i])) id += expr[i++];
      tokens.push({ t: 'id', v: id });
      continue;
    }
    throw new Error(`Неподдерживаемый символ: "${ch}"`);
  }
  return tokens;
}

function splitTopArgs(str) {
  const args = [];
  let cur = '';
  let depth = 0;
  let quote = null;
  for (let i = 0; i < str.length; i++) {
    const ch = str[i];
    if (quote) {
      cur += ch;
      if (ch === quote && str[i - 1] !== '\\') quote = null;
      continue;
    }
    if (ch === '"' || ch === "'") { quote = ch; cur += ch; continue; }
    if (ch === '(' || ch === '[') { depth++; cur += ch; continue; }
    if (ch === ')' || ch === ']') { depth--; cur += ch; continue; }
    if (ch === ',' && depth === 0) { args.push(cur.trim()); cur = ''; continue; }
    cur += ch;
  }
  if (cur.trim()) args.push(cur.trim());
  return args;
}

function evalMiniExpr(raw, env) {
  const tokens = tokenizeExpr(raw);
  let pos = 0;
  const peek = () => tokens[pos];
  const take = () => tokens[pos++];

  function callBuiltin(name, args) {
    if (name === 'bin') {
      const n = Math.trunc(Number(args[0] ?? 0));
      return n < 0 ? '-0b' + (-n).toString(2) : '0b' + n.toString(2);
    }
    if (name === 'hex') return '0x' + Math.trunc(Number(args[0] ?? 0)).toString(16);
    if (name === 'oct') return '0o' + Math.trunc(Number(args[0] ?? 0)).toString(8);
    if (name === 'int') {
      const base = args.length > 1 ? Number(args[1]) : 10;
      const parsed = parseInt(String(args[0] ?? '0'), base);
      return Number.isNaN(parsed) ? 0 : parsed;
    }
    if (name === 'str') return String(args[0] ?? '');
    if (name === 'abs') return Math.abs(Number(args[0] ?? 0));
    if (name === 'len') return args[0] != null ? String(args[0]).length : 0;
    if (name === 'range') {
      const a = args.map(Number);
      let start = 0, stop = 0, step = 1;
      if (a.length === 1) stop = a[0];
      else if (a.length === 2) { start = a[0]; stop = a[1]; }
      else if (a.length >= 3) { start = a[0]; stop = a[1]; step = a[2] || 1; }
      const out = [];
      for (let k = start; step > 0 ? k < stop : k > stop; k += step) {
        out.push(k);
        if (out.length > 200) throw new Error('range() ограничен 200 элементами в мини-песочнице');
      }
      return out;
    }
    throw new Error(`Функция ${name}() не поддерживается в мини-песочнице`);
  }

  function parseCmp() {
    let left = parseAdd();
    while (peek() && peek().t === 'op' && ['==', '!=', '<', '>', '<=', '>='].includes(peek().v)) {
      const op = take().v;
      const right = parseAdd();
      if (op === '==') left = left === right;
      else if (op === '!=') left = left !== right;
      else if (op === '<') left = left < right;
      else if (op === '>') left = left > right;
      else if (op === '<=') left = left <= right;
      else if (op === '>=') left = left >= right;
    }
    return left;
  }

  function parseAdd() {
    let left = parseMul();
    while (peek() && peek().t === 'op' && (peek().v === '+' || peek().v === '-')) {
      const op = take().v;
      const right = parseMul();
      if (op === '+') left = (typeof left === 'string' || typeof right === 'string') ? String(left) + String(right) : Number(left) + Number(right);
      else left = Number(left) - Number(right);
    }
    return left;
  }

  function parseMul() {
    let left = parsePow();
    while (peek() && peek().t === 'op' && ['*', '/', '//', '%'].includes(peek().v)) {
      const op = take().v;
      const right = parsePow();
      if (op === '*') left = typeof left === 'string' ? left.repeat(Math.max(0, Number(right))) : Number(left) * Number(right);
      else if (op === '/') left = Number(left) / Number(right);
      else if (op === '//') left = Math.floor(Number(left) / Number(right));
      else if (op === '%') left = ((Number(left) % Number(right)) + Number(right)) % Number(right);
    }
    return left;
  }

  function parsePow() {
    let base = parseUnary();
    if (peek() && peek().t === 'op' && peek().v === '**') {
      take();
      const exp = parsePow();
      base = Math.pow(Number(base), Number(exp));
    }
    return base;
  }

  function parseUnary() {
    if (peek() && peek().t === 'op' && peek().v === '-') { take(); return -Number(parseUnary()); }
    if (peek() && peek().t === 'op' && peek().v === '+') { take(); return +Number(parseUnary()); }
    return parsePostfix();
  }

  function parsePostfix() {
    let val = parsePrimary();
    while (peek() && peek().t === 'dot') {
      take();
      const method = take();
      if (!method || method.t !== 'id') throw new Error('Ожидалось имя метода после точки');
      if (peek() && peek().t === 'op' && peek().v === '(') {
        take();
        const mArgs = [];
        if (!(peek() && peek().t === 'op' && peek().v === ')')) {
          mArgs.push(parseCmp());
          while (peek() && peek().t === 'op' && peek().v === ',') {
            take();
            mArgs.push(parseCmp());
          }
        }
        if (!(peek() && peek().t === 'op' && peek().v === ')')) throw new Error('Не закрыта скобка )');
        take();
        const s = String(val);
        if (method.v === 'count') val = s.split(String(mArgs[0] ?? '')).length - 1;
        else if (method.v === 'upper') val = s.toUpperCase();
        else if (method.v === 'lower') val = s.toLowerCase();
        else throw new Error(`Метод .${method.v}() не поддерживается`);
      }
    }
    return val;
  }

  function parsePrimary() {
    const tok = take();
    if (!tok) throw new Error('Неожиданный конец выражения');
    if (tok.t === 'num' || tok.t === 'str') return tok.v;
    if (tok.t === 'id') {
      if (tok.v === 'True') return true;
      if (tok.v === 'False') return false;
      if (peek() && peek().t === 'op' && peek().v === '(') {
        take();
        const args = [];
        if (!(peek() && peek().t === 'op' && peek().v === ')')) {
          args.push(parseCmp());
          while (peek() && peek().t === 'op' && peek().v === ',') {
            take();
            args.push(parseCmp());
          }
        }
        if (!(peek() && peek().t === 'op' && peek().v === ')')) throw new Error('Не закрыта скобка )');
        take();
        return callBuiltin(tok.v, args);
      }
      if (Object.prototype.hasOwnProperty.call(env, tok.v)) return env[tok.v];
      throw new Error(`Переменная "${tok.v}" не определена`);
    }
    if (tok.t === 'op' && tok.v === '(') {
      const inner = parseCmp();
      if (!(peek() && peek().t === 'op' && peek().v === ')')) throw new Error('Не закрыта скобка )');
      take();
      return inner;
    }
    throw new Error(`Неожиданный токен: ${tok.v}`);
  }

  return parseCmp();
}

function runMiniPython(source) {
  const lines = String(source || '').replace(/\r\n/g, '\n').split('\n');
  const env = {};
  const output = [];
  let steps = 0;

  function execBlock(startIdx, minIndent) {
    let i = startIdx;
    while (i < lines.length) {
      const raw = lines[i];
      const trimmed = raw.trim();
      if (!trimmed || trimmed.startsWith('#')) { i++; continue; }
      const indent = raw.match(/^ */)[0].length;
      if (indent < minIndent) return i;

      steps++;
      if (steps > 400) throw new Error('Превышен лимит шагов мини-песочницы (400)');

      const forMatch = trimmed.match(/^for\s+([a-zA-Z_]\w*)\s+in\s+range\((.*)\)\s*:$/);
      if (forMatch) {
        const varName = forMatch[1];
        const rArgs = splitTopArgs(forMatch[2]).map((a) => Number(evalMiniExpr(a, env)));
        let start = 0, stop = 0, step = 1;
        if (rArgs.length === 1) stop = rArgs[0];
        else if (rArgs.length === 2) { start = rArgs[0]; stop = rArgs[1]; }
        else if (rArgs.length >= 3) { start = rArgs[0]; stop = rArgs[1]; step = rArgs[2]; }
        if (step === 0) throw new Error('Шаг range() не может быть равен 0');

        const bodyStart = i + 1;
        let bodyEnd = bodyStart;
        const bodyIndent = (lines[bodyStart] || '').match(/^ */)[0].length;
        if (bodyStart >= lines.length || bodyIndent <= indent) {
          throw new Error('Ожидался блок с отступом после for');
        }
        while (bodyEnd < lines.length) {
          const bt = lines[bodyEnd].trim();
          if (bt && !bt.startsWith('#') && lines[bodyEnd].match(/^ */)[0].length <= indent) break;
          bodyEnd++;
        }

        let iters = 0;
        for (let k = start; step > 0 ? k < stop : k > stop; k += step) {
          iters++;
          if (iters > 100) throw new Error('Слишком много итераций (макс. 100)');
          env[varName] = k;
          execSlice(bodyStart, bodyEnd, bodyIndent);
        }
        i = bodyEnd;
        continue;
      }

      const ifMatch = trimmed.match(/^if\s+(.+)\s*:$/);
      if (ifMatch) {
        const cond = Boolean(evalMiniExpr(ifMatch[1], env));
        const bodyStart = i + 1;
        let bodyEnd = bodyStart;
        const bodyIndent = (lines[bodyStart] || '').match(/^ */)[0].length;
        while (bodyEnd < lines.length) {
          const bt = lines[bodyEnd].trim();
          if (bt && !bt.startsWith('#') && lines[bodyEnd].match(/^ */)[0].length <= indent) break;
          bodyEnd++;
        }
        if (cond && bodyIndent > indent) execSlice(bodyStart, bodyEnd, bodyIndent);
        i = bodyEnd;
        continue;
      }

      const printMatch = trimmed.match(/^print\((.*)\)$/);
      if (printMatch) {
        const args = printMatch[1].trim() ? splitTopArgs(printMatch[1]) : [];
        const rendered = args.map((a) => {
          const v = evalMiniExpr(a, env);
          if (v === true) return 'True';
          if (v === false) return 'False';
          return String(v);
        }).join(' ');
        output.push(rendered);
        i++;
        continue;
      }

      const augMatch = trimmed.match(/^([a-zA-Z_]\w*)\s*(\+=|-=|\*=)\s*(.+)$/);
      if (augMatch) {
        const [, name, op, rhs] = augMatch;
        const val = Number(evalMiniExpr(rhs, env));
        const prev = Number(env[name] ?? 0);
        if (op === '+=') env[name] = prev + val;
        else if (op === '-=') env[name] = prev - val;
        else if (op === '*=') env[name] = prev * val;
        i++;
        continue;
      }

      const assignMatch = trimmed.match(/^([a-zA-Z_]\w*)\s*=\s*(.+)$/);
      if (assignMatch && !trimmed.startsWith('==')) {
        env[assignMatch[1]] = evalMiniExpr(assignMatch[2], env);
        i++;
        continue;
      }

      throw new Error(`Строка ${i + 1}: не поддерживается "${trimmed}"`);
    }
    return i;
  }

  function execSlice(startIdx, endIdx, minIndent) {
    const saved = lines.length;
    const orig = lines.slice(0);
    lines.length = endIdx;
    try {
      execBlock(startIdx, minIndent);
    } finally {
      lines.length = saved;
      for (let j = 0; j < orig.length; j++) lines[j] = orig[j];
    }
  }

  execBlock(0, 0);
  return output.length ? output.join('\n') : '(код выполнен без вывода print)';
}

// =========================================================================
// SVG Unit Circle Widget (for math-7 trigonometry)
// =========================================================================
function renderUnitCircleSVG(degRaw) {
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
function renderGeometrySVG(aRaw, bRaw, kRaw) {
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
function renderGraphWidgetSVG(wRaw) {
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
function renderVennWidgetSVG(aRaw, bRaw, abRaw) {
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
function _fanoCleanSet(codes) {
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

function renderFanoTreeSVG(usedRaw) {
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
function renderGridShapeSVG(gsRaw) {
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
function renderFuncFitSVG(ffRaw) {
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
function renderQuadraticSVG(a, b, c) {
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
function renderDerivSVG(x0) {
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

function renderStereoSVG(angleDeg, k) {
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

function renderProbTreeSVG(p1, p2) {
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

function evalTruthOp(op, a, b) {
  if (op === 'and') return a && b ? 1 : 0;
  if (op === 'or') return a || b ? 1 : 0;
  if (op === 'imp') return !a || b ? 1 : 0;
  if (op === 'eq') return a === b ? 1 : 0;
  if (op === 'nand') return !(a && b) ? 1 : 0;
  return 0;
}

function renderTruthTableHTML(tw) {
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

const ROBOT_WALLS = new Set(['0,3', '1,3', '2,3', '2,4', '2,5']);
function renderRobotGridHTML(rw) {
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
// Data Loading
// =========================================================================
async function bootstrap() {
  if (!state.token) {
    render();
    return;
  }
  try {
    const me = await api('/api/auth/me');
    state.user = me.user || me;
    const role = String(state.user?.role || 'student').toLowerCase();
    if (role === 'parent') state.tab = 'parent';
    else if (role === 'admin' || role === 'methodist') state.tab = 'admin';
    else state.tab = 'today';
    state.diagExamType = String(state.user?.exam_type || 'ege').toLowerCase() === 'oge' ? 'oge' : 'ege';
    state.diagTarget = Number(state.user?.target_score || 80);
    await loadCurrentTabData();
    loadNotifications();
  } catch {
    clearSession();
  }
  render();
}

async function loadNotifications() {
  if (!state.token || !state.user) return;
  try {
    const res = await api('/api/notifications');
    state.notifications = Array.isArray(res?.items) ? res.items : [];
    state.unreadNotifs = Number(res?.unread_count ?? 0);
    render();
  } catch {
    // Non-blocking
  }
}

async function startDiagnostic(examType) {
  const ex = examType || state.diagExamType || state.user?.exam_type || 'ege';
  state.diagExamType = ex === 'oge' ? 'oge' : 'ege';
  state.diagResult = null;
  state.diagAnswers = {};
  try {
    const res = await api(`/api/diagnostic/start?exam_type=${encodeURIComponent(state.diagExamType)}`);
    state.activeDiag = res;
    state.diagTarget = Number(res.target_score || state.diagTarget || 80);
    render();
  } catch (err) {
    toast(err.message || 'Не удалось запустить диагностику', 'error');
  }
}

function renderParentDynamicsSVG(weeks) {
  if (!Array.isArray(weeks) || !weeks.length) {
    return `<p class="xs muted">Недостаточно данных для графика динамики.</p>`;
  }
  const W = 420;
  const H = 148;
  const padL = 32;
  const padR = 38;
  const padT = 16;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const allVals = weeks.flatMap((w) => [Number(w.score_math || 0), Number(w.score_inf || 0)]);
  const minV = Math.max(0, Math.floor((Math.min(...allVals, 40) - 5) / 10) * 10);
  const maxV = Math.min(100, Math.ceil((Math.max(...allVals, 80) + 5) / 10) * 10);
  const span = Math.max(10, maxV - minV);
  const sx = (i) => padL + (weeks.length === 1 ? plotW / 2 : (i / (weeks.length - 1)) * plotW);
  const sy = (v) => padT + plotH - ((v - minV) / span) * plotH;
  const mathPts = weeks.map((w, i) => `${sx(i).toFixed(1)},${sy(Number(w.score_math || 0)).toFixed(1)}`).join(' ');
  const infPts = weeks.map((w, i) => `${sx(i).toFixed(1)},${sy(Number(w.score_inf || 0)).toFixed(1)}`).join(' ');
  const gridVals = [minV, Math.round((minV + maxV) / 2), maxV];
  return `
  <div class="parent-dyn-box">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:6px">
      <b class="small">Динамика прогноза за 4 недели</b>
      <span class="xs muted" style="display:flex;gap:10px;align-items:center">
        <span><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--blue);margin-right:4px"></i>Математика</span>
        <span><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--violet);margin-right:4px"></i>Информатика</span>
      </span>
    </div>
    <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block" role="img" aria-label="Динамика прогноза балла за 4 недели">
      ${gridVals.map((gv) => {
        const y = sy(gv).toFixed(1);
        return `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(15,23,42,.08)" stroke-dasharray="3 3"/>
                <text x="${padL - 6}" y="${Number(y) + 4}" text-anchor="end" font-size="10" fill="#64748b">${gv}</text>`;
      }).join('')}
      <polyline points="${mathPts}" fill="none" stroke="var(--blue)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
      <polyline points="${infPts}" fill="none" stroke="var(--violet)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
      ${weeks.map((w, i) => {
        const x = sx(i).toFixed(1);
        const ym = sy(Number(w.score_math || 0)).toFixed(1);
        const yi = sy(Number(w.score_inf || 0)).toFixed(1);
        return `<circle cx="${x}" cy="${ym}" r="3.8" fill="var(--blue)"/>
                <circle cx="${x}" cy="${yi}" r="3.8" fill="var(--violet)"/>
                <text x="${x}" y="${H - 16}" text-anchor="middle" font-size="10" fill="#475569">${esc(w.label)}</text>
                <text x="${x}" y="${H - 4}" text-anchor="middle" font-size="9" fill="#94a3b8">${w.attempts || 0} поп. · ${w.accuracy_pct || 0}%</text>`;
      }).join('')}
    </svg>
  </div>`;
}

async function loadCurrentTabData() {
  if (!state.user) return;
  state.loading = true;
  render();
  try {
    const t = state.tab;
    if (t === 'today' || t === 'progress') {
      state.dashboard = await api('/api/dashboard');
    } else if (t === 'lectures') {
      const res = await api('/api/topics');
      state.topics = Array.isArray(res) ? res : (res.items || res.topics || []);
    } else if (t === 'bank') {
      const [topicsRes, tasksRes] = await Promise.all([
        api('/api/topics').catch(() => []),
        fetchBankTasks()
      ]);
      state.topics = Array.isArray(topicsRes) ? topicsRes : (topicsRes.items || topicsRes.topics || []);
      state.bankTasks = tasksRes;
    } else if (t === 'exams') {
      const [res, memoRes] = await Promise.all([
        api('/api/exams/history').catch(() => []),
        api('/api/exam-memo').catch(() => null)
      ]);
      state.examHistory = Array.isArray(res) ? res : (res?.items || res?.history || []);
      state.examMemo = memoRes;
    } else if (t === 'tutor') {
      await loadTutorHistory();
    } else if (t === 'achievements') {
      const g = await api('/api/gamification').catch(() => null);
      state.achievements = g?.achievements || [];
      state.bonuses = g;
      state.referrals = g?.referral || null;
    } else if (t === 'billing') {
      const [ord, g] = await Promise.all([
        api('/api/orders').catch(() => ({ orders: [] })),
        api('/api/gamification').catch(() => null)
      ]);
      state.orders = Array.isArray(ord) ? ord : (ord?.orders || ord?.items || []);
      state.activeSub = ord?.active_subscription || null;
      state.bonuses = g;
    } else if (t === 'profile') {
      const me = await api('/api/auth/me').catch(() => null);
      if (me) state.user = me.user || me;
    } else if (t === 'parent') {
      const res = await api('/api/parent/children').catch(() => []);
      state.children = Array.isArray(res) ? res : (res.children || res.items || []);
    } else if (t === 'admin') {
      const [ov, ts, ls, topicsRes, fnRes] = await Promise.all([
        api('/api/admin/overview').catch(() => null),
        api('/api/admin/tasks').catch(() => api('/api/tasks').catch(() => [])),
        api('/api/admin/leads').catch(() => []),
        api('/api/topics').catch(() => []),
        api('/api/admin/funnel').catch(() => null)
      ]);
      state.adminOverview = ov;
      state.adminFunnel = fnRes;
      state.adminTasks = Array.isArray(ts) ? ts : (ts?.items || ts?.tasks || []);
      state.adminLeads = Array.isArray(ls) ? ls : (ls?.items || ls?.leads || []);
      state.topics = Array.isArray(topicsRes) ? topicsRes : (topicsRes?.items || []);
    }
  } catch (err) {
    toast(err.message || 'Ошибка загрузки данных', 'error');
  } finally {
    state.loading = false;
    render();
  }
}

async function fetchBankTasks() {
  const qs = new URLSearchParams();
  if (state.bankFilters.exam_type) qs.set('exam_type', state.bankFilters.exam_type);
  if (state.bankFilters.subject) qs.set('subject', state.bankFilters.subject);
  if (state.bankFilters.topic_id) qs.set('topic_id', state.bankFilters.topic_id);
  if (state.bankFilters.difficulty) qs.set('difficulty', state.bankFilters.difficulty);
  const query = qs.toString() ? `?${qs.toString()}` : '';
  const res = await api(`/api/tasks${query}`);
  return Array.isArray(res) ? res : (res.items || res.tasks || []);
}

async function loadTutorHistory() {
  const subj = state.tutorSubject;
  const res = await api(`/api/tutor/history?subject=${encodeURIComponent(subj)}`).catch(() => ({ messages: [] }));
  state.tutorHistory = Array.isArray(res) ? res : (res.messages || res.items || []);
  state.tutorQuota = res?.quota || res?.remaining_quota || null;
}

async function openTopicLecture(topicId) {
  stopSpeech();
  stopExamTimer();
  state.activeExam = null;
  state.examResult = null;
  state.activeTest = null;
  state.testResult = null;
  state.qaOpen = false;
  state.qaAnswer = null;
  state.segCheckResult = null;
  try {
    const data = await api(`/api/topics/${encodeURIComponent(topicId)}`);
    const baseTopic = data.topic || data;
    state.activeTopic = Object.assign({}, baseTopic, {
      id: baseTopic.id || baseTopic.topic_id || topicId,
      segments: data.lecture?.segments || baseTopic.segments || []
    });
    state.activeSegmentIdx = 0;
    state.mascotState = 'idle';
    if (isInf(state.activeTopic.subject)) {
      state.pyCode = DEFAULT_PYTHON_SNIPPETS[0].code;
      state.pyOutput = '';
      state.pyError = false;
    }
    state.tab = 'lectures';
    state.lectureFinished = false;
    state.lecturePausedAt = 0;
    state.lectureBoardStep = 0;
    state.lectureAutoplayBlocked = false;
    state.lectureDurations = (state.activeTopic.segments || []).map((s) =>
      Math.max(6, Math.round(_segSpeechText(s).length / 13.5))
    );
    render();
    playSegment(0, 0);
  } catch (err) {
    toast(err.message || 'Не удалось открыть лекцию', 'error');
  }
}

async function startTopicTest(topicId) {
  stopSpeech();
  stopExamTimer();
  state.activeTopic = null;
  state.testResult = null;
  try {
    const data = await api(`/api/topics/${encodeURIComponent(topicId)}/test`);
    const matchedTopic = (state.topics || []).find((t) => String(t.topic_id || t.id) === String(topicId));
    state.activeTest = {
      topicId,
      topicTitle: data.title || data.topic_title || matchedTopic?.title || 'Контрольная работа',
      subject: data.subject || matchedTopic?.subject || 'math',
      tasks: data.tasks || data.items || (Array.isArray(data) ? data : []),
      passThreshold: data.threshold_pct || data.pass_threshold || 70
    };
    state.testAnswers = {};
    state.testResult = null;
    state.tab = 'lectures';
    render();
  } catch (err) {
    toast(err.message || 'Не удалось загрузить контрольную', 'error');
  }
}

async function startMockExam(subject, examType, mode) {
  stopSpeech();
  stopExamTimer();
  const useMode = mode || state.examMode || 'quick';
  try {
    const data = await api('/api/exams/start', {
      method: 'POST',
      body: { subject, exam_type: examType, mode: useMode }
    });
    state.activeExam = {
      exam_id: data.exam_id,
      subject: data.subject || subject,
      exam_type: data.exam_type || examType,
      time_limit_sec: Number(data.time_limit_sec) || 1800,
      started_at: data.started_at || new Date().toISOString(),
      tasks: Array.isArray(data.tasks) ? data.tasks : []
    };
    state.examAnswers = {};
    state.examCurrentIdx = 0;
    state.examElapsedSec = 0;
    state.examSubmitting = false;
    state.examResult = null;
    state.tab = 'exams';
    render();
    startExamTimer();
  } catch (err) {
    toast(err.message || 'Не удалось запустить пробник', 'error');
  }
}

async function submitActiveExam(auto = false) {
  if (!state.activeExam || state.examSubmitting) return;
  stopExamTimer();
  state.examSubmitting = true;
  render();
  const exam = state.activeExam;
  const answers = (exam.tasks || []).map((t) => ({
    task_id: t.id,
    answer: String(state.examAnswers[t.id] || '').trim()
  }));
  try {
    const res = await api(`/api/exams/${encodeURIComponent(exam.exam_id)}/submit`, {
      method: 'POST',
      body: { answers, elapsed_sec: Math.max(0, Math.round(state.examElapsedSec)) }
    });
    state.examResult = res;
    if (state.dashboard?.stats) {
      if (res.bonus_awarded) {
        state.dashboard.stats.bonus_points = (Number(state.dashboard.stats.bonus_points) || 0) + Number(res.bonus_awarded);
      }
      state.dashboard.stats.mock_exams_count = (Number(state.dashboard.stats.mock_exams_count) || 0) + 1;
    }
    const histRes = await api('/api/exams/history').catch(() => null);
    if (histRes) {
      state.examHistory = Array.isArray(histRes) ? histRes : (histRes?.items || histRes?.history || []);
    }
    toast(auto ? 'Время вышло! Пробник автоматически отправлен на проверку.' : 'Пробник проверен! Посмотри подробный разбор.', auto ? 'warning' : 'success');
  } catch (err) {
    toast(err.message || 'Не удалось проверить пробник', 'error');
    const limit = Number(exam.time_limit_sec) || 1800;
    if (!auto && state.examElapsedSec < limit) startExamTimer();
  } finally {
    state.examSubmitting = false;
    render();
  }
}

// =========================================================================
// Auth Screen Renderer
// =========================================================================
function renderAuthView() {
  const refCode = extractRefParam();
  const isReg = state.authMode === 'register';
  return `
  <div class="auth-shell">
    <div class="auth-layout">
      <section class="auth-hero">
        <div>
          <a href="../" class="logo logo-dark" aria-label="На главную">
            <span class="logo-mark">${ICONS.zap}</span>
            <span class="logo-txt">без <s>Шпор</s></span>
          </a>
          <h1>Подготовка к ЕГЭ и ОГЭ с <span>ИИ-репетиторами</span></h1>
          <p>Интерактивные лекции с паузой на любой вопрос, контрольные 4+3+2, интервальные повторения, банк заданий и отчёты для родителей.</p>
        </div>

        <div class="auth-mascots">
          <div class="am-card">
            ${mascotSVG('pifagor', 'idle', 50)}
            <div><b>Кот Пифагор</b><span>Математика ЕГЭ/ОГЭ</span></div>
          </div>
          <div class="am-card">
            ${mascotSVG('bayt', 'happy', 50)}
            <div><b>Бобёр Байт</b><span>Информатика ЕГЭ/ОГЭ</span></div>
          </div>
        </div>

        <div class="demo-box">
          <div class="demo-box-head">
            <b>⚡ Быстрый вход (обкатка)</b>
            <span class="chip chip-lime">в 1 клик</span>
          </div>
          <div class="demo-box-btns">
            <button type="button" class="demo-btn" data-demo-role="student">
              <span>🎓 Войти как ученик</span>
              <span>лекции, тесты, ИИ →</span>
            </button>
            <button type="button" class="demo-btn" data-demo-role="parent">
              <span>👨‍👩‍👧 Войти как родитель</span>
              <span>прогресс и оплата →</span>
            </button>
            <button type="button" class="demo-btn" data-demo-role="admin">
              <span>🛠 Войти как методист (админ)</span>
              <span>генерация, задачи, лиды →</span>
            </button>
          </div>
        </div>
      </section>

      <section class="auth-card">
        <div class="auth-tabs" role="tablist">
          <button type="button" class="${!isReg ? 'on' : ''}" data-auth-mode="login">Вход</button>
          <button type="button" class="${isReg ? 'on' : ''}" data-auth-mode="register">Регистрация</button>
        </div>

        ${isReg ? `
        <form id="auth-form">
          <div class="field-row">
            <div class="field">
              <label>Роль</label>
              <select name="role">
                <option value="student">Ученик</option>
                <option value="parent">Родитель</option>
              </select>
            </div>
            <div class="field">
              <label>Класс</label>
              <select name="grade">
                <option value="11">11 класс</option>
                <option value="10">10 класс</option>
                <option value="9">9 класс</option>
                <option value="8">8 класс</option>
              </select>
            </div>
          </div>
          <div class="field">
            <label>Имя</label>
            <input name="name" type="text" required placeholder="Например, Алексей">
          </div>
          <div class="field">
            <label>Почта</label>
            <input name="email" type="email" required placeholder="you@example.ru">
          </div>
          <div class="field">
            <label>Пароль</label>
            <input name="password" type="password" required minlength="6" placeholder="Минимум 6 символов">
          </div>
          <div class="field-row">
            <div class="field">
              <label>Экзамен</label>
              <select name="exam_type">
                <option value="ege">ЕГЭ</option>
                <option value="oge">ОГЭ</option>
              </select>
            </div>
            <div class="field">
              <label>Цель баллов</label>
              <input name="target_score" type="number" min="40" max="100" value="82">
            </div>
          </div>
          <div class="field">
            <label>Предметы</label>
            <div class="pill-checks">
              <label class="pill-check"><input type="checkbox" name="subj_math" checked> Математика</label>
              <label class="pill-check"><input type="checkbox" name="subj_inf" checked> Информатика</label>
            </div>
          </div>
          <div class="field">
            <label>Реферальный код (если есть)</label>
            <input name="ref_code" type="text" placeholder="BEZSHPOR-XXXX" value="${esc(refCode)}">
          </div>
          <label class="check-line">
            <input name="consent_pdn" type="checkbox" required>
            <span>Даю согласие на обработку персональных данных в соответствии с 152-ФЗ РФ (обязательно).</span>
          </label>
          <label class="check-line">
            <input name="consent_parent" type="checkbox">
            <span>Подтверждаю наличие согласия родителя / законного представителя (для несовершеннолетних).</span>
          </label>
          <button type="submit" class="btn btn-primary btn-lg btn-block">${ICONS.arrowR} Создать аккаунт</button>
        </form>
        ` : `
        <form id="auth-form">
          <div class="field">
            <label>Почта</label>
            <input name="email" type="email" required placeholder="you@example.ru">
          </div>
          <div class="field">
            <label>Пароль</label>
            <input name="password" type="password" required minlength="4" placeholder="Твой пароль">
          </div>
          <button type="submit" class="btn btn-primary btn-lg btn-block">${ICONS.arrowR} Войти в кабинет</button>
        </form>
        <div class="notice notice-info" style="margin-top:16px">
          <span>Подсказка: для мгновенной проверки всех функций платформы используй кнопки <b>«Быстрый вход (обкатка)»</b> слева.</span>
        </div>
        `}

        <a href="../" class="auth-back">${ICONS.arrowL} Вернуться на лендинг</a>
      </section>
    </div>
  </div>`;
}

// =========================================================================
// Shell & Navigation
// =========================================================================
function getNavItems() {
  const role = String(state.user?.role || 'student').toLowerCase();
  if (role === 'parent') {
    return [
      { id: 'parent', label: 'Дети и отчёты', icon: ICONS.users },
      { id: 'billing', label: 'Оплата подписки', icon: ICONS.wallet },
      { id: 'profile', label: 'Профиль', icon: ICONS.user }
    ];
  }
  if (role === 'admin' || role === 'methodist') {
    return [
      { id: 'admin', label: 'Админка методиста', icon: ICONS.shield },
      { id: 'lectures', label: 'Лекции (предпросмотр)', icon: ICONS.play },
      { id: 'bank', label: 'Банк заданий', icon: ICONS.book },
      { id: 'tutor', label: 'ИИ-репетитор', icon: ICONS.bot },
      { id: 'profile', label: 'Профиль', icon: ICONS.user }
    ];
  }
  return [
    { id: 'today', label: 'Сегодня', icon: ICONS.home },
    { id: 'lectures', label: 'Лекции и темы', icon: ICONS.play },
    { id: 'bank', label: 'Банк заданий', icon: ICONS.book },
    { id: 'exams', label: 'Пробники', icon: ICONS.timer },
    { id: 'tutor', label: 'ИИ-репетитор', icon: ICONS.bot },
    { id: 'progress', label: 'Успеваемость', icon: ICONS.chart },
    { id: 'achievements', label: 'Достижения и бонусы', icon: ICONS.award },
    { id: 'billing', label: 'Подписка и заказы', icon: ICONS.wallet },
    { id: 'profile', label: 'Профиль', icon: ICONS.user }
  ];
}

function getTabTitle() {
  if (state.tab === 'lectures' && state.activeTest) return `Контрольная: ${state.activeTest.topicTitle}`;
  if (state.tab === 'lectures' && state.activeTopic) return state.activeTopic.title || 'Интерактивная лекция';
  if (state.tab === 'exams' && state.examResult) return `Результат пробника: ${examTypeLabel(state.examResult.exam_type)} · ${subjLabel(state.examResult.subject)}`;
  if (state.tab === 'exams' && state.activeExam) return `Пробник: ${examTypeLabel(state.activeExam.exam_type)} · ${subjLabel(state.activeExam.subject)}`;
  const item = getNavItems().find((i) => i.id === state.tab);
  return item ? item.label : 'Кабинет';
}

function renderShell(contentHtml) {
  const nav = getNavItems();
  const streak = state.dashboard?.stats?.streak_days ?? state.user?.streak_days ?? 0;
  const bonus = getBonusBalance();
  return `
  <div class="shell ${state.menuOpen ? 'menu-open' : ''}">
    <div class="sb-overlay" data-close-menu></div>
    <aside class="sidebar">
      <div class="sb-top">
        <a href="../" class="logo logo-dark">
          <span class="logo-mark">${ICONS.zap}</span>
          <span class="logo-txt">без <s>Шпор</s></span>
        </a>
        <button type="button" class="sb-close" data-close-menu aria-label="Закрыть меню">${ICONS.x}</button>
      </div>
      <div class="sb-user">
        <div class="sb-ava">${esc(initials(state.user?.name))}</div>
        <div class="sb-uinfo">
          <b>${esc(state.user?.name || 'Пользователь')}</b>
          <span>${esc(roleLabel(state.user?.role))}${state.user?.exam_type ? ` · ${String(state.user.exam_type).toUpperCase()}` : ''}</span>
        </div>
      </div>
      <nav class="sb-nav">
        ${nav.map((item) => `
          <button type="button" class="sb-item ${state.tab === item.id ? 'on' : ''}" data-tab="${item.id}">
            ${item.icon}
            <span>${esc(item.label)}</span>
          </button>
        `).join('')}
      </nav>
      <div class="sb-foot">
        <a href="../" class="sb-link">${ICONS.arrowL} На лендинг</a>
        <button type="button" class="sb-link" data-logout>${ICONS.logout} Выйти</button>
      </div>
    </aside>

    <div class="main-wrap">
      <header class="topbar">
        <div class="tb-left">
          <button type="button" class="burger-btn" data-open-menu aria-label="Меню">${ICONS.menu}</button>
          <div class="tb-title">${esc(getTabTitle())}</div>
        </div>
        <div class="tb-right">
          ${String(state.user?.role || 'student') === 'student' ? `
            <span class="tb-stat streak">🔥 <b>${streak}</b> <span class="lbl">дн.</span></span>
            <span class="tb-stat bonus">★ <b>${bonus}</b> <span class="lbl">бонус</span></span>
          ` : `
            <span class="chip chip-blue">${esc(roleLabel(state.user?.role))}</span>
          `}
          <div class="notif-wrap">
            <button type="button" id="btn-notif-bell" class="notif-btn" data-toggle-notifs aria-label="Уведомления на сайте">
              ${ICONS.bell}
              ${state.unreadNotifs > 0 ? `<span class="notif-badge">${state.unreadNotifs > 99 ? '99+' : state.unreadNotifs}</span>` : ''}
            </button>
            ${state.notifOpen ? `
              <div id="notif-panel" class="notif-panel">
                <div class="notif-head">
                  <b>Уведомления на сайте</b>
                  ${state.unreadNotifs > 0 ? `<button type="button" class="link xs" data-notif-read-all>Прочитать все</button>` : `<span class="xs muted">Все прочитано</span>`}
                </div>
                <div class="notif-list">
                  ${state.notifications.length ? state.notifications.map((n) => `
                    <button type="button" class="notif-item ${n.is_read ? '' : 'unread'}" data-notif-open="${esc(n.id)}" data-notif-tab="${esc(n.action_tab || '')}" data-notif-topic="${esc(n.action_topic_id || '')}">
                      <div class="notif-item-top">
                        <b>${esc(n.title)}</b>
                        ${n.is_read ? '' : `<span class="notif-dot"></span>`}
                      </div>
                      <p>${esc(n.body)}</p>
                      <span class="xs muted">${fmtDateTime(n.created_at)}</span>
                    </button>
                  `).join('') : `<div class="notif-empty small muted">Новых уведомлений нет.</div>`}
                </div>
              </div>
            ` : ''}
          </div>
        </div>
      </header>
      <main class="content">
        ${state.loading ? `<div class="empty-state"><b>Загружаем данные…</b></div>` : contentHtml}
      </main>
    </div>
  </div>`;
}

// =========================================================================
// Tab Views: Student
// =========================================================================
function renderTodayTab() {
  const d = state.dashboard || {};
  const st = d.stats || {};
  const mathScore = st.predicted_scores?.math ?? 0;
  const infScore = st.predicted_scores?.inf ?? 0;
  const streak = st.streak_days ?? 0;
  const bonus = getBonusBalance();
  const mockExamsCount = Number(st.mock_exams_count ?? 0);
  const plan = d.today_plan || [];
  const reviews = d.spaced_reviews || [];
  const topics = d.topics_progress || [];

  return `
  <div class="card-dark" style="margin-bottom:18px;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap">
    <div>
      <span class="chip chip-lime">План на сегодня</span>
      <h2 style="font-family:var(--fd);font-size:1.35rem;margin-top:10px">Привет, ${esc(state.user?.name || 'ученик')}!</h2>
      <p style="color:#A3ACD6;font-size:.9rem;margin-top:4px">
        ${reviews.length ? `Сегодня ждут <b>${reviews.length}</b> интервальных повторения — закрой их, чтобы не забыть материал.` : 'Отличный темп! Выбери лекцию или реши пару задач из банка.'}
      </p>
    </div>
    <div style="display:flex;gap:10px;align-items:center">
      ${mascotSVG('pifagor', 'happy', 58)}
      ${mascotSVG('bayt', 'idle', 58)}
    </div>
  </div>

  <div class="kpi-grid">
    <div class="kpi">
      <span class="kpi-label">Прогноз · Математика</span>
      <span class="kpi-val blue">${mathScore}<small style="font-size:.6em;color:var(--mut2)">/100</small></span>
      <span class="kpi-sub">Кот Пифагор следит за ОДЗ</span>
    </div>
    <div class="kpi">
      <span class="kpi-label">Прогноз · Информатика</span>
      <span class="kpi-val violet">${infScore}<small style="font-size:.6em;color:var(--mut2)">/100</small></span>
      <span class="kpi-sub">Бобёр Байт проверяет range()</span>
    </div>
    <div class="kpi">
      <span class="kpi-label">Серия дней</span>
      <span class="kpi-val">🔥 ${streak}</span>
      <span class="kpi-sub">Занимайся каждый день</span>
    </div>
    <div class="kpi">
      <span class="kpi-label">Бонусные баллы</span>
      <span class="kpi-val teal">${bonus}</span>
      <span class="kpi-sub">Скидка до 20% на подписку</span>
    </div>
  </div>

  ${(() => {
    const diagSaved = d.diagnostic || state.user?.diag || null;
    if (state.activeDiag) {
      const tasks = state.activeDiag.tasks || [];
      return `
      <section class="card diag-card" style="margin-bottom:16px">
        <div class="card-head">
          <div>
            <h3 class="card-title">🎯 Входная диагностика (${esc(String(state.diagExamType).toUpperCase())})</h3>
            <span class="xs muted">Реши ${tasks.length} коротких задач — соберём персональный план по твоим слабым местам</span>
          </div>
          <button type="button" class="btn btn-ghost btn-sm" data-cancel-diag>Отмена</button>
        </div>
        <div class="diag-meta-row">
          <div class="seg-filter">
            <button type="button" class="${state.diagExamType === 'ege' ? 'on' : ''}" data-diag-exam="ege">ЕГЭ</button>
            <button type="button" class="${state.diagExamType === 'oge' ? 'on' : ''}" data-diag-exam="oge">ОГЭ</button>
          </div>
          <label class="xs muted" style="display:flex;align-items:center;gap:6px">
            Цель баллов:
            <input type="number" id="diag-target-input" min="30" max="100" value="${esc(state.diagTarget)}" style="width:68px;padding:5px 8px;border:1px solid var(--line2);border-radius:8px;background:var(--bg)">
          </label>
          <label class="xs muted" style="display:flex;align-items:center;gap:6px">
            Часов/нед:
            <input type="number" id="diag-hours-input" min="1" max="30" value="${esc(state.diagHours)}" style="width:60px;padding:5px 8px;border:1px solid var(--line2);border-radius:8px;background:var(--bg)">
          </label>
        </div>
        <form id="diag-submit-form" style="display:flex;flex-direction:column;gap:10px;margin-top:12px">
          ${tasks.map((t, i) => `
            <div class="diag-q-card">
              <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;margin-bottom:6px;flex-wrap:wrap">
                <span class="xs" style="font-weight:800">${i + 1}. ${esc(t.topic_title)} <span class="muted">· КИМ ${esc(t.kim_number)}</span></span>
                <span class="chip ${isInf(t.subject) ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(t.subject))}</span>
              </div>
              <div class="small" style="margin-bottom:8px;line-height:1.45">${esc(t.statement_md)}</div>
              <input type="text" name="diag_ans_${esc(t.id)}" data-diag-ans="${esc(t.id)}" value="${esc(state.diagAnswers[t.id] || '')}" placeholder="Ваш ответ (число или строка)">
            </div>
          `).join('')}
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:4px">
            <button type="submit" class="btn btn-primary" ${state.diagSubmitting ? 'disabled' : ''}>${state.diagSubmitting ? 'Проверяем…' : 'Завершить диагностику и собрать план'}</button>
            <button type="button" class="btn btn-ghost" data-cancel-diag>Закрыть</button>
          </div>
        </form>
      </section>`;
    }
    if (state.diagResult) {
      const r = state.diagResult;
      return `
      <section class="card diag-card" style="margin-bottom:16px">
        <div class="card-head">
          <div>
            <h3 class="card-title">✅ Персональный план готов!</h3>
            <span class="xs muted">Точность: ${r.correct_count}/${r.total} (${r.accuracy_pct}%)${r.bonus_awarded ? ` · начислено +${r.bonus_awarded} бонусов` : ''}</span>
          </div>
          <button type="button" class="btn btn-ghost btn-sm" data-close-diag-result>Свернуть</button>
        </div>
        ${(r.weak_topics || []).length ? `
          <div style="margin-bottom:12px">
            <div class="xs muted" style="font-weight:800;margin-bottom:6px">Слабые темы (подняли наверх плана):</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
              ${r.weak_topics.map((w) => `<span class="chip chip-amber">🎯 ${esc(w.title)}</span>`).join('')}
            </div>
          </div>
        ` : `<div class="notice notice-ok" style="margin-bottom:12px"><span>Отличный старт! Ошибок в диагностике нет — переходим к следующему блоку трека.</span></div>`}
        <div class="plan-list">
          ${(r.priority_plan || []).map((p) => `
            <div class="plan-item">
              <span class="plan-dot">${p.priority ? '🎯' : '▸'}</span>
              <div class="plan-body">
                <b>${esc(p.title)}</b>
                <span>${esc(p.reason)} · ${p.estimated_minutes || 25} мин</span>
              </div>
              <button type="button" class="btn btn-soft btn-sm" data-open-topic="${esc(p.topic_id)}">Открыть</button>
            </div>
          `).join('')}
        </div>
      </section>`;
    }
    if (diagSaved && diagSaved.completed_at) {
      return `
      <div class="diag-banner done">
        <div>
          <b>🎯 Персональный план активен (${esc(String(diagSaved.exam_type || 'ege').toUpperCase())})</b>
          <span class="small muted">Диагностика: ${diagSaved.correct_count ?? 0}/${diagSaved.total ?? 0} (${diagSaved.accuracy_pct ?? 0}%) · слабых тем: ${(diagSaved.weak_topics || []).length} · обновлено ${fmtDate(diagSaved.completed_at)}</span>
        </div>
        <button type="button" class="btn btn-soft btn-sm" data-start-diag>Обновить диагностику</button>
      </div>`;
    }
    return `
    <div class="diag-banner">
      <div>
        <b>🎯 Входная диагностика (6 задач · ~5 минут)</b>
        <span class="small muted">Определим слабые темы, автоматически перестроим «План на сегодня» и начислим +35 бонусов.</span>
      </div>
      <button type="button" class="btn btn-lime btn-sm" data-start-diag>Пройти диагностику →</button>
    </div>`;
  })()}

  <div class="sprint-banner">
    <div>
      <b>⚡ Тренажёр слабых мест (5 задач)</b>
      <div class="xs muted">Собирает 5 задач строго по твоим прошлым ошибкам. За 5/5 — +30 бонусов и закрытие SM-2!</div>
    </div>
    <button type="button" class="btn btn-primary btn-sm" data-start-sprint ${state.sprintLoading ? 'disabled' : ''}>${state.sprintLoading ? 'Собираем…' : 'Начать спринт'}</button>
  </div>

  ${state.activeSprint ? `
    <section class="card diag-card" style="margin-bottom:16px">
      <div class="card-head">
        <h3 class="card-title">⚡ Спринт слабых мест (${(state.activeSprint.tasks || []).length} задач)</h3>
        <button type="button" class="btn btn-ghost btn-sm" data-close-sprint>Закрыть</button>
      </div>
      <form id="sprint-submit-form" style="display:flex;flex-direction:column;gap:10px">
        ${(state.activeSprint.tasks || []).map((t, i) => `
          <div class="diag-q-card">
            <div style="display:flex;justify-content:space-between;gap:8px;margin-bottom:4px">
              <span class="xs" style="font-weight:800">${i + 1}. ${esc(t.topic_title)}</span>
              <span class="chip ${isInf(t.subject) ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(t.subject))}</span>
            </div>
            <div class="small" style="margin-bottom:6px">${renderMathHTML(t.statement_md, { auto: !isInf(t.subject) })}</div>
            <input type="text" data-sprint-ans="${esc(t.id)}" value="${esc(state.sprintAnswers[t.id] || '')}" placeholder="Твой ответ">
          </div>
        `).join('')}
        <button type="submit" class="btn btn-lime btn-sm" style="align-self:flex-start">Проверить спринт</button>
      </form>
    </section>
  ` : state.sprintResult ? `
    <section class="card" style="margin-bottom:16px">
      <div class="card-head">
        <h3 class="card-title">${state.sprintResult.perfect ? '🎉 Спринт 5/5 пройден!' : `Спринт проверен: ${state.sprintResult.correct_count}/${state.sprintResult.total}`}</h3>
        <button type="button" class="btn btn-ghost btn-sm" data-close-sprint>Свернуть</button>
      </div>
      ${state.sprintResult.bonus_awarded ? `<div class="notice notice-ok" style="margin-bottom:10px"><span>Начислено <b>+${state.sprintResult.bonus_awarded} бонусов</b>!</span></div>` : ''}
      <div style="display:flex;flex-direction:column;gap:6px">
        ${(state.sprintResult.details || []).map((dt) => `
          <div class="small" style="display:flex;justify-content:space-between;padding:6px 10px;border-radius:8px;background:${dt.correct ? '#ECFDF5' : '#FEF2F2'}">
            <span>${dt.correct ? '✅' : '❌'} ${esc(dt.topic_title)}</span>
            <span class="xs muted">Ответ: <b>${esc(dt.expected_answer)}</b></span>
          </div>
        `).join('')}
      </div>
    </section>
  ` : ''}

  <div class="today-exam-banner">
    <div class="teb-left">
      <span class="teb-ic">${ICONS.timer}</span>
      <div>
        <b>${mockExamsCount > 0 ? `Пробные экзамены · сдано: ${mockExamsCount}` : 'Проверь себя на пробном экзамене'}</b>
        <span>${mockExamsCount > 0 ? '10 задач · таймер 30 минут · подробный разбор и слабые темы' : '10 задач · 30 мин · +60 бонусов за первый пробник'}</span>
      </div>
    </div>
    <button type="button" class="btn btn-primary btn-sm" data-tab="exams">К пробникам →</button>
  </div>

  <div class="grid-2">
    <section class="card">
      <div class="card-head">
        <h3 class="card-title">План на сегодня</h3>
        <button type="button" class="btn btn-soft btn-sm" data-tab="lectures">К лекциям →</button>
      </div>
      ${plan.length ? `
        <div class="plan-list">
          ${plan.map((item) => `
            <div class="plan-item ${item.done ? 'done' : ''}">
              <span class="plan-dot">${item.done ? '✓' : '▸'}</span>
              <div class="plan-body">
                <b>${item.priority ? `<span class="chip chip-amber" style="margin-right:6px;padding:2px 7px;font-size:.7rem">🎯 Приоритет</span>` : ''}${esc(item.title || item.name || item.t)}</b>
                <span>${esc(item.subtitle || subjLabel(item.subject || item.s))} · ${esc(item.minutes || item.duration_min || 15)} мин</span>
              </div>
              ${item.topic_id ? `<button type="button" class="btn btn-ghost btn-sm" ${item.kind === 'test' || item.kind === 'review' ? `data-start-test="${esc(item.topic_id)}"` : `data-open-topic="${esc(item.topic_id)}"`}>Открыть</button>` : ''}
            </div>
          `).join('')}
        </div>
      ` : `<p class="muted small">План сформируется после первой лекции или контрольной.</p>`}
    </section>

    <section class="card">
      <div class="card-head">
        <h3 class="card-title">Интервальные повторения</h3>
        <span class="chip chip-amber">SM-2</span>
      </div>
      ${reviews.length ? `
        <div class="plan-list">
          ${reviews.map((r) => `
            <div class="plan-item">
              <span class="plan-dot" style="background:var(--amber-soft);color:#B26A00">↻</span>
              <div class="plan-body">
                <b>${esc(r.topic_title || r.title || 'Тема')}</b>
                <span>${esc(subjLabel(r.subject))} · интервал ${r.interval_days || 1} дн. · срок: ${fmtDate(r.next_review_at || r.due_at)}</span>
              </div>
              <button type="button" class="btn btn-primary btn-sm" data-start-test="${esc(r.topic_id || r.id)}">Повторить контрольную</button>
            </div>
          `).join('')}
        </div>
      ` : `
        <div class="empty-state" style="padding:20px">
          <b>На сегодня повторений нет 🎉</b>
          <p class="small" style="margin-top:6px">После сдачи контрольной тема появится здесь по расписанию 1 → 3 → 7 → 14 → 30 дней.</p>
        </div>
      `}
    </section>
  </div>

  <section class="card">
    <div class="card-head">
      <h3 class="card-title">Прогресс по темам</h3>
      <button type="button" class="btn btn-ghost btn-sm" data-tab="progress">Подробно</button>
    </div>
    ${topics.length ? topics.map((t) => {
      const pct = Math.min(100, Math.max(0, Number(t.progress_pct ?? t.progress ?? 0)));
      return `
        <div class="prog-row">
          <div class="prog-top">
            <span>${esc(t.title || t.name)} <span class="muted2 xs">· ${esc(subjLabel(t.subject))}</span></span>
            <span>${Math.round(pct)}%</span>
          </div>
          <div class="prog-bar ${isInf(t.subject) ? 'inf' : ''}"><i style="width:${pct}%"></i></div>
        </div>`;
    }).join('') : `<p class="muted small">Пока нет данных по темам — открой первую интерактивную лекцию!</p>`}
  </section>`;
}

function renderLecturesTab() {
  if (state.activeTest) return renderControlTestView();
  if (state.activeTopic) return renderLecturePlayerView();

  const allTopics = state.topics || [];
  const fExam = String(state.lectureFilters?.exam_type || '').toLowerCase();
  const fSubj = String(state.lectureFilters?.subject || '').toLowerCase();
  const topics = allTopics.filter((t) => {
    const tExam = String(t.exam_type || '').toLowerCase();
    const tSubj = isInf(t.subject) ? 'inf' : 'math';
    if (fExam && tExam && tExam !== 'both' && tExam !== fExam) return false;
    if (fExam && !tExam) return false;
    if (fSubj && tSubj !== fSubj) return false;
    return true;
  });

  return `
  <div class="notice notice-info">
    <span>Интерактивные лекции ведут <b>Кот Пифагор</b> (математика) и <b>Бобёр Байт</b> (информатика). В любой момент нажми <b>«✋ Стоп, есть вопрос!»</b> — лекция встанет на паузу.</span>
  </div>
  <div class="lec-filters">
    <div class="lec-filter-groups">
      <div class="seg-filter" role="group" aria-label="Экзамен">
        <button type="button" class="${fExam === '' ? 'on' : ''}" data-lec-exam="">Все экзамены</button>
        <button type="button" class="${fExam === 'ege' ? 'on' : ''}" data-lec-exam="ege">ЕГЭ</button>
        <button type="button" class="${fExam === 'oge' ? 'on' : ''}" data-lec-exam="oge">ОГЭ</button>
      </div>
      <div class="seg-filter" role="group" aria-label="Предмет">
        <button type="button" class="${fSubj === '' ? 'on' : ''}" data-lec-subject="">Все предметы</button>
        <button type="button" class="${fSubj === 'math' ? 'on' : ''}" data-lec-subject="math">Математика</button>
        <button type="button" class="${fSubj === 'inf' ? 'on' : ''}" data-lec-subject="inf">Информатика</button>
      </div>
    </div>
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
      <div class="seg-filter" role="group" aria-label="Вид">
        <button type="button" class="${state.lectureViewMode === 'map' ? 'on' : ''}" data-lec-view="map">🗺️ Карта пути</button>
        <button type="button" class="${state.lectureViewMode === 'list' ? 'on' : ''}" data-lec-view="list">📋 Список</button>
      </div>
      <span class="lec-count">Найдено тем: <b>${topics.length}</b></span>
    </div>
  </div>
  ${state.lectureViewMode === 'map' && topics.length ? (() => {
    const chSize = Math.max(1, Math.ceil(topics.length / 3));
    const chapters = [
      { title: 'Глава 1 · Фундамент', items: topics.slice(0, chSize) },
      { title: 'Глава 2 · Уверенная часть 1', items: topics.slice(chSize, chSize * 2) },
      { title: 'Глава 3 · Профиль и часть 2', items: topics.slice(chSize * 2) }
    ].filter((ch) => ch.items.length > 0);
    let firstUndoneSeen = false;
    return chapters.map((ch) => {
      const doneCnt = ch.items.filter((x) => x.test_passed || Number(x.progress_pct || 0) >= 80).length;
      return `
      <section class="skill-chapter">
        <div class="skill-chapter-head">
          <h3 class="card-title">${esc(ch.title)}</h3>
          <span class="chip ${doneCnt === ch.items.length ? 'chip-teal' : 'chip-blue'}">Пройдено ${doneCnt}/${ch.items.length}</span>
        </div>
        <div class="skill-track">
          ${ch.items.map((t, ti) => {
            const inf = isInf(t.subject);
            const tid = t.topic_id || t.id;
            const pct = Math.round(Math.min(100, Math.max(0, Number(t.progress_pct ?? t.progress ?? 0))));
            const isDone = Boolean(t.test_passed) || pct >= 80;
            const isCur = !isDone && !firstUndoneSeen;
            if (isCur) firstUndoneSeen = true;
            const gain = 3 + ((ti + 1) % 4);
            return `
            <div class="skill-node ${isDone ? 'done' : isCur ? 'active' : ''}">
              <div class="skill-node-top">
                <span class="xs" style="font-weight:800">${isDone ? '✅ Закрыта' : isCur ? '🔵 Цель сейчас' : '⭐ Далее'}</span>
                <span class="skill-gain">+${gain} б.</span>
              </div>
              <b class="small" style="line-height:1.3">${esc(t.title)}</b>
              <div class="xs muted">${esc(examTypeLabel(t.exam_type))} · ${esc(subjLabel(t.subject))}${t.kim_number ? ` · КИМ №${esc(t.kim_number)}` : ''}</div>
              <div class="prog-bar ${inf ? 'inf' : ''}" style="margin:2px 0"><i style="width:${pct}%"></i></div>
              <div style="display:flex;gap:6px;margin-top:4px">
                <button type="button" class="btn ${inf ? 'btn-violet' : 'btn-primary'} btn-sm" style="flex:1;padding:6px 10px" data-open-topic="${esc(tid)}">${ICONS.play} Лекция</button>
                <button type="button" class="btn btn-ghost btn-sm" style="padding:6px 10px" data-start-test="${esc(tid)}">Тест</button>
              </div>
            </div>`;
          }).join('')}
        </div>
      </section>`;
    }).join('');
  })() : `
  <div class="grid-3">
    ${topics.length ? topics.map((t) => {
      const inf = isInf(t.subject);
      const tid = t.topic_id || t.id;
      const tExam = String(t.exam_type || '').toLowerCase();
      const examChipClass = tExam === 'oge' ? 'chip-amber' : tExam === 'ege' ? 'chip-teal' : '';
      const pct = Math.min(100, Math.max(0, Number(t.progress_pct ?? t.progress ?? 0)));
      return `
      <article class="topic-card ${inf ? 'inf' : ''}">
        <div class="topic-card-top">
          <span class="chip ${inf ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(t.subject))}</span>
          <span class="chip ${examChipClass}">${esc(examTypeLabel(t.exam_type))}</span>
        </div>
        <h3>${esc(t.title)}</h3>
        <p class="muted small">${esc(t.description || (inf ? 'Интерактивная лекция с Бобром Байтом и Python-виджетом' : 'Интерактивная лекция с Котом Пифагором и SVG-графиком'))}</p>
        <div class="prog-row" style="margin:2px 0">
          <div class="prog-top xs"><span>Прогресс</span><span>${Math.round(pct)}%</span></div>
          <div class="prog-bar ${inf ? 'inf' : ''}"><i style="width:${pct}%"></i></div>
        </div>
        <div class="topic-actions">
          <button type="button" class="btn ${inf ? 'btn-violet' : 'btn-primary'} btn-sm" data-open-topic="${esc(tid)}">${ICONS.play} Лекция</button>
          <button type="button" class="btn btn-ghost btn-sm" data-start-test="${esc(tid)}">Контрольная (9)</button>
        </div>
      </article>`;
    }).join('') : `<div class="empty-state" style="grid-column:1/-1"><b>Темы не найдены</b><p class="small">Попробуй сбросить фильтр экзамена или предмета.</p></div>`}
  </div>`}`;
}

function getSegments(topic) {
  const segs = topic?.segments || topic?.lecture_segments || [];
  if (segs.length) return segs;
  return [{
    id: `${topic?.id || 'topic'}-seg-1`,
    title: topic?.title || 'Введение в тему',
    speech: topic?.summary || topic?.description || 'Привет! Сегодня разберём эту тему по шагам. Если что-то непонятно — смело нажимай «Стоп, есть вопрос!».',
    formula: isInf(topic?.subject) ? null : 'y = ax² + bx + c,  D = b² − 4ac',
    code: isInf(topic?.subject) ? 'for i in range(1, 6):\n    print(i)' : null,
    alt: {
      simpler: 'Посмотри на задачу с самого простого примера: подставь маленькие числа и проверь шаг за шагом.',
      example: 'Разберём на экзаменационном примере: сначала выпиши условие, потом аккуратно выполни вычисление и проверь себя.'
    },
    faq: [],
    check: null
  }];
}

function _highlightCodeLine(raw) {
  let s = esc(raw);
  s = s.replace(/\b(from|import|def|return|for|while|if|elif|else|in|and|or|not|pass|range|print|len|sum|min|max|any|all|lru_cache|int|bin|hex|float|str|list|set|dict)\b/g, '<span class="vb-kw">$1</span>');
  s = s.replace(/(\/\/|%|==|!=|&lt;=|&gt;=|⇒|→)/g, '<span class="vb-op">$1</span>');
  return s;
}

function _highlightMathLine(raw) {
  let s = esc(raw);
  s = s.replace(/(D\s*=|ОДЗ:|x₁,₂|x₁|x₂|Sₙ|aₙ|bₙ|P\([^)]+\))/g, '<span class="vb-hi">$1</span>');
  s = s.replace(/(≠|≤|≥|⇒|→|⇔|±|√|π)/g, '<span class="vb-op">$1</span>');
  return s;
}

function _renderBoardMiniDiagram(seg, topic, inf) {
  const txt = `${topic?.id || ''} ${seg?.title || ''} ${seg?.formula_or_code || ''}`.toLowerCase();
  if (inf) {
    if (txt.includes('граф') || txt.includes('путь') || txt.includes('дейкстр') || txt.includes('dag')) {
      return `<svg class="vb-mini-svg" viewBox="0 0 110 76" aria-hidden="true">
        <path d="M18 38 L52 16 L92 38 L52 60 Z" fill="none" stroke="rgba(197,244,103,.38)" stroke-width="2"/>
        <path d="M18 38 L52 60" stroke="#12B886" stroke-width="2.6"/>
        <path d="M52 60 L92 38" stroke="#C5F467" stroke-width="2.6" stroke-dasharray="4 3"/>
        <circle cx="18" cy="38" r="8" fill="#7054F6" stroke="#fff" stroke-width="1.5"/>
        <circle cx="52" cy="16" r="7" fill="#18224A" stroke="#9AA3CE" stroke-width="1.5"/>
        <circle cx="52" cy="60" r="7" fill="#12B886" stroke="#fff" stroke-width="1.5"/>
        <circle cx="92" cy="38" r="8" fill="#C5F467" stroke="#0B1230" stroke-width="1.5"/>
        <text x="18" y="41" text-anchor="middle" font-size="8" font-weight="800" fill="#fff">A</text>
        <text x="52" y="19" text-anchor="middle" font-size="7.5" font-weight="800" fill="#D9E0FF">B</text>
        <text x="52" y="63" text-anchor="middle" font-size="7.5" font-weight="800" fill="#0B1230">C</text>
        <text x="92" y="41" text-anchor="middle" font-size="8" font-weight="800" fill="#0B1230">F</text>
      </svg>`;
    }
    if (txt.includes('бит') || txt.includes('байт') || txt.includes('кодир') || txt.includes('объём')) {
      return `<svg class="vb-mini-svg" viewBox="0 0 110 76" aria-hidden="true">
        ${[0, 1, 2, 3, 4, 5, 6, 7].map((i) => `<rect x="${9 + i * 11.5}" y="22" width="9.5" height="22" rx="3" fill="${i % 2 === 0 ? '#12B886' : '#7054F6'}" opacity=".88"/><text x="${13.8 + i * 11.5}" y="36" text-anchor="middle" font-family="monospace" font-size="9" font-weight="800" fill="#fff">${i % 3 === 0 ? '1' : '0'}</text>`).join('')}
        <path d="M10 52h88" stroke="#C5F467" stroke-width="2" stroke-linecap="round"/>
        <text x="54" y="65" text-anchor="middle" font-family="monospace" font-size="8.5" font-weight="700" fill="#C5F467">8 бит = 1 байт</text>
      </svg>`;
    }
    return `<svg class="vb-mini-svg" viewBox="0 0 110 76" aria-hidden="true">
      <rect x="8" y="14" width="24" height="18" rx="5" fill="#7054F6"/>
      <rect x="43" y="14" width="24" height="18" rx="5" fill="#12B886"/>
      <rect x="78" y="14" width="24" height="18" rx="5" fill="#C5F467"/>
      <text x="20" y="26" text-anchor="middle" font-family="monospace" font-size="8.5" font-weight="800" fill="#fff">i=1</text>
      <text x="55" y="26" text-anchor="middle" font-family="monospace" font-size="8.5" font-weight="800" fill="#0B1230">i=2</text>
      <text x="90" y="26" text-anchor="middle" font-family="monospace" font-size="8.5" font-weight="800" fill="#0B1230">i=3</text>
      <path d="M32 23h9M67 23h9" stroke="#C5F467" stroke-width="2" stroke-linecap="round"/>
      <path d="M16 48h78M16 58h52" stroke="rgba(255,255,255,.35)" stroke-width="3" stroke-linecap="round"/>
    </svg>`;
  }
  if (txt.includes('sin') || txt.includes('cos') || txt.includes('тригон') || txt.includes('окруж')) {
    return `<svg class="vb-mini-svg" viewBox="0 0 110 76" aria-hidden="true">
      <line x1="16" y1="38" x2="94" y2="38" stroke="#6E7AAE" stroke-width="1.5"/>
      <line x1="55" y1="6" x2="55" y2="70" stroke="#6E7AAE" stroke-width="1.5"/>
      <circle cx="55" cy="38" r="24" fill="none" stroke="#3C68FF" stroke-width="2.4"/>
      <line x1="55" y1="38" x2="73" y2="22" stroke="#C5F467" stroke-width="2.6"/>
      <circle cx="73" cy="22" r="4" fill="#C5F467"/>
      <line x1="73" y1="22" x2="73" y2="38" stroke="#FF9E64" stroke-width="1.8" stroke-dasharray="3 2"/>
      <text x="80" y="20" font-size="8.5" font-weight="800" fill="#C5F467">α</text>
    </svg>`;
  }
  if (txt.includes('куб') || txt.includes('призм') || txt.includes('пирам') || txt.includes('треуг') || txt.includes('пифагор')) {
    return `<svg class="vb-mini-svg" viewBox="0 0 110 76" aria-hidden="true">
      <polygon points="22,60 88,60 22,16" fill="rgba(49,92,255,.22)" stroke="#7EA4FF" stroke-width="2.4" stroke-linejoin="round"/>
      <rect x="22" y="50" width="10" height="10" fill="none" stroke="#C5F467" stroke-width="2"/>
      <text x="12" y="42" font-size="9" font-weight="800" fill="#C5F467">a</text>
      <text x="53" y="72" font-size="9" font-weight="800" fill="#C5F467">b</text>
      <text x="59" y="34" font-size="9" font-weight="800" fill="#FF9E64">c</text>
    </svg>`;
  }
  return `<svg class="vb-mini-svg" viewBox="0 0 110 76" aria-hidden="true">
    <line x1="12" y1="54" x2="98" y2="54" stroke="#6E7AAE" stroke-width="1.5"/>
    <line x1="55" y1="8" x2="55" y2="68" stroke="#6E7AAE" stroke-width="1.5"/>
    <path d="M20 12 Q55 86 90 12" fill="none" stroke="#C5F467" stroke-width="2.8" stroke-linecap="round"/>
    <circle cx="34" cy="54" r="3.8" fill="#FF9E64"/>
    <circle cx="76" cy="54" r="3.8" fill="#FF9E64"/>
    <text x="34" y="66" text-anchor="middle" font-size="8" font-weight="700" fill="#FF9E64">x₁</text>
    <text x="76" y="66" text-anchor="middle" font-size="8" font-weight="700" fill="#FF9E64">x₂</text>
  </svg>`;
}

function _buildBoardTips(seg, inf) {
  const txt = `${seg?.title || ''} ${seg?.formula_or_code || ''} ${seg?.speech || ''}`.toLowerCase();
  const tips = [];
  if (inf) {
    if (txt.includes('range')) tips.push('Следи за правой границей range() — она НЕ включается!');
    if (txt.includes('//') || txt.includes('%')) tips.push('// даёт целую часть, % — остаток от деления');
    if (txt.includes('lru_cache')) tips.push('@lru_cache запоминает позиции и мгновенно решает №19–21');
    if (txt.includes('dp') || txt.includes('стрел')) tips.push('Складывай значения всех входящих в вершину стрелок');
    if (txt.includes('бит') || txt.includes('байт') || txt.includes('кодир')) tips.push('1 байт = 8 бит · всегда проверяй единицы измерения');
    tips.push('Иди по стрелке строка за строкой — проверяй значения переменных');
    tips.push('Подставь маленький пример, чтобы поймать ошибку на границе');
    tips.push('Сверь условие вывода: что именно нужно вернуть в ответ');
  } else {
    if (txt.includes('дискримин') || txt.includes('d =')) tips.push('Обрати внимание на знак коэффициента b в формуле D = b² − 4ac');
    if (txt.includes('виет')) tips.push('Сумма корней с противоположным знаком, произведение — как есть');
    if (txt.includes('одз')) tips.push('Сначала всегда выпиши ОДЗ, и только потом решай уравнение');
    if (txt.includes('sin') || txt.includes('cos')) tips.push('Обязательно проверь знак функции в заданной четверти');
    if (txt.includes('k²') || txt.includes('k³') || txt.includes('πr')) tips.push('Следи за степенью: площадь растёт как k², объём как k³');
    if (txt.includes('прогресс') || txt.includes('n − 1')) tips.push('От первого члена до n-го ровно (n − 1) шаг!');
    tips.push('Разбери выделенную строку — именно в ней главный приём темы');
    tips.push('Проверь знаки и коэффициенты перед подстановкой чисел');
    tips.push('Сверь ответ с вопросом задачи: корень, сумма или длина');
  }
  return [tips[0], tips[1], tips[2]];
}

function renderLectureVisualBoard(seg, topic, stepIdx) {
  const inf = isInf(topic?.subject);
  const raw = String(seg?.formula_or_code || seg?.formula || seg?.code || '').trim();
  let lines = raw ? raw.split('\n').map((l) => l.trimEnd()).filter((l) => l.trim().length > 0).slice(0, 6) : [];
  if (!lines.length) {
    lines = _segSpeechText(seg)
      .split(/(?<=[.!?])\s+/)
      .filter(Boolean)
      .slice(0, 3);
  }
  const focusIdx = lines.length ? Math.min(lines.length - 1, Math.floor((stepIdx / 3) * lines.length)) : 0;
  const tips = _buildBoardTips(seg, inf);
  const miniSvg = _renderBoardMiniDiagram(seg, topic, inf);

  return `
    <div class="visual-board ${inf ? 'inf' : ''}" id="lecture-visual-board" data-step="${stepIdx}" data-focus="${focusIdx}" data-tips="${esc(JSON.stringify(tips))}">
      <div class="vb-head">
        <span class="vb-badge">${inf ? 'Трассировка и код' : 'Ключевая формула'}</span>
        ${miniSvg}
      </div>

      <div class="vb-stage">
        <div class="vb-arrow-col" aria-hidden="true">
          <div class="vb-arrow-wrap">
            <svg viewBox="0 0 44 36" class="vb-arrow-svg">
              <path d="M2 18 H32" stroke="#C5F467" stroke-width="4" stroke-linecap="round"/>
              <path d="M24 9 L36 18 L24 27" fill="none" stroke="#C5F467" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>
        </div>

        <div class="vb-lines ${inf ? 'mono' : ''}">
          ${lines.map((line, i) => `
            <div class="vb-line ${i === focusIdx ? 'is-focus' : i < focusIdx ? 'is-done' : ''}" data-vb-line="${i}">
              ${inf ? `<span class="vb-ln">${i + 1}</span><code>${_highlightCodeLine(line)}</code>` : `<span class="vb-expr">${typeof window !== 'undefined' && window.katex ? renderMathHTML(line, { auto: true }) : _highlightMathLine(line)}</span>`}
            </div>
          `).join('')}
        </div>
      </div>

      <div class="vb-footer">
        <div class="vb-callout">
          <span class="vb-callout-dot"></span>
          <span id="vb-callout-text">${esc(tips[stepIdx] || tips[0])}</span>
        </div>
        <div class="vb-steps" role="group" aria-label="Акцент на элементе">
          ${[0, 1, 2].map((s) => `<button type="button" class="vb-step-dot ${s === stepIdx ? 'on' : ''}" data-vb-step="${s}">${s + 1}</button>`).join('')}
        </div>
      </div>
    </div>`;
}

function renderLecturePlayerView() {
  const topic = state.activeTopic;
  const inf = isInf(topic.subject);
  const kind = inf ? 'bayt' : 'pifagor';
  const mascot = MASCOTS[kind];
  const segs = getSegments(topic);
  const idx = Math.max(0, Math.min(state.activeSegmentIdx, segs.length - 1));
  const seg = segs[idx];
  const altSimpler = seg.alt?.simpler || seg.alt_simpler || 'Объясним проще: разбей шаг на два маленьких действия и проверь знак на каждом.';
  const altExample = seg.alt?.example || seg.alt_example || 'Пример: подставь конкретное число и проследи результат — так формула запомнится сразу.';
  const faqs = seg.faq || seg.faqs || [];
  const check = seg.check || seg.mini_check || null;
  const widgetKind = inf ? 'python'
    : topic.id === 'math-2' ? 'deriv'
    : topic.id === 'math-6' ? 'stereo'
    : ['math-5', 'oge-math-5'].includes(topic.id) ? 'prob'
    : topic.id === 'math-7' ? 'trig'
    : ['math-11', 'oge-math-7'].includes(topic.id) ? 'func'
    : topic.id === 'oge-math-9' ? 'grid'
    : ['math-4', 'oge-math-3'].includes(topic.id) ? 'geom'
    : 'quad';
  const infVisualKind = ['inf-6', 'oge-inf-4'].includes(topic.id) ? 'graph'
    : topic.id === 'oge-inf-7' ? 'venn'
    : ['inf-10', 'oge-inf-8'].includes(topic.id) ? 'fano'
    : ['inf-3', 'oge-inf-2'].includes(topic.id) ? 'truth'
    : topic.id === 'oge-inf-12' ? 'robot'
    : null;
  const quad = widgetKind === 'quad' ? renderQuadraticSVG(state.quad.a, state.quad.b, state.quad.c) : null;
  const trig = widgetKind === 'trig' ? renderUnitCircleSVG(state.trigDeg) : null;
  const funcF = widgetKind === 'func' ? renderFuncFitSVG(state.funcFit) : null;
  const geom = widgetKind === 'geom' ? renderGeometrySVG(state.geom.a, state.geom.b, state.geom.k) : null;
  const gridS = widgetKind === 'grid' ? renderGridShapeSVG(state.gridShape) : null;
  const derivW = widgetKind === 'deriv' ? renderDerivSVG(state.derivX) : null;
  const stereoW = widgetKind === 'stereo' ? renderStereoSVG(state.stereo.angle, state.stereo.k) : null;
  const probW = widgetKind === 'prob' ? renderProbTreeSVG(state.probW.p1, state.probW.p2) : null;
  const graphW = infVisualKind === 'graph' ? renderGraphWidgetSVG(state.graphW) : null;
  const venn = infVisualKind === 'venn' ? renderVennWidgetSVG(state.venn.a, state.venn.b, state.venn.ab) : null;
  const fano = infVisualKind === 'fano' ? renderFanoTreeSVG(state.fanoUsed) : null;
  const tl = getLectureTimeline();
  const speechText = _segSpeechText(seg);
  const activeCue = _getActiveSubtitleCue(seg, tl.segPct);
  const stepIdx = Math.max(0, Math.min(2, Number(state.lectureBoardStep) || 0));

  const isFs = Boolean(document.fullscreenElement);
  const statusLabel = state.lectureLoadingAudio
    ? 'Готовим озвучку…'
    : state.lecturePlaying
      ? 'Идёт лекция'
      : state.qaOpen
        ? 'Пауза · вопрос'
        : state.lectureFinished
          ? 'Лекция завершена'
          : 'Пауза';

  return `
  <div class="player-shell cinema-shell">
    <div class="player-head">
      <button type="button" class="btn btn-ghost btn-sm" data-back-topics>${ICONS.arrowL} Ко всем темам</button>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <span class="chip ${inf ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(topic.subject))} · ${esc(examTypeLabel(topic.exam_type))}</span>
        <button type="button" class="btn btn-lime btn-sm" data-complete-lecture="${esc(topic.id)}">Завершить (+25)</button>
        <button type="button" class="btn btn-primary btn-sm" data-start-test="${esc(topic.id)}">Контрольная (9)</button>
      </div>
    </div>

    <section class="stage-card cinema ${inf ? 'inf' : ''}" id="lecture-stage">
      <div class="stage-top">
        <div class="stage-meta">
          <b>${esc(topic.title)}</b>
          <span>Блок ${idx + 1} из ${segs.length} · ${esc(seg.title || topic.title)}</span>
        </div>
        <div class="stage-controls">
          <span class="lec-status-pill" id="lec-status-pill">${esc(statusLabel)}</span>
          <button type="button" class="btn btn-stop-q btn-sm" data-open-qa>✋ Стоп, есть вопрос!</button>
          <button type="button" class="btn btn-dark-ghost btn-sm" id="btn-lec-fs" data-lec-fullscreen title="На весь экран (F)">
            ${isFs ? '🗗 Выйти' : '⛶ На весь экран'}
          </button>
        </div>
      </div>

      <div class="cinema-body">
        <div class="cinema-mascot-col">
          <div id="stage-mascot-slot">${mascotSVG(kind, state.mascotState, 120)}</div>
          <div class="cinema-mascot-name">
            <b>${esc(mascot.name)}</b>
            <span id="stage-eq" class="speech-eq ${state.speaking ? 'on' : ''}"><i></i><i></i><i></i><i></i></span>
          </div>
        </div>

        <div class="cinema-content-col">
          ${renderLectureVisualBoard(seg, topic, stepIdx)}
        </div>
      </div>

      ${state.lectureSubtitles && speechText ? `
        <div class="yt-captions" id="lec-captions" role="status" aria-live="polite">
          <span id="lec-captions-text">${esc(activeCue.text)}</span>
        </div>
      ` : ''}

      ${state.lectureAutoplayBlocked ? `
        <div class="stage-overlay">
          <button type="button" class="btn btn-lime btn-lg" data-lec-toggle-play>▶ Начать лекцию со звуком</button>
          <span class="small" style="color:#CFD6F8">Браузер попросил один клик, чтобы включить звук лекции</span>
        </div>
      ` : ''}

      ${state.lectureFinished ? `
        <div class="stage-finish-bar">
          <div>
            <b>Лекция пройдена до конца!</b>
            <p class="xs">Закрепи тему — забери +25 бонусных баллов или переходи сразу к контрольной из 9 задач.</p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button type="button" class="btn btn-dark-ghost btn-sm" data-seg-idx="0">↻ Повторить сначала</button>
            <button type="button" class="btn btn-lime btn-sm" data-complete-lecture="${esc(topic.id)}">Завершить (+25)</button>
            <button type="button" class="btn btn-primary btn-sm" data-start-test="${esc(topic.id)}">Контрольная (9) →</button>
          </div>
        </div>
      ` : ''}

      <div class="yt-controls">
        <div class="yt-chapters ${segs.length > 6 ? 'compact' : ''}" role="tablist" aria-label="Блоки лекции">
          ${segs.map((s, i) => `
            <button type="button" class="yt-chapter ${i === idx ? 'active' : i < idx ? 'done' : ''}" style="flex-grow:${Math.max(1, Math.round(tl.durs[i] || 10))}" data-seg-idx="${i}" title="${i + 1}. ${esc(s.title || `Блок ${i + 1}`)}">
              <span class="yt-ch-track">
                <i class="yt-ch-fill" style="width:${i < idx ? '100' : i === idx ? tl.segPct.toFixed(2) : '0'}%"></i>
              </span>
              <span class="yt-ch-label">${segs.length > 6 ? `${i + 1}` : `${i + 1}. ${esc(s.title || `Блок ${i + 1}`)}`}</span>
            </button>
          `).join('')}
        </div>

        <input type="range" id="lec-seek" class="yt-seek" min="0" max="100" step="0.1" value="${tl.globalPct.toFixed(2)}" style="--seek-pct:${tl.globalPct.toFixed(2)}%" data-lec-seek-bar aria-label="Перемотка всей лекции">

        <div class="yt-bar">
          <div class="yt-bar-left">
            <button type="button" id="btn-lec-play" class="yt-btn yt-btn-play" data-lec-toggle-play aria-label="${state.lecturePlaying ? 'Пауза' : 'Продолжить'}">${state.lectureLoadingAudio ? '…' : state.lecturePlaying ? '⏸' : '▶'}</button>
            <button type="button" class="yt-btn" data-seg-idx="${Math.max(0, idx - 1)}" ${idx === 0 ? 'disabled' : ''} title="Предыдущий блок">⏮</button>
            <button type="button" class="yt-btn yt-btn-text" data-lec-seek="-5" title="Назад 5 сек (←)">−5с</button>
            <button type="button" class="yt-btn yt-btn-text" data-lec-seek="5" title="Вперёд 5 сек (→)">+5с</button>
            <button type="button" class="yt-btn" data-seg-idx="${Math.min(segs.length - 1, idx + 1)}" ${idx >= segs.length - 1 ? 'disabled' : ''} title="Следующий блок">⏭</button>
            <span class="yt-time"><span id="lec-time-cur">${_fmtTime(tl.globalSec)}</span> / <span id="lec-time-dur">${_fmtTime(tl.total)}</span></span>
          </div>
          <div class="yt-bar-right">
            <button type="button" class="yt-btn yt-btn-text ${state.lectureSubtitles ? 'active' : ''}" data-lec-subtitles title="Субтитры (C)">CC</button>
            <div class="yt-speed-wrap">
              <button type="button" id="btn-lec-speed" class="yt-btn yt-btn-text ${state.lectureSpeedOpen ? 'active' : ''}" data-lec-speed-toggle title="Скорость воспроизведения (шаг 0.05×, клавиши < / >)">${_fmtSpeed(state.lectureSpeed)}</button>
              ${state.lectureSpeedOpen ? `
                <div class="yt-speed-pop" role="dialog" aria-label="Скорость воспроизведения">
                  <div class="yt-speed-head">
                    <span>Скорость</span>
                    <b id="lec-speed-val">${_fmtSpeed(state.lectureSpeed)}</b>
                    <button type="button" class="yt-speed-reset" data-lec-speed-set="1">1.00×</button>
                  </div>
                  <div class="yt-speed-row">
                    <button type="button" class="yt-speed-step" data-lec-speed-delta="-0.05" title="Медленнее на 0.05×">−0.05</button>
                    <input type="range" id="lec-speed-slider" min="0.50" max="2.00" step="0.05" value="${_clampSpeed(state.lectureSpeed).toFixed(2)}" data-lec-speed-range aria-label="Скорость от 0.50 до 2.00 с шагом 0.05">
                    <button type="button" class="yt-speed-step" data-lec-speed-delta="0.05" title="Быстрее на 0.05×">+0.05</button>
                  </div>
                  <div class="yt-speed-presets">
                    ${LEC_SPEED_PRESETS.map((pv) => `
                      <button type="button" class="yt-speed-preset ${Math.abs(_clampSpeed(state.lectureSpeed) - pv) < 0.001 ? 'active' : ''}" data-lec-speed-set="${pv.toFixed(2)}">${pv.toFixed(2)}×</button>
                    `).join('')}
                  </div>
                </div>
              ` : ''}
            </div>
            <button type="button" class="yt-btn" data-lec-mute title="${state.lectureMuted ? 'Включить звук' : 'Выключить звук'}">${state.lectureMuted ? '🔇' : '🔊'}</button>
            <button type="button" class="yt-btn" data-lec-fullscreen title="Полный экран (F)">${isFs ? '🗗' : '⛶'}</button>
          </div>
        </div>
      </div>
    </section>

    ${state.qaOpen ? `
      <section class="qa-drawer" id="qa-drawer">
        <div class="qa-drawer-head">
          <h3>✋ Пауза! Задай вопрос ${esc(mascot.name)}</h3>
          <button type="button" class="btn btn-teal btn-sm" data-close-qa>Понятно, продолжаем ▶</button>
        </div>
        <div class="qa-quick">
          <button type="button" class="btn btn-soft btn-sm" data-qa-alt="simpler">Объяснить проще (0 ₽)</button>
          <button type="button" class="btn btn-soft btn-sm" data-qa-alt="example">Покажи на примере (0 ₽)</button>
          <button type="button" class="btn btn-soft btn-sm" data-qa-steps>Разбери по шагам</button>
          ${faqs.map((f, fi) => `
            <button type="button" class="qa-faq-btn" data-qa-faq="${fi}">FAQ (0 ₽): ${esc(f.q || f.question)}</button>
          `).join('')}
        </div>
        ${state.qaLoading ? `<div class="qa-answer">Думаю над объяснением…</div>` : ''}
        ${state.qaAnswer ? `<div class="qa-answer"><b>${esc(mascot.shortName)}:</b> ${esc(state.qaAnswer)} <div style="margin-top:8px"><button type="button" class="btn btn-soft btn-sm" data-speak-qa>🔊 Прослушать ответ</button></div></div>` : ''}
        <form id="qa-free-form" class="qa-input-row">
          <input name="question" id="qa-question-input" type="text" required placeholder="Свой вопрос по этому блоку лекции…">
          <button type="button" id="btn-qa-voice" class="btn btn-ghost btn-sm mic-btn ${state.qaListening ? 'recording' : ''}" data-qa-voice title="Задать вопрос голосом (STT)">${state.qaListening ? '🔴 Слушаю…' : '🎙️ Голос'}</button>
          <button type="submit" class="btn btn-primary btn-sm">${ICONS.send} Спросить</button>
        </form>
        <input type="hidden" id="qa-alt-simpler-text" value="${esc(altSimpler)}">
        <input type="hidden" id="qa-alt-example-text" value="${esc(altExample)}">
      </section>
    ` : ''}

    ${check ? `
      <section class="check-box">
        <h4>Проверь себя</h4>
        <p style="font-size:.9rem;margin-bottom:10px">${esc(check.q || check.question || check.prompt)}</p>
        ${Array.isArray(check.options) && check.options.length ? `
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            ${check.options.map((opt, oi) => `
              <button type="button" class="btn btn-ghost btn-sm" data-check-opt="${oi}">${esc(opt)}</button>
            `).join('')}
          </div>
        ` : `
          <form id="seg-check-form" class="qa-input-row">
            <input name="ans" type="text" required placeholder="Твой ответ">
            <button type="submit" class="btn btn-primary btn-sm">Проверить</button>
          </form>
        `}
        ${state.segCheckResult ? `<div class="attempt-box ${state.segCheckResult.ok ? 'ok' : 'bad'}">${esc(state.segCheckResult.msg)}</div>` : ''}
      </section>
    ` : ''}

    <!-- Topic-aware Informatics SVG Widget (Graphs / Euler-Venn) -->
    ${infVisualKind === 'graph' ? `
      <section class="widget-box">
        <div class="card-head">
          <h3 class="card-title">🕸️ Интерактивный граф: кратчайший путь A → D</h3>
          <span class="chip chip-lime">0 ₽ · без сервера</span>
        </div>
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="graph-svg-wrap">${graphW.svg}</div>
            <p class="small muted" id="graph-info" style="margin-top:8px;text-align:center">${esc(graphW.info)}</p>
          </div>
          <div>
            <div class="chip chip-lime" id="graph-best-chip" style="margin-bottom:14px;font-family:var(--fm);font-size:.92rem">${esc(graphW.bestLabel)}</div>
            <div class="slider-row">
              <label><span>Ребро A–B</span><span class="mono" id="graph-val-ab">${state.graphW.ab}</span></label>
              <input type="range" min="1" max="12" step="1" value="${state.graphW.ab}" data-graph-w="ab">
            </div>
            <div class="slider-row">
              <label><span>Ребро B–C</span><span class="mono" id="graph-val-bc">${state.graphW.bc}</span></label>
              <input type="range" min="1" max="12" step="1" value="${state.graphW.bc}" data-graph-w="bc">
            </div>
            <div class="slider-row">
              <label><span>Ребро A–C</span><span class="mono" id="graph-val-ac">${state.graphW.ac}</span></label>
              <input type="range" min="1" max="12" step="1" value="${state.graphW.ac}" data-graph-w="ac">
            </div>
            <div class="slider-row">
              <label><span>Ребро C–D</span><span class="mono" id="graph-val-cd">${state.graphW.cd}</span></label>
              <input type="range" min="1" max="12" step="1" value="${state.graphW.cd}" data-graph-w="cd">
            </div>
            <div class="slider-row">
              <label><span>Ребро B–D</span><span class="mono" id="graph-val-bd">${state.graphW.bd}</span></label>
              <input type="range" min="1" max="12" step="1" value="${state.graphW.bd}" data-graph-w="bd">
            </div>
            <p class="xs muted">Меняй веса дорог — лаймовым цветом сразу подсветится кратчайший маршрут (логика алгоритма Дейкстры).</p>
          </div>
        </div>
      </section>
    ` : infVisualKind === 'venn' ? `
      <section class="widget-box">
        <div class="card-head">
          <h3 class="card-title">⭕ Круги Эйлера: поисковые запросы (ОГЭ №8)</h3>
          <span class="chip chip-lime">0 ₽ · без сервера</span>
        </div>
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="venn-svg-wrap">${venn.svg}</div>
            <p class="small muted" id="venn-info" style="margin-top:8px;text-align:center">${esc(venn.info)}</p>
          </div>
          <div>
            <div class="chip chip-lime" id="venn-formula-chip" style="margin-bottom:14px;font-family:var(--fm);font-size:.92rem">|А | Б| = |А| + |Б| − |А &amp; Б|</div>
            <div class="slider-row">
              <label><span>Запрос А</span><span class="mono" id="venn-val-a">${state.venn.a}</span></label>
              <input type="range" min="20" max="500" step="10" value="${state.venn.a}" data-venn="a">
            </div>
            <div class="slider-row">
              <label><span>Запрос Б</span><span class="mono" id="venn-val-b">${state.venn.b}</span></label>
              <input type="range" min="20" max="500" step="10" value="${state.venn.b}" data-venn="b">
            </div>
            <div class="slider-row">
              <label><span>Пересечение А &amp; Б</span><span class="mono" id="venn-val-ab">${venn.abClamped}</span></label>
              <input type="range" id="venn-slider-ab" min="0" max="${Math.min(state.venn.a, state.venn.b)}" step="10" value="${venn.abClamped}" data-venn="ab">
            </div>
            <p class="xs muted">Смотри, как меняется объединение «А | Б», чтобы не посчитать центральную область дважды.</p>
          </div>
        </div>
      </section>
    ` : infVisualKind === 'fano' ? `
      <section class="widget-box">
        <div class="card-head">
          <h3 class="card-title">🌳 Двоичное дерево: условие Фано (ЕГЭ №4)</h3>
          <span class="chip chip-lime">0 ₽ · без сервера</span>
        </div>
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="fano-svg-wrap">${fano.svg}</div>
            <p class="small muted" id="fano-info" style="margin-top:8px;text-align:center">${esc(fano.info)}</p>
          </div>
          <div>
            <div class="chip chip-lime" id="fano-best-chip" style="margin-bottom:12px;font-family:var(--fm);font-size:.92rem">Свободный код: ${esc(fano.bestCode)}</div>
            <div class="xs muted" style="margin-bottom:6px;font-weight:700">Пресеты из ЕГЭ:</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px">
              <button type="button" class="btn btn-soft btn-sm" data-fano-preset="0,10,110">0, 10, 110</button>
              <button type="button" class="btn btn-soft btn-sm" data-fano-preset="00,01,10">00, 01, 10</button>
              <button type="button" class="btn btn-soft btn-sm" data-fano-preset="1,00,010">1, 00, 010</button>
              <button type="button" class="btn btn-soft btn-sm" data-fano-preset="0,100,101">0, 100, 101</button>
            </div>
            <div class="xs muted" style="margin-bottom:6px;font-weight:700">Занять / освободить узел:</div>
            <div style="display:flex;gap:5px;flex-wrap:wrap" id="fano-toggles">
              ${['0','1','00','01','10','11','000','001','010','011','100','101','110','111'].map((code) => `
                <button type="button" class="btn btn-sm ${fano.used.includes(code) ? 'btn-primary' : 'btn-ghost'}" style="padding:4px 8px;font-family:var(--fm);font-size:.78rem" data-fano-toggle="${code}">${code}</button>
              `).join('')}
            </div>
            <p class="xs muted" style="margin-top:10px">Красные узлы заняты, их поддеревья закрыты. Лаймовый узел — самый короткий и минимальный свободный код.</p>
          </div>
        </div>
      </section>
    ` : infVisualKind === 'truth' ? `
      <section class="widget-box">
        <div class="card-head">
          <h3 class="card-title">⚡ Интерактивная таблица истинности (ЕГЭ №2 / ОГЭ №3)</h3>
          <span class="chip chip-lime">0 ₽ · без сервера</span>
        </div>
        <div class="widget-grid">
          <div id="truth-tbl-wrap">${renderTruthTableHTML(state.truthW)}</div>
          <div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px">
              ${[['imp', '→ Импликация'], ['eq', '≡ Эквивал.'], ['and', '∧ И'], ['or', '∨ ИЛИ'], ['nand', '¬(И)']].map(([op, lbl]) => `
                <button type="button" class="btn btn-sm ${state.truthW.op === op ? 'btn-primary' : 'btn-ghost'}" data-truth-op="${op}">${lbl}</button>
              `).join('')}
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <button type="button" class="btn btn-sm ${state.truthW.a ? 'btn-teal' : 'btn-ghost'}" data-truth-toggle="a">A = ${state.truthW.a}</button>
              <button type="button" class="btn btn-sm ${state.truthW.b ? 'btn-teal' : 'btn-ghost'}" data-truth-toggle="b">B = ${state.truthW.b}</button>
            </div>
            <p class="xs muted" style="margin-top:10px">Ловушка импликации: A → B ложно ТОЛЬКО в одной строке — когда A = 1 и B = 0!</p>
          </div>
        </div>
      </section>
    ` : infVisualKind === 'robot' ? `
      <section class="widget-box">
        <div class="card-head">
          <h3 class="card-title">🤖 Пошаговый исполнитель Робот (ОГЭ №15.1)</h3>
          <span class="chip chip-lime">0 ₽ · без сервера</span>
        </div>
        <div class="widget-grid">
          <div>
            <div id="robot-grid-wrap">${renderRobotGridHTML(state.robotW)}</div>
            <p class="xs muted" id="robot-status" style="margin-top:8px;text-align:center">${esc(state.robotW.err || `Клетка (${state.robotW.r}; ${state.robotW.c}) · закрашено: ${(state.robotW.painted || []).length}`)}</p>
          </div>
          <div class="robot-pad">
            <button type="button" class="btn btn-soft btn-sm" data-robot-move="-1,0">↑ Вверх</button>
            <div class="robot-pad-row">
              <button type="button" class="btn btn-soft btn-sm" data-robot-move="0,-1">← Влево</button>
              <button type="button" class="btn btn-lime btn-sm" data-robot-paint>Закрасить</button>
              <button type="button" class="btn btn-soft btn-sm" data-robot-move="0,1">→ Вправо</button>
            </div>
            <button type="button" class="btn btn-soft btn-sm" data-robot-move="1,0">↓ Вниз</button>
            <button type="button" class="btn btn-ghost btn-sm" style="margin-top:6px" data-robot-reset>Сброс поля</button>
          </div>
        </div>
      </section>
    ` : ''}

    <!-- Interactive Widget: topic-aware Math SVG widget OR CS Python 3.12 Sandbox -->
    <section class="widget-box">
      <div class="card-head">
        <h3 class="card-title">${
          widgetKind === 'python'
            ? '💻 Песочница Python 3.12 (ЕГЭ/ОГЭ)'
            : widgetKind === 'deriv'
              ? '📉 Лаборатория производной и касательной (ЕГЭ №8, 12)'
              : widgetKind === 'stereo'
                ? '🧊 3D-стереометрия и масштаб k² / k³ (ЕГЭ №3)'
                : widgetKind === 'prob'
                  ? '🎲 Дерево вероятностей (ЕГЭ №4, 5 / ОГЭ №10)'
                  : widgetKind === 'trig'
                    ? '🧭 Интерактивная тригонометрическая окружность'
                    : widgetKind === 'func'
                      ? '📉 Графики функций по коэффициентам (ЕГЭ №11)'
                      : widgetKind === 'grid'
                        ? '📏 Фигуры на квадратной решётке 1×1 (ОГЭ №18)'
                        : widgetKind === 'geom'
                          ? '📐 Чертёж: Пифагор и масштабирование k² / k³'
                          : '📈 Интерактивный график y = ax² + bx + c'
        }</h3>
        <span class="chip ${inf ? 'chip-violet' : 'chip-blue'}">${inf ? 'Python 3.12 · песочница' : '0 ₽ · без сервера'}</span>
      </div>
      ${widgetKind === 'deriv' ? `
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="deriv-svg-wrap">${derivW.svg}</div>
            <p class="small muted" id="deriv-status" style="margin-top:8px;text-align:center">${esc(derivW.status)}</p>
          </div>
          <div>
            <div class="stat-mini-grid">
              <div class="stat-mini"><span class="xs muted">x₀</span><b id="deriv-x0">${state.derivX.toFixed(2)}</b></div>
              <div class="stat-mini"><span class="xs muted">f(x₀)</span><b id="deriv-y0">${derivW.y0}</b></div>
              <div class="stat-mini"><span class="xs muted">f'(x₀)</span><b id="deriv-k">${derivW.k}</b></div>
            </div>
            <div class="slider-row">
              <label><span>Точка касания x₀</span><span class="mono" id="deriv-val-x">${state.derivX.toFixed(2)}</span></label>
              <input type="range" min="-1" max="5" step="0.25" value="${state.derivX}" data-deriv-x>
            </div>
            <p class="xs muted">Кривая f(x) = x² − 4x + 3. В точке экстремума x₀ = 2 касательная строго горизонтальна, и f'(x₀) = 0!</p>
          </div>
        </div>
      ` : widgetKind === 'stereo' ? `
        <div class="widget-grid">
          <div class="svg-graph-wrap" id="stereo-svg-wrap">${stereoW.svg}</div>
          <div>
            <div class="stat-mini-grid">
              <div class="stat-mini"><span class="xs muted">Длины</span><b id="stereo-lin">${stereoW.lin}</b></div>
              <div class="stat-mini"><span class="xs muted">Площадь</span><b id="stereo-area">${stereoW.area}</b></div>
              <div class="stat-mini"><span class="xs muted">Объём</span><b id="stereo-vol">${stereoW.vol}</b></div>
            </div>
            <div class="slider-row">
              <label><span>Угол обзора</span><span class="mono" id="stereo-val-angle">${state.stereo.angle}°</span></label>
              <input type="range" min="10" max="70" step="2" value="${state.stereo.angle}" data-stereo="angle">
            </div>
            <div class="slider-row">
              <label><span>Коэффициент подобия k</span><span class="mono" id="stereo-val-k">${state.stereo.k}</span></label>
              <input type="range" min="1" max="4" step="1" value="${state.stereo.k}" data-stereo="k">
            </div>
          </div>
        </div>
      ` : widgetKind === 'prob' ? `
        <div class="widget-grid">
          <div class="svg-graph-wrap" id="prob-svg-wrap">${probW.svg}</div>
          <div>
            <div class="stat-mini-grid">
              <div class="stat-mini"><span class="xs muted">P(оба)</span><b id="prob-both">${probW.both}</b></div>
              <div class="stat-mini"><span class="xs muted">P(хотя бы 1)</span><b id="prob-atleast">${probW.atLeast}</b></div>
              <div class="stat-mini"><span class="xs muted">P(ни одного)</span><b id="prob-none">${probW.none}</b></div>
            </div>
            <div class="slider-row">
              <label><span>Шаг 1 (p₁)</span><span class="mono" id="prob-val-p1">${state.probW.p1}</span></label>
              <input type="range" min="0.1" max="0.9" step="0.1" value="${state.probW.p1}" data-prob="p1">
            </div>
            <div class="slider-row">
              <label><span>Шаг 2 (p₂)</span><span class="mono" id="prob-val-p2">${state.probW.p2}</span></label>
              <input type="range" min="0.1" max="0.9" step="0.1" value="${state.probW.p2}" data-prob="p2">
            </div>
          </div>
        </div>
      ` : widgetKind === 'python' ? `
        <div style="display:flex;gap:7px;flex-wrap:wrap;margin-bottom:10px">
          ${DEFAULT_PYTHON_SNIPPETS.map((sn, si) => `
            <button type="button" class="btn btn-soft btn-sm" data-py-preset="${si}">${esc(sn.label)}</button>
          `).join('')}
        </div>
        <textarea id="py-editor" class="py-editor" spellcheck="false">${esc(state.pyCode)}</textarea>
        <div style="display:flex;gap:8px;align-items:center;margin-top:10px;flex-wrap:wrap">
          <button type="button" class="btn btn-violet btn-sm" data-run-python>▶ Запустить код</button>
          <span class="xs muted">Поддерживается полный Python 3.12: def, while, list/dict, itertools, functools, math (лимит 2 сек).</span>
        </div>
        <div class="py-out ${state.pyError ? 'err' : ''}" id="py-out">${esc(state.pyOutput || 'Нажми «Запустить код», чтобы увидеть вывод.')}</div>
      ` : widgetKind === 'trig' ? `
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="trig-svg-wrap">${trig.svg}</div>
            <p class="small muted" id="trig-info" style="margin-top:8px;text-align:center">${esc(trig.info)}</p>
          </div>
          <div>
            <div class="chip chip-lime" style="margin-bottom:14px;font-family:var(--fm);font-size:.92rem">sin²(α) + cos²(α) = 1</div>
            <div class="slider-row">
              <label><span>Угол α</span><span class="mono" id="trig-val-deg">${state.trigDeg}°</span></label>
              <input type="range" min="0" max="360" step="15" value="${state.trigDeg}" data-trig-deg>
            </div>
            <p class="xs muted">Двигай ползунок и смотри, как меняются знаки cos (ось X, оранжевая линия) и sin (ось Y, зелёная линия) в каждой четверти.</p>
          </div>
        </div>
      ` : widgetKind === 'func' ? `
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="func-svg-wrap">${funcF.svg}</div>
            <p class="small muted" id="func-info" style="margin-top:8px;text-align:center">${esc(funcF.info)}</p>
          </div>
          <div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px">
              <button type="button" class="btn btn-sm ${funcF.kind === 'lin' ? 'btn-primary' : 'btn-ghost'}" data-func-kind="lin">Прямая</button>
              <button type="button" class="btn btn-sm ${funcF.kind === 'hyp' ? 'btn-primary' : 'btn-ghost'}" data-func-kind="hyp">Гипербола</button>
              <button type="button" class="btn btn-sm ${funcF.kind === 'par' ? 'btn-primary' : 'btn-ghost'}" data-func-kind="par">Парабола</button>
            </div>
            <div class="chip chip-lime" id="func-formula-chip" style="margin-bottom:14px;font-family:var(--fm);font-size:.92rem">${esc(funcF.formula)}</div>
            ${funcF.kind === 'lin' ? `
              <div class="slider-row">
                <label><span>Наклон k</span><span class="mono" id="func-val-k">${funcF.k}</span></label>
                <input type="range" min="-4" max="4" step="1" value="${funcF.k}" data-func-param="k">
              </div>
              <div class="slider-row">
                <label><span>Сдвиг b</span><span class="mono" id="func-val-b">${funcF.b}</span></label>
                <input type="range" min="-4" max="4" step="1" value="${funcF.b}" data-func-param="b">
              </div>
            ` : funcF.kind === 'hyp' ? `
              <div class="slider-row">
                <label><span>Коэффициент k</span><span class="mono" id="func-val-k">${funcF.k}</span></label>
                <input type="range" min="-6" max="6" step="1" value="${funcF.k}" data-func-param="k">
              </div>
              <div class="slider-row">
                <label><span>Асимптота a</span><span class="mono" id="func-val-a">${funcF.a}</span></label>
                <input type="range" min="-3" max="3" step="1" value="${funcF.a}" data-func-param="a">
              </div>
            ` : `
              <div class="slider-row">
                <label><span>Коэффициент a</span><span class="mono" id="func-val-a">${funcF.a}</span></label>
                <input type="range" min="-2" max="2" step="1" value="${funcF.a}" data-func-param="a">
              </div>
              <div class="slider-row">
                <label><span>Вершина x₀</span><span class="mono" id="func-val-xv">${funcF.xv}</span></label>
                <input type="range" min="-3" max="3" step="1" value="${funcF.xv}" data-func-param="xv">
              </div>
              <div class="slider-row">
                <label><span>Вершина y₀</span><span class="mono" id="func-val-yv">${funcF.yv}</span></label>
                <input type="range" min="-4" max="4" step="1" value="${funcF.yv}" data-func-param="yv">
              </div>
            `}
          </div>
        </div>
      ` : widgetKind === 'grid' ? `
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="grid-svg-wrap">${gridS.svg}</div>
            <p class="small muted" id="grid-info" style="margin-top:8px;text-align:center">${esc(gridS.info)}</p>
          </div>
          <div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px">
              <button type="button" class="btn btn-sm ${gridS.kind === 'tri' ? 'btn-primary' : 'btn-ghost'}" data-grid-kind="tri">Треугольник</button>
              <button type="button" class="btn btn-sm ${gridS.kind === 'trap' ? 'btn-primary' : 'btn-ghost'}" data-grid-kind="trap">Трапеция</button>
              <button type="button" class="btn btn-sm ${gridS.kind === 'rhomb' ? 'btn-primary' : 'btn-ghost'}" data-grid-kind="rhomb">Ромб</button>
            </div>
            <div class="chip chip-lime" id="grid-formula-chip" style="margin-bottom:14px;font-family:var(--fm);font-size:.92rem">${esc(gridS.formulaChip)}</div>
            <div class="slider-row">
              <label><span>${gridS.kind === 'rhomb' ? 'Диагональ d₁' : 'Основание a'}</span><span class="mono" id="grid-val-a">${gridS.a}</span></label>
              <input type="range" min="2" max="10" step="${gridS.kind === 'rhomb' ? 2 : 1}" value="${gridS.a}" data-grid-param="a">
            </div>
            ${gridS.kind === 'trap' ? `
              <div class="slider-row">
                <label><span>Основание b</span><span class="mono" id="grid-val-b">${gridS.b}</span></label>
                <input type="range" min="2" max="10" step="1" value="${gridS.b}" data-grid-param="b">
              </div>
            ` : ''}
            <div class="slider-row">
              <label><span>${gridS.kind === 'rhomb' ? 'Диагональ d₂' : 'Высота h'}</span><span class="mono" id="grid-val-h">${gridS.h}</span></label>
              <input type="range" min="2" max="6" step="${gridS.kind === 'rhomb' ? 2 : 1}" value="${gridS.h}" data-grid-param="h">
            </div>
          </div>
        </div>
      ` : widgetKind === 'geom' ? `
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="geom-svg-wrap">${geom.svg}</div>
            <p class="small muted" id="geom-info" style="margin-top:8px;text-align:center">${esc(geom.info)}</p>
          </div>
          <div>
            <div class="chip chip-lime" style="margin-bottom:14px;font-family:var(--fm);font-size:.92rem">c² = a² + b² · S ~ k² · V ~ k³</div>
            <div class="slider-row">
              <label><span>Катет a</span><span class="mono" id="geom-val-a">${state.geom.a}</span></label>
              <input type="range" min="1" max="12" step="1" value="${state.geom.a}" data-geom="a">
            </div>
            <div class="slider-row">
              <label><span>Катет b</span><span class="mono" id="geom-val-b">${state.geom.b}</span></label>
              <input type="range" min="1" max="12" step="1" value="${state.geom.b}" data-geom="b">
            </div>
            <div class="slider-row">
              <label><span>Коэффициент подобия k</span><span class="mono" id="geom-val-k">${state.geom.k}</span></label>
              <input type="range" min="1" max="5" step="1" value="${state.geom.k}" data-geom="k">
            </div>
          </div>
        </div>
      ` : `
        <div class="widget-grid">
          <div>
            <div class="svg-graph-wrap" id="quad-svg-wrap">${quad.svg}</div>
            <p class="small muted" id="quad-info" style="margin-top:8px;text-align:center">${esc(quad.info)}</p>
          </div>
          <div>
            <div class="chip chip-lime" id="quad-formula" style="margin-bottom:14px;font-family:var(--fm);font-size:.92rem">${esc(quad.formula)}</div>
            <div class="slider-row">
              <label><span>Коэффициент a</span><span class="mono" id="quad-val-a">${state.quad.a}</span></label>
              <input type="range" min="-3" max="3" step="0.5" value="${state.quad.a}" data-quad="a">
            </div>
            <div class="slider-row">
              <label><span>Коэффициент b</span><span class="mono" id="quad-val-b">${state.quad.b}</span></label>
              <input type="range" min="-8" max="8" step="1" value="${state.quad.b}" data-quad="b">
            </div>
            <div class="slider-row">
              <label><span>Коэффициент c</span><span class="mono" id="quad-val-c">${state.quad.c}</span></label>
              <input type="range" min="-6" max="8" step="1" value="${state.quad.c}" data-quad="c">
            </div>
            <p class="xs muted">Двигай ползунки и наблюдай, как меняются ветви параболы, дискриминант и корни (зелёные точки) и вершина (оранжевая точка).</p>
          </div>
        </div>
      `}
    </section>
  </div>`;
}

function renderControlTestView() {
  const test = state.activeTest;
  const inf = isInf(test.subject);
  const mascotKind = inf ? 'bayt' : 'pifagor';
  const res = state.testResult;

  if (res) {
    const score = Number(res.score_pct ?? res.score ?? 0);
    const passed = res.passed ?? score >= (test.passThreshold || 70);
    const items = res.items || res.results || [];
    const correctN = res.correct_count ?? res.correct ?? 0;
    return `
    <div class="player-shell">
      <div class="player-head">
        <button type="button" class="btn btn-ghost btn-sm" data-exit-test>${ICONS.arrowL} Вернуться к лекции</button>
        <button type="button" class="btn btn-primary btn-sm" data-tab="today">На главную →</button>
      </div>
      <div class="test-result-hero ${passed ? 'pass' : 'fail'}">
        ${mascotSVG(mascotKind, passed ? 'happy' : 'strict', 80)}
        <div style="flex:1;min-width:220px">
          <span class="chip ${passed ? 'chip-teal' : 'chip-coral'}">${passed ? 'Зачёт сдан!' : 'Нужно доработать'}</span>
          <h2 style="font-family:var(--fd);font-size:1.5rem;margin:8px 0">${Math.round(score)}% (${correctN}/${res.total ?? test.tasks.length})</h2>
          <p style="font-weight:700">${esc(res.mascot_summary || res.comment || (passed ? 'Отличная работа! Тема закреплена.' : 'Разберём ошибки ниже и попробуем ещё раз.'))}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px">
            ${res.next_review_days ? `<span class="chip chip-blue">Следующее повторение через ${res.next_review_days} дн.</span>` : ''}
            ${res.bonus_awarded ? `<span class="chip chip-lime">+${res.bonus_awarded} бонусных баллов</span>` : ''}
          </div>
        </div>
      </div>

      <section class="card">
        <h3 class="card-title" style="margin-bottom:12px">Разбор ответов</h3>
        <div class="test-breakdown">
          ${items.map((it, i) => `
            <div class="tb-row ${it.correct ? 'ok' : 'bad'}">
              <b>${i + 1}. ${it.correct ? '✅ Верно' : '❌ Ошибка'}</b>
              ${it.statement_md ? `<div class="small" style="margin:4px 0">${fmtMd(it.statement_md)}</div>` : ''}
              <div class="xs muted">Твой ответ: <b>${esc(it.user_answer ?? '—')}</b> · Правильный: <b>${esc(it.expected_answer ?? '—')}</b></div>
              ${it.solution_md ? `<div class="xs" style="margin-top:4px;white-space:pre-line">${fmtMd(it.solution_md)}</div>` : ''}
            </div>
          `).join('')}
        </div>
        ${!passed ? `<button type="button" class="btn btn-primary" style="margin-top:14px" data-start-test="${esc(test.topicId)}">Пройти контрольную снова</button>` : ''}
      </section>
    </div>`;
  }

  return `
  <div class="player-shell">
    <div class="player-head">
      <button type="button" class="btn btn-ghost btn-sm" data-exit-test>${ICONS.arrowL} Назад к лекции</button>
      <span class="chip chip-amber">9 задач: 4 + 3 + 2 · порог ${test.passThreshold || 70}%</span>
    </div>
    <form id="control-test-form">
      ${test.tasks.map((task, idx) => `
        <div class="test-item">
          <div class="test-item-head">
            <span class="chip chip-blue">Задача ${idx + 1}</span>
            <span class="stars-diff">${diffStars(task.difficulty)}</span>
          </div>
          <p style="font-size:.95rem;margin-bottom:10px;white-space:pre-wrap">${fmtMd(task.statement_md || task.prompt || task.question)}</p>
          <input type="text" class="field-input" data-test-task="${esc(task.id)}" value="${esc(state.testAnswers[task.id] || '')}" placeholder="Введи ответ" style="width:100%;max-width:340px;background:var(--bg);border:1.5px solid var(--line2);border-radius:11px;padding:10px 13px">
        </div>
      `).join('')}
      <button type="submit" class="btn btn-lime btn-lg">Сдать контрольную на проверку →</button>
    </form>
  </div>`;
}

function renderExamsTab() {
  if (state.examResult) return renderExamResultView();
  if (state.activeExam) return renderActiveExamView();

  const history = state.examHistory || [];
  const isFull = state.examMode === 'full';
  const memo = state.examMemo;
  return `
  <div class="notice notice-info" style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
    <span>Выбери режим пробного экзамена: <b>${isFull ? 'боевой КИМ (18 задач · 90 мин)' : 'быстрый (10 задач · 30 мин)'}</b>.</span>
    <div class="seg-filter" role="group" aria-label="Режим пробника">
      <button type="button" class="${!isFull ? 'on' : ''}" data-exam-mode="quick">Быстрый (10 · 30м)</button>
      <button type="button" class="${isFull ? 'on' : ''}" data-exam-mode="full">Боевой КИМ (18 · 90м)</button>
    </div>
  </div>

  <div class="exam-tracks-grid">
    ${EXAM_TRACKS.map((tr) => {
      const inf = isInf(tr.subject);
      return `
      <article class="exam-track-card ${inf ? 'inf' : ''}">
        <div class="exam-track-head">
          <div class="exam-track-meta">
            <div class="exam-track-chips">
              <span class="chip ${tr.exam_type === 'oge' ? 'chip-amber' : 'chip-teal'}">${examTypeLabel(tr.exam_type)}</span>
              <span class="chip ${inf ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(tr.subject))}</span>
            </div>
            <h3>${esc(tr.title)}</h3>
            <span class="xs muted">${esc(tr.mascotName)}</span>
          </div>
          ${mascotSVG(tr.mascot, 'idle', 60)}
        </div>
        <p class="exam-track-info">${isFull ? '18 задач · 90 мин · расширенный разбор' : '10 задач · 30 мин'} · +60 бонусов за пробник</p>
        <button type="button" class="btn ${inf ? 'btn-violet' : 'btn-primary'} btn-block" data-exam-start="${tr.exam_type}:${tr.subject}">${ICONS.timer} Начать пробник</button>
      </article>`;
    }).join('')}
  </div>

  <section class="memo-card">
    <div class="card-head" style="margin-bottom:6px">
      <h3 class="card-title">📜 Краткая памятка перед экзаменом</h3>
      <span class="chip ${memo?.unlocked ? 'chip-lime' : 'chip-amber'}">${memo?.unlocked ? 'Открыта!' : 'За 3 дня до экзамена'}</span>
    </div>
    ${memo?.unlocked ? `
      <div class="memo-grid">
        ${(memo.sections || []).map((s) => `
          <div class="memo-sec">
            <b class="small">${esc(s.title)}</b>
            <ul>${(s.items || []).map((it) => `<li>${renderMathHTML(it, { auto: true })}</li>`).join('')}</ul>
          </div>
        `).join('')}
      </div>
    ` : `<p class="small muted">${esc(memo?.reason || 'Без шпор! Краткая памятка формул откроется ровно за 3 дня до даты экзамена из твоего профиля.')}</p>`}
  </section>

  <section class="card">
    <div class="card-head">
      <h3 class="card-title">История пробников</h3>
      <span class="chip">${history.length}</span>
    </div>
    ${history.length ? `
      <div class="table-wrap">
        <table class="tbl">
          <thead>
            <tr>
              <th>Дата</th>
              <th>Трек</th>
              <th>Верных</th>
              <th>Результат</th>
              <th>Слабые темы</th>
            </tr>
          </thead>
          <tbody>
            ${history.map((h) => {
              const isOge = String(h.exam_type || '').toLowerCase() === 'oge';
              const total = Number(h.total ?? 10);
              const correct = Number(h.correct_count ?? 0);
              const pct = total ? Math.round((correct / total) * 100) : 0;
              const scoreText = isOge
                ? `Оценка ${esc(h.grade_oge ?? '—')} (${pct}%)`
                : `${esc(h.scaled_score ?? 0)}/100`;
              const scoreSub = isOge ? '' : `<div class="xs muted">перв.: ${esc(h.primary_score ?? correct)}</div>`;
              const weaks = Array.isArray(h.weak_topics) ? h.weak_topics : [];
              return `
              <tr>
                <td class="small" style="white-space:nowrap">${fmtDateTime(h.finished_at)}</td>
                <td><b>${examTypeLabel(h.exam_type)} · ${esc(subjLabel(h.subject))}</b></td>
                <td><b>${correct} / ${total}</b></td>
                <td><span class="chip ${isOge ? 'chip-amber' : 'chip-blue'}">${scoreText}</span>${scoreSub}</td>
                <td>
                  ${weaks.length ? `<div class="exam-history-chips">${weaks.map((w) => {
                    const wt = typeof w === 'string' ? w : (w.title || w.topic_title || 'Тема');
                    const wid = typeof w === 'object' ? (w.topic_id || w.id) : '';
                    return wid
                      ? `<button type="button" class="chip chip-coral" data-open-topic="${esc(wid)}">${esc(wt)}</button>`
                      : `<span class="chip chip-coral">${esc(wt)}</span>`;
                  }).join('')}</div>` : `<span class="chip chip-teal">Без пробелов</span>`}
                </td>
              </tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
    ` : `
      <div class="empty-state">
        <b>Пока нет завершённых пробников</b>
        <p class="small" style="margin-top:6px">Запусти любой трек выше — результат и слабые темы появятся здесь.</p>
      </div>
    `}
  </section>`;
}

function renderActiveExamView() {
  const exam = state.activeExam;
  const tasks = exam.tasks || [];
  const total = tasks.length || 10;
  const idx = Math.max(0, Math.min(state.examCurrentIdx, Math.max(0, tasks.length - 1)));
  const task = tasks[idx];
  const limit = Number(exam.time_limit_sec) || 1800;
  const remaining = Math.max(0, limit - state.examElapsedSec);
  const timerCls = remaining <= 60 ? 'danger' : remaining <= 300 ? 'warn' : '';
  const answeredCount = tasks.filter((t) => String(state.examAnswers[t.id] || '').trim().length > 0).length;

  return `
  <div class="exam-active-shell">
    <div class="exam-topbar">
      <div class="exam-topbar-left">
        <div class="exam-timer ${timerCls}" id="exam-timer-box">${ICONS.timer}<span id="exam-timer-val">${fmtTimer(remaining)}</span></div>
        <span class="chip chip-blue" id="exam-answered-count">Отвечено ${answeredCount} / ${total}</span>
      </div>
      <button type="button" class="btn btn-danger btn-sm" data-exam-exit ${state.examSubmitting ? 'disabled' : ''}>Выйти без сохранения</button>
    </div>

    <div class="exam-nav-strip" role="navigation" aria-label="Номера заданий">
      ${tasks.map((t, i) => {
        const isAnswered = String(state.examAnswers[t.id] || '').trim().length > 0;
        return `<button type="button" class="exam-q-btn ${i === idx ? 'active' : ''} ${isAnswered ? 'answered' : ''}" data-exam-q="${i}" data-exam-task-id="${esc(t.id)}">${i + 1}</button>`;
      }).join('')}
    </div>

    ${task ? `
    <article class="exam-task-card">
      <div class="test-item-head">
        <div style="display:flex;gap:7px;flex-wrap:wrap;align-items:center">
          <span class="chip chip-blue">Задание ${idx + 1} из ${total}</span>
          ${task.kim_number ? `<span class="chip">КИМ №${esc(task.kim_number)}</span>` : ''}
          ${task.topic_title ? `<span class="chip chip-violet">${esc(task.topic_title)}</span>` : ''}
        </div>
        <span class="stars-diff">${diffStars(task.difficulty)}</span>
      </div>
      <div class="exam-statement">${fmtMd(task.statement_md || '')}</div>
      <div class="exam-answer-row">
        <label for="exam-answer-input">Твой ответ</label>
        <input id="exam-answer-input" type="text" data-exam-answer="${esc(task.id)}" value="${esc(state.examAnswers[task.id] || '')}" placeholder="Введи ответ" autocomplete="off">
      </div>
    </article>
    ` : `<div class="empty-state"><b>Задания не загружены</b></div>`}

    <div class="exam-actions">
      <div class="exam-actions-nav">
        <button type="button" class="btn btn-ghost" data-exam-prev ${idx <= 0 ? 'disabled' : ''}>← Назад</button>
        <button type="button" class="btn btn-soft" data-exam-next ${idx >= tasks.length - 1 ? 'disabled' : ''}>Далее →</button>
      </div>
      <button type="button" class="btn btn-lime btn-lg" data-exam-submit ${state.examSubmitting ? 'disabled' : ''}>${state.examSubmitting ? 'Проверяем…' : 'Завершить и проверить пробник'}</button>
    </div>
  </div>`;
}

function renderExamResultView() {
  const res = state.examResult;
  const inf = isInf(res.subject);
  const isOge = String(res.exam_type || '').toLowerCase() === 'oge';
  const mascotKind = inf ? 'bayt' : 'pifagor';
  const total = Number(res.total ?? (res.items?.length || 10));
  const correct = Number(res.correct_count ?? 0);
  const pct = total ? Math.round((correct / total) * 100) : 0;
  const good = isOge ? Number(res.grade_oge || 0) >= 4 : Number(res.scaled_score || 0) >= 60;
  const weakTopics = Array.isArray(res.weak_topics) ? res.weak_topics : [];
  const items = Array.isArray(res.items) ? res.items : [];

  return `
  <div class="player-shell">
    <div class="player-head">
      <button type="button" class="btn btn-ghost btn-sm" data-exam-back-list>${ICONS.arrowL} К списку пробников</button>
      <button type="button" class="btn btn-primary btn-sm" data-exam-start="${esc(res.exam_type)}:${esc(res.subject)}">Пройти ещё раз</button>
    </div>

    <div class="exam-result-hero">
      <div class="exam-score-badge">
        <div class="exam-score-num">${isOge ? `Оценка ${esc(res.grade_oge ?? '—')}` : `${esc(res.scaled_score ?? 0)}<small style="font-size:.5em;opacity:.75">/100</small>`}</div>
        <div class="exam-score-sub">${isOge ? `${pct}% выполнено` : `Первичный балл: ${esc(res.primary_score ?? correct)}`}</div>
      </div>
      ${mascotSVG(mascotKind, good ? 'happy' : 'strict', 78)}
      <div style="flex:1;min-width:220px">
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">
          <span class="chip chip-dark">${examTypeLabel(res.exam_type)} · ${esc(subjLabel(res.subject))}</span>
          <span class="chip chip-dark">Верных: ${correct} / ${total}</span>
          <span class="chip chip-dark">Время: ${fmtTimer(res.elapsed_sec)}</span>
          ${res.bonus_awarded ? `<span class="chip chip-lime">+${esc(res.bonus_awarded)} бонусов</span>` : ''}
        </div>
        <p style="font-size:.96rem;font-weight:700;color:#F3F5FF;line-height:1.5">${esc(res.mascot_summary || (good ? 'Отличный результат! Продолжай в том же духе.' : 'Хорошая тренировка! Давай разберём слабые темы ниже.'))}</p>
      </div>
    </div>

    <section class="card">
      <div class="card-head">
        <h3 class="card-title">Слабые темы</h3>
        <span class="chip ${weakTopics.length ? 'chip-amber' : 'chip-teal'}">${weakTopics.length ? `${weakTopics.length} для повторения` : 'Всё отлично'}</span>
      </div>
      ${weakTopics.length ? `
        <div class="exam-weak-list">
          ${weakTopics.map((w) => `
            <div class="exam-weak-item">
              <b>${esc(w.title || w.topic_title || 'Тема')}</b>
              ${w.topic_id ? `<button type="button" class="btn btn-primary btn-sm" data-open-topic="${esc(w.topic_id)}">Открыть лекцию</button>` : ''}
            </div>
          `).join('')}
        </div>
      ` : `<p class="muted small">Слабых тем не выявлено — ты справился со всеми разделами!</p>`}
    </section>

    <section class="card">
      <h3 class="card-title" style="margin-bottom:12px">Полный разбор заданий (${items.length})</h3>
      <div class="test-breakdown">
        ${items.map((it, i) => `
          <div class="tb-row ${it.correct ? 'ok' : 'bad'}">
            <div class="test-item-head">
              <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
                <b>${i + 1}. ${it.correct ? '✅ Верно' : '❌ Ошибка'}</b>
                ${it.kim_number ? `<span class="chip">КИМ №${esc(it.kim_number)}</span>` : ''}
                ${it.topic_title ? `<span class="chip chip-violet">${esc(it.topic_title)}</span>` : ''}
              </div>
              <span class="stars-diff">${diffStars(it.difficulty)}</span>
            </div>
            ${it.statement_md ? `<div class="small" style="margin:6px 0;white-space:pre-wrap">${fmtMd(it.statement_md)}</div>` : ''}
            <div class="xs muted" style="margin-top:6px">Твой ответ: <b>${esc(it.user_answer || '—')}</b> · Правильный: <b>${esc(it.expected_answer ?? '—')}</b></div>
            ${it.solution_md ? `<div class="xs" style="margin-top:6px;padding-top:6px;border-top:1px dashed var(--line2);white-space:pre-wrap"><b>Разбор:</b> ${fmtMd(it.solution_md)}</div>` : ''}
          </div>
        `).join('')}
      </div>
    </section>
  </div>`;
}

function renderBankTab() {
  const tasks = state.bankTasks || [];
  return `
  <div class="filter-bar">
    <div class="field">
      <label>Экзамен</label>
      <select id="bank-filter-exam">
        <option value="">Все</option>
        <option value="ege" ${state.bankFilters.exam_type === 'ege' ? 'selected' : ''}>ЕГЭ</option>
        <option value="oge" ${state.bankFilters.exam_type === 'oge' ? 'selected' : ''}>ОГЭ</option>
      </select>
    </div>
    <div class="field">
      <label>Предмет</label>
      <select id="bank-filter-subject">
        <option value="">Все предметы</option>
        <option value="math" ${state.bankFilters.subject === 'math' ? 'selected' : ''}>Математика</option>
        <option value="inf" ${state.bankFilters.subject === 'inf' ? 'selected' : ''}>Информатика</option>
      </select>
    </div>
    <div class="field">
      <label>Тема</label>
      <select id="bank-filter-topic">
        <option value="">Все темы</option>
        ${state.topics.map((t) => `<option value="${esc(t.topic_id || t.id)}" ${String(state.bankFilters.topic_id) === String(t.topic_id || t.id) ? 'selected' : ''}>${esc(t.title)}</option>`).join('')}
      </select>
    </div>
    <div class="field">
      <label>Сложность</label>
      <select id="bank-filter-diff">
        <option value="">Любая</option>
        <option value="1" ${state.bankFilters.difficulty === '1' ? 'selected' : ''}>★ Лёгкая</option>
        <option value="2" ${state.bankFilters.difficulty === '2' ? 'selected' : ''}>★★ Средняя</option>
        <option value="3" ${state.bankFilters.difficulty === '3' ? 'selected' : ''}>★★★ Сложная</option>
      </select>
    </div>
    <button type="button" class="btn btn-primary" data-apply-bank-filter>Найти</button>
  </div>

  ${tasks.length ? tasks.map((task) => {
    const hints = state.bankHints[task.id] || [];
    const attempt = state.bankAttempts[task.id];
    const nextStep = hints.length + 1;
    const tExam = String(task.exam_type || '').toLowerCase();
    return `
    <article class="task-card">
      <div class="test-item-head">
        <div style="display:flex;gap:7px;flex-wrap:wrap;align-items:center">
          <span class="chip ${isInf(task.subject) ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(task.subject))}</span>
          ${tExam ? `<span class="chip ${tExam === 'oge' ? 'chip-amber' : 'chip-teal'}">${examTypeLabel(tExam)}</span>` : ''}
          ${task.kim_number ? `<span class="chip">КИМ №${esc(task.kim_number)}</span>` : ''}
          ${task.source ? `<span class="chip xs">${esc(task.source)}</span>` : ''}
        </div>
        <span class="stars-diff">${diffStars(task.difficulty)}</span>
      </div>
      <p style="font-size:.95rem;margin-bottom:12px;white-space:pre-wrap">${fmtMd(task.statement_md || task.prompt || task.title)}</p>
      <form class="qa-input-row" data-task-attempt="${esc(task.id)}">
        <input name="answer" type="text" required placeholder="Введи ответ">
        <button type="submit" class="btn btn-primary btn-sm">Проверить</button>
        <button type="button" class="btn btn-soft btn-sm" data-task-hint="${esc(task.id)}" data-hint-step="${nextStep}" ${nextStep > 3 ? 'disabled' : ''}>
          ${nextStep <= 3 ? `Подсказка ${nextStep}/3` : 'Все подсказки открыты'}
        </button>
      </form>
      ${hints.map((h, i) => `<div class="hint-box"><b>Подсказка ${i + 1}:</b> ${fmtMd(h)}</div>`).join('')}
      ${attempt ? `<div class="attempt-box ${attempt.ok ? 'ok' : 'bad'}">${fmtMd(attempt.msg)}</div>` : ''}
    </article>`;
  }).join('') : `<div class="empty-state"><b>Задач по выбранным фильтрам нет</b></div>`}`;
}

function renderTutorTab() {
  const kind = isInf(state.tutorSubject) ? 'bayt' : 'pifagor';
  const mascot = MASCOTS[kind];
  const msgs = state.tutorHistory || [];
  const quickPrompts = state.tutorSubject === 'math'
    ? ['Объясни дискриминант проще', 'Как не терять ОДЗ?', 'Дай задачу на квадратное уравнение', 'Дай шпоры по математике']
    : ['Объясни границы range()', 'Когда использовать // и %?', 'Переведи 25 в двоичную', 'Дай шпоры по информатике'];

  return `
  <section class="tutor-shell">
    <div class="tutor-head">
      ${mascotSVG(kind, state.tutorSending ? 'thinking' : 'idle', 48)}
      <div>
        <b style="font-family:var(--fd);font-size:.96rem;display:block">${esc(mascot.name)}</b>
        <span class="xs" style="color:#A3ACD6">${esc(mascot.role)}${state.tutorQuota != null ? ` · осталось ${typeof state.tutorQuota === 'object' ? Math.max(0, (state.tutorQuota.messages_limit ?? 0) - (state.tutorQuota.messages_used ?? 0)) : state.tutorQuota} сообщ.` : ''}</span>
      </div>
      <div class="tutor-switch">
        <button type="button" class="${state.tutorSubject === 'math' ? 'on' : ''}" data-tutor-subj="math">Пифагор</button>
        <button type="button" class="${state.tutorSubject === 'inf' ? 'on' : ''}" data-tutor-subj="inf">Байт</button>
      </div>
    </div>

    <div class="tutor-msgs" id="tutor-msgs">
      ${msgs.length ? msgs.map((m) => {
        const isUser = m.role === 'user';
        const isRefusal = /без шпор|не выдаю|не дам|памятка откроется/i.test(m.content || m.text || '');
        return `
        <div class="chat-msg ${isUser ? 'user' : 'assistant'} ${!isUser && isRefusal ? 'refusal' : ''}">
          ${!isUser ? mascotSVG(kind, isRefusal ? 'strict' : 'idle', 34) : ''}
          <div class="chat-bub">${fmtMd(m.content || m.text || m.reply || '')}${m.created_at ? `<span class="chat-meta">${fmtDateTime(m.created_at)}${m.tier ? ` · ${esc(m.tier)}` : ''}</span>` : ''}</div>
        </div>`;
      }).join('') : `
        <div class="chat-msg assistant">
          ${mascotSVG(kind, 'happy', 36)}
          <div class="chat-bub">Привет! Я ${esc(mascot.name)}. ${esc(mascot.tagline)} Спрашивай что угодно — но без шпор: решаем честно и по шагам!</div>
        </div>
      `}
      ${state.tutorSending ? `
        <div class="chat-msg assistant">
          ${mascotSVG(kind, 'thinking', 34)}
          <div class="chat-bub">Думаю над наводящим вопросом…</div>
        </div>` : ''}
    </div>

    <div class="tutor-quick">
      ${quickPrompts.map((p) => `<button type="button" data-tutor-quick="${esc(p)}">${esc(p)}</button>`).join('')}
    </div>

    <form id="tutor-form" class="tutor-input">
      <textarea name="message" rows="1" required placeholder="Напиши вопрос ${esc(mascot.shortName)}… (Enter — отправить)"></textarea>
      <button type="button" class="btn btn-lime" data-tutor-send ${state.tutorSending ? 'disabled' : ''}>${ICONS.send}</button>
    </form>
  </section>

  <section class="card part2-card" style="margin-top:18px">
    <div class="card-head">
      <h3 class="card-title">📝 Проверка 2-й части по критериям ФИПИ</h3>
      <span class="chip ${isInf(state.tutorSubject) ? 'chip-violet' : 'chip-blue'}">${isInf(state.tutorSubject) ? 'Информатика · 2 балла' : 'Математика · 2–4 балла'}</span>
    </div>
    <p class="small muted" style="margin-bottom:12px">Вставь условие и <b>своё</b> развёрнутое решение (или код) — ИИ-эксперт проверит шаги, ОДЗ/краевые случаи и выставит предварительный балл. Работает без шпор.</p>
    <form id="part2-form" style="display:flex;flex-direction:column;gap:10px">
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        <select name="kim_number" class="select" style="width:auto;min-width:140px">
          ${(isInf(state.tutorSubject)
            ? [['24', 'КИМ №24 (строки)'], ['25', 'КИМ №25 (делители)'], ['26', 'КИМ №26 (жадный)'], ['27', 'КИМ №27 (префиксы)']]
            : [['13', 'КИМ №13 (уравнения)'], ['15', 'КИМ №15 (неравенства)'], ['16', 'КИМ №16 (финансовая)'], ['18', 'КИМ №18 (параметр)']]
          ).map(([val, lbl]) => `<option value="${val}" ${state.part2Kim === val ? 'selected' : ''}>${lbl}</option>`).join('')}
        </select>
        <select name="max_points" class="select" style="width:auto;min-width:120px">
          <option value="2">Макс. 2 балла</option>
          <option value="3">Макс. 3 балла</option>
          <option value="4">Макс. 4 балла</option>
        </select>
      </div>
      <textarea name="statement" class="py-editor" style="min-height:64px;background:var(--bg);color:var(--ink);border-color:var(--line);font-family:var(--fb)" placeholder="Условие задачи (необязательно, но помогает точнее проверить)…"></textarea>
      <textarea name="solution" class="py-editor" style="min-height:110px;background:var(--bg);color:var(--ink);border-color:var(--line);font-family:var(--fm)" placeholder="Твоё решение по шагам, ОДЗ и строка «Ответ: …» (или приложи фото ниже)"></textarea>
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
        <label class="btn btn-soft btn-sm" style="cursor:pointer">
          📷 Фото тетради
          <input type="file" id="part2-photo-input" accept="image/jpeg,image/png,image/webp" hidden>
        </label>
        ${state.part2PhotoB64 ? `
          <div class="photo-preview">
            <img src="${esc(state.part2PhotoB64)}" alt="Фото решения">
            <span class="xs muted">${esc(state.part2PhotoName || 'photo.jpg')}</span>
            <button type="button" class="btn btn-ghost btn-sm" data-clear-part2-photo>✕</button>
          </div>
        ` : `<span class="xs muted">JPG/PNG/WEBP до 5 МБ (распознавание OCR)</span>`}
      </div>
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
        <button type="submit" class="btn btn-primary btn-sm" ${state.part2Loading ? 'disabled' : ''}>${state.part2Loading ? 'Проверяю по критериям…' : 'Проверить по ФИПИ'}</button>
        <span class="xs muted">Перед отправкой ФИО/email/телефоны обезличиваются (152-ФЗ).</span>
      </div>
    </form>
    ${state.part2Result ? `
      <div class="attempt-box ${state.part2Result.blocked_cheatsheet ? 'bad' : state.part2Result.score >= state.part2Result.max_points ? 'ok' : ''}" style="margin-top:12px">
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:6px">
          <span class="chip ${state.part2Result.score >= state.part2Result.max_points ? 'chip-teal' : state.part2Result.score > 0 ? 'chip-amber' : 'chip-coral'}">Балл: ${state.part2Result.score} / ${state.part2Result.max_points}</span>
          <b>${esc(state.part2Result.verdict || '')}</b>
          ${state.part2Result.free_demo ? '<span class="chip chip-blue">Демо-проверка</span>' : ''}
        </div>
        <div class="small" style="white-space:pre-line">${fmtMd(state.part2Result.criteria_md || '')}</div>
      </div>
    ` : ''}
  </section>`;
}

function renderProgressTab() {
  const d = state.dashboard || {};
  const st = d.stats || {};
  const math = Number(st.predicted_scores?.math ?? 0);
  const inf = Number(st.predicted_scores?.inf ?? 0);
  const accuracy = Number(st.accuracy_pct ?? 0);
  const solved = Number(st.solved_total ?? 0);
  const topics = d.topics_progress || [];
  const reviews = d.spaced_reviews || [];

  const barChart = `
  <svg viewBox="0 0 360 150" style="width:100%;max-width:460px;display:block">
    <line x1="30" y1="125" x2="345" y2="125" stroke="#D6DCF0" stroke-width="2"/>
    <rect x="70" y="${125 - math * 1.05}" width="72" height="${Math.max(4, math * 1.05)}" rx="10" fill="#315CFF"/>
    <text x="106" y="${118 - math * 1.05}" text-anchor="middle" font-size="13" font-weight="800" fill="#0B1230">${math}</text>
    <text x="106" y="143" text-anchor="middle" font-size="12" font-weight="700" fill="#5B6284">Математика</text>

    <rect x="195" y="${125 - inf * 1.05}" width="72" height="${Math.max(4, inf * 1.05)}" rx="10" fill="#7054F6"/>
    <text x="231" y="${118 - inf * 1.05}" text-anchor="middle" font-size="13" font-weight="800" fill="#0B1230">${inf}</text>
    <text x="231" y="143" text-anchor="middle" font-size="12" font-weight="700" fill="#5B6284">Информатика</text>
  </svg>`;

  return `
  <div class="kpi-grid">
    <div class="kpi"><span class="kpi-label">Прогноз · Математика</span><span class="kpi-val blue">${math}</span><span class="kpi-sub">из 100 баллов</span></div>
    <div class="kpi"><span class="kpi-label">Прогноз · Информатика</span><span class="kpi-val violet">${inf}</span><span class="kpi-sub">из 100 баллов</span></div>
    <div class="kpi"><span class="kpi-label">Точность</span><span class="kpi-val teal">${Math.round(accuracy)}%</span><span class="kpi-sub">верных попыток</span></div>
    <div class="kpi"><span class="kpi-label">Решено задач</span><span class="kpi-val">${solved}</span><span class="kpi-sub">в банке и контрольных</span></div>
  </div>
  <div class="grid-2">
    <section class="card">
      <h3 class="card-title" style="margin-bottom:12px">Прогноз баллов по предметам</h3>
      ${barChart}
    </section>
    <section class="card">
      <h3 class="card-title" style="margin-bottom:12px">Интервальные повторения</h3>
      ${reviews.length ? reviews.map((r) => `
        <div class="plan-item" style="margin-bottom:8px">
          <div class="plan-body">
            <b>${esc(r.topic_title || r.title)}</b>
            <span>${esc(subjLabel(r.subject))} · след. дата: ${fmtDate(r.next_review_at || r.due_at)}</span>
          </div>
          <button type="button" class="btn btn-soft btn-sm" data-start-test="${esc(r.topic_id || r.id)}">Повторить</button>
        </div>
      `).join('') : `<p class="muted small">Пока нет тем в очереди повторений.</p>`}
    </section>
  </div>
  <section class="card">
    <h3 class="card-title" style="margin-bottom:14px">Карта тем</h3>
    ${topics.length ? topics.map((t) => {
      const pct = Math.min(100, Math.max(0, Number(t.progress_pct ?? t.progress ?? 0)));
      return `
      <div class="prog-row">
        <div class="prog-top"><span>${esc(t.title || t.name)} · <small class="muted">${esc(subjLabel(t.subject))}</small></span><span>${Math.round(pct)}%</span></div>
        <div class="prog-bar ${isInf(t.subject) ? 'inf' : ''}"><i style="width:${pct}%"></i></div>
      </div>`;
    }).join('') : `<p class="muted small">Нет данных по темам.</p>`}
  </section>`;
}

function renderAchievementsTab() {
  const achList = Array.isArray(state.achievements) ? state.achievements : [];
  const bonHistory = state.bonuses?.bonus_ledger || [];
  const balance = getBonusBalance();
  const ref = state.referrals || {};
  const refCode = ref.code || state.user?.referral_code || 'BEZSHPOR';
  const refLink = `${window.location.origin}/app/?ref=${encodeURIComponent(refCode)}`;

  return `
  <div class="grid-even">
    <section class="card-dark">
      <span class="chip chip-lime">Бонусный счёт</span>
      <div style="font-family:var(--fd);font-size:2.2rem;color:var(--lime);margin:10px 0">${balance} баллов</div>
      <p class="small" style="color:#A3ACD6">1 балл = 1 ₽ скидки. Можно списать до <b>20%</b> от чека подписки. Оплата по СБП даёт ещё <b>+30 бонусов</b>.</p>
      <button type="button" class="btn btn-lime btn-sm" style="margin-top:14px" data-tab="billing">Использовать при оплате →</button>
    </section>

    <section class="card-dark" style="background:linear-gradient(155deg,#25195E,#121B3F)">
      <span class="chip chip-violet">🎁 Подари +150 бонусов другу</span>
      <h3 style="font-family:var(--fd);font-size:1.05rem;margin:10px 0">Зови друзей — +150 бонусов обоим</h3>
      <div class="ref-box">
        <code style="color:var(--lime);font-size:.95rem;font-weight:700">${esc(refCode)}</code>
        <button type="button" class="btn btn-dark-ghost btn-sm" data-copy="${esc(refCode)}">${ICONS.copy} Код</button>
        <button type="button" class="btn btn-lime btn-sm" data-copy="${esc(`Готовлюсь к ЕГЭ/ОГЭ в «без Шпор» — живые лекции с котом и бобром без шпаргалок! По моему коду ${refCode} обоим +150 бонусов: ${refLink}`)}">📋 Приглашение</button>
      </div>
      <div style="display:flex;gap:14px;flex-wrap:wrap;margin-top:12px" class="small">
        <span>Приглашено: <b>${ref.invited_count ?? 0}</b></span>
        <span>Начислено: <b>${ref.earned_points ?? 0} баллов</b></span>
      </div>
    </section>
  </div>

  <section class="card" style="margin-bottom:16px">
    <h3 class="card-title" style="margin-bottom:14px">Достижения</h3>
    ${achList.length ? `
      <div class="badge-grid">
        ${achList.map((a) => {
          const on = Boolean(a.unlocked ?? a.earned ?? a.achieved ?? a.on);
          const pc = Number(a.progress_current ?? (on ? 1 : 0));
          const pt = Number(a.progress_target ?? 1);
          const pp = Math.min(100, Math.max(0, Number(a.progress_pct ?? (on ? 100 : 0))));
          return `
          <div class="ach-card ${on ? 'on' : 'off'}">
            <div class="ach-ic">${achIcon(a.icon, on)}</div>
            <b style="font-size:.86rem">${esc(a.title || a.name)}</b>
            <span class="xs muted">${esc(a.description || '')}</span>
            <div class="ach-prog"><i style="width:${pp}%"></i></div>
            <span class="xs muted">${pc} / ${pt} (${pp}%)</span>
            <span class="chip ${on ? 'chip-lime' : ''}">${on ? 'Открыто' : 'В процессе'}</span>
          </div>`;
        }).join('')}
      </div>
    ` : `<p class="muted small">Бейджи появятся по мере прохождения лекций и контрольных.</p>`}
  </section>

  <section class="card">
    <h3 class="card-title" style="margin-bottom:12px">История начислений и списаний</h3>
    ${bonHistory.length ? `
      <div class="table-wrap">
        <table class="tbl">
          <thead><tr><th>Дата</th><th>Операция</th><th>Баллы</th></tr></thead>
          <tbody>
            ${bonHistory.map((h) => `
              <tr>
                <td>${fmtDateTime(h.created_at)}</td>
                <td>${esc(h.reason || h.description || h.type)}</td>
                <td><b style="color:${Number(h.amount) >= 0 ? '#0B8A66' : '#C92A2A'}">${Number(h.amount) >= 0 ? '+' : ''}${h.amount}</b></td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    ` : `<p class="muted small">История бонусов пока пуста.</p>`}
  </section>`;
}

function calcBillingPrice() {
  const plan = BILLING_PLANS.find((p) => p.id === state.billingPlanId) || BILLING_PLANS[2];
  const subtotal = plan.basePrice;
  const maxBonus20 = Math.floor(subtotal * 0.2);
  const availBonus = getBonusBalance();
  const maxUsable = Math.min(maxBonus20, availBonus);
  const bonusUsed = Math.max(0, Math.min(state.billingBonusUse, maxUsable));
  const total = Math.max(1, subtotal - bonusUsed);
  return { plan, subtotal, maxBonus20, maxUsable, bonusUsed, total };
}

function renderBillingTab() {
  const calc = calcBillingPrice();
  const balance = getBonusBalance();
  const orders = state.orders || [];

  return `
  ${state.activeSub ? `
    <div class="notice notice-ok">
      <span>Активная подписка: <b>${esc(state.activeSub.tariff_code)}</b> до ${fmtDate(state.activeSub.expires_at)} · автопродление: <b>${state.activeSub.auto_renew ? 'вкл' : 'выкл'}</b></span>
    </div>
  ` : ''}
  ${state.billingTargetChildId ? `
    <div class="notice notice-info">
      <span>Оформление подписки <b>за ребёнка</b> (ID: ${esc(state.billingTargetChildId)}).</span>
      <button type="button" class="btn btn-ghost btn-sm" style="margin-left:auto" data-clear-child-pay>Сбросить</button>
    </div>
  ` : ''}

  <div class="plan-grid">
    ${BILLING_PLANS.map((p) => `
      <div class="plan-card ${p.pro ? 'pro' : ''} ${state.billingPlanId === p.id ? 'selected' : ''}" data-bill-plan="${p.id}">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
          <span class="chip ${p.pro ? 'chip-lime' : p.oneTime ? 'chip-amber' : 'chip-blue'}">${p.oneTime ? 'Разово' : 'Подписка'}</span>
          ${state.billingPlanId === p.id ? `<span class="chip chip-teal">Выбрано</span>` : ''}
        </div>
        <h3 style="font-family:var(--fd);font-size:1rem">${esc(p.title)}</h3>
        <span class="xs" style="opacity:.75">${esc(p.subtitle)}</span>
        <div class="plan-price">${fmtMoney(p.basePrice)}</div>
        <ul style="list-style:none;display:flex;flex-direction:column;gap:6px;font-size:.82rem;margin-top:4px">
          ${p.features.map((f) => `<li>✓ ${esc(f)}</li>`).join('')}
        </ul>
      </div>
    `).join('')}
  </div>

  <section class="card" style="margin-bottom:16px">
    <h3 class="card-title" style="margin-bottom:12px">Оформление заказа</h3>
    <div class="pay-toggle" style="margin-bottom:16px">
      <button type="button" class="pay-opt ${state.billingMethod === 'sbp' ? 'on' : ''}" data-pay-method="sbp">
        <span>СБП (мгновенно)</span>
        <span class="chip chip-lime">+30 бонусов</span>
      </button>
      <button type="button" class="pay-opt ${state.billingMethod === 'card' ? 'on' : ''}" data-pay-method="card">
        <span>Банковская карта</span>
        <span class="chip">54-ФЗ чек</span>
      </button>
    </div>

    <div class="slider-row" style="margin-bottom:16px">
      <label>
        <span>Списать бонусные баллы (баланс: ${balance}, лимит 20% = ${calc.maxBonus20} ₽)</span>
        <span class="mono">−${calc.bonusUsed} ₽</span>
      </label>
      <div style="display:flex;gap:10px;align-items:center">
        <input type="range" id="billing-bonus-range" min="0" max="${calc.maxUsable}" value="${calc.bonusUsed}" ${calc.maxUsable === 0 ? 'disabled' : ''}>
        <input type="number" id="billing-bonus-input" min="0" max="${calc.maxUsable}" value="${calc.bonusUsed}" ${calc.maxUsable === 0 ? 'disabled' : ''} style="width:92px;background:var(--bg);border:1.5px solid var(--line2);border-radius:10px;padding:7px 10px">
      </div>
    </div>

    <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;padding-top:12px;border-top:1px solid var(--line)">
      <div>
        <div class="xs muted">Итого к оплате (${esc(calc.plan.title)})</div>
        <div style="font-family:var(--fd);font-size:1.55rem;font-weight:800;color:var(--ink)">${fmtMoney(calc.total)}</div>
      </div>
      <button type="button" class="btn btn-primary btn-lg" data-create-order>Создать заказ</button>
    </div>
  </section>

  <section class="card">
    <div class="card-head">
      <h3 class="card-title">История заказов</h3>
    </div>
    ${orders.length ? `
      <div class="table-wrap">
        <table class="tbl">
          <thead><tr><th>№</th><th>Тариф</th><th>Сумма</th><th>Метод</th><th>Статус</th><th>Действие</th></tr></thead>
          <tbody>
            ${orders.map((o) => {
              const paid = o.status === 'paid';
              return `
              <tr>
                <td class="mono xs">${esc(o.order_number || `#${o.id}`)}</td>
                <td><b>${esc(o.tariff_title || o.tariff_code)}</b></td>
                <td><b>${fmtMoney(o.final_price_rub ?? o.base_price_rub)}</b>${o.bonus_used ? `<div class="xs muted">−${o.bonus_used} бонус.</div>` : ''}</td>
                <td>${esc(String(o.payment_method || 'sbp').toUpperCase())}</td>
                <td><span class="chip ${paid ? 'chip-teal' : 'chip-amber'}">${paid ? 'Оплачен' : 'Ожидает оплаты'}</span></td>
                <td>
                  ${!paid ? `<button type="button" class="btn btn-lime btn-sm" data-confirm-order="${esc(o.id)}">Подтвердить тест-оплату</button>` : ''}
                  ${paid && o.auto_renew ? `<button type="button" class="btn btn-danger btn-sm" data-cancel-order-renew="${esc(o.id)}">Отменить автопродление</button>` : ''}
                  ${paid && !o.auto_renew ? `<span class="xs muted">Автопродление выкл.</span>` : ''}
                </td>
              </tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
    ` : `<p class="muted small">Заказов пока нет.</p>`}
  </section>`;
}

function renderProfileTab() {
  const u = state.user || {};
  const subj = Array.isArray(u.subjects) ? u.subjects : String(u.subjects || 'math,inf').split(',');
  const inviteCode = u.parent_invite_code || u.invite_code || state.dashboard?.parent_invite_code || '';

  return `
  <div class="grid-2">
    <section class="card">
      <h3 class="card-title" style="margin-bottom:14px">Личные данные</h3>
      <form id="profile-form">
        <div class="field">
          <label>Имя</label>
          <input name="name" type="text" required value="${esc(u.name || '')}">
        </div>
        <div class="field-row">
          <div class="field">
            <label>Класс</label>
            <select name="grade">
              ${[8, 9, 10, 11].map((g) => `<option value="${g}" ${Number(u.grade) === g ? 'selected' : ''}>${g} класс</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>Экзамен</label>
            <select name="exam_type">
              <option value="ege" ${String(u.exam_type || 'ege').toLowerCase() === 'ege' ? 'selected' : ''}>ЕГЭ</option>
              <option value="oge" ${String(u.exam_type || '').toLowerCase() === 'oge' ? 'selected' : ''}>ОГЭ</option>
            </select>
          </div>
        </div>
        <div class="field">
          <label>Цель баллов</label>
          <input name="target_score" type="number" min="40" max="100" value="${esc(u.target_score ?? 82)}">
        </div>
        <div class="field">
          <label>Предметы</label>
          <div class="pill-checks">
            <label class="pill-check"><input type="checkbox" name="subj_math" ${subj.includes('math') ? 'checked' : ''}> Математика</label>
            <label class="pill-check"><input type="checkbox" name="subj_inf" ${subj.includes('inf') ? 'checked' : ''}> Информатика</label>
          </div>
        </div>
        <button type="submit" class="btn btn-primary">Сохранить изменения</button>
      </form>
    </section>

    <section class="card">
      <h3 class="card-title" style="margin-bottom:10px">Привязка родителя</h3>
      <p class="small muted" style="margin-bottom:14px">Передай этот код родителю, чтобы он видел твой прогресс, прогноз баллов и еженедельные отчёты. Переписка с ИИ-репетитором остаётся приватной.</p>
      ${inviteCode ? `
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;background:var(--bg);border:1.5px dashed var(--blue);border-radius:13px;padding:12px 14px">
          <code style="font-size:1.1rem;font-weight:800;color:var(--blue)">${esc(inviteCode)}</code>
          <button type="button" class="btn btn-soft btn-sm" data-copy="${esc(inviteCode)}">${ICONS.copy} Скопировать</button>
        </div>
      ` : `<p class="small muted">Код приглашения генерируется сервером в профиле ученика.</p>`}
    </section>

    <section class="card" style="grid-column:1/-1">
      <h3 class="card-title" style="margin-bottom:8px">💬 Оставить отзыв бета-теста</h3>
      <p class="small muted" style="margin-bottom:10px">Что вызвало «вау», а что стоит улучшить? Отзыв сразу попадёт в админку команды.</p>
      <form id="beta-feedback-form" style="display:flex;flex-direction:column;gap:10px">
        <div style="display:flex;gap:10px;flex-wrap:wrap">
          <select name="rating" class="select" style="width:auto;min-width:130px">
            <option value="5">⭐⭐⭐⭐⭐ 5 — вау!</option>
            <option value="4">⭐⭐⭐⭐ 4 — хорошо</option>
            <option value="3">⭐⭐⭐ 3 — нормально</option>
            <option value="2">⭐⭐ 2 — есть проблемы</option>
            <option value="1">⭐ 1 — неудобно</option>
          </select>
          <select name="area" class="select" style="width:auto;min-width:160px">
            <option value="lectures">Лекции и голос</option>
            <option value="tutor">ИИ-репетитор / фото ч.2</option>
            <option value="exams">Пробники и спринт</option>
            <option value="parent">Кабинет родителя</option>
            <option value="mobile">Мобильная версия</option>
          </select>
        </div>
        <textarea name="message" rows="2" required minlength="3" placeholder="Коротко напиши свои впечатления или идею…"></textarea>
        <button type="submit" class="btn btn-primary btn-sm" style="align-self:flex-start">Отправить отзыв</button>
      </form>
    </section>
  </div>`;
}

// =========================================================================
// Tab Views: Parent
// =========================================================================
function renderParentTab() {
  const children = state.children || [];
  return `
  <section class="card" style="margin-bottom:16px">
    <h3 class="card-title" style="margin-bottom:10px">Привязать ребёнка по коду</h3>
    <form id="parent-link-form" class="qa-input-row">
      <input name="code" type="text" required placeholder="Введи код приглашения из профиля ученика">
      <button type="submit" class="btn btn-primary">Привязать</button>
    </form>
  </section>

  <div class="notice notice-info">
    <span>🔒 <b>Приватность:</b> переписка ребёнка с ИИ-репетитором приватна — родитель видит только прогресс, регулярность, прогноз баллов и слабые темы.</span>
  </div>

  <div class="grid-even">
    ${children.length ? children.map((c) => {
      const weak = c.weak_topics || [];
      const wr = c.weekly_report && typeof c.weekly_report === 'object' ? c.weekly_report : null;
      const wrText = typeof c.weekly_report === 'string' ? c.weekly_report : (wr?.summary_text || '');
      const sub = c.subscription;
      const subLabel = sub ? (sub.tariff_code === 'pro_both' || (Array.isArray(sub.subjects) && sub.subjects.length >= 2) ? 'PRO · 2 предмета' : 'PRO · 1 предмет') : 'Бесплатный тариф';
      const tpList = Array.isArray(c.topics_progress) ? c.topics_progress : [];
      const doneTopics = tpList.filter((t) => t.progress_pct > 0 || t.attempts_total > 0 || t.lecture_completed);
      return `
      <article class="card">
        <div class="card-head">
          <div>
            <h3 class="card-title">${esc(c.name || 'Ученик')}</h3>
            <span class="xs muted">${c.grade ? `${c.grade} класс · ` : ''}${String(c.exam_type || 'ЕГЭ').toUpperCase()}</span>
          </div>
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;justify-content:flex-end">
            <span class="chip ${sub ? 'chip-teal' : ''}">${esc(subLabel)}</span>
            <span class="chip chip-coral">🔥 ${c.stats?.streak_days ?? 0} дн.</span>
          </div>
        </div>
        <div class="kpi-grid" style="grid-template-columns:1fr 1fr;margin-bottom:12px">
          <div class="kpi" style="box-shadow:none;background:var(--bg)">
            <span class="kpi-label">Математика</span>
            <span class="kpi-val blue">${c.stats?.predicted_scores?.math ?? 0}</span>
          </div>
          <div class="kpi" style="box-shadow:none;background:var(--bg)">
            <span class="kpi-label">Информатика</span>
            <span class="kpi-val violet">${c.stats?.predicted_scores?.inf ?? 0}</span>
          </div>
        </div>
        ${weak.length ? `
          <div style="margin-bottom:12px">
            <div class="xs muted" style="font-weight:800;margin-bottom:6px">Слабые темы:</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
              ${weak.map((w) => `<span class="chip chip-amber">${esc(typeof w === 'string' ? w : w.title)}</span>`).join('')}
            </div>
          </div>
        ` : ''}
        ${c.weekly_report ? `
          <div class="notice notice-ok" style="margin-bottom:12px;display:flex;flex-direction:column;gap:8px">
            <span class="small"><b>Еженедельный отчёт на сайте:</b> ${esc(wrText)}</span>
            ${wr ? `
              <div class="kpi-grid parent-wr-kpis" style="grid-template-columns:repeat(4,1fr);gap:6px;margin:2px 0">
                <div class="kpi" style="box-shadow:none;background:var(--sur);padding:6px 8px">
                  <span class="xs muted">Попыток</span>
                  <b class="small">${wr.attempts ?? 0}</b>
                </div>
                <div class="kpi" style="box-shadow:none;background:var(--sur);padding:6px 8px">
                  <span class="xs muted">Верных</span>
                  <b class="small">${wr.correct ?? 0}</b>
                </div>
                <div class="kpi" style="box-shadow:none;background:var(--sur);padding:6px 8px">
                  <span class="xs muted">Точность</span>
                  <b class="small">${wr.accuracy_pct ?? 0}%</b>
                </div>
                <div class="kpi" style="box-shadow:none;background:var(--sur);padding:6px 8px">
                  <span class="xs muted">Контрольн.</span>
                  <b class="small">${wr.tests_taken ?? 0}</b>
                </div>
              </div>
            ` : ''}
            <button type="button" class="btn btn-soft btn-sm" style="align-self:flex-start" data-copy-parent-report="${esc(c.id)}">📋 Скопировать сводку</button>
          </div>
        ` : ''}
        ${doneTopics.length ? `
          <details style="margin-bottom:12px;background:var(--bg);border-radius:12px;padding:10px 12px">
            <summary class="small" style="cursor:pointer;font-weight:700">Прогресс по темам (${doneTopics.length} из ${tpList.length})</summary>
            <div style="display:flex;flex-direction:column;gap:6px;margin-top:10px;max-height:220px;overflow:auto">
              ${doneTopics.map((t) => `
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:0.84rem">
                  <span>${t.test_passed ? '✅' : t.lecture_completed ? '📘' : '🔄'} ${esc(t.title || t.topic_id)}</span>
                  <span class="xs muted" style="white-space:nowrap">${t.progress_pct ?? 0}% · ${t.accuracy_pct ?? 0}% точн.</span>
                </div>
              `).join('')}
            </div>
          </details>
        ` : ''}
        ${c.pace_status ? `
          <div class="pace-pill ${esc(c.pace_status.code)}">
            <div>
              <b class="small">${c.pace_status.code === 'great' ? '🚀' : c.pace_status.code === 'on_track' ? '🟢' : '🟡'} ${esc(c.pace_status.label)}</b>
              <div class="xs">${esc(c.pace_status.hint)}</div>
            </div>
          </div>
        ` : ''}
        ${Array.isArray(c.activity_heatmap) && c.activity_heatmap.length ? `
          <div class="heatmap-wrap">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <b class="xs">Регулярность за 28 дней</b>
              <span class="xs muted">светлее → темнее = больше задач</span>
            </div>
            <div class="heatmap-grid">
              ${c.activity_heatmap.map((cell) => `<div class="hm-cell lvl-${cell.level}" title="${esc(cell.label)}: ${cell.count} активн."></div>`).join('')}
            </div>
          </div>
        ` : ''}
        ${Array.isArray(c.recent_milestones) && c.recent_milestones.length ? `
          <div style="margin-bottom:12px">
            <b class="xs muted">События последних недель:</b>
            <div class="milestone-list">
              ${c.recent_milestones.map((m) => `<div class="milestone-row"><span>${m.kind === 'mock_exam' ? '⏱️' : '✅'} ${esc(m.title)}</span><span class="xs muted">${fmtDate(m.date)}</span></div>`).join('')}
            </div>
          </div>
        ` : ''}
        ${Array.isArray(c.weekly_dynamics) && c.weekly_dynamics.length ? renderParentDynamicsSVG(c.weekly_dynamics) : ''}
        <div class="parent-exam-list">
          <b class="small" style="display:block;margin-bottom:6px">История пробников</b>
          ${Array.isArray(c.mock_exams) && c.mock_exams.length ? c.mock_exams.slice(0, 6).map((ex) => `
            <div class="parent-exam-row">
              <div>
                <b class="xs">${esc(String(ex.exam_type || 'ege').toUpperCase())} · ${esc(subjLabel(ex.subject))}</b>
                <div class="xs muted">${fmtDate(ex.finished_at)} · верных ${ex.correct_count ?? 0}/${ex.total ?? 10}</div>
              </div>
              <span class="chip ${isInf(ex.subject) ? 'chip-violet' : 'chip-blue'}">${ex.exam_type === 'oge' ? `Оценка ${ex.grade_oge ?? '—'}` : `${ex.scaled_score ?? 0}/100`}</span>
            </div>
          `).join('') : `<p class="xs muted">Пробники пока не сдавались.</p>`}
        </div>
        <button type="button" class="btn btn-lime btn-block" data-pay-for-child="${esc(c.id)}">Оплатить подписку за ребёнка</button>
      </article>`;
    }).join('') : `<div class="empty-state" style="grid-column:1/-1"><b>Дети пока не привязаны</b><p class="small">Введите код приглашения ученика в форме выше.</p></div>`}
  </div>`;
}

// =========================================================================
// Tab Views: Admin / Methodist
// =========================================================================
function renderAdminTab() {
  const ov = state.adminOverview || {};
  const tasks = state.adminTasks || [];
  const leads = state.adminLeads || [];

  return `
  <div class="kpi-grid">
    <div class="kpi"><span class="kpi-label">Пользователей</span><span class="kpi-val blue">${ov.users_total ?? 0}</span></div>
    <div class="kpi"><span class="kpi-label">Задач в банке</span><span class="kpi-val violet">${ov.tasks_total ?? tasks.length}</span></div>
    <div class="kpi"><span class="kpi-label">Оплаченных заказов</span><span class="kpi-val teal">${ov.orders_paid ?? 0}</span></div>
    <div class="kpi"><span class="kpi-label">Заявок с лендинга</span><span class="kpi-val">${ov.leads_total ?? leads.length}</span></div>
  </div>
  ${state.adminFunnel ? `
    <section class="card" style="margin-bottom:16px">
      <h3 class="card-title" style="margin-bottom:10px">📊 Воронка и активность (Этап 7)</h3>
      <div class="kpi-grid" style="margin-bottom:0">
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Визитов лендинга</span><b class="kpi-val">${state.adminFunnel.landing_views ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Диагностик</span><b class="kpi-val blue">${state.adminFunnel.diagnostic_complete ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Лекций / тестов</span><b class="kpi-val violet">${state.adminFunnel.lectures_completed ?? 0} / ${state.adminFunnel.tests_passed ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Пробников / отзывов</span><b class="kpi-val teal">${state.adminFunnel.mock_exams_finished ?? 0} / ${state.adminFunnel.feedback_total ?? 0}</b></div>
      </div>
    </section>
  ` : ''}

  <div class="grid-2">
    <section class="card">
      <div class="card-head">
        <h3 class="card-title">Генератор задач</h3>
        <span class="chip chip-lime">Safe-by-Design</span>
      </div>
      <p class="small muted" style="margin-bottom:12px">Создаёт новые параметрические задачи для математики и информатики и добавляет их в банк на проверку методиста.</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <button type="button" class="btn btn-primary" data-admin-generate="math">${ICONS.sparkles} Сгенерировать задачи (математика)</button>
        <button type="button" class="btn btn-violet" data-admin-generate="inf">${ICONS.sparkles} Сгенерировать задачи (информатика)</button>
      </div>
    </section>

    <section class="card">
      <h3 class="card-title" style="margin-bottom:12px">Добавить задачу вручную</h3>
      <form id="admin-task-form">
        <div class="field-row-3">
          <div class="field"><label>Тема</label><select name="topic_id">${state.topics.map((tp) => `<option value="${esc(tp.topic_id || tp.id)}">${esc(tp.title)}</option>`).join('')}</select></div>
          <div class="field"><label>Сложность</label><select name="difficulty"><option value="1">★ 1</option><option value="2">★★ 2</option><option value="3">★★★ 3</option></select></div>
          <div class="field"><label>Источник</label><select name="source"><option value="methodist">methodist</option><option value="generator">generator</option><option value="ai_draft">ai_draft</option></select></div>
        </div>
        <div class="field"><label>Условие</label><textarea name="statement_md" rows="2" required placeholder="Текст задания"></textarea></div>
        <div class="field-row">
          <div class="field"><label>Ответ</label><input name="answer" type="text" required placeholder="42"></div>
          <div class="field"><label>Подсказка</label><input name="hint" type="text" placeholder="Первый шаг решения"></div>
        </div>
        <div class="field"><label>Решение</label><input name="solution_md" type="text" required placeholder="Краткий разбор решения"></div>
        <button type="submit" class="btn btn-teal btn-sm">Сохранить задачу</button>
      </form>
    </section>
  </div>

  <section class="card" style="margin-bottom:16px">
    <h3 class="card-title" style="margin-bottom:12px">Банк задач (${tasks.length})</h3>
    <div class="table-wrap">
      <table class="tbl">
        <thead><tr><th>ID</th><th>Предмет</th><th>Условие</th><th>Сложность</th><th>Источник</th><th>Активна</th></tr></thead>
        <tbody>
          ${tasks.slice(0, 60).map((t) => `
            <tr>
              <td class="mono xs">#${esc(t.id)}</td>
              <td><span class="chip ${isInf(t.subject) ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(t.subject))}</span></td>
              <td style="max-width:300px">${esc(String(t.statement_md || t.prompt || '').slice(0, 120))}</td>
              <td class="stars-diff">${diffStars(t.difficulty)}</td>
              <td>
                <select data-admin-task-source="${esc(t.id)}" style="background:var(--bg);border:1px solid var(--line2);border-radius:8px;padding:5px 8px;font-size:.78rem">
                  ${['methodist', 'generator', 'author', 'ai_draft'].map((src) => `<option value="${src}" ${t.source === src ? 'selected' : ''}>${src}</option>`).join('')}
                </select>
              </td>
              <td>
                <label style="display:inline-flex;align-items:center;gap:6px;cursor:pointer">
                  <input type="checkbox" data-admin-task-active="${esc(t.id)}" ${t.is_active !== false ? 'checked' : ''}>
                  <span class="xs">${t.is_active !== false ? 'Да' : 'Скрыта'}</span>
                </label>
              </td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <h3 class="card-title" style="margin-bottom:12px">Заявки и обращения с лендинга (${leads.length})</h3>
    ${leads.length ? `
      <div class="table-wrap">
        <table class="tbl">
          <thead><tr><th>Дата</th><th>Контакт</th><th>Тема / Источник</th><th>Сообщение</th></tr></thead>
          <tbody>
            ${leads.map((l) => `
              <tr>
                <td class="xs">${fmtDateTime(l.created_at)}</td>
                <td><b>${esc(l.email || l.contact || '—')}</b>${l.name ? `<div class="xs muted">${esc(l.name)}</div>` : ''}</td>
                <td><span class="chip">${esc(l.topic || l.source || 'landing')}</span></td>
                <td>${esc(l.message || l.comment || '')}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    ` : `<p class="muted small">Обращений пока нет.</p>`}
  </section>`;
}

// =========================================================================
// Main Render
// =========================================================================
function render() {
  const root = document.getElementById('app');
  if (!root) return;
  if (!state.token || !state.user) {
    root.innerHTML = renderAuthView();
  } else {
    let view = '';
    switch (state.tab) {
      case 'today': view = renderTodayTab(); break;
      case 'lectures': view = renderLecturesTab(); break;
      case 'bank': view = renderBankTab(); break;
      case 'exams': view = renderExamsTab(); break;
      case 'tutor': view = renderTutorTab(); break;
      case 'progress': view = renderProgressTab(); break;
      case 'achievements': view = renderAchievementsTab(); break;
      case 'billing': view = renderBillingTab(); break;
      case 'profile': view = renderProfileTab(); break;
      case 'parent': view = renderParentTab(); break;
      case 'admin': view = renderAdminTab(); break;
      default: view = renderTodayTab();
    }
    root.innerHTML = renderShell(view);
    if (state.tab === 'tutor') {
      const box = document.getElementById('tutor-msgs');
      if (box) box.scrollTop = box.scrollHeight;
    }
  }
  renderAssistantPanel();
}

// =========================================================================
// Floating Site Assistant
// =========================================================================
function renderAssistantPanel() {
  const panel = document.getElementById('assistant-panel');
  if (!panel) return;
  panel.hidden = !state.assistantOpen;
  if (!state.assistantOpen) return;

  panel.innerHTML = `
    <div class="ap-head">
      <div>
        <b>Помощник по сайту</b>
        <span>Тарифы, лекции, СБП, возврат и помощь</span>
      </div>
      <button type="button" data-ap-close style="color:#fff;font-size:1.2rem;padding:4px 8px">×</button>
    </div>
    <div class="ap-msgs" id="ap-msgs">
      ${state.assistantMsgs.map((m) => `<div class="ap-bub ${m.role}">${esc(m.text)}</div>`).join('')}
      ${state.assistantBusy ? `<div class="ap-bub bot">Печатаю ответ…</div>` : ''}
    </div>
    <div class="ap-quick">
      <button type="button" data-ap-quick="Сколько стоят тарифы?">Тарифы</button>
      <button type="button" data-ap-quick="Как работают интерактивные лекции?">Лекции</button>
      <button type="button" data-ap-quick="Как отменить автопродление?">Отмена подписки</button>
      <button type="button" data-ap-handoff>Передать человеку</button>
    </div>
    ${state.assistantHandoffOpen ? `
      <form id="ap-handoff-form" class="ap-foot">
        <input name="email" type="email" required placeholder="Твоя почта для ответа" style="background:var(--bg);border:1.5px solid var(--line2);border-radius:10px;padding:8px 10px;font-size:.84rem">
        <input name="message" type="text" required placeholder="Кратко опиши вопрос" style="background:var(--bg);border:1.5px solid var(--line2);border-radius:10px;padding:8px 10px;font-size:.84rem">
        <button type="submit" class="btn btn-primary btn-sm btn-block">Отправить оператору</button>
      </form>
    ` : `
      <form id="ap-form" class="ap-foot">
        <div class="ap-row">
          <input name="message" type="text" required placeholder="Спроси о платформе…">
          <button type="submit" class="btn btn-primary btn-sm">${ICONS.send}</button>
        </div>
      </form>
    `}
  `;
  const msgs = document.getElementById('ap-msgs');
  if (msgs) msgs.scrollTop = msgs.scrollHeight;
}

async function sendAssistantMessage(text) {
  const q = String(text || '').trim();
  if (!q || state.assistantBusy) return;
  state.assistantMsgs.push({ role: 'user', text: q });
  state.assistantBusy = true;
  renderAssistantPanel();
  try {
    const res = await api('/api/site-assistant', { method: 'POST', body: { message: q }, ignoreAuth: true });
    state.assistantMsgs.push({ role: 'bot', text: res.reply || res.answer || res.message || 'Готово! Могу также передать вопрос человеку.' });
    if (res.handoff_suggested || res.need_human) state.assistantHandoffOpen = true;
  } catch (err) {
    state.assistantMsgs.push({ role: 'bot', text: `Не удалось связаться с помощником (${err.message}). Нажмите «Передать человеку», чтобы оставить заявку.` });
  } finally {
    state.assistantBusy = false;
    renderAssistantPanel();
  }
}

// =========================================================================
// Event Delegation
// =========================================================================
document.addEventListener('click', async (e) => {
  const target = e.target;

  // Close speed popover when clicking outside
  if (state.lectureSpeedOpen && !target.closest('.yt-speed-wrap')) {
    state.lectureSpeedOpen = false;
    render();
    updateBoardStepDOM(state.lectureBoardStep);
  }

  if (target.closest('[data-qa-voice]')) {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      toast('Голосовой ввод (STT) не поддерживается этим браузером — используйте текстовое поле.', 'warning');
      return;
    }
    if (window._egeSttRec && state.qaListening) {
      try { window._egeSttRec.stop(); } catch { /* ignore */ }
      state.qaListening = false;
      const btn = document.getElementById('btn-qa-voice');
      if (btn) { btn.classList.remove('recording'); btn.textContent = '🎙️ Голос'; }
      return;
    }
    try {
      const rec = new SR();
      rec.lang = 'ru-RU';
      rec.interimResults = true;
      rec.maxAlternatives = 1;
      window._egeSttRec = rec;
      state.qaListening = true;
      const btn = document.getElementById('btn-qa-voice');
      if (btn) { btn.classList.add('recording'); btn.textContent = '🔴 Слушаю…'; }
      rec.onresult = (ev) => {
        let transcript = '';
        for (let i = 0; i < ev.results.length; i++) {
          transcript += ev.results[i][0].transcript;
        }
        const inp = document.getElementById('qa-question-input');
        if (inp) inp.value = transcript.trim();
      };
      rec.onerror = () => {
        state.qaListening = false;
        const b = document.getElementById('btn-qa-voice');
        if (b) { b.classList.remove('recording'); b.textContent = '🎙️ Голос'; }
        toast('Не удалось распознать голос — попробуйте ещё раз.', 'warning');
      };
      rec.onend = () => {
        state.qaListening = false;
        const b = document.getElementById('btn-qa-voice');
        if (b) { b.classList.remove('recording'); b.textContent = '🎙️ Голос'; }
      };
      rec.start();
    } catch {
      state.qaListening = false;
      toast('Проверьте доступ к микрофону в браузере.', 'warning');
    }
    return;
  }

  const copyParentBtn = target.closest('[data-copy-parent-report]');
  if (copyParentBtn) {
    const cid = copyParentBtn.getAttribute('data-copy-parent-report');
    const child = (state.children || []).find((x) => String(x.id) === String(cid));
    if (child) {
      const wr = child.weekly_report || {};
      const lines = [
        `📊 «без Шпор» · Недельный отчёт (${child.name})`,
        `Прогноз: Математика ${child.stats?.predicted_scores?.math ?? 0} · Информатика ${child.stats?.predicted_scores?.inf ?? 0}`,
        `Точность: ${child.stats?.accuracy_pct ?? 0}% · Серия: ${child.stats?.streak_days ?? 0} дн.`,
        typeof wr === 'string' ? wr : (wr.summary_text || ''),
        '(Личная переписка с ИИ-репетитором скрыта для приватности ученика.)',
      ].filter(Boolean).join('\n');
      try {
        await navigator.clipboard.writeText(lines);
        toast('Сводка отчёта скопирована.', 'success');
      } catch {
        toast('Не удалось скопировать автоматически.', 'warning');
      }
    }
    return;
  }

  // Notifications center
  if (target.closest('[data-toggle-notifs]')) {
    state.notifOpen = !state.notifOpen;
    if (state.notifOpen) loadNotifications();
    render();
    return;
  }
  if (target.closest('[data-notif-read-all]')) {
    try {
      const res = await api('/api/notifications/read', { method: 'POST', body: {} });
      state.notifications = state.notifications.map((n) => Object.assign({}, n, { is_read: true }));
      state.unreadNotifs = Number(res?.unread_count ?? 0);
      render();
    } catch (err) {
      toast(err.message || 'Не удалось обновить уведомления', 'error');
    }
    return;
  }
  const notifItem = target.closest('[data-notif-open]');
  if (notifItem) {
    const nid = Number(notifItem.getAttribute('data-notif-open'));
    const nextTab = notifItem.getAttribute('data-notif-tab');
    const nextTopic = notifItem.getAttribute('data-notif-topic');
    state.notifOpen = false;
    try {
      const res = await api('/api/notifications/read', { method: 'POST', body: { notification_id: nid } });
      state.notifications = state.notifications.map((n) => (n.id === nid ? Object.assign({}, n, { is_read: true }) : n));
      state.unreadNotifs = Number(res?.unread_count ?? 0);
    } catch { /* ignore */ }
    if (nextTopic) {
      await openTopicLecture(nextTopic);
    } else if (nextTab) {
      state.tab = nextTab;
      await loadCurrentTabData();
    } else {
      render();
    }
    return;
  }

  // Close notifications popover when clicking outside
  if (state.notifOpen && !target.closest('.notif-wrap')) {
    state.notifOpen = false;
    render();
  }

  // Entrance Diagnostic actions
  if (target.closest('[data-start-diag]')) {
    await startDiagnostic(state.diagExamType);
    return;
  }
  const diagExBtn = target.closest('[data-diag-exam]');
  if (diagExBtn) {
    const ex = diagExBtn.getAttribute('data-diag-exam');
    if (ex !== state.diagExamType) await startDiagnostic(ex);
    return;
  }
  if (target.closest('[data-cancel-diag]')) {
    state.activeDiag = null;
    render();
    return;
  }
  if (target.closest('[data-close-diag-result]')) {
    state.diagResult = null;
    render();
    return;
  }

  // Assistant FAB
  if (target.closest('#assistant-fab')) {
    state.assistantOpen = !state.assistantOpen;
    renderAssistantPanel();
    return;
  }
  if (target.closest('[data-ap-close]')) {
    state.assistantOpen = false;
    renderAssistantPanel();
    return;
  }
  const apQuick = target.closest('[data-ap-quick]');
  if (apQuick) {
    sendAssistantMessage(apQuick.getAttribute('data-ap-quick'));
    return;
  }
  if (target.closest('[data-ap-handoff]')) {
    state.assistantHandoffOpen = !state.assistantHandoffOpen;
    renderAssistantPanel();
    return;
  }

  // Sprint actions
  if (target.closest('[data-start-sprint]')) {
    state.sprintLoading = true;
    state.sprintResult = null;
    state.sprintAnswers = {};
    render();
    try {
      const res = await api('/api/sprint/start', { method: 'POST', body: {} });
      state.activeSprint = res;
    } catch (err) {
      toast(err.message || 'Не удалось собрать спринт', 'error');
    } finally {
      state.sprintLoading = false;
      render();
    }
    return;
  }
  if (target.closest('[data-close-sprint]')) {
    state.activeSprint = null;
    state.sprintResult = null;
    render();
    return;
  }
  const lecViewBtn = target.closest('[data-lec-view]');
  if (lecViewBtn) {
    state.lectureViewMode = lecViewBtn.getAttribute('data-lec-view');
    render();
    return;
  }
  const examModeBtn = target.closest('[data-exam-mode]');
  if (examModeBtn) {
    state.examMode = examModeBtn.getAttribute('data-exam-mode');
    render();
    return;
  }
  if (target.closest('[data-clear-part2-photo]')) {
    state.part2PhotoB64 = null;
    state.part2PhotoName = '';
    render();
    return;
  }

  // Copy helper
  const cp = target.closest('[data-copy]');
  if (cp) {
    copyText(cp.getAttribute('data-copy'));
    return;
  }

  // Auth mode toggle
  const authMode = target.closest('[data-auth-mode]');
  if (authMode) {
    state.authMode = authMode.getAttribute('data-auth-mode');
    render();
    return;
  }

  // Quick Demo Login
  const demoBtn = target.closest('[data-demo-role]');
  if (demoBtn) {
    const role = demoBtn.getAttribute('data-demo-role');
    demoBtn.disabled = true;
    try {
      const res = await api('/api/auth/demo-login', { method: 'POST', body: { role }, ignoreAuth: true });
      const tok = res.token || res.access_token;
      if (!tok) throw new Error('Сервер не вернул токен');
      saveSession(tok, res.user || { role, name: roleLabel(role) });
      state.tab = role === 'parent' ? 'parent' : role === 'admin' ? 'admin' : 'today';
      toast(`Вы вошли как ${roleLabel(role)} (обкатка)`, 'success');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Ошибка быстрого входа', 'error');
      demoBtn.disabled = false;
    }
    return;
  }

  // Mobile menu
  if (target.closest('[data-open-menu]')) {
    state.menuOpen = true;
    render();
    return;
  }
  if (target.closest('[data-close-menu]')) {
    state.menuOpen = false;
    render();
    return;
  }

  // Logout
  if (target.closest('[data-logout]')) {
    clearSession();
    toast('Вы вышли из аккаунта', 'info');
    render();
    return;
  }

  // Tab switch
  const tabBtn = target.closest('[data-tab]');
  if (tabBtn) {
    stopSpeech();
    stopExamTimer();
    state.menuOpen = false;
    state.tab = tabBtn.getAttribute('data-tab');
    state.activeTopic = null;
    state.activeTest = null;
    state.testResult = null;
    state.activeExam = null;
    state.examResult = null;
    state.examSubmitting = false;
    await loadCurrentTabData();
    return;
  }

  // Lecture filters
  const lecExamBtn = target.closest('[data-lec-exam]');
  if (lecExamBtn) {
    state.lectureFilters.exam_type = lecExamBtn.getAttribute('data-lec-exam') || '';
    render();
    return;
  }
  const lecSubjBtn = target.closest('[data-lec-subject]');
  if (lecSubjBtn) {
    state.lectureFilters.subject = lecSubjBtn.getAttribute('data-lec-subject') || '';
    render();
    return;
  }

  // Mock exams controls
  const examStartBtn = target.closest('[data-exam-start]');
  if (examStartBtn) {
    if (examStartBtn.disabled) return;
    const raw = examStartBtn.getAttribute('data-exam-start') || '';
    const [et, subj] = raw.split(':');
    if (et && subj) {
      examStartBtn.disabled = true;
      try {
        await startMockExam(subj, et);
      } finally {
        if (examStartBtn.isConnected) examStartBtn.disabled = false;
      }
    }
    return;
  }
  const examQBtn = target.closest('[data-exam-q]');
  if (examQBtn && state.activeExam) {
    state.examCurrentIdx = Number(examQBtn.getAttribute('data-exam-q')) || 0;
    render();
    return;
  }
  if (target.closest('[data-exam-prev]') && state.activeExam) {
    state.examCurrentIdx = Math.max(0, state.examCurrentIdx - 1);
    render();
    return;
  }
  if (target.closest('[data-exam-next]') && state.activeExam) {
    const maxIdx = Math.max(0, (state.activeExam.tasks?.length || 1) - 1);
    state.examCurrentIdx = Math.min(maxIdx, state.examCurrentIdx + 1);
    render();
    return;
  }
  if (target.closest('[data-exam-submit]') && state.activeExam) {
    await submitActiveExam(false);
    return;
  }
  if (target.closest('[data-exam-exit]')) {
    stopExamTimer();
    state.activeExam = null;
    state.examAnswers = {};
    state.examCurrentIdx = 0;
    state.examElapsedSec = 0;
    state.examSubmitting = false;
    state.examResult = null;
    toast('Вы вышли из пробника без сохранения', 'info');
    render();
    return;
  }
  if (target.closest('[data-exam-back-list]')) {
    stopExamTimer();
    state.activeExam = null;
    state.examResult = null;
    state.examSubmitting = false;
    await loadCurrentTabData();
    return;
  }

  // Lecture open / close / segments
  const openTopic = target.closest('[data-open-topic]');
  if (openTopic) {
    await openTopicLecture(openTopic.getAttribute('data-open-topic'));
    return;
  }
  if (target.closest('[data-back-topics]')) {
    stopSpeech();
    state.activeTopic = null;
    render();
    return;
  }
  const segBtn = target.closest('[data-seg-idx]');
  if (segBtn && !segBtn.disabled) {
    const newIdx = Number(segBtn.getAttribute('data-seg-idx')) || 0;
    await playSegment(newIdx, 0);
    return;
  }

  // YouTube-style lecture controls
  if (target.closest('[data-lec-toggle-play]')) {
    if (state.lecturePlaying) {
      pauseLecture();
    } else if (state.lectureFinished) {
      await playSegment(0, 0);
    } else {
      await resumeLecture();
    }
    return;
  }
  const lecSeekBtn = target.closest('[data-lec-seek]');
  if (lecSeekBtn) {
    seekLectureBy(Number(lecSeekBtn.getAttribute('data-lec-seek')) || 0);
    return;
  }
  if (target.closest('[data-lec-speed-toggle]')) {
    state.lectureSpeedOpen = !state.lectureSpeedOpen;
    render();
    updateBoardStepDOM(state.lectureBoardStep);
    return;
  }
  const speedDeltaBtn = target.closest('[data-lec-speed-delta]');
  if (speedDeltaBtn) {
    const delta = Number(speedDeltaBtn.getAttribute('data-lec-speed-delta')) || 0;
    _setLectureSpeed(state.lectureSpeed + delta);
    return;
  }
  const speedSetBtn = target.closest('[data-lec-speed-set]');
  if (speedSetBtn) {
    _setLectureSpeed(Number(speedSetBtn.getAttribute('data-lec-speed-set')));
    return;
  }
  if (target.closest('[data-lec-subtitles]')) {
    state.lectureSubtitles = !state.lectureSubtitles;
    render();
    updateBoardStepDOM(state.lectureBoardStep);
    return;
  }
  const vbStepBtn = target.closest('[data-vb-step]');
  if (vbStepBtn) {
    const step = Number(vbStepBtn.getAttribute('data-vb-step')) || 0;
    state.lectureBoardStep = step;
    updateBoardStepDOM(step);
    return;
  }
  if (target.closest('[data-lec-mute]')) {
    state.lectureMuted = !state.lectureMuted;
    if (currentAudio) currentAudio.muted = state.lectureMuted;
    const btn = target.closest('[data-lec-mute]');
    if (btn) btn.textContent = state.lectureMuted ? '🔇' : '🔊';
    return;
  }
  if (target.closest('[data-lec-fullscreen]')) {
    const stage = document.getElementById('lecture-stage');
    if (!stage) return;
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen();
      } else if (stage.requestFullscreen) {
        await stage.requestFullscreen();
      }
    } catch { /* ignore */ }
    return;
  }
  if (target.closest('[data-speak-qa]') && state.qaAnswer) {
    await speakQaText(state.qaAnswer);
    return;
  }

  // Pause Q&A drawer
  if (target.closest('[data-open-qa]')) {
    pauseLecture();
    state.qaOpen = true;
    state.mascotState = 'thinking';
    render();
    return;
  }
  if (target.closest('[data-close-qa]')) {
    _stopQaAudio();
    state.qaOpen = false;
    state.mascotState = 'idle';
    render();
    await resumeLecture();
    return;
  }
  const qaAlt = target.closest('[data-qa-alt]');
  if (qaAlt) {
    const mode = qaAlt.getAttribute('data-qa-alt');
    const txt = document.getElementById(mode === 'simpler' ? 'qa-alt-simpler-text' : 'qa-alt-example-text')?.value || '';
    state.qaAnswer = txt;
    state.mascotState = 'happy';
    render();
    if (!state.lectureMuted && txt) speakQaText(txt);
    return;
  }
  if (target.closest('[data-qa-steps]') && state.activeTopic) {
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    state.qaLoading = true;
    state.mascotState = 'thinking';
    render();
    try {
      const res = await api('/api/tutor/chat', {
        method: 'POST',
        body: {
          subject: isInf(state.activeTopic.subject) ? 'inf' : 'math',
          message: 'Разбери текущий блок лекции по шагам, не выдавая сразу конечный ответ.',
          lecture_segment_id: seg.id
        }
      });
      state.qaAnswer = res.reply || res.message || res.content || '';
      state.mascotState = 'happy';
    } catch (err) {
      state.qaAnswer = `Не удалось получить ответ: ${err.message}`;
      state.mascotState = 'strict';
    } finally {
      state.qaLoading = false;
      render();
      if (!state.lectureMuted && state.qaAnswer && state.mascotState === 'happy') speakQaText(state.qaAnswer);
    }
    return;
  }
  const truthOpBtn = target.closest('[data-truth-op]');
  if (truthOpBtn) {
    state.truthW.op = truthOpBtn.getAttribute('data-truth-op');
    render();
    return;
  }
  const truthTogBtn = target.closest('[data-truth-toggle]');
  if (truthTogBtn) {
    const k = truthTogBtn.getAttribute('data-truth-toggle');
    state.truthW[k] = state.truthW[k] ? 0 : 1;
    render();
    return;
  }
  const robMoveBtn = target.closest('[data-robot-move]');
  if (robMoveBtn) {
    const [dr, dc] = robMoveBtn.getAttribute('data-robot-move').split(',').map(Number);
    const nr = state.robotW.r + dr, nc = state.robotW.c + dc;
    if (nr < 0 || nr >= 5 || nc < 0 || nc >= 6) {
      state.robotW.err = 'Ой! Граница поля — Робот остановился.';
    } else if (ROBOT_WALLS.has(`${nr},${nc}`)) {
      state.robotW.err = 'Стоп! Впереди стена — используй условие «свободно»!';
    } else {
      state.robotW.r = nr; state.robotW.c = nc; state.robotW.err = '';
    }
    const gw = document.getElementById('robot-grid-wrap');
    const st = document.getElementById('robot-status');
    if (gw) gw.innerHTML = renderRobotGridHTML(state.robotW);
    if (st) st.textContent = state.robotW.err || `Клетка (${state.robotW.r}; ${state.robotW.c}) · закрашено: ${(state.robotW.painted || []).length}`;
    return;
  }
  if (target.closest('[data-robot-paint]')) {
    const key = `${state.robotW.r},${state.robotW.c}`;
    if (!state.robotW.painted.includes(key)) state.robotW.painted.push(key);
    state.robotW.err = '';
    const gw = document.getElementById('robot-grid-wrap');
    const st = document.getElementById('robot-status');
    if (gw) gw.innerHTML = renderRobotGridHTML(state.robotW);
    if (st) st.textContent = `Клетка (${state.robotW.r}; ${state.robotW.c}) закрашена! Всего: ${state.robotW.painted.length}`;
    return;
  }
  if (target.closest('[data-robot-reset]')) {
    state.robotW = { r: 1, c: 1, painted: [], err: '' };
    const gw = document.getElementById('robot-grid-wrap');
    const st = document.getElementById('robot-status');
    if (gw) gw.innerHTML = renderRobotGridHTML(state.robotW);
    if (st) st.textContent = 'Клетка (1; 1) · закрашено: 0';
    return;
  }
  const qaFaq = target.closest('[data-qa-faq]');
  if (qaFaq) {
    const fi = Number(qaFaq.getAttribute('data-qa-faq'));
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const f = (seg.faq || seg.faqs || [])[fi];
    state.qaAnswer = f?.a || f?.answer || '';
    state.mascotState = 'happy';
    render();
    return;
  }

  // Lecture mini-check option
  const chkOpt = target.closest('[data-check-opt]');
  if (chkOpt && state.activeTopic) {
    const oi = Number(chkOpt.getAttribute('data-check-opt'));
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const chk = seg.check || seg.mini_check;
    const correct = chk.answer ?? chk.correct_index ?? chk.a;
    const ok = String(oi) === String(correct) || String(chk.options[oi]) === String(correct);
    state.segCheckResult = { ok, msg: ok ? `Верно! ${chk.explanation || ''}` : `Пока не точно. ${chk.explanation || 'Попробуй другой вариант!'}` };
    state.mascotState = ok ? 'happy' : 'strict';
    if (ok) fireConfetti();
    render();
    return;
  }

  // Complete lecture
  const doneLec = target.closest('[data-complete-lecture]');
  if (doneLec) {
    const tid = doneLec.getAttribute('data-complete-lecture');
    try {
      const res = await api(`/api/topics/${encodeURIComponent(tid)}/lecture-complete`, { method: 'POST', body: {} });
      toast(res.message || `Лекция завершена! +${res.bonus_awarded ?? 25} бонусных баллов 🎉`, 'success');
      state.mascotState = 'happy';
      if (state.dashboard?.stats && res.bonus_awarded) {
        state.dashboard.stats.bonus_points = (Number(state.dashboard.stats.bonus_points) || 0) + Number(res.bonus_awarded);
      }
      render();
    } catch (err) {
      toast(err.message || 'Не удалось отметить завершение лекции', 'error');
    }
    return;
  }

  // Start / exit control test
  const startTest = target.closest('[data-start-test]');
  if (startTest) {
    await startTopicTest(startTest.getAttribute('data-start-test'));
    return;
  }
  if (target.closest('[data-exit-test]')) {
    state.activeTest = null;
    state.testResult = null;
    render();
    return;
  }

  const fanoPreset = target.closest('[data-fano-preset]');
  if (fanoPreset) {
    state.fanoUsed = _fanoCleanSet(fanoPreset.getAttribute('data-fano-preset').split(','));
    render();
    return;
  }
  const fanoToggle = target.closest('[data-fano-toggle]');
  if (fanoToggle) {
    const code = fanoToggle.getAttribute('data-fano-toggle');
    if (state.fanoUsed.includes(code)) {
      state.fanoUsed = state.fanoUsed.filter((c) => c !== code);
    } else {
      state.fanoUsed = _fanoCleanSet([...state.fanoUsed, code]);
    }
    render();
    return;
  }
  const funcKindBtn = target.closest('[data-func-kind]');
  if (funcKindBtn) {
    state.funcFit.kind = funcKindBtn.getAttribute('data-func-kind') || 'lin';
    render();
    return;
  }
  const gridKindBtn = target.closest('[data-grid-kind]');
  if (gridKindBtn) {
    state.gridShape.kind = gridKindBtn.getAttribute('data-grid-kind') || 'tri';
    render();
    return;
  }

  // Python presets & runner
  const pyPreset = target.closest('[data-py-preset]');
  if (pyPreset) {
    const sn = DEFAULT_PYTHON_SNIPPETS[Number(pyPreset.getAttribute('data-py-preset'))];
    if (sn) {
      state.pyCode = sn.code;
      state.pyOutput = '';
      state.pyError = false;
      render();
    }
    return;
  }
  if (target.closest('[data-run-python]')) {
    const ed = document.getElementById('py-editor');
    if (ed) state.pyCode = ed.value;
    const out = document.getElementById('py-out');
    if (state.token) {
      if (out) {
        out.textContent = 'Выполняем в Python 3.12…';
        out.classList.remove('err');
      }
      try {
        const res = await api('/api/code/run', {
          method: 'POST',
          body: { code: state.pyCode }
        });
        const parts = [];
        if (res.stdout) parts.push(res.stdout.replace(/\s+$/, ''));
        if (res.stderr) parts.push(res.stderr.replace(/\s+$/, ''));
        const body = parts.length ? parts.join('\n') : '(вывод пуст)';
        state.pyOutput = `${body}\n[${res.elapsed_ms ?? 0} мс]`;
        state.pyError = !res.ok || Boolean(res.stderr);
      } catch (_err) {
        try {
          state.pyOutput = runMiniPython(state.pyCode);
          state.pyError = false;
        } catch (err) {
          state.pyOutput = `Ошибка: ${err.message}`;
          state.pyError = true;
        }
      }
    } else {
      try {
        state.pyOutput = runMiniPython(state.pyCode);
        state.pyError = false;
      } catch (err) {
        state.pyOutput = `Ошибка: ${err.message}`;
        state.pyError = true;
      }
    }
    if (out) {
      out.textContent = state.pyOutput;
      out.classList.toggle('err', state.pyError);
    }
    return;
  }

  // Task bank filter & hints
  if (target.closest('[data-apply-bank-filter]')) {
    state.bankFilters = {
      exam_type: document.getElementById('bank-filter-exam')?.value || '',
      subject: document.getElementById('bank-filter-subject')?.value || '',
      topic_id: document.getElementById('bank-filter-topic')?.value || '',
      difficulty: document.getElementById('bank-filter-diff')?.value || ''
    };
    try {
      state.bankTasks = await fetchBankTasks();
      render();
    } catch (err) {
      toast(err.message, 'error');
    }
    return;
  }
  const hintBtn = target.closest('[data-task-hint]');
  if (hintBtn) {
    const tid = hintBtn.getAttribute('data-task-hint');
    const step = Number(hintBtn.getAttribute('data-hint-step')) || 1;
    try {
      const res = await api(`/api/tasks/${encodeURIComponent(tid)}/hint`, { method: 'POST', body: { step } });
      if (!state.bankHints[tid]) state.bankHints[tid] = [];
      state.bankHints[tid].push(res.hint || res.text || res.message || 'Попробуй разложить задачу на шаги.');
      render();
    } catch (err) {
      toast(err.message, 'error');
    }
    return;
  }

  // Tutor switcher & quick prompts
  const tutorSubj = target.closest('[data-tutor-subj]');
  if (tutorSubj) {
    state.tutorSubject = tutorSubj.getAttribute('data-tutor-subj');
    await loadTutorHistory();
    render();
    return;
  }
  const tutorQuick = target.closest('[data-tutor-quick]');
  if (tutorQuick) {
    await sendTutorMessage(tutorQuick.getAttribute('data-tutor-quick'));
    return;
  }
  if (target.closest('[data-tutor-send]')) {
    e.preventDefault();
    const ta = document.querySelector('#tutor-form textarea');
    const val = ta?.value || '';
    if (ta) ta.value = '';
    await sendTutorMessage(val);
    return;
  }

  // Billing controls
  const billPlan = target.closest('[data-bill-plan]');
  if (billPlan) {
    state.billingPlanId = billPlan.getAttribute('data-bill-plan');
    render();
    return;
  }
  const payMethod = target.closest('[data-pay-method]');
  if (payMethod) {
    state.billingMethod = payMethod.getAttribute('data-pay-method');
    render();
    return;
  }
  if (target.closest('[data-clear-child-pay]')) {
    state.billingTargetChildId = null;
    render();
    return;
  }
  if (target.closest('[data-create-order]')) {
    const calc = calcBillingPrice();
    try {
      const payload = {
        tariff_code: calc.plan.code,
        use_bonus_points: calc.bonusUsed,
        payment_method: state.billingMethod,
        beneficiary_id: state.billingTargetChildId ? Number(state.billingTargetChildId) : undefined
      };
      const res = await api('/api/orders', { method: 'POST', body: payload });
      const ord = res.order || res;
      toast(`Заказ ${ord.order_number || `#${ord.id}`} создан! Нажмите «Подтвердить тест-оплату».`, 'success');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Ошибка создания заказа', 'error');
    }
    return;
  }
  const confirmOrd = target.closest('[data-confirm-order]');
  if (confirmOrd) {
    const oid = confirmOrd.getAttribute('data-confirm-order');
    try {
      await api(`/api/orders/${encodeURIComponent(oid)}/confirm-demo`, { method: 'POST', body: {} });
      toast('Тестовая оплата подтверждена! Подписка активна 🎉', 'success');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message, 'error');
    }
    return;
  }
  if (target.closest('[data-cancel-order-renew]')) {
    const oid = target.closest('[data-cancel-order-renew]').getAttribute('data-cancel-order-renew');
    try {
      await api(`/api/orders/${encodeURIComponent(oid)}/cancel-renew`, { method: 'POST', body: {} });
      toast('Автопродление отключено. Доступ сохранится до конца периода.', 'info');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Автопродление не удалось отключить', 'error');
    }
    return;
  }

  // Parent pay for child
  const payChild = target.closest('[data-pay-for-child]');
  if (payChild) {
    state.billingTargetChildId = payChild.getAttribute('data-pay-for-child');
    state.tab = 'billing';
    await loadCurrentTabData();
    return;
  }

  // Admin generate tasks
  const genBtn = target.closest('[data-admin-generate]');
  if (genBtn) {
    const subj = genBtn.getAttribute('data-admin-generate') || 'math';
    try {
      const res = await api('/api/admin/tasks/generate', { method: 'POST', body: { subject: subj, count_per_topic: 3 } });
      toast(`Сгенерировано задач (${subjLabel(subj)}): ${res.created_count ?? 0}`, 'success');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message, 'error');
    }
    return;
  }
});

// Live input events (sliders, bonus cap)
document.addEventListener('input', (e) => {
  const t = e.target;
  if (t.matches('[data-lec-speed-range]')) {
    _setLectureSpeed(t.value);
    return;
  }
  if (t.matches('[data-func-param]')) {
    const k = t.getAttribute('data-func-param');
    state.funcFit[k] = Number(t.value);
    const ff = renderFuncFitSVG(state.funcFit);
    const valEl = document.getElementById(`func-val-${k}`);
    if (valEl) valEl.textContent = ff[k];
    const wrap = document.getElementById('func-svg-wrap');
    const info = document.getElementById('func-info');
    const chip = document.getElementById('func-formula-chip');
    if (wrap) wrap.innerHTML = ff.svg;
    if (info) info.textContent = ff.info;
    if (chip) chip.textContent = ff.formula;
    return;
  }
  if (t.matches('[data-grid-param]')) {
    const k = t.getAttribute('data-grid-param');
    state.gridShape[k] = Number(t.value) || 2;
    const gs = renderGridShapeSVG(state.gridShape);
    const valEl = document.getElementById(`grid-val-${k}`);
    if (valEl) valEl.textContent = gs[k];
    const wrap = document.getElementById('grid-svg-wrap');
    const info = document.getElementById('grid-info');
    const chip = document.getElementById('grid-formula-chip');
    if (wrap) wrap.innerHTML = gs.svg;
    if (info) info.textContent = gs.info;
    if (chip) chip.textContent = gs.formulaChip;
    return;
  }
  if (t.matches('[data-graph-w]')) {
    const k = t.getAttribute('data-graph-w');
    state.graphW[k] = Number(t.value) || 1;
    const valEl = document.getElementById(`graph-val-${k}`);
    if (valEl) valEl.textContent = state.graphW[k];
    const g = renderGraphWidgetSVG(state.graphW);
    const wrap = document.getElementById('graph-svg-wrap');
    const info = document.getElementById('graph-info');
    const best = document.getElementById('graph-best-chip');
    if (wrap) wrap.innerHTML = g.svg;
    if (info) info.textContent = g.info;
    if (best) best.textContent = g.bestLabel;
    return;
  }
  if (t.matches('[data-venn]')) {
    const k = t.getAttribute('data-venn');
    state.venn[k] = Number(t.value) || 0;
    const maxAb = Math.min(state.venn.a, state.venn.b);
    if (state.venn.ab > maxAb) state.venn.ab = maxAb;
    const abSlider = document.getElementById('venn-slider-ab');
    if (abSlider) {
      abSlider.max = String(maxAb);
      abSlider.value = String(state.venn.ab);
    }
    ['a', 'b', 'ab'].forEach((key) => {
      const valEl = document.getElementById(`venn-val-${key}`);
      if (valEl) valEl.textContent = state.venn[key];
    });
    const v = renderVennWidgetSVG(state.venn.a, state.venn.b, state.venn.ab);
    const wrap = document.getElementById('venn-svg-wrap');
    const info = document.getElementById('venn-info');
    if (wrap) wrap.innerHTML = v.svg;
    if (info) info.textContent = v.info;
    return;
  }
  if (t.matches('[data-deriv-x]')) {
    state.derivX = Number(t.value) || 0;
    const d = renderDerivSVG(state.derivX);
    const w = document.getElementById('deriv-svg-wrap');
    if (w) w.innerHTML = d.svg;
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    set('deriv-val-x', state.derivX.toFixed(2)); set('deriv-x0', state.derivX.toFixed(2));
    set('deriv-y0', d.y0); set('deriv-k', d.k); set('deriv-status', d.status);
    return;
  }
  if (t.matches('[data-stereo]')) {
    const k = t.getAttribute('data-stereo');
    state.stereo[k] = Number(t.value) || 1;
    const s = renderStereoSVG(state.stereo.angle, state.stereo.k);
    const w = document.getElementById('stereo-svg-wrap');
    if (w) w.innerHTML = s.svg;
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    set('stereo-val-angle', `${state.stereo.angle}°`); set('stereo-val-k', state.stereo.k);
    set('stereo-lin', s.lin); set('stereo-area', s.area); set('stereo-vol', s.vol);
    return;
  }
  if (t.matches('[data-prob]')) {
    const k = t.getAttribute('data-prob');
    state.probW[k] = Number(t.value) || 0.1;
    const p = renderProbTreeSVG(state.probW.p1, state.probW.p2);
    const w = document.getElementById('prob-svg-wrap');
    if (w) w.innerHTML = p.svg;
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    set('prob-val-p1', state.probW.p1); set('prob-val-p2', state.probW.p2);
    set('prob-both', p.both); set('prob-atleast', p.atLeast); set('prob-none', p.none);
    return;
  }
  if (t.matches('[data-trig-deg]')) {
    state.trigDeg = Number(t.value) || 0;
    const valEl = document.getElementById('trig-val-deg');
    if (valEl) valEl.textContent = `${state.trigDeg}°`;
    const trig = renderUnitCircleSVG(state.trigDeg);
    const wrap = document.getElementById('trig-svg-wrap');
    const info = document.getElementById('trig-info');
    if (wrap) wrap.innerHTML = trig.svg;
    if (info) info.textContent = trig.info;
    return;
  }
  if (t.matches('[data-geom]')) {
    const k = t.getAttribute('data-geom');
    state.geom[k] = Number(t.value) || 1;
    const valEl = document.getElementById(`geom-val-${k}`);
    if (valEl) valEl.textContent = state.geom[k];
    const geom = renderGeometrySVG(state.geom.a, state.geom.b, state.geom.k);
    const wrap = document.getElementById('geom-svg-wrap');
    const info = document.getElementById('geom-info');
    if (wrap) wrap.innerHTML = geom.svg;
    if (info) info.textContent = geom.info;
    return;
  }
  if (t.matches('[data-quad]')) {
    const k = t.getAttribute('data-quad');
    state.quad[k] = Number(t.value);
    const valEl = document.getElementById(`quad-val-${k}`);
    if (valEl) valEl.textContent = state.quad[k];
    const quad = renderQuadraticSVG(state.quad.a, state.quad.b, state.quad.c);
    const wrap = document.getElementById('quad-svg-wrap');
    const info = document.getElementById('quad-info');
    const formula = document.getElementById('quad-formula');
    if (wrap) wrap.innerHTML = quad.svg;
    if (info) info.textContent = quad.info;
    if (formula) formula.textContent = quad.formula;
    return;
  }
  if (t.id === 'py-editor') {
    state.pyCode = t.value;
    return;
  }
  if (t.matches('[data-test-task]')) {
    state.testAnswers[t.getAttribute('data-test-task')] = t.value;
    return;
  }
  if (t.matches('[data-exam-answer]')) {
    const tid = t.getAttribute('data-exam-answer');
    state.examAnswers[tid] = t.value;
    const isAnswered = String(t.value || '').trim().length > 0;
    const navBtns = document.querySelectorAll('[data-exam-q]');
    navBtns.forEach((btn) => {
      if (btn.getAttribute('data-exam-task-id') === String(tid)) {
        btn.classList.toggle('answered', isAnswered);
      }
    });
    if (state.activeExam) {
      const tasks = state.activeExam.tasks || [];
      const count = tasks.filter((x) => String(state.examAnswers[x.id] || '').trim().length > 0).length;
      const counter = document.getElementById('exam-answered-count');
      if (counter) counter.textContent = `Отвечено ${count} / ${tasks.length || 10}`;
    }
    return;
  }
  if (t.id === 'lec-seek' || t.matches('[data-lec-seek-bar]')) {
    seekLectureToPct(t.value);
    return;
  }
  if (t.id === 'billing-bonus-range' || t.id === 'billing-bonus-input') {
    const calc = calcBillingPrice();
    const val = Math.max(0, Math.min(Number(t.value) || 0, calc.maxUsable));
    state.billingBonusUse = val;
    render();
  }
});

// Admin toggles & selects
document.addEventListener('change', async (e) => {
  const t = e.target;
  if (t.matches('[data-admin-task-active]')) {
    const tid = t.getAttribute('data-admin-task-active');
    try {
      await api(`/api/admin/tasks/${encodeURIComponent(tid)}`, { method: 'PATCH', body: { is_active: t.checked } });
      toast(`Задача #${tid}: ${t.checked ? 'активна' : 'скрыта'}`, 'success');
      const found = state.adminTasks.find((x) => String(x.id) === String(tid));
      if (found) found.is_active = t.checked;
      render();
    } catch (err) {
      toast(err.message, 'error');
      t.checked = !t.checked;
    }
    return;
  }
  if (t.matches('[data-admin-task-source]')) {
    const tid = t.getAttribute('data-admin-task-source');
    try {
      await api(`/api/admin/tasks/${encodeURIComponent(tid)}`, { method: 'PATCH', body: { source: t.value } });
      toast(`Источник задачи #${tid} обновлён: ${t.value}`, 'success');
    } catch (err) {
      toast(err.message, 'error');
    }
  }
});

// Form submissions
async function sendTutorMessage(text) {
  const msg = String(text || '').trim();
  if (!msg || state.tutorSending) return;
  state.tutorHistory.push({ role: 'user', content: msg, created_at: new Date().toISOString() });
  state.tutorSending = true;
  render();
  try {
    const res = await api('/api/tutor/chat', {
      method: 'POST',
      body: { subject: state.tutorSubject, message: msg }
    });
    const reply = res.reply || res.message || res.content || mascotQuote(state.tutorSubject, 'refusal');
    state.tutorHistory.push({
      role: 'assistant',
      content: reply,
      tier: res.tier || res.model_tier,
      created_at: new Date().toISOString()
    });
    if (res.quota !== undefined) state.tutorQuota = res.quota;
  } catch (err) {
    state.tutorHistory.push({
      role: 'assistant',
      content: `Ошибка запроса к репетитору: ${err.message}`,
      created_at: new Date().toISOString()
    });
  } finally {
    state.tutorSending = false;
    render();
  }
}

document.addEventListener('submit', async (e) => {
  const form = e.target;

  if (form.id === 'auth-form') {
    e.preventDefault();
    const fd = new FormData(form);
    const email = String(fd.get('email') || '').trim();
    const password = String(fd.get('password') || '');
    try {
      if (state.authMode === 'register') {
        if (!fd.get('consent_pdn')) {
          toast('Необходимо согласие на обработку ПДн (152-ФЗ)', 'error');
          return;
        }
        const subjects = [];
        if (fd.get('subj_math')) subjects.push('math');
        if (fd.get('subj_inf')) subjects.push('inf');
        if (!subjects.length) subjects.push('math');
        const payload = {
          name: String(fd.get('name') || '').trim(),
          email,
          password,
          role: String(fd.get('role') || 'student'),
          grade: Number(fd.get('grade') || 11),
          exam_type: String(fd.get('exam_type') || 'ege'),
          subjects,
          target_score: Number(fd.get('target_score') || 80),
          consent_pdn: true,
          consent_parent: Boolean(fd.get('consent_parent')),
          referral_code: String(fd.get('ref_code') || '').trim() || undefined
        };
        const res = await api('/api/auth/register', { method: 'POST', body: payload, ignoreAuth: true });
        saveSession(res.token || res.access_token, res.user);
        state.tab = payload.role === 'parent' ? 'parent' : 'today';
        toast('Аккаунт создан! Добро пожаловать в «без Шпор» 🎉', 'success');
      } else {
        const res = await api('/api/auth/login', { method: 'POST', body: { email, password }, ignoreAuth: true });
        saveSession(res.token || res.access_token, res.user);
        const role = String(res.user?.role || 'student').toLowerCase();
        state.tab = role === 'parent' ? 'parent' : (role === 'admin' || role === 'methodist') ? 'admin' : 'today';
        toast('С возвращением!', 'success');
      }
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Ошибка авторизации', 'error');
    }
    return;
  }

  if (form.id === 'qa-free-form') {
    e.preventDefault();
    const q = new FormData(form).get('question');
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    state.qaLoading = true;
    state.mascotState = 'thinking';
    render();
    try {
      const res = await api('/api/tutor/chat', {
        method: 'POST',
        body: {
          subject: isInf(state.activeTopic.subject) ? 'inf' : 'math',
          message: String(q || '').trim(),
          lecture_segment_id: seg.id
        }
      });
      state.qaAnswer = res.reply || res.message || res.content || '';
      state.mascotState = /без шпор|не выдаю|не дам/i.test(state.qaAnswer) ? 'strict' : 'happy';
    } catch (err) {
      state.qaAnswer = `Не удалось получить ответ: ${err.message}`;
      state.mascotState = 'strict';
    } finally {
      state.qaLoading = false;
      render();
      if (!state.lectureMuted && state.qaAnswer && state.mascotState === 'happy') speakQaText(state.qaAnswer);
    }
    return;
  }

  if (form.id === 'seg-check-form') {
    e.preventDefault();
    const ans = String(new FormData(form).get('ans') || '').trim();
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const chk = seg.check || seg.mini_check;
    const expected = String(chk.answer ?? '').trim().toLowerCase().replace(',', '.');
    const ok = ans.toLowerCase().replace(',', '.') === expected;
    state.segCheckResult = { ok, msg: ok ? `Верно! ${chk.explanation || ''}` : `Пока неверно. ${chk.explanation || ''}` };
    state.mascotState = ok ? 'happy' : 'strict';
    if (ok) fireConfetti();
    render();
    return;
  }

  if (form.id === 'control-test-form' && state.activeTest) {
    e.preventDefault();
    const answers = state.activeTest.tasks.map((t) => ({
      task_id: t.id,
      answer: String(state.testAnswers[t.id] || '').trim()
    }));
    try {
      const res = await api(`/api/topics/${encodeURIComponent(state.activeTest.topicId)}/test/submit`, {
        method: 'POST',
        body: { answers }
      });
      state.testResult = res;
      if (res.passed) fireConfetti();
      toast(res.passed ? 'Контрольная сдана! 🎉' : 'Контрольная проверена — посмотри разбор ошибок', res.passed ? 'success' : 'warning');
      render();
    } catch (err) {
      toast(err.message || 'Ошибка отправки контрольной', 'error');
    }
    return;
  }

  if (form.matches('[data-task-attempt]')) {
    e.preventDefault();
    const tid = form.getAttribute('data-task-attempt');
    const ans = String(new FormData(form).get('answer') || '').trim();
    try {
      const res = await api(`/api/tasks/${encodeURIComponent(tid)}/attempt`, {
        method: 'POST',
        body: { answer: ans }
      });
      const ok = Boolean(res.is_correct ?? res.correct ?? res.ok);
      state.bankAttempts[tid] = {
        ok,
        msg: res.feedback || res.message || (ok ? '✅ Верно! Отличная работа.' : '❌ Пока не сходится — попробуй подсказку.')
      };
      render();
    } catch (err) {
      toast(err.message, 'error');
    }
    return;
  }

  if (form.id === 'part2-form') {
    e.preventDefault();
    const fd = new FormData(form);
    const kim = String(fd.get('kim_number') || '13');
    const maxPts = Number(fd.get('max_points') || 2);
    const statement = String(fd.get('statement') || '').trim();
    const solution = String(fd.get('solution') || '').trim();
    state.part2Kim = kim;
    state.part2Loading = true;
    state.part2Result = null;
    render();
    try {
      const res = await api('/api/tutor/check-part2', {
        method: 'POST',
        body: {
          subject: isInf(state.tutorSubject) ? 'inf' : 'math',
          kim_number: kim,
          statement,
          solution,
          image_base64: state.part2PhotoB64 || undefined,
          max_points: maxPts,
        },
      });
      state.part2Result = res;
      if (res.ocr_note) toast(res.ocr_note, res.ocr_provider && res.ocr_provider.startsWith('yandex-ocr') ? 'success' : 'warning');
      if (res.quota !== undefined) state.tutorQuota = res.quota;
    } catch (err) {
      toast(err.message || 'Не удалось проверить решение', 'error');
    } finally {
      state.part2Loading = false;
      render();
    }
    return;
  }

  if (form.id === 'tutor-form') {
    e.preventDefault();
    const ta = form.querySelector('textarea');
    const val = ta?.value || '';
    if (ta) ta.value = '';
    await sendTutorMessage(val);
    return;
  }

  if (form.id === 'profile-form') {
    e.preventDefault();
    const fd = new FormData(form);
    const subjects = [];
    if (fd.get('subj_math')) subjects.push('math');
    if (fd.get('subj_inf')) subjects.push('inf');
    const payload = {
      name: String(fd.get('name') || '').trim(),
      grade: Number(fd.get('grade') || 11),
      exam_type: String(fd.get('exam_type') || 'ege'),
      target_score: Number(fd.get('target_score') || 80),
      subjects
    };
    try {
      const res = await api('/api/profile', { method: 'PATCH', body: payload });
      state.user = res.user || Object.assign({}, state.user, payload);
      toast('Профиль обновлён', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось сохранить профиль', 'error');
    }
    return;
  }

  if (form.id === 'parent-link-form') {
    e.preventDefault();
    const code = String(new FormData(form).get('code') || '').trim();
    try {
      await api('/api/parent/link', { method: 'POST', body: { invite_code: code } });
      toast('Ребёнок успешно привязан!', 'success');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Не удалось привязать код', 'error');
    }
    return;
  }

  if (form.id === 'admin-task-form') {
    e.preventDefault();
    const fd = new FormData(form);
    const payload = {
      topic_id: String(fd.get('topic_id') || ''),
      difficulty: Number(fd.get('difficulty') || 1),
      source: String(fd.get('source') || 'methodist'),
      statement_md: String(fd.get('statement_md') || '').trim(),
      answer: String(fd.get('answer') || '').trim(),
      solution_md: String(fd.get('solution_md') || '').trim(),
      hints: fd.get('hint') ? [String(fd.get('hint')).trim()] : [],
      is_active: true
    };
    try {
      await api('/api/admin/tasks', { method: 'POST', body: payload });
      toast('Задача добавлена в банк', 'success');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message, 'error');
    }
    return;
  }

  if (form.id === 'beta-feedback-form') {
    e.preventDefault();
    const fd = new FormData(form);
    try {
      const res = await api('/api/feedback', {
        method: 'POST',
        body: {
          rating: Number(fd.get('rating') || 5),
          area: String(fd.get('area') || 'platform'),
          message: String(fd.get('message') || '').trim()
        }
      });
      form.reset();
      toast(`Спасибо за отзыв (#${res.ticket_number})!`, 'success');
    } catch (err) {
      toast(err.message || 'Не удалось отправить отзыв', 'error');
    }
    return;
  }

  if (form.id === 'sprint-submit-form' && state.activeSprint) {
    e.preventDefault();
    const tasks = state.activeSprint.tasks || [];
    const answers = tasks.map((t) => {
      const el = form.querySelector(`[data-sprint-ans="${t.id}"]`);
      const val = String(el?.value ?? state.sprintAnswers[t.id] ?? '').trim();
      state.sprintAnswers[t.id] = val;
      return { task_id: t.id, answer: val };
    });
    try {
      const res = await api('/api/sprint/submit', { method: 'POST', body: { answers } });
      state.activeSprint = null;
      state.sprintResult = res;
      if (res.perfect) fireConfetti();
      toast(res.perfect ? `Спринт 5/5! +${res.bonus_awarded} бонусов 🎉` : `Спринт проверен: ${res.correct_count}/${res.total}`, res.perfect ? 'success' : 'info');
      state.dashboard = await api('/api/dashboard');
      loadNotifications();
      render();
    } catch (err) {
      toast(err.message || 'Не удалось проверить спринт', 'error');
    }
    return;
  }

  if (form.id === 'diag-submit-form') {
    e.preventDefault();
    const tasks = state.activeDiag?.tasks || [];
    const tInp = document.getElementById('diag-target-input');
    const hInp = document.getElementById('diag-hours-input');
    state.diagTarget = Math.min(100, Math.max(30, Number(tInp?.value || state.diagTarget || 80)));
    state.diagHours = Math.min(30, Math.max(1, Number(hInp?.value || state.diagHours || 4)));
    const answers = tasks.map((t) => {
      const el = form.querySelector(`[data-diag-ans="${t.id}"]`);
      const val = String(el?.value ?? state.diagAnswers[t.id] ?? '').trim();
      state.diagAnswers[t.id] = val;
      return { task_id: t.id, answer: val };
    });
    state.diagSubmitting = true;
    render();
    try {
      const res = await api('/api/diagnostic/submit', {
        method: 'POST',
        body: {
          exam_type: state.diagExamType,
          target_score: state.diagTarget,
          hours_per_week: state.diagHours,
          answers
        }
      });
      state.activeDiag = null;
      state.diagResult = res;
      if (state.user) {
        state.user.diag = res.diag;
        state.user.exam_type = state.diagExamType;
        state.user.target_score = state.diagTarget;
      }
      toast(res.bonus_awarded ? `План готов! +${res.bonus_awarded} бонусов 🎉` : 'Персональный план обновлён!', 'success');
      fireConfetti();
      state.dashboard = await api('/api/dashboard');
      loadNotifications();
    } catch (err) {
      toast(err.message || 'Не удалось проверить диагностику', 'error');
    } finally {
      state.diagSubmitting = false;
      render();
    }
    return;
  }

  if (form.id === 'ap-form') {
    e.preventDefault();
    const input = form.querySelector('input[name="message"]');
    const val = input?.value || '';
    if (input) input.value = '';
    await sendAssistantMessage(val);
    return;
  }

  if (form.id === 'ap-handoff-form') {
    e.preventDefault();
    const fd = new FormData(form);
    try {
      await api('/api/leads', {
        method: 'POST',
        body: {
          kind: 'support',
          email: String(fd.get('email') || '').trim(),
          message: String(fd.get('message') || '').trim(),
          topic: 'Помощник по сайту (передача человеку)'
        },
        ignoreAuth: true
      });
      state.assistantHandoffOpen = false;
      state.assistantMsgs.push({ role: 'bot', text: 'Заявка передана команде! Ответим на указанную почту.' });
      toast('Обращение передано оператору', 'success');
      renderAssistantPanel();
    } catch (err) {
      toast(err.message || 'Не удалось отправить обращение', 'error');
    }
  }
});

// Enter-to-send in tutor textarea + YouTube-like lecture hotkeys
document.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey && e.target.closest('#tutor-form textarea')) {
    e.preventDefault();
    e.target.closest('#tutor-form').requestSubmit();
    return;
  }
  if (state.tab === 'lectures' && state.activeTopic) {
    const tag = (e.target && e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
    if (e.code === 'Space') {
      e.preventDefault();
      if (state.lecturePlaying) pauseLecture();
      else if (state.lectureFinished) playSegment(0, 0);
      else resumeLecture();
    } else if (e.code === 'ArrowLeft') {
      e.preventDefault();
      seekLectureBy(-5);
    } else if (e.code === 'ArrowRight') {
      e.preventDefault();
      seekLectureBy(5);
    } else if (e.code === 'KeyC') {
      state.lectureSubtitles = !state.lectureSubtitles;
      render();
      updateBoardStepDOM(state.lectureBoardStep);
    } else if (e.shiftKey && e.code === 'Comma') {
      e.preventDefault();
      _setLectureSpeed(state.lectureSpeed - LEC_SPEED_STEP);
    } else if (e.shiftKey && e.code === 'Period') {
      e.preventDefault();
      _setLectureSpeed(state.lectureSpeed + LEC_SPEED_STEP);
    } else if (e.code === 'KeyF') {
      const stage = document.getElementById('lecture-stage');
      if (stage) {
        if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
        else if (stage.requestFullscreen) stage.requestFullscreen().catch(() => {});
      }
    }
  }
});

document.addEventListener('fullscreenchange', () => {
  const isFs = Boolean(document.fullscreenElement);
  const topBtn = document.getElementById('btn-lec-fs');
  if (topBtn) topBtn.textContent = isFs ? '🗗 Выйти' : '⛶ На весь экран';
  const barBtns = document.querySelectorAll('.yt-bar [data-lec-fullscreen]');
  barBtns.forEach((b) => { b.textContent = isFs ? '🗗' : '⛶'; });
});

document.addEventListener('change', (e) => {
  const inp = e.target;
  if (inp && inp.id === 'part2-photo-input' && inp.files && inp.files[0]) {
    const file = inp.files[0];
    if (file.size > 5 * 1024 * 1024) {
      toast('Фото должно быть не больше 5 МБ.', 'warning');
      inp.value = '';
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      state.part2PhotoB64 = String(reader.result || '');
      state.part2PhotoName = file.name || 'solution.jpg';
      render();
    };
    reader.readAsDataURL(file);
  }
});

// Boot
bootstrap();
