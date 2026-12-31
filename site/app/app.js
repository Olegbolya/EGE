import {loadContentReview, renderContentReview, contentAction, contentSubmit} from './modules/content_review.js';
import { MASCOTS, mascotSVG, normalizeMascot, mascotQuote } from './mascots.js';
import {
  ICONS, EXAM_TRACKS, esc, _toLatexSimple, renderMathHTML, fireConfetti,
  fmtMd, ACH_ICON_MAP, achIcon, fmtMoney, fmtDate, fmtDateTime, initials,
  subjLabel, isInf, examTypeLabel, fmtTimer, roleLabel, diffStars, extractRefParam, ruPlural,
  checkTypedAnswer
} from './modules/utils.js';
import { runMiniPython } from './modules/mini_python.js';
import {
  renderUnitCircleSVG, renderGeometrySVG, renderGraphWidgetSVG, renderVennWidgetSVG,
  renderFanoTreeSVG, _fanoCleanSet, renderGridShapeSVG, renderFuncFitSVG, renderQuadraticSVG,
  renderDerivSVG, renderStereoSVG, renderProbTreeSVG, evalTruthOp,
  renderTruthTableHTML, ROBOT_WALLS, renderRobotGridHTML, renderBoardVisualDiagram
} from './modules/widgets.js';

// =========================================================================
// Constants & Icons
// =========================================================================
const TOKEN_KEY = 'bezshpor_token';


const BILLING_PLANS = [
  {
    id: 'math_1m',
    code: 'math_1m',
    title: 'Математика · 1 мес',
    subtitle: 'Кот Пифагор · ЕГЭ/ОГЭ',
    basePrice: 890,
    oneTime: false,
    features: ['Интерактивные лекции и быстрые ответы', 'Банк заданий и контрольные', '300 сообщений маскоту/мес', '30 проверок ч.2 · 25 мин голоса'],
    pro: false
  },
  {
    id: 'inf_1m',
    code: 'inf_1m',
    title: 'Информатика · 1 мес',
    subtitle: 'Бобёр Байт · ЕГЭ/ОГЭ',
    basePrice: 890,
    oneTime: false,
    features: ['Интерактивные лекции и быстрые ответы', 'Python-тренажёр и контрольные', '300 сообщений маскоту/мес', '30 проверок ч.2 · 25 мин голоса'],
    pro: false
  },
  {
    id: 'bundle_1m',
    code: 'bundle_1m',
    title: 'PRO · 2 предмета · 1 мес',
    subtitle: 'Математика + Информатика · 30 дней',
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
    code: 'from functools import lru_cache\n\nT = 30\n@lru_cache(None)\ndef f(s):\n    if s >= T: return 0\n    nxt = [f(s + 1), f(s * 2)]\n    if any(x == 0 for x in nxt): return 1\n    if all(x == 1 for x in nxt): return -1\n    if any(x == -1 for x in nxt): return 2\n    return -2 if all(x in (1, 2) for x in nxt) else 99\n\nprint("L1:", [s for s in range(1, T) if f(s) == -1])\nprint("W2:", [s for s in range(1, T) if f(s) == 2])'
  }
];

// =========================================================================
// State
// =========================================================================
const state = {
  token: sessionStorage.getItem(TOKEN_KEY) || localStorage.getItem(TOKEN_KEY) || '',
  user: null,
  tab: 'today',
  authMode: 'login',
  authAgeCategory: '',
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
  lectureTranscriptOpen: false,
  lectureResumeIdx: null,
  lectureDurations: [],
  lectureBoardStep: 0,
  mascotState: 'idle',
  qaOpen: false,
  qaAnswer: null,
  qaLoading: false,
  segCheckResult: null,
  segCheckAttempts: {},
  segTransferResult: {},
  segHintOpen: {},
  ttsWithdrawnNotice: null,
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
  part2Draft: {statement:'', solution:'', max_points:2},
  part2FromOcr: false,
  part2OcrConfirmed: false,
  // Personal route & AI transition guard
  routeEditOpen: false,
  routeSwapStepId: null,
  transitionModal: null,
  transitionPromptedTopics: {},
  // Onboarding wizard (first login)
  onboardingOpen: false,
  onboardingDismissed: false,
  onboardingStep: 1,
  obExamType: 'ege',
  obSubjects: ['math', 'inf'],
  obTarget: 80,
  obExamDate: '',
  obIntensity: 'normal',
  obDiagTasks: [],
  obDiagAnswers: {},
  obLoading: false,
  // Mistakes journal tab
  mistakesData: null,
  mistakesFilters: { status: 'all', subject: '' },
  mistakeAttempts: {},
  // Bookmarks / Personal notes (Task 3)
  bookmarks: [],
  bookmarkKeys: [],
  bookmarkFilter: 'all',
  // Auth UI state (BS-04, BS-10, BS-11, BS-18)
  authResetOpen: false,
  authRole: 'student',
  authGrade: 11,
  authExam: 'ege',
  authTarget: 80,
  authDiagDraft: null,
  // Bank practice series (BS-14)
  bankSeries: null,
  // Tutor TTS (Task 5a)
  tutorSpeakingIdx: null,
  // Control work / test
  activeTest: null,
  testAnswers: {},
  testResult: null,
  // Mock exams
  examHistory: [],
  examOpen: [],
  examSaveStatus: "",
  examDraftConflict: false,
  activeExam: null,
  examAnswers: {},
  examCurrentIdx: 0,
  examElapsedSec: 0,
  examSubmitting: false,
  examResult: null,
  // Bank
  bankFilters: { exam_type: '', subject: '', topic_id: '', difficulty: '', status: 'all' },
  bankTasks: [],
  bankTotalCount: null,
  bankDrafts: {},
  bankHints: {},
  bankAttempts: {},
  issueDraft: null,
  myIssues: [],
  segTransferResult: null,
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
  adminInventory: null,
  adminNpdFinance: null,
  routeWhyOpen: {},
  adminFamilies: [],
  adminSelectedFamily: null,
  adminFamilyDetail: null,
  adminFamilyLoading: false,
  adminFamilyBasisType: 'self_created',
  adminIssues: [],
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

let examTimerId = null;
let examSaveTimer = null;
let examSavePromise = null;

function examElapsedNow() {
  const exam = state.activeExam;
  if (!exam) return 0;
  return Math.min(Number(exam.time_limit_sec), (exam._elapsedBase || 0) +
    Math.floor(Math.max(0, performance.now() - (exam._clockBase || performance.now())) / 1000));
}

function updateExamSaveStatus(message) {
  state.examSaveStatus = message;
  const label = document.getElementById('exam-save-status');
  if (label) label.textContent = message;
}

function cacheExamDraft() {
  if (!state.activeExam) return;
  _saveDraftMap(`bsp_exam_draft_${state.activeExam.exam_id}`, {
    revision: state.activeExam.draft_revision, answers: state.examAnswers
  });
}

async function persistExamDraft() {
  clearTimeout(examSaveTimer);
  if (examSavePromise) { await examSavePromise; return persistExamDraft(); }
  const exam = state.activeExam;
  if (!exam || state.examResult || state.examDraftConflict) return false;
  if (examElapsedNow() >= exam.time_limit_sec) return true;
  const snapshot = JSON.stringify(state.examAnswers);
  const answers = (exam.tasks || []).map(t => ({task_id: t.id, answer: String(state.examAnswers[t.id] || '')}));
  updateExamSaveStatus('Сохраняем ответы…');
  examSavePromise = api(`/api/exams/${exam.exam_id}/draft`, {method: 'PUT', body: {
    answers, expected_revision: exam.draft_revision
  }}).then(data => {
    if (state.activeExam !== exam) return false;
    exam.draft_revision = data.draft_revision;
    exam._elapsedBase = data.elapsed_sec; exam._clockBase = performance.now();
    cacheExamDraft();
    updateExamSaveStatus('Ответы сохранены на сервере');
    if (JSON.stringify(state.examAnswers) !== snapshot) scheduleExamSave();
    return true;
  }).catch(error => {
    if (state.activeExam !== exam) return false;
    state.examDraftConflict = error.status === 409;
    updateExamSaveStatus(error.status === 409
      ? 'Конфликт или истекло время. Нажмите «Загрузить сохранённое».'
      : 'Нет связи: ответы пока только в этой вкладке. Нажмите «Повторить сохранение».');
    return false;
  }).finally(() => { examSavePromise = null; });
  return examSavePromise;
}

function scheduleExamSave() {
  cacheExamDraft();
  updateExamSaveStatus('Есть несохранённые изменения');
  clearTimeout(examSaveTimer);
  examSaveTimer = setTimeout(() => persistExamDraft(), 400);
}

function activateExam(data, useLocal = true) {
  stopSpeech(); stopExamTimer(); clearTimeout(examSaveTimer);
  state.activeExam = {...data, _elapsedBase: data.elapsed_sec || 0, _clockBase: performance.now()};
  state.examAnswers = {...(data.answers || {})};
  const local = useLocal ? _loadDraftMap(`bsp_exam_draft_${data.exam_id}`) : {};
  const sameRevision = local.revision === data.draft_revision && local.answers;
  if (sameRevision && !data.expired) state.examAnswers = {...state.examAnswers, ...local.answers};
  state.examElapsedSec = data.elapsed_sec || 0;
  state.examCurrentIdx = 0; state.examSubmitting = false; state.examResult = null;
  state.examDraftConflict = false; state.tab = 'exams';
  state.examSaveStatus = data.expired
    ? 'Время вышло: будут проверены только ответы, сохранённые до окончания времени.'
    : 'Восстановлены ответы и время с сервера';
  render(); startExamTimer();
  if (sameRevision && !data.expired) scheduleExamSave();
}

async function resumeMockExam(id, useLocal = true) {
  try { activateExam(await api(`/api/exams/${encodeURIComponent(id)}`), useLocal); }
  catch (error) { toast(error.message || 'Не удалось восстановить пробник', 'error'); }
}

window.addEventListener('online', () => {
  if (state.activeExam && !state.examResult && !state.examDraftConflict) persistExamDraft();
});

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
    state.examElapsedSec = examElapsedNow();
    updateExamTimerDOM();
    if (limit - state.examElapsedSec <= 0) {
      stopExamTimer();
      submitActiveExam(true);
    }
  }, 1000);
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
  const xTotal = res.headers.get('X-Total-Count');
  if (xTotal !== null && xTotal !== '') {
    state.lastTotalCount = Number(xTotal);
  }
  return data;
}

function clampTargetScore(examType, val) {
  const isOge = String(examType || '').toLowerCase() === 'oge';
  const n = Number(val);
  if (isOge) {
    if (!Number.isFinite(n)) return 4;
    return Math.min(5, Math.max(3, Math.round(n)));
  }
  if (!Number.isFinite(n)) return 80;
  return Math.min(100, Math.max(40, Math.round(n)));
}

function renderTaskAnswerInput(task, inputAttrs, placeholderText = 'Введи ответ') {
  const atype = String(task?.answer_type || '').toLowerCase();
  if (atype === 'ordered_tuple' || atype === 'ordered_pair') {
    const val = String(inputAttrs?.value || '');
    const parts = val.split(';').map((s) => s.trim());
    const xv = parts[0] || '';
    const yv = parts[1] || '';
    const tid = esc(task.id);
    const scope = esc(inputAttrs?.scope || 'bank');
    return `
      <div class="tuple-inputs" data-tuple-wrap="${scope}-${tid}" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;flex:1;min-width:210px">
        <label class="xs muted" style="display:inline-flex;align-items:center;gap:4px"><b>x</b><input type="text" data-tuple-x="${scope}-${tid}" value="${esc(xv)}" placeholder="x" style="width:90px;padding:8px 10px;border:1.5px solid var(--line2);border-radius:10px;background:var(--bg)"></label>
        <label class="xs muted" style="display:inline-flex;align-items:center;gap:4px"><b>y</b><input type="text" data-tuple-y="${scope}-${tid}" value="${esc(yv)}" placeholder="y" style="width:90px;padding:8px 10px;border:1.5px solid var(--line2);border-radius:10px;background:var(--bg)"></label>
        <input type="hidden" name="${esc(inputAttrs?.name || 'answer')}" ${inputAttrs?.extraAttr || ''} data-tuple-hidden="${scope}-${tid}" value="${esc(val)}">
      </div>`;
  }
  return `<input type="text" name="${esc(inputAttrs?.name || 'answer')}" ${inputAttrs?.extraAttr || ''} value="${esc(inputAttrs?.value || '')}" placeholder="${esc(placeholderText)}" class="${esc(inputAttrs?.cls || '')}" ${inputAttrs?.style ? `style="${inputAttrs.style}"` : ''} ${inputAttrs?.required ? 'required' : ''}>`;
}

function saveSession(token, user) {
  state.token = token;
  if (user) state.user = user;
  if (state.idOptions?.beta) { sessionStorage.setItem(TOKEN_KEY, token); localStorage.removeItem(TOKEN_KEY); }
  else localStorage.setItem(TOKEN_KEY, token);
}

function clearSession() {
  document.getElementById('guest-player')?.close();
  if(state.idOptions?.beta && state.user?.id) {
    const marker=`:beta:${state.user.id}:`;
    for(const store of [localStorage,sessionStorage]) {
      try {for(const key of Object.keys(store))if(key.includes(marker))store.removeItem(key);}catch(_e){}
    }
  }
  clearTimeout(examSaveTimer);
  state.examOpen = [];
  state.bankTasks = [];
  state.bankAttempts = {};
  state.bankDrafts = {};
  state.bankHints = {};
  stopSpeech();
  stopExamTimer();
  state.idRegistration = null;
  state.authMode = 'login';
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
  state.part2Draft = {statement:'', solution:'', max_points:2};
  state.part2PhotoB64 = null; state.part2PhotoPreview = null; state.part2Result = null;
  state.part2FromOcr = false; state.part2OcrConfirmed = false; state.part2Busy = false;
  localStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(TOKEN_KEY);
  state.children = []; state.familyRequests = []; state.notifications = []; state.unreadNotifs = 0;
  state.tutorHistory = []; state.bookmarks = []; state.bookmarkKeys = []; state.bankSeries = null;
  state.testAnswers = {}; state.bonuses = null; state.adminLeads = []; state.adminOverview = null;
  state.betaAccounts = []; state.betaInvites = []; state.betaSpend = null; state.betaErasures = []; state.betaOperations = null; state.betaIssuedCode = null; state.betaRecoveryCode = null;
  state.onboardingDismissed = false; state.onboardingOpen = false; state.transitionModal = null;
  state.assistantOpen = false; state.notifOpen = false;
  document.getElementById('context-feedback')?.remove();
  document.getElementById('guest-player')?.remove();
  if (state.idOptions?.beta) history.replaceState(null, '', location.pathname);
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

function _buildSubtitleCues(text, precomputed = null) {
  if (Array.isArray(precomputed) && precomputed.length) {
    return precomputed.map((c) => ({
      text: String(c.text || ''),
      startPct: Number(c.start_pct ?? c.startPct ?? 0),
      endPct: Number(c.end_pct ?? c.endPct ?? 100)
    })).filter((c) => c.text);
  }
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
  const cues = _buildSubtitleCues(_segSpeechText(seg), seg?._calSubtitles || seg?.subtitle_cues);
  if (!cues.length) return { text: '', idx: 0, total: 0 };
  const pct = Math.max(0, Math.min(100, Number(segPct) || 0));
  for (let i = 0; i < cues.length; i++) {
    if (pct <= cues[i].endPct || i === cues.length - 1) {
      return { text: cues[i].text, idx: i, total: cues.length };
    }
  }
  return { text: cues[0].text, idx: 0, total: cues.length };
}

const LEC_POS_KEY = 'bezshpor_lec_pos_v1';
function userStorageKey(key) { return state.idOptions?.beta ? `${key}:beta:${state.user?.id || 'guest'}:${state.user?.session_version || 0}` : key; }
function _getSavedLecturePos(topicId) {
  if (!topicId) return 0;
  try {
    const map = JSON.parse(localStorage.getItem(userStorageKey(LEC_POS_KEY)) || '{}');
    const v = Number(map[String(topicId)] || 0);
    return Number.isInteger(v) && v > 0 ? v : 0;
  } catch { return 0; }
}
function _saveLecturePos(topicId, segIdx, totalSegs) {
  if (!topicId) return;
  try {
    const map = JSON.parse(localStorage.getItem(userStorageKey(LEC_POS_KEY)) || '{}');
    if (segIdx > 0 && segIdx < totalSegs) map[String(topicId)] = segIdx;
    else delete map[String(topicId)];
    localStorage.setItem(userStorageKey(LEC_POS_KEY), JSON.stringify(map));
  } catch { /* ignore */ }
}

function _saveDraftMap(key, obj) {
  try { sessionStorage.setItem(userStorageKey(key), JSON.stringify(obj || {})); } catch { /* ignore */ }
}
function _loadDraftMap(key) {
  try {
    const raw = sessionStorage.getItem(userStorageKey(key));
    return raw ? (JSON.parse(raw) || {}) : {};
  } catch { return {}; }
}
function _clearDraftMap(key) {
  try { sessionStorage.removeItem(userStorageKey(key)); } catch { /* ignore */ }
}

function renderAnswerQuickPad(kind = 'math') {
  const chips = kind === 'inf'
    ? [['−', '−'], [',', ','], ['; ', '; ']]
    : [['−', '−'], [',', ','], ['/', '/'], ['; ', '; '], ['√', '√'], ['π', 'π']];
  const hint = kind === 'inf'
    ? 'Числа и строки — без лишних пробелов'
    : 'Дробь или десятичное: 0,5 или 1/2';
  return `
    <div class="ans-quick-pad" data-ans-pad>
      <div class="ans-qp-chips">
        ${chips.map(([lbl, val]) => `<button type="button" class="ans-qp-btn" data-insert-sym="${esc(val)}" title="Вставить «${esc(lbl)}»">${esc(lbl)}</button>`).join('')}
      </div>
      <span class="ans-qp-hint">${esc(hint)}</span>
    </div>`;
}

let _lecSyncRaf = 0;
function _stopLectureSyncLoop() {
  if (_lecSyncRaf) {
    try { cancelAnimationFrame(_lecSyncRaf); } catch { /* ignore */ }
    _lecSyncRaf = 0;
  }
}
function _startLectureSyncLoop() {
  _stopLectureSyncLoop();
  if (typeof requestAnimationFrame !== 'function') return;
  const tick = () => {
    if (!currentAudio || currentAudio.paused || currentAudio.ended || !state.lecturePlaying) {
      _lecSyncRaf = 0;
      return;
    }
    state.lecturePausedAt = currentAudio.currentTime || 0;
    updateLectureProgressDOM();
    _lecSyncRaf = requestAnimationFrame(tick);
  };
  _lecSyncRaf = requestAnimationFrame(tick);
}
const ttsBlobCache = new Map();
const ttsTimingsCache = new Map();

function _decodeTtsTimingsHeader(raw) {
  if (!raw || typeof raw !== 'string') return null;
  try {
    let b64 = raw.replace(/-/g, '+').replace(/_/g, '/');
    while (b64.length % 4) b64 += '=';
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const txt = new TextDecoder('utf-8').decode(bytes);
    const parsed = JSON.parse(txt);
    if (parsed && Number(parsed.d) > 0 && Array.isArray(parsed.c) && parsed.c.length) return parsed;
  } catch { /* ignore malformed header */ }
  return null;
}

function _vowelWeightRatio(chunkText, matchIdx) {
  const s = String(chunkText || '');
  const isV = (ch) => /[аеёиоуыэюя]/i.test(ch);
  let total = 0;
  let before = 0;
  for (let i = 0; i < s.length; i++) {
    const w = isV(s[i]) ? 1 : (/[а-яёa-z]/i.test(s[i]) ? 0.16 : 0.12);
    total += w;
    if (i < matchIdx) before += w;
  }
  return total > 0 ? Math.max(0, Math.min(1, before / total)) : 0;
}

function _syncText(value) {
  return String(value || '').toLowerCase().replace(/ё/g, 'е')
    .replace(/[\u0301+]/g, '').replace(/[^а-яa-z0-9]+/g, ' ').trim();
}

function _findNormPhraseMs(phrases, chunks, minMs = 0, maxMs = Infinity) {
  const keys = (Array.isArray(phrases) ? phrases : [phrases]).map(_syncText).filter(Boolean);
  // Keep the original text for time estimation; number words are longer than digits.
  const numbers = ['ноль','один','два','три','четыре','пять','шесть','семь','восемь','девять','десять'];
  for (const key of keys.slice()) {
    const spoken = key.replace(/\b(10|[0-9])\b/g, n => numbers[Number(n)]);
    if (spoken !== key) keys.push(spoken);
  }
  if (!keys.length || !Array.isArray(chunks)) return -1;
  for (let i = 0; i < chunks.length; i++) {
    const [start, end, raw] = chunks[i];
    if (end < minMs || start > maxMs) continue;
    const text = _syncText(raw);
    // A phrase may straddle two MP3 chunks. Only count starts in this chunk.
    const joined = ' ' + text + ' ' + _syncText(chunks[i + 1]?.[2]) + ' ';
    let earliest = Infinity;
    for (const key of keys) {
      const needle = ' ' + key + ' ';
      for (let pos = joined.indexOf(needle); pos >= 0 && pos < text.length;
           pos = joined.indexOf(needle, pos + 1)) {
        const ms = start + _vowelWeightRatio(text, pos) * (end - start);
        if (ms >= minMs && ms <= maxMs) earliest = Math.min(earliest, ms);
      }
    }
    if (Number.isFinite(earliest)) return Math.round(earliest);
  }
  return -1;
}

// A spoken fraction is not a literal reading of its TeX. Match the actual
// narration, with a separate start for the line and for each highlighted term.
function _spokenBoardPlan(id) {
  switch (id) {
    case 'math-2-s1': return [['физический смысл'], ['геометрический смысл'], ['если касательная идёт вверх']];
    case 'math-2-s2': return [['первая производная любой константы'], ['третья производная квадратного'], ['четвёртая производная дроби']];
    case 'math-2-s3': return [['производная суммы'], ['возьмём пример'], ['вот и весь ответ']];
    case 'math-2-s4': return [['производная произведения'], ['производная частного'], ['обрати особое внимание на знак']];
    case 'math-2-s7': return [['но если дан график производной'], ['выше оси икс'], ['ниже оси икс'], ['а точки экстремума']];
    case 'math-7-s2': return [['по теореме пифагора'], ['по нему зная синус'], ['знак плюс или минус']];
    case 'math-7-s3': return [['пи радиан'], ['пи на четыре'], ['удобно помнить']];
    case 'math-7-s5': return [['синус двойного угла'], ['у косинуса двойного угла'], ['два косинус квадрат минус один']];
    case 'math-7-s6': return [['когда мы решаем уравнение'], ['когда решаем синус икс'], ['и вторая точка'], ['всегда проверяй модуль']];
    case 'math-7-ex3': return [['выполняем по шагам'], ['при ка равно'], ['итоговый ответ']];
    case 'inf-7-s2': return [['не менее т камней'], ['больше т камней']];
    case 'oge-inf-1-s2': return [['первая восьмибитная'], ['вторая шестнадцатибитная'], ['третья тридцатидвухбитная']];
    case 'oge-math-1-s1': return [
      ['возьмём одну вторую', ['одну вторую', '1/2'], ['плюс одну треть', '+ 1/3']],
      ['первую дробь домножаем', ['первую дробь', '(1 · 3)/(2 · 3)'], ['а вторую', '(1 · 2)/(3 · 2)']],
      ['получаем три шестых', ['три шестых', '3/6'], ['плюс два шестых', '+ 2/6']],
      ['теперь складываем', ['теперь складываем', '(3 + 2)/6'], ['ответ пять шестых', '5/6']],
    ];
    case 'oge-math-1-s2': return [
      ['разберём пример', ['три четвёртых', '3/4'], ['разделить на', 'деление'],
        ['девять восьмых', '9/8'], ['получаем три четвёртых', '3/4'],
        ['умножить на восемь', 'умножение'], ['восемь девятых', '8/9']],
      ['сокращаем три и девять', ['сокращаем три и девять', '(3 · 8)/(4 · 9)']],
      ['в числителе остаётся', ['в числителе остаётся', '(1 · 2)/(1 · 3)'], ['итого две третьих', '2/3']],
    ];
    // Entries follow visual order. Null marks a symbol with no spoken cue.
    case 'oge-math-1-s3': return [
      ['корень из а умножить', ['корню из произведения','√(ab)'], ['корень из а','√a'], ['на корень из бэ','√b'], null],
      ['корень из дроби', ['корень из дроби','√(a/b)'], ['дроби из корней','√a / √b'], null],
      ['а вот корень из суммы', ['корень из девяти','√(9 + 16)'], ['корень из двадцати пяти','√25'], ['то есть пять','5'], ['не три','≠ √9'], ['плюс четыре','+ √16']],
    ];
    case 'oge-math-1-s4': return [
      ['при умножении степеней', ['при умножении','aᵐ · aⁿ'], ['показатели складываются','aᵐ⁺ⁿ'], ['при делении','aᵐ / aⁿ'], ['вычитаются','aᵐ⁻ⁿ']],
      ['при возведении степени', ['при возведении степени','(aᵐ)ⁿ = aᵐ·ⁿ']],
      ['любое ненулевое число', ['отрицательный показатель','a⁻ⁿ'], ['в знаменатель дроби','1 / aⁿ'], ['в нулевой степени','a⁰'], ['равно единице','1'], null],
    ];
    case 'oge-math-1-s5': return [
      ['сначала товар стоил', ['сначала товар стоил','100 ₽'], ['затем подорожал','+20 ₽'], ['новая цена','120 ₽'], null],
      ['а потом дали скидку', ['а потом дали скидку','20% от 120'], ['новой цены сто двадцать','120'], null, null, ['это двадцать четыре','24 ₽'], null],
      ['итоговая цена', null, null, ['девяносто шесть','96 ₽'], null, ['а не сто','не 100 ₽']],
    ];
    case 'oge-math-1-s6': return [
      ['две третьих плюс', ['две третьих плюс','2/3 + 1/6'], null, null],
      ['общий знаменатель', ['первую дробь умножаем','(2 · 2)/6 + 1/6'], null, null],
      ['получаем четыре шестых', ['получаем четыре шестых','(4 + 1)/6'], null, null, ['равно пять шестых','5/6'], null, ['обыкновенную дробь двадцать','24/10']],
      ['умножаем пять шестых', ['умножаем пять шестых','(5 · 24)/(6 · 10)'], ['четыре разделить','4/2'], ['ровно два','2']],
    ];
    case 'oge-math-1-s7': return [
      ['корень из выражения', ['корень из выражения','√((2⁶ · 3⁴)/5²)'], null],
      ['вместо этого разделим', ['вместо этого разделим','Делим показатели на два'], ['выйдет два в третьей','(2³ · 3²)/5']],
      ['в числителе считаем', ['восемь умножить','(8 · 9)/5'], ['равно семьдесят два','72/5']],
      ['делим семьдесят два', null, ['делим семьдесят два','144/10'], ['получаем четырнадцать','14,4'], null],
    ];
    default: return null;
  }
}

// Rows can share a phrase or be read out of display order. A reference
// formula with no narration stays visible without getting a timed spotlight.
function _spokenWordPct(text, offset) {
  const prefix = _syncText(text.slice(0, offset));
  return Math.min(100, 100 * _vowelWeightRatio(_syncText(text), prefix ? prefix.length + 1 : 0) + 0.001);
}

function _narratedRows(anchors, chunks, totalMs) {
  if (!anchors.length || !anchors.every(a => 'narration' in a)) return null;
  const starts = anchors.map(a => a.narration === null ? null :
    _findNormPhraseMs([a.narration], chunks, 0, totalMs));
  if (starts.some(ms => ms < 0) || !starts.some(Number.isFinite)) return null;
  return starts.map(ms => ms === null ? 101 : Math.min(99.99, ms * 100 / totalMs));
}

function _boardStepAt(cues, pct) {
  let best = -1;
  let step = 0;
  cues.forEach((start, i) => {
    if (start <= pct && start > best) {
      best = start;
      step = i;
    }
  });
  return step;
}

function _calibrateBoardAndSubtitlesToTimings(seg, timings) {
  if (!seg || !timings || !Number(timings.d) || !Array.isArray(timings.c) || !timings.c.length) return;
  const totalMs = Number(timings.d);
  const chunks = timings.c;
  const msToPct = (ms) => Math.round(Math.max(0, Math.min(99.5, (ms / totalMs) * 100)) * 10) / 10;

  // Map estimated speech positions to measured audio even for lines without a verbal anchor.
  const weights = chunks.map(c => Math.max(1, (_syncText(c[2]).match(/[аеиоуыэюяaeiou]/g) || []).length));
  const sum = weights.reduce((n, w) => n + w, 0);
  const measuredPct = pct => {
    let target = sum * Number(pct || 0) / 100;
    for (let i = 0; i < chunks.length; i++) {
      const [start, end] = chunks[i];
      if (target <= weights[i]) return msToPct(start + (end - start) * target / weights[i]);
      target -= weights[i];
    }
    return 99;
  };

  // 1. Calibrate subtitle_cues to real measured MP3 chunk boundaries
  if (Array.isArray(seg.subtitle_cues) && seg.subtitle_cues.length) {
    let lastStart = 0;
    let cursorMs = 0;
    seg._calSubtitles = seg.subtitle_cues.map((c, i) => {
      const key = String(c.norm || c.text || '').toLowerCase().slice(0, 26).trim();
      const shortKey = key.split(/\s+/).slice(0, 3).join(' ');
      let hitMs = _findNormPhraseMs([key, shortKey], chunks, cursorMs, totalMs);
      let sPct = i === 0 ? 0 : (hitMs >= 0 ? msToPct(hitMs) : measuredPct(c.start_pct));
      if (hitMs >= 0) cursorMs = Math.max(cursorMs, hitMs + 1);
      sPct = Math.max(lastStart, Math.min(98.5, sPct));
      lastStart = sPct;
      return { text: c.text, start_pct: sPct, end_pct: Number(c.end_pct || 100) };
    });
    for (let i = 0; i < seg._calSubtitles.length; i++) {
      seg._calSubtitles[i].end_pct = i === seg._calSubtitles.length - 1
        ? 100
        : Math.max(seg._calSubtitles[i].start_pct + 0.4, seg._calSubtitles[i + 1].start_pct);
    }
  }

  // 2. Calibrate line_cues & intro_end_pct from measured MP3 chunks
  const plan = _spokenBoardPlan(seg.id);
  const anchors = plan
    ? plan.map(([phrase], i) => ({...seg.line_anchors?.[i], phrases: [phrase]}))
    : seg.line_anchors || [];
  const calLinePcts = [];
  const narrated = !plan && _narratedRows(anchors, chunks, totalMs);
  if (narrated) {
    calLinePcts.push(...narrated);
    seg._calIntroEndPct = Math.min(...narrated);
    seg._calLineCues = calLinePcts;
  } else if (anchors.length) {
    let cursorMs = 0;
    const matches = anchors.map(a => {
      const phrases = Array.isArray(a.phrases) ? a.phrases : [];
      const hitMs = phrases.length ? _findNormPhraseMs(phrases, chunks, cursorMs, totalMs) : -1;
      if (hitMs >= 0) cursorMs = hitMs + 200;
      return hitMs;
    });
    seg._calIntroEndPct = matches[0] >= 0 ? msToPct(matches[0]) : measuredPct(seg.intro_end_pct);
    calLinePcts.push(0);
    // Keep unspoken rows between the surrounding spoken cues. Prefer a
    // nearby sentence break to switching halfway through a spoken word.
    const breaks = chunks.slice(1).flatMap(([start], i) =>
      /[.!?…]\s*$/.test(chunks[i][2]) ? [msToPct(start)] : []);
    let prev = seg._calIntroEndPct;
    for (let i = 1; i < anchors.length; i++) {
      let pct = msToPct(matches[i]);
      if (matches[i] < 0) {
        const next = matches.findIndex((ms, j) => j > i && ms >= 0);
        const end = next < 0 ? 100 : msToPct(matches[next]);
        const gap = (end - prev) / ((next < 0 ? anchors.length : next) - i + 1);
        const target = prev + gap;
        const nearby = breaks.filter(p => Math.abs(p - target) < gap * 0.4);
        pct = nearby.sort((a,b) => Math.abs(a-target) - Math.abs(b-target))[0] ?? target;
      }
      prev = Math.round(Math.min(99.5 - 0.3 * (anchors.length - i - 1), Math.max(prev + 0.3, pct)) * 10) / 10;
      calLinePcts.push(prev);
    }
    seg._calLineCues = calLinePcts;
  }

  let words = null;
  if (seg.id === 'oge-inf-1-ex1') {
    const starts = ['первое слово', 'затем пробел', 'дальше союз', 'еще один', 'последнее слово',
      'в словах', 'между словами', 'на каждую', 'всего десять'];
    const marks = starts.map(prefix => _findNormPhraseMs([prefix], chunks, 0, totalMs));
    if (marks.every((v, i) => v >= 0 && (!i || v > marks[i-1]))) {
      words = marks.map(ms => ms * 100 / totalMs);
      // Keep the measured start of "первое слово" so a click skips the introduction.
      seg._calIntroEndPct = words[0];
      calLinePcts.splice(0, calLinePcts.length, words[0], ...words.slice(5));
      seg._calLineCues = calLinePcts;
    }
  }

  // 3. Apply calibrated line cues & token cues directly to live board DOM if mounted
  const board = document.getElementById('lecture-visual-board');
  if (!board) return;
  if (calLinePcts.length) {
    board.dataset.cues = JSON.stringify(calLinePcts);
  }
  const lineEls = board.querySelectorAll('.vb-line');
  board.toggleAttribute('data-narrated', Boolean(narrated));
  lineEls.forEach((lineEl, li) => {
    if (narrated) lineEl.dataset.spokenAt = String(calLinePcts[li]);
    else delete lineEl.dataset.spokenAt;
    const toks = lineEl.querySelectorAll('[data-vb-tok]');
    if (!toks.length) return;
    if (seg.id === 'oge-inf-1-ex1' && li === 0) {
      toks.forEach((tk, i) => tk.setAttribute('data-tok-pct', String(words?.[i] ?? 101)));
      return;
    }
    if (narrated && (narrated[li] > 100 || narrated.indexOf(narrated[li]) !== narrated.lastIndexOf(narrated[li]))) {
      toks.forEach(tk => {
        tk.setAttribute('data-row-only', '');
        tk.dataset.tokPct = String(narrated[li]);
      });
      return;
    }
    const lineStartPct = narrated ? narrated[li] : li === 0
      ? Math.max(0, Number(seg._calIntroEndPct ?? seg.intro_end_pct ?? 0))
      : Number(calLinePcts[li] ?? seg.line_cues?.[li] ?? 0);
    const nextLinePct = narrated ? Math.min(100, ...narrated.filter(p => p > lineStartPct))
      : li + 1 < calLinePcts.length
      ? Number(calLinePcts[li + 1])
      : (li + 1 < (seg.line_cues || []).length ? Number(seg.line_cues[li + 1]) : 100);
    const minMs = (lineStartPct / 100) * totalMs;
    const maxMs = (nextLinePct / 100) * totalMs;

    if (plan?.[li]) {
      // If the renderer changed the term count, highlight just the current row.
      const terms = plan[li].slice(1);
      const from = Math.max(0, minMs - totalMs * 0.0006);
      const positions = terms.map(term => term
        ? _findNormPhraseMs([term[0]], chunks, from, maxMs) : Infinity);
      const aligned = terms.length === toks.length && positions.every(ms => ms >= 0);
      toks.forEach((tk, i) => {
        tk.dataset.tokPct = String(aligned ? (terms[i] ? msToPct(positions[i]) : 101) : lineStartPct);
        tk.toggleAttribute('data-row-only', !aligned);
        if (aligned && terms[i]) tk.title = tk.dataset.tokLabel = terms[i][1];
      });
      return;
    }
    // A fixed delay between unmatched symbols races ahead of the narration.
    // Keep the row in focus unless every symbol has an ordered spoken cue.
    let cursorMs = Math.max(0, minMs - totalMs * 0.0005);
    const positions = Array.from(toks, tk => {
      const phrase = tk.getAttribute('data-tok-match');
      const hit = phrase ? _findNormPhraseMs([phrase], chunks, cursorMs, maxMs) : -1;
      if (hit >= 0) cursorMs = hit + 80;
      return hit;
    });
    const aligned = positions.every(ms => ms >= 0 && ms < maxMs);
    toks.forEach((tk, i) => {
      tk.toggleAttribute('data-row-only', !aligned);
      tk.dataset.tokPct = String(aligned ? Math.max(lineStartPct, msToPct(positions[i])) : lineStartPct);
    });
  });
  board.dataset.introUntil = String(plan || narrated || words ? seg._calIntroEndPct : 0);
  board.dataset.hwCal = '1';
}
let currentAudio = null;
let lectureUtterance = null;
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
  _stopLectureSyncLoop();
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
    lectureUtterance = null;
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  } catch { /* ignore */ }
  state.speaking = false;
  state.lecturePlaying = false;
  state.lectureLoadingAudio = false;
  state.lecturePausedAt = 0;
  if (state.mascotState === 'speaking') state.mascotState = 'idle';
  updateMascotDOM();
}

function lectureAudioKey(mascot, segmentId, text) {
  return [mascot, segmentId || '', String(text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 1500)].join(':');
}

async function fetchSegmentAudioUrl(text, mascot, signal, lectureSegmentId = null) {
  const clean = String(text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 1500);
  if (!clean) return null;
  const key = lectureAudioKey(mascot, lectureSegmentId, text);
  if (!state.activeTopic?.requiresAudioRelease && ttsBlobCache.has(key)) return ttsBlobCache.get(key);
  if (!state.token) return null;
  const body = { text: clean, mascot };
  if (lectureSegmentId) body.lecture_segment_id = String(lectureSegmentId);
  const resp = await fetch('/api/tts', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${state.token}`
    },
    body: JSON.stringify(body),
    signal
  });
  if (resp.status === 403) {
    let detail = 'Материал обновляется / отозван на проверку, озвучка остановлена.';
    try {
      const errData = await resp.json();
      if (errData && errData.detail) detail = String(errData.detail);
    } catch (_) {}
    const err = new Error(detail);
    err.code = 'TTS_WITHDRAWN';
    throw err;
  }
  if (!resp.ok) return null;
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const timings = _decodeTtsTimingsHeader(resp.headers.get('X-TTS-Timings'));
  if (!resp.headers.get('Cache-Control')?.includes('no-store')) ttsBlobCache.set(key, url);
  if (timings) ttsTimingsCache.set(key, timings);
  return url;
}

function prefetchNextSegment(topic, currentIdx) {
  if (!topic || !state.token || topic.requiresAudioRelease) return;
  const segs = getSegments(topic);
  const next = segs[currentIdx + 1];
  if (!next) return;
  const text = _segSpeechText(next);
  const mascot = _segMascot(topic);
  fetchSegmentAudioUrl(text, mascot, undefined, next.id).catch(() => { /* silent prefetch */ });
}

function _speakBrowserFallback(clean, onDone) {
  if (state.activeTopic?.requiresAudioRelease) {
    stopSpeech();
    updateMascotDOM();
    toast('Озвучка сейчас недоступна.', 'warning');
    return;
  }
  if (!('speechSynthesis' in window)) {
    state.speaking = false;
    state.lecturePlaying = false;
    state.lectureLoadingAudio = false;
    state.mascotState = 'idle';
    updateMascotDOM();
    toast('Озвучка speechSynthesis не поддерживается вашим браузером', 'warning');
    return;
  }
  const utter = new SpeechSynthesisUtterance(clean.replace(/(?<!\p{L})[ое]гэ(?!\p{L})/giu, word => word[0].toLowerCase() + ' гэ э́'));
  utter.lang = 'ru-RU';
  utter.rate = state.lectureSpeed || 1;
  try {
    const voices = window.speechSynthesis.getVoices() || [];
    const ru = voices.find((v) => v.lang && v.lang.toLowerCase().startsWith('ru') && (!state.idOptions?.beta || v.localService));
    if (ru) utter.voice = ru;
    else if (state.idOptions?.beta) { stopSpeech(); updateMascotDOM(); toast('Локальный русский голос недоступен. Читайте текст лекции.', 'warning'); return; }
  } catch { /* ignore */ }
  if (onDone) {
    // The browser voice has no MP3 clock. Follow actual word boundaries when available.
    currentAudio = null;
    lectureUtterance = utter;
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const duration = getLectureTimeline().segDur;
    const original = utter.text;
    const from = Math.min(0.99, state.lecturePausedAt / duration);
    let offset = 0;
    if (from) {
      for (const word of original.matchAll(/\S+/gu)) {
        if (_spokenWordPct(original, word.index) > from * 100 + 0.01) break;
        offset = word.index;
      }
    }
    utter.text = original.slice(offset);
    const timings = {d: duration * 1000, c: [[0, duration * 1000, original]]};
    seg._timings = timings;
    _calibrateBoardAndSubtitlesToTimings(seg, timings);
    let gotBoundary = false;
    utter.onboundary = event => {
      gotBoundary = true;
      if (lectureUtterance !== utter || !Number.isFinite(event.charIndex)) return;
      state.lecturePausedAt = duration * _spokenWordPct(original, offset + event.charIndex) / 100;
      updateLectureProgressDOM();
    };
    // Not all system voices emit word boundaries. Estimate only until the first event.
    utter.addEventListener('start', () => {
      const start = performance.now();
      const tick = now => {
        if (lectureUtterance !== utter || gotBoundary) return;
        state.lecturePausedAt = Math.min(duration, duration * from + (now - start) * utter.rate / 1000);
        updateLectureProgressDOM();
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  }
  utter.onstart = () => {
    if (onDone && lectureUtterance !== utter) return;
    state.speaking = true;
    state.lecturePlaying = true;
    state.lectureLoadingAudio = false;
    state.mascotState = 'speaking';
    updateMascotDOM();
  };
  utter.onend = () => {
    if (onDone && lectureUtterance !== utter) return;
    if (onDone) lectureUtterance = null;
    state.speaking = false;
    state.mascotState = 'idle';
    updateMascotDOM();
    if (typeof onDone === 'function') onDone();
  };
  utter.onerror = () => {
    if (onDone && lectureUtterance !== utter) return;
    if (onDone) lectureUtterance = null;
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
  const syncTime = segTime;

  const syncPct = liveDur ? Math.max(0, Math.min(100, (syncTime / liveDur) * 100)) : 0;
  const globalSec = Math.max(0, Math.min(total, (offsets[idx] || 0) + segTime));
  const globalPct = Math.max(0, Math.min(100, (globalSec / total) * 100));
  return { durs, offsets, total, segTime, segDur: liveDur, segPct, syncPct, globalSec, globalPct };
}

function _buildSpeechWeightTable(speech) {
  const s = String(speech || '');
  const len = s.length;
  const cum = new Array(len + 1);
  cum[0] = 0;
  for (let i = 0; i < len; i++) {
    const ch = s[i];
    let w = 1;
    if (ch === '.' || ch === '!' || ch === '?' || ch === '…') w = 14;
    else if (ch === ',' || ch === ';' || ch === ':' || ch === '—' || ch === '–') w = 7;
    cum[i + 1] = cum[i] + w;
  }
  return { text: s, lower: s.toLowerCase(), cum, total: Math.max(1, cum[len] || 1) };
}

function _charPosToSpeechPct(charIdx, table) {
  if (!table || !table.total) return 0;
  const safe = Math.max(0, Math.min(table.text.length, Number(charIdx) || 0));
  return Math.round((table.cum[safe] / table.total) * 1000) / 10;
}

const _PY_KEYWORDS = new Set([
  'from', 'import', 'def', 'return', 'for', 'while', 'if', 'elif', 'else',
  'in', 'and', 'or', 'not', 'pass', 'break', 'continue', 'True', 'False', 'None'
]);
const _PY_BUILTINS = new Set([
  'range', 'print', 'len', 'sum', 'min', 'max', 'any', 'all', 'lru_cache',
  'int', 'bin', 'hex', 'float', 'str', 'list', 'set', 'dict', 'replace', 'count'
]);

const _TOKEN_SYNONYMS = {
  for: ['слово for', 'цикл for', 'for', 'цикл'],
  while: ['пока внутри', 'цикл while', 'while', 'пока'],
  in: ['слово in', ' in ', 'встречается', 'перебор'],
  range: ['функция range', 'range', 'диапазон', 'последовательност'],
  print: ['команда print', 'print', 'вывед', 'вывод', 'напечата'],
  if: ['условие if', 'если ', ' if'],
  else: ['ветка else', 'иначе', 'else'],
  elif: ['elif', 'иначе если'],
  ':': ['двоеточи'],
  __indent__: ['четыре пробела', 'пробел', 'отступ', 'телом цикла', 'тело цикла'],
  '//': ['двойной слеш', 'целочисленн', 'целая часть'],
  '%': ['процент', 'остаток'],
  '==': ['равно'],
  '+=': ['прибавляем', 'увеличи', 'складываем'],
  '0': ['ноль', 'нуля', 'нулю'],
  '1': ['один', 'единиц'],
  '2': ['два', 'двух', 'двойк', 'чётн'],
  '3': ['три', 'трёх', 'тройк'],
  '4': ['четыр'],
  '5': ['пять', 'пяти', 'пятёрк'],
  '6': ['шесть', 'шести'],
  '7': ['семь', 'семи'],
  '8': ['восемь', 'восьми', 'восьмёрк'],
  '9': ['девять', 'девяти'],
  '10': ['десять', 'десяти'],
};

function _describeCodeToken(tok) {
  if (tok === '__indent__') return 'Отступ тела цикла (4 пробела)';
  if (tok === 'for') return 'for — ключевое слово цикла';
  if (tok === 'while') return 'while — цикл с условием';
  if (tok === 'in') return 'in — перебор элементов';
  if (tok === 'range') return 'range() — диапазон целых чисел';
  if (tok === 'print') return 'print() — вывод результата';
  if (tok === 'if') return 'if — проверка условия';
  if (tok === 'elif') return 'elif — доп. условие';
  if (tok === 'else') return 'else — ветка «иначе»';
  if (tok === 'def') return 'def — объявление функции';
  if (tok === 'return') return 'return — возврат ответа';
  if (tok === 'break') return 'break — досрочный выход';
  if (tok === 'continue') return 'continue — пропуск шага';
  if (tok === ':') return ': — начало блока с отступом';
  if (tok === '//') return '// — целочисленное деление';
  if (tok === '%') return '% — остаток от деления';
  if (tok === '==') return '== — проверка равенства';
  if (tok === '!=') return '!= — проверка неравенства';
  if (tok === '+=') return '+= — прибавить и сохранить';
  if (tok === '*=') return '*= — умножить и сохранить';
  if (tok === '=') return '= — присваивание значения';
  if (/^[a-zA-Z]$/.test(tok)) return `${tok} — переменная`;
  if (/^\d+$/.test(tok)) return `${tok} — числовое значение`;
  if (/^['"].*['"]$/.test(tok)) return `${tok} — строка текста`;
  if (/^[A-Za-z_]\w*$/.test(tok)) return `${tok} — имя / функция`;
  return tok;
}

function _tokenizeCodeLine(line) {
  const tokens = [];
  const raw = String(line || '');
  const indentMatch = raw.match(/^( +)/);
  let rest = raw;
  if (indentMatch && indentMatch[1].length >= 2) {
    tokens.push({ kind: 'indent', text: indentMatch[1], key: '__indent__', cls: 'vb-indent' });
    rest = raw.slice(indentMatch[1].length);
  } else if (indentMatch) {
    tokens.push({ kind: 'ws', text: indentMatch[1] });
    rest = raw.slice(indentMatch[1].length);
  }
  const commentIdx = (() => {
    let inQ = null;
    for (let i = 0; i < rest.length; i++) {
      const ch = rest[i];
      if (inQ) {
        if (ch === inQ && rest[i - 1] !== '\\') inQ = null;
      } else if (ch === '\'' || ch === '"') {
        inQ = ch;
      } else if (ch === '#') {
        return i;
      }
    }
    return -1;
  })();
  const codePart = commentIdx >= 0 ? rest.slice(0, commentIdx) : rest;
  const commentPart = commentIdx >= 0 ? rest.slice(commentIdx) : '';
  const re = /('(?:\\.|[^'])*'|"(?:\\.|[^"])*"|\/\/|==|!=|<=|>=|\+=|-=|\*=|\/=|->|⇒|→|[A-Za-zА-Яа-яЁё_][A-Za-zА-Яа-яЁё0-9_]*|\d+(?:[.,]\d+)?|[()[\]{}:.,+\-*/%<>=]|\s+|.)/g;
  let m;
  while ((m = re.exec(codePart)) !== null) {
    const piece = m[0];
    if (/^\s+$/.test(piece)) {
      tokens.push({ kind: 'ws', text: piece });
    } else if (/^['"]/.test(piece)) {
      tokens.push({ kind: 'tok', text: piece, key: piece.toLowerCase(), cls: 'vb-str' });
    } else if (_PY_KEYWORDS.has(piece)) {
      tokens.push({ kind: 'tok', text: piece, key: piece.toLowerCase(), cls: 'vb-kw' });
    } else if (_PY_BUILTINS.has(piece)) {
      tokens.push({ kind: 'tok', text: piece, key: piece.toLowerCase(), cls: 'vb-fn' });
    } else if (/^(\/\/|==|!=|<=|>=|\+=|-=|\*=|\/=|->|⇒|→|[+\-*/%<>=:])$/.test(piece)) {
      tokens.push({ kind: 'tok', text: piece, key: piece, cls: 'vb-op' });
    } else if (/^\d/.test(piece)) {
      tokens.push({ kind: 'tok', text: piece, key: piece, cls: 'vb-num' });
    } else if (/^[()[\]{}.,]$/.test(piece)) {
      tokens.push({ kind: 'punct', text: piece, key: piece, cls: 'vb-punct' });
    } else {
      tokens.push({ kind: 'tok', text: piece, key: piece.toLowerCase(), cls: 'vb-var' });
    }
  }
  if (commentPart) {
    tokens.push({ kind: 'comment', text: commentPart, key: '__comment__', cls: 'vb-comment' });
  }
  return tokens;
}

function _computeBoardTokenPlan(seg, lines, lineCues, inf) {
  const speech = _segSpeechText(seg);
  const wTable = _buildSpeechWeightTable(speech);
  const explicit = Array.isArray(seg?.token_cues) ? seg.token_cues : [];
  const mathCues = Array.isArray(seg?.math_cues) ? seg.math_cues : [];
  const introEndPct = Math.max(0, Math.min(65, Number(seg?._calIntroEndPct ?? seg?.intro_end_pct ?? 0)));

  return lines.map((line, lineIdx) => {
    const rawStart = Number(lineCues[lineIdx] ?? 0);
    const startPct = lineIdx === 0 ? Math.max(rawStart, introEndPct) : rawStart;
    const endPct = lineIdx + 1 < lineCues.length ? Number(lineCues[lineIdx + 1]) : 98;
    const span = Math.max(2, endPct - startPct);

    if (inf) {
      const parts = _tokenizeCodeLine(line);
      const trackable = [];
      parts.forEach((p, pi) => {
        if (p.kind === 'tok' || p.kind === 'indent') trackable.push({ p, pi });
      });
      const plan = new Array(trackable.length).fill(null);

      // 1. Explicit token_cues for this line
      const lineExp = explicit.filter((c) => Number(c.line) === lineIdx);
      for (const ec of lineExp) {
        const want = String(ec.token || '').toLowerCase();
        const foundIdx = trackable.findIndex((item, ti) => !plan[ti] && (item.p.key === want || item.p.text.toLowerCase() === want));
        if (foundIdx >= 0) {
          let pct = null;
          if (Number.isFinite(Number(ec.pct))) {
            pct = Math.max(0, Math.min(99, Number(ec.pct)));
          } else if (ec.match) {
            const pos = wTable.lower.indexOf(String(ec.match).toLowerCase());
            if (pos >= 0) pct = _charPosToSpeechPct(pos, wTable);
          }
          plan[foundIdx] = {
            pct,
            label: ec.label || _describeCodeToken(trackable[foundIdx].p.key === '__indent__' ? '__indent__' : trackable[foundIdx].p.text),
            match: ec.norm_match || ec.match || '',
            explicit: true,
          };
        }
      }

      // 2. Synonym auto-alignment for unanchored tokens when line has no explicit cues
      if (!lineExp.length && wTable.text.length > 0) {
        let searchFrom = 0;
        const approxStartChar = Math.floor((startPct / 100) * wTable.text.length * 0.85);
        searchFrom = Math.max(0, Math.min(wTable.text.length, approxStartChar));
        trackable.forEach((item, ti) => {
          if (plan[ti]) return;
          const key = item.p.key;
          const syns = _TOKEN_SYNONYMS[key] || (key.length === 1 && /[a-z]/.test(key) ? [`переменн`, `счётчик`, `счетчик`, ` ${key} `, ` ${key},`] : [key]);
          let hit = -1;
          for (const syn of syns) {
            if (syn.length < 2) continue;
            const pos = wTable.lower.indexOf(syn.toLowerCase(), searchFrom);
            if (pos >= 0) {
              const candPct = _charPosToSpeechPct(pos, wTable);
              if (candPct >= startPct - 4 && candPct <= endPct + 2) {
                hit = pos;
                break;
              }
            }
          }
          if (hit >= 0) {
            searchFrom = hit + 1;
            plan[ti] = {
              pct: Math.max(startPct, Math.min(endPct - 0.5, _charPosToSpeechPct(hit, wTable))),
              label: _describeCodeToken(key === '__indent__' ? '__indent__' : item.p.text),
              explicit: false,
            };
          }
        });
      }

      // 3. Interpolate missing percentages monotonically within [startPct, endPct]
      const count = trackable.length;
      let lastPct = startPct;
      for (let ti = 0; ti < count; ti++) {
        if (!plan[ti]) {
          plan[ti] = { pct: null, label: _describeCodeToken(trackable[ti].p.key === '__indent__' ? '__indent__' : trackable[ti].p.text) };
        }
        if (plan[ti].pct === null || plan[ti].pct === undefined) {
          let nextAnchorIdx = -1;
          for (let j = ti + 1; j < count; j++) {
            if (plan[j] && plan[j].pct !== null && plan[j].pct !== undefined) { nextAnchorIdx = j; break; }
          }
          const nextPct = nextAnchorIdx >= 0 ? Math.max(lastPct + 0.5, plan[nextAnchorIdx].pct) : (startPct + span * 0.94);
          const stepsLeft = nextAnchorIdx >= 0 ? (nextAnchorIdx - ti + 1) : (count - ti + 1);
          const pVal = ti === 0 ? startPct : lastPct + (nextPct - lastPct) / stepsLeft;
          plan[ti].pct = Math.round(Math.max(0, Math.min(99, pVal)) * 10) / 10;
        } else {
          plan[ti].pct = Math.round(Math.max(lastPct, Math.min(99, plan[ti].pct)) * 10) / 10;
        }
        lastPct = plan[ti].pct;
      }

      return { lineIdx, inf: true, startPct, endPct, items: plan };
    }

    // Math line: build semantic cue slots (exact DOM atoms tagged after KaTeX render)
    const clean = String(line || '').trim();
    const rawHints = [];
    if (/\\d?frac/.test(clean)) rawHints.push('дробь');
    if (/\\sqrt/.test(clean)) rawHints.push('квадратный корень');
    if (/\bD\b/.test(clean)) rawHints.push('дискриминант');
    if (/sin/i.test(clean)) rawHints.push('синус');
    if (/cos/i.test(clean)) rawHints.push('косинус');
    if (/tg|tan/i.test(clean)) rawHints.push('тангенс');
    const lineExp = explicit.filter((c) => Number(c.line) === lineIdx).map((c) => {
      let pct = Number.isFinite(Number(c.pct)) ? Number(c.pct) : null;
      if (pct === null && c.match) {
        const pos = wTable.lower.indexOf(String(c.match).toLowerCase());
        if (pos >= 0) pct = _charPosToSpeechPct(pos, wTable);
      }
      return { token: c.token || '', label: c.label || c.token || '', pct };
    });
    const mcObj = mathCues.find((m) => Number(m.line) === lineIdx);
    const mathItems = mcObj && Array.isArray(mcObj.items) ? mcObj.items : [];
    return { lineIdx, inf: false, startPct, endPct, introEndPct: lineIdx === 0 ? introEndPct : 0, rawHints, explicit: lineExp, mathItems };
  });
}

function _renderTokenizedCodeLine(line, lineIdx, linePlan) {
  const parts = _tokenizeCodeLine(line);
  let tIdx = 0;
  return parts.map((p) => {
    if (p.kind === 'ws') return esc(p.text);
    if (p.kind === 'comment') return `<span class="vb-comment">${esc(p.text)}</span>`;
    if (p.kind === 'punct') return `<span class="vb-punct">${esc(p.text)}</span>`;
    const meta = linePlan?.items?.[tIdx] || { pct: linePlan?.startPct || 0, label: _describeCodeToken(p.key === '__indent__' ? '__indent__' : p.text) };
    const id = `${lineIdx}:${tIdx}`;
    tIdx++;
    const matchAttr = meta.match ? ` data-tok-match="${esc(meta.match)}"` : '';
    if (p.kind === 'indent') {
      const dots = '·'.repeat(Math.min(8, p.text.length));
      return `<span class="vb-tok vb-indent" data-vb-tok="${id}" data-tok-pct="${meta.pct}" data-tok-label="${esc(meta.label)}"${matchAttr} title="${esc(meta.label)}">${dots}</span>`;
    }
    return `<span class="vb-tok ${p.cls}" data-vb-tok="${id}" data-tok-pct="${meta.pct}" data-tok-label="${esc(meta.label)}"${matchAttr} title="${esc(meta.label)}">${esc(p.text)}</span>`;
  }).join('');
}

// KaTeX groups signs, powers and fractions differently from the narrated formula.
// Assign cues only to matching spans. An extra DOM atom must not shift later labels.
function _mathKey(text) {
  return String(text).normalize('NFKC').replace(/[\s\u200b,;√]/g, '')
    .replace(/[−–]/g, '-').replace(/[⋅×]/g, '·').replace(/\ue020=/g, '≠');
}

function _matchMathSpans(raw, items) {
  const groups = [];
  let cursor = 0;
  for (const item of items) {
    const key = _mathKey(item.text);
    if (!key) continue;
    let found = false;
    for (let start = cursor; start < raw.length && !found; start++) {
      let text = '';
      for (let end = start; end < raw.length; end++) {
        text += raw[end].txt;
        const candidate = _mathKey(text);
        if (!key.startsWith(candidate)) break;
        if (key !== candidate) continue;
        // Don't match the first digit of a longer number.
        if (/\d$/.test(key) && /^\d/.test(raw[end + 1]?.txt || '')) continue;
        if (start > cursor) groups.push({els: raw.slice(cursor, start).map(x => x.el),
          text: raw.slice(cursor, start).map(x => x.txt).join('')});
        if (/^[,;]$/.test(raw[end + 1]?.txt || '')) end++;
        groups.push({els: raw.slice(start, end + 1).map(x => x.el), text, item});
        cursor = end + 1;
        found = true;
        break;
      }
    }
  }
  if (!cursor) return null;
  if (cursor < raw.length) groups.push({els: raw.slice(cursor).map(x => x.el),
    text: raw.slice(cursor).map(x => x.txt).join('')});
  return groups;
}

function _buildSemanticMathGroups(baseEls, items) {
  const raw = [];
  baseEls.forEach((base) => {
    Array.from(base.children).forEach((ch) => {
      if (ch.classList.contains('mspace') || ch.classList.contains('strut')) return;
      const txt = (ch.textContent || '').replace(/\s+/g, '').trim();
      if (!txt) return;
      raw.push({ el: ch, txt });
    });
  });
  if (!raw.length) return [];
  const aligned = _matchMathSpans(raw, items);
  if (aligned) return aligned;

  const isSign = (t) => /^[+−\-±⇒→⇔]$/.test(t);
  const isRel = (t) => /^[=<>≤≥≠≡]$/.test(t);
  const isComma = (t) => /^[,;]$/.test(t);
  const isOpenP = (t) => /^[([{]$/.test(t);
  const isCloseP = (t) => /^[)\]}]$/.test(t);

  // Merge raw KaTeX atoms into meaningful algebraic terms (never bare "(", ")", or "+")
  const groups = [];
  let i = 0;
  while (i < raw.length) {
    const cur = raw[i];
    const bucket = [cur.el];
    let textAcc = cur.txt;

    // 1. Attach leading arrow/sign to the term following it (e.g., "+ bx", "− 7x", "⇒ a")
    if (isSign(cur.txt) && i + 1 < raw.length && !isCloseP(raw[i + 1].txt)) {
      i++;
      bucket.push(raw[i].el);
      textAcc += ' ' + raw[i].txt;
    }

    // 2. Keep parenthesized blocks together, e.g. "(a ≠ 0)", "(−7)²", "sin(α)"
    if (isOpenP(raw[i].txt) || (bucket.length === 1 && i + 1 < raw.length && isOpenP(raw[i + 1].txt) && /^(sin|cos|tg|ctg|log|f|g|P)$/i.test(raw[i].txt))) {
      let depth = isOpenP(raw[i].txt) ? 1 : 0;
      while (i + 1 < raw.length && (depth > 0 || isOpenP(raw[i + 1].txt))) {
        i++;
        bucket.push(raw[i].el);
        textAcc += raw[i].txt;
        if (isOpenP(raw[i].txt)) depth++;
        else if (isCloseP(raw[i].txt)) depth = Math.max(0, depth - 1);
      }
    } else if (isRel(raw[i].txt)) {
      // 3. Keep "= 0", "> 0", "≤ 5", "= −7" together as a crisp relation unit
      if (i + 1 < raw.length && !isOpenP(raw[i + 1].txt) && !isCloseP(raw[i + 1].txt)) {
        i++;
        bucket.push(raw[i].el);
        textAcc += ' ' + raw[i].txt;
        if (isSign(raw[i].txt) && i + 1 < raw.length && !isRel(raw[i + 1].txt) && !isComma(raw[i + 1].txt)) {
          i++;
          bucket.push(raw[i].el);
          textAcc += raw[i].txt;
        }
      }
    } else {
      // 4. Keep consecutive algebraic term pieces (e.g. "2" + "x²", "a" + "x²", "4" + "a" + "c")
      while (
        i + 1 < raw.length &&
        !isSign(raw[i + 1].txt) &&
        !isRel(raw[i + 1].txt) &&
        !isComma(raw[i + 1].txt) &&
        !isOpenP(raw[i + 1].txt) &&
        !isCloseP(raw[i + 1].txt) &&
        !raw[i].el.querySelector?.('.mfrac') &&
        !raw[i + 1].el.querySelector?.('.mfrac') &&
        bucket.length < 4
      ) {
        i++;
        bucket.push(raw[i].el);
        textAcc += raw[i].txt;
      }
      // Attach trailing "= value" when left side is a single variable like "a = 2" / "b = −7" / "c = 3"
      if (
        bucket.length === 1 &&
        /^[a-zA-Zαβxy₁₂]+$/.test(raw[i].txt) &&
        i + 2 < raw.length &&
        isRel(raw[i + 1].txt)
      ) {
        i++;
        bucket.push(raw[i].el);
        textAcc += ' ' + raw[i].txt;
        i++;
        bucket.push(raw[i].el);
        textAcc += ' ' + raw[i].txt;
        if (isSign(raw[i].txt) && i + 1 < raw.length && !isComma(raw[i + 1].txt) && !isRel(raw[i + 1].txt)) {
          i++;
          bucket.push(raw[i].el);
          textAcc += raw[i].txt;
        }
      }
    }

    // Consume trailing punctuation comma silently into group
    if (i + 1 < raw.length && isComma(raw[i + 1].txt)) {
      i++;
      bucket.push(raw[i].el);
    }

    // Ignore orphan closing brackets
    if (bucket.length === 1 && isCloseP(textAcc) && groups.length > 0) {
      groups[groups.length - 1].els.push(bucket[0]);
      groups[groups.length - 1].text += textAcc;
    } else {
      groups.push({ els: bucket, text: textAcc.replace(/\s+/g, ' ').trim() });
    }
    i++;
  }
  return groups;
}

function _ensureMathLineTokensDOM(board) {
  if (!board) return;
  let plan = [];
  try { plan = board.dataset.tokenPlan ? JSON.parse(board.dataset.tokenPlan) : []; } catch { plan = []; }
  const lineEls = board.querySelectorAll('.vb-line');
  lineEls.forEach((lineEl, lineIdx) => {
    const lp = plan[lineIdx];
    if (!lp || lp.inf) return;
    const expr = lineEl.querySelector('.vb-expr');
    if (!expr || expr.dataset.mtokReady === '1') return;
    const bases = expr.querySelectorAll('.katex-html > .base');
    const groups = _buildSemanticMathGroups(bases,
      board.dataset.spokenPlan ? [] : (lp.mathItems || []));
    if (!groups.length) return;
    const startPct = Number(lp.startPct ?? 0);
    const endPct = Number(lp.endPct ?? 98);
    const span = Math.max(2, endPct - startPct);
    const n = groups.length;
    const readingSpan = Math.min(span * 0.85, Math.max(4, n * 2.4));
    let lastP = startPct;
    groups.forEach((g, ai) => {
      const mi = g.item;
      let pct = mi && Number.isFinite(Number(mi.pct))
        ? Math.max(lastP, Math.min(endPct - 0.3, Number(mi.pct)))
        : Math.round((startPct + (ai / Math.max(1, n)) * readingSpan) * 10) / 10;
      pct = Math.round(pct * 10) / 10;
      lastP = pct;
      const rawTxt = g.text.slice(0, 34);
      const hasFrac = g.els.some((el) => el.querySelector?.('.mfrac'));
      const hasSqrt = g.els.some((el) => el.querySelector?.('.sqrt'));
      let label = rawTxt;
      if (hasFrac) label = `дробь ${rawTxt.slice(0, 26)}`;
      else if (hasSqrt) label = `корень ${rawTxt.slice(0, 26)}`;
      else if (/^=\s*0$/.test(rawTxt)) label = 'равно 0';
      else if (/≠/.test(rawTxt)) label = `условие ${rawTxt}`;
      const wrap = document.createElement('span');
      wrap.className = 'vb-mtok';
      wrap.setAttribute('data-vb-tok', `${lineIdx}:${ai}`);
      wrap.setAttribute('data-tok-pct', String(pct));
      wrap.setAttribute('data-tok-label', label);
      if (mi && mi.match) wrap.setAttribute('data-tok-match', String(mi.match));
      wrap.setAttribute('title', label);
      const firstEl = g.els[0];
      if (firstEl && firstEl.parentNode) {
        firstEl.parentNode.insertBefore(wrap, firstEl);
        g.els.forEach((el) => wrap.appendChild(el));
      }
    });
    expr.dataset.mtokReady = '1';
  });
}

function updateBoardTokenDOM(segPct) {
  const board = document.getElementById('lecture-visual-board');
  if (!board) return;
  _ensureMathLineTokensDOM(board);
  if (board.dataset.hwCal !== '1' && state.activeTopic) {
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    if (seg && seg._timings) _calibrateBoardAndSubtitlesToTimings(seg, seg._timings);
  }
  const pct = Math.max(0, Math.min(100, Number(segPct) || 0));
  const lineEls = board.querySelectorAll('.vb-line');
  const liveEl = document.getElementById('vb-live-tok');
  let activeLabel = '';
  let inIntro = pct < Number(board.dataset.introUntil || 0);
  board.classList.toggle('is-narration-intro', inIntro);
  if (board.hasAttribute('data-narrated')) {
    const active = lineEls[state.lectureBoardStep]?.dataset.spokenAt;
    board.querySelectorAll('[data-vb-step]').forEach(dot => {
      const row = lineEls[Number(dot.dataset.vbStep)];
      dot.classList.toggle('on', !inIntro && row?.dataset.spokenAt === active);
      dot.disabled = Number(row?.dataset.spokenAt) > 100;
    });
    lineEls.forEach((line, i) => {
      const current = !inIntro && line.dataset.spokenAt === active;
      line.classList.toggle('is-focus', current && i === state.lectureBoardStep);
      line.classList.toggle('is-related', current && i !== state.lectureBoardStep);
      line.classList.toggle('is-done', !inIntro && Number(line.dataset.spokenAt) < Number(active));
    });
  } else if (board.dataset.spokenPlan && lineEls.length && state.lectureBoardStep === 0) {
    lineEls[0].classList.toggle('is-focus', !inIntro);
  }

  lineEls.forEach((lineEl, lineIdx) => {
    const isFocus = lineEl.classList.contains('is-focus');
    const isDone = lineEl.classList.contains('is-done');
    const toks = lineEl.querySelectorAll('[data-vb-tok]');
    if (!toks.length) return;
    if (!isFocus || toks[0].hasAttribute('data-row-only')) {
      toks.forEach((tk) => {
        tk.classList.remove('is-tok-active');
        tk.classList.toggle('is-tok-done', isDone);
      });
      return;
    }
    // The lecturer may read the right side first (e.g. the product of roots).
    let activeIdx = -1;
    let latest = -1;
    toks.forEach((tk, i) => {
      const start = Number(tk.dataset.tokPct || 0);
      if (start <= pct && start >= latest) {
        latest = start;
        activeIdx = i;
      }
    });
    toks.forEach((tk, i) => {
      tk.classList.toggle('is-tok-active', i === activeIdx);
      tk.classList.toggle('is-tok-done', i !== activeIdx && Number(tk.dataset.tokPct) <= pct);
    });
    const activeTk = toks[activeIdx];
    activeLabel = activeTk?.getAttribute('data-tok-label') || activeTk?.textContent?.trim() || '';
  });

  if (liveEl) {
    liveEl.classList.toggle('is-intro', inIntro);
    if (inIntro) {
      liveEl.textContent = '🎙️ Вступление лектора';
      liveEl.style.visibility = 'visible';
    } else if (activeLabel) {
      liveEl.textContent = `🔍 ${activeLabel}`;
      liveEl.style.visibility = 'visible';
    } else {
      liveEl.style.visibility = 'hidden';
    }
  }
}

function updateBoardStepDOM(stepIdx) {
  const board = document.getElementById('lecture-visual-board');
  if (!board) return;
  const lines = board.querySelectorAll('.vb-line');
  const count = lines.length;
  const focusIdx = count > 0 ? Math.max(0, Math.min(count - 1, Number(stepIdx) || 0)) : 0;
  board.dataset.step = String(focusIdx);
  board.dataset.focus = String(focusIdx);
  lines.forEach((el, i) => {
    el.classList.toggle('is-focus', i === focusIdx);
    el.classList.toggle('is-done', i < focusIdx);
  });
  const dots = board.querySelectorAll('[data-vb-step]');
  dots.forEach((d) => {
    d.classList.toggle('on', Number(d.getAttribute('data-vb-step')) === focusIdx);
  });
  const linesBox = board.querySelector('.vb-lines');
  const arrow = board.querySelector('.vb-arrow-wrap');
  const targetLine = lines[focusIdx];
  if (arrow && targetLine) {
    if (linesBox && linesBox.scrollHeight > linesBox.clientHeight + 2) {
      const topEdge = targetLine.offsetTop;
      const botEdge = topEdge + targetLine.offsetHeight;
      if (topEdge < linesBox.scrollTop || botEdge > linesBox.scrollTop + linesBox.clientHeight) {
        linesBox.scrollTop = Math.max(0, topEdge - Math.round((linesBox.clientHeight - targetLine.offsetHeight) / 2));
      }
    }
    const alignArrow = () => {
      const curBox = board.querySelector('.vb-lines');
      const top = targetLine.offsetTop - (curBox ? curBox.scrollTop : 0) + (targetLine.offsetHeight / 2) - 18;
      arrow.style.transform = `translateY(${Math.max(0, top)}px)`;
    };
    alignArrow();
    if (typeof requestAnimationFrame === 'function') requestAnimationFrame(alignArrow);
  }
  const callout = document.getElementById('vb-callout-text');
  let tips = [];
  try { tips = board.dataset.tips ? JSON.parse(board.dataset.tips) : []; } catch { tips = []; }
  if (callout && tips.length) {
    callout.textContent = tips[focusIdx % tips.length];
  }
  const tl = getLectureTimeline();
  updateBoardTokenDOM(tl.syncPct ?? tl.segPct);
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

  if (currentAudio || lectureUtterance) {
    const board = document.getElementById('lecture-visual-board');
    let cues = [];
    try { cues = board?.dataset?.cues ? JSON.parse(board.dataset.cues) : []; } catch { cues = []; }
    const lineCount = board ? board.querySelectorAll('.vb-line').length : 0;
    if (!Array.isArray(cues) || !cues.length) {
      cues = lineCount > 0 ? Array.from({ length: lineCount }, (_, i) => (i / lineCount) * 100) : [0];
    }
    const syncPct = Number.isFinite(tl.syncPct) ? tl.syncPct : tl.segPct;
    const nextStep = _boardStepAt(cues, syncPct);
    if (nextStep !== state.lectureBoardStep) {
      state.lectureBoardStep = nextStep;
      updateBoardStepDOM(nextStep);
    } else {
      updateBoardTokenDOM(syncPct);
    }
  }

  const uiSyncPct = Number.isFinite(tl.syncPct) ? tl.syncPct : tl.segPct;
  if (state.lectureSubtitles) {
    const capEl = document.getElementById('lec-captions-text');
    if (capEl && segs[idx]) {
      const cue = _getActiveSubtitleCue(segs[idx], uiSyncPct);
      if (capEl.textContent !== cue.text) {
        capEl.textContent = cue.text;
      }
    }
  }
  if (state.lectureTranscriptOpen && segs[idx]) {
    const trBox = document.getElementById('lec-transcript-box');
    if (trBox) {
      const cue = _getActiveSubtitleCue(segs[idx], uiSyncPct);
      trBox.querySelectorAll('.lec-tr-cue').forEach((btn, ci) => {
        btn.classList.toggle('active', ci === cue.idx);
      });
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
    lectureUtterance = null;
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  } catch { /* ignore */ }

  state.quickOpen = false;
  state.activeSegmentIdx = clamped;
  _saveLecturePos(state.activeTopic.id, clamped, segs.length);
  state.lectureFinished = false;
  resetLectureQuestion();
  state.segCheckResult = null;
  state.lecturePausedAt = resumeSec;
  state.lectureAutoplayBlocked = false;
  state.lectureLoadingAudio = true;
  state.lecturePlaying = true;
  state.speaking = false;
  state.lectureBoardStep = 0;
  state.mascotState = 'thinking';
  render();

  if (!clean || seg.withdrawn) {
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
    url = await fetchSegmentAudioUrl(clean, mascot, ac.signal, seg?.id || null);
  } catch (err) {
    if (err && err.name === 'AbortError') return;
    if (err && err.code === 'TTS_WITHDRAWN') {
      speechAbort = null;
      stopSpeech();
      state.lecturePlaying = false;
      state.lectureLoadingAudio = false;
      state.speaking = false;
      state.ttsWithdrawnNotice = err.message || 'Материал обновляется / отозван на проверку, озвучка остановлена.';
      toast(state.ttsWithdrawnNotice, 'warning');
      render();
      return;
    }
    url = null;
  }
  if (ac.signal.aborted) return;
  speechAbort = null;
  state.ttsWithdrawnNotice = null;

  if (!url) {
    _speakBrowserFallback(seg.narration_text || clean, () => _handleSegmentEnded(clamped));
    return;
  }

  const ttsKey = lectureAudioKey(mascot, seg?.id, clean);
  delete seg._timings;
  delete seg._calSubtitles;
  delete seg._calLineCues;
  delete seg._calIntroEndPct;
  // Older caches can return audio without the timing header. Use the spoken
  // phrases on a relative clock instead of falling back to equally spaced rows.
  const cachedTimings = ttsTimingsCache.get(ttsKey) || (clean && (_spokenBoardPlan(seg.id) || seg.line_anchors?.length)
    ? {d: 100000, c: [[0, 100000, seg.narration_text || clean]]} : null);
  if (cachedTimings) {
    seg._timings = cachedTimings;
    _calibrateBoardAndSubtitlesToTimings(seg, cachedTimings);
  }

  const audio = new Audio(url);
  if (state.activeTopic?.requiresAudioRelease) {
    const release = () => URL.revokeObjectURL(url);
    audio.addEventListener('loadeddata', release, {once:true});
    audio.addEventListener('error', release, {once:true});
  }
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
    if (cachedTimings) {
      _ensureMathLineTokensDOM(document.getElementById('lecture-visual-board'));
      _calibrateBoardAndSubtitlesToTimings(seg, cachedTimings);
    }
    updateLectureProgressDOM();
    updateBoardStepDOM(state.lectureBoardStep);
  };
  audio.onseeked = audio.ontimeupdate = () => {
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
    _startLectureSyncLoop();
  };
  audio.onpause = () => {
    if (currentAudio !== audio) return;
    _stopLipSync();
    _stopLectureSyncLoop();
    if (!audio.ended) {
      state.speaking = false;
      state.lecturePlaying = false;
      if (state.mascotState === 'speaking') state.mascotState = 'idle';
      updateMascotDOM();
    }
  };
  audio.onended = () => {
    if (currentAudio !== audio) return;
    _stopLectureSyncLoop();
    state.lecturePausedAt = 0;
    _handleSegmentEnded(clamped);
  };
  audio.onerror = () => {
    if (currentAudio !== audio) return;
    state.lectureLoadingAudio = false;
    state.speaking = false;
    state.lecturePlaying = false;
    updateMascotDOM();
    _speakBrowserFallback(seg.narration_text || clean, () => _handleSegmentEnded(clamped));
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
      _speakBrowserFallback(seg.narration_text || clean, () => _handleSegmentEnded(clamped));
    }
  }
}

function pauseLecture() {
  _stopLipSync();
  _stopLectureSyncLoop();
  if (currentAudio && !currentAudio.paused) {
    state.lecturePausedAt = currentAudio.currentTime || state.lecturePausedAt || 0;
    try { currentAudio.pause(); } catch { /* ignore */ }
  }
  try {
    lectureUtterance = null;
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
    const seekPct = (currentAudio.currentTime / currentAudio.duration) * 100;
    const board = document.getElementById('lecture-visual-board');
    let cues = [];
    try { cues = board?.dataset?.cues ? JSON.parse(board.dataset.cues) : []; } catch { cues = []; }
    const step = _boardStepAt(cues, seekPct);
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
    if (err?.code === 'TTS_WITHDRAWN') return toast(err.message, 'warning');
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
    const size = wrap.closest('.cinema-mascot-pip') ? 46 : 120;
    wrap.innerHTML = mascotSVG(kind, state.mascotState, size);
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
        ? '⏸ Идёт лекция'
        : state.qaOpen
          ? '▶ Пауза · вопрос'
          : state.lectureFinished
            ? '↻ Лекция завершена'
            : '▶ Пауза';
  }
  updateLectureProgressDOM();
}

// =========================================================================
// Data Loading
// =========================================================================
const VALID_TABS = new Set(['today', 'lectures', 'bank', 'mistakes', 'bookmarks', 'exams', 'tutor', 'progress', 'achievements', 'billing', 'profile', 'parent', 'admin', 'beta-admin', 'content-review']);

function syncHashFromState() {
  if (!state.token || !state.user) return;
  let path = `/${state.tab || 'today'}`;
  if (state.tab === 'lectures' && state.activeTopic?.id) {
    path = `/lectures/${encodeURIComponent(state.activeTopic.id)}`;
  }
  const desired = `#${path}`;
  if (window.location.hash !== desired) {
    window.history.replaceState(null, '', desired);
  }
}

async function applyHashRoute() {
  const h = String(window.location.hash || '');
  if (!h.startsWith('#/')) return false;
  const raw = h.slice(2).split('?')[0];
  const parts = raw.split('/').filter(Boolean);
  if (!parts.length) return false;
  const tab = parts[0];
  if (!VALID_TABS.has(tab) || (state.idOptions?.beta && !getNavItems().some(item => item.id === tab))) return false;
  const role = String(state.user?.role || 'student').toLowerCase();
  if (['admin','content-review','beta-admin'].includes(tab) && role !== 'admin' && role !== 'methodist') return false;
  if (tab === 'parent' && role !== 'parent' && role !== 'admin') return false;
  state.tab = tab;
  if (tab === 'lectures' && parts[1]) {
    await openTopicLecture(decodeURIComponent(parts[1]));
    return true;
  }
  return true;
}

function loadBankSeriesFromStorage() {
  try {
    const raw = sessionStorage.getItem(userStorageKey('bsp_bank_series'));
    if (raw) state.bankSeries = JSON.parse(raw);
  } catch { /* ignore */ }
}

function saveBankSeries() {
  try {
    if (state.bankSeries) sessionStorage.setItem(userStorageKey('bsp_bank_series'), JSON.stringify(state.bankSeries));
    else sessionStorage.removeItem(userStorageKey('bsp_bank_series'));
  } catch { /* ignore */ }
}

function loadLandingDiagDraft() {
  try {
    const raw = localStorage.getItem('bsp_diag_draft');
    if (!raw) return;
    const draft = JSON.parse(raw);
    if (draft && typeof draft === 'object') {
      state.authDiagDraft = draft;
      if (draft.exam_type === 'oge' || draft.exam_type === 'ege') state.authExam = draft.exam_type;
      if (draft.grade) state.authGrade = Number(draft.grade);
      if (draft.target) state.authTarget = Number(draft.target);
    }
  } catch { /* ignore */ }
}

async function bootstrap() {
  loadLandingDiagDraft();
  try {
    state.idOptions = await api('/api/auth/id/options', {ignoreAuth:true});
    const ref = extractRefParam();
    if (ref) sessionStorage.setItem('id_ref', ref.slice(0,32));
  } catch (e) { state.idError = e.message; }
  if (!state.token && state.idOptions) {
    try {
      const status = new URLSearchParams(location.search).get('id');
      if (status) history.replaceState(null, '', location.pathname);
      if (status === 'error') throw new Error('Вход отменён или истёк. Попробуйте ещё раз.');
      if (status === 'ready') {
        const session = await api('/api/auth/id/finish', {method:'POST', body:null});
        if (session.registration) {
          state.idRegistration = session.provider;
          state.authMode = 'register';
        } else saveSession(session.token, session.user);
      }
    } catch (e) { state.idError = e.message; }
  }
  if (!state.token) {
    render();
    return;
  }
  try {
    const me = await api('/api/auth/me');
    state.user = me.user || me;
    loadBankSeriesFromStorage();
    const role = String(state.user?.role || 'student').toLowerCase();
    if (role === 'parent') state.tab = 'parent';
    else if (role === 'admin' || role === 'methodist') state.tab = 'admin';
    else state.tab = 'today';
    state.diagExamType = String(state.user?.exam_type || 'ege').toLowerCase() === 'oge' ? 'oge' : 'ege';
    state.diagTarget = Number(state.user?.target_score || 80);
    const openedLecture = await applyHashRoute();
    if (!(openedLecture && state.activeTopic)) {
      await loadCurrentTabData();
    }
    loadNotifications();
    if (role === 'student') loadBookmarksSilent();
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

function observedPercent(value) {
  return value == null || !Number.isFinite(Number(value)) ? '—' : `${Number(value)}%`;
}

function renderParentDynamicsSVG(weeks) {
  if (!Array.isArray(weeks) || !weeks.some(w => w.score_math != null || w.score_inf != null)) {
    return `<p class="xs muted">Пока нет ответов для графика. Недели без данных не заменяются нулём или прогнозом.</p>`;
  }
  const W = 420, H = 158, left = 32, top = 14, width = 352, height = 100;
  const x = i => left + i * width / Math.max(1, weeks.length - 1);
  const y = v => top + height - Number(v) * height / 100;
  const series = (key, color) => weeks.map((w, i) => {
    if (w[key] == null) return '';
    const line = i > 0 && weeks[i - 1][key] != null
      ? `<line x1="${x(i-1)}" y1="${y(weeks[i-1][key])}" x2="${x(i)}" y2="${y(w[key])}" stroke="${color}" stroke-width="2"/>` : '';
    return `${line}<circle cx="${x(i)}" cy="${y(w[key])}" r="4" fill="${color}"><title>${esc(w.label)}: ${observedPercent(w[key])}</title></circle>`;
  }).join('');
  return `<div class="parent-dyn-box">
    <b class="small">Фактическая точность за 4 недели</b>
    <p class="xs muted">Математика — синий; информатика — фиолетовый. Текущий экзамен, UTC. Это не экзаменационный балл.</p>
    <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto" role="img" aria-label="Доля верных учебных ответов за четыре недели; пропуски означают отсутствие данных">
      ${[0,50,100].map(v=>`<line x1="${left}" x2="${left+width}" y1="${y(v)}" y2="${y(v)}" stroke="rgba(15,23,42,.1)"/><text x="26" y="${y(v)+4}" text-anchor="end" font-size="10">${v}%</text>`).join('')}
      ${series('score_math','var(--blue)')}${series('score_inf','var(--violet)')}
      ${weeks.map((w,i)=>`<text x="${x(i)}" y="134" text-anchor="middle" font-size="9">${esc(w.label)}</text><text x="${x(i)}" y="149" text-anchor="middle" font-size="9">${w.attempts || 0} поп.</text>`).join('')}
    </svg></div>`;
}

async function loadCurrentTabData() {
  if (!state.user) return;
  state.loading = true;
  render();
  try {
    const t = state.tab;
    if (t === 'today' || t === 'progress') {
      state.dashboard = await api('/api/dashboard');
      if (
        t === 'today' &&
        state.user?.role === 'student' &&
        !state.onboardingDismissed &&
        !state.user?.route_prefs?.onboarding_done &&
        !state.dashboard?.personal_route?.onboarding_done &&
        !state.user?.diag?.completed_at &&
        Number(state.dashboard?.stats?.solved_total ?? 0) === 0
      ) {
        openOnboardingWizard(true);
      }
    } else if (t === 'mistakes') {
      const params = new URLSearchParams();
      if (state.mistakesFilters.status && state.mistakesFilters.status !== 'all') params.set('status', state.mistakesFilters.status);
      if (state.mistakesFilters.subject) params.set('subject', state.mistakesFilters.subject);
      const qs = params.toString();
      state.mistakesData = await api(`/api/mistakes${qs ? `?${qs}` : ''}`).catch(() => ({ open_count: 0, resolved_count: 0, total_count: 0, items: [] }));
    } else if (t === 'bookmarks') {
      const kind = state.bookmarkFilter || 'all';
      const bm = await api(`/api/bookmarks?kind=${encodeURIComponent(kind)}`).catch(() => ({ items: [], ref_keys: [] }));
      state.bookmarks = bm.items || [];
      state.bookmarkKeys = bm.ref_keys || [];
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
      const [res, memoRes, activeRes] = await Promise.all([
        api('/api/exams/history').catch(() => []),
        api('/api/exam-memo').catch(() => null),
        api('/api/exams/active').catch(() => ({items: []}))
      ]);
      state.examOpen = activeRes.items || [];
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
      const reqs = [
        api('/api/orders').catch(() => ({ orders: [] })),
        api('/api/gamification').catch(() => null)
      ];
      if (String(state.user?.role || '').toLowerCase() === 'parent') {
        reqs.push(api('/api/parent/children').catch(() => ({ children: [] })));
      }
      const [ord, g, chRes] = await Promise.all(reqs);
      state.orders = Array.isArray(ord) ? ord : (ord?.orders || ord?.items || []);
      state.activeSub = ord?.active_subscription || null;
      state.bonuses = g;
      if (chRes) {
        state.children = Array.isArray(chRes) ? chRes : (chRes.children || chRes.items || []);
        if (state.children.length === 1 && !state.billingTargetChildId) {
          state.billingTargetChildId = state.children[0].id;
        }
      }
    } else if (t === 'profile') {
      const me = await api('/api/auth/me').catch(() => null);
      if (me) state.user = me.user || me;
      if (state.idOptions?.beta && ['student','parent'].includes(state.user?.role)) state.familyRequests = (await api('/api/beta/family')).items;
    } else if (t === 'content-review') {
      await loadContentReview(state, api);
    } else if (t === 'beta-admin') {
      state.betaReadiness = null;
      const [a,i,b,r,e,o] = await Promise.all([api('/api/beta/accounts'),api('/api/beta/invitations'),api('/api/beta/spend'),api('/api/beta/readiness'),api('/api/beta/erasure-requests'),api('/api/beta/operations')]);
      state.betaAccounts=a.items; state.betaInvites=i.items; state.betaSpend=b; state.betaReadiness=r; state.betaErasures=e.items; state.betaOperations=o;
    } else if (t === 'parent') {
      const res = await api('/api/parent/children').catch(() => []);
      state.children = Array.isArray(res) ? res : (res.children || res.items || []);
      if (state.idOptions?.beta) state.familyRequests = (await api('/api/beta/family')).items;
    } else if (t === 'admin') {
      const [ov, ts, ls, topicsRes, fnRes, invRes, issRes, famRes, npdRes] = await Promise.all([
        api('/api/admin/overview').catch(() => null),
        api('/api/admin/tasks').catch(() => api('/api/tasks').catch(() => [])),
        api('/api/admin/leads').catch(() => []),
        api('/api/topics').catch(() => []),
        api('/api/admin/funnel').catch(() => null),
        api('/api/admin/inventory').catch(() => null),
        api('/api/admin/issues').catch(() => []),
        api('/api/admin/families').catch(() => null),
        api('/api/admin/finance/npd-summary').catch(() => null)
      ]);
      state.adminOverview = ov;
      state.adminFunnel = fnRes;
      state.adminInventory = invRes;
      state.adminNpdFinance = npdRes;
      state.adminFamilies = Array.isArray(famRes?.families) ? famRes.families : [];
      state.adminIssues = Array.isArray(issRes) ? issRes : [];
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

async function fetchBankTasks(offset = 0) {
  const qs = new URLSearchParams();
  if (state.bankFilters.exam_type) qs.set('exam_type', state.bankFilters.exam_type);
  if (state.bankFilters.subject) qs.set('subject', state.bankFilters.subject);
  if (state.bankFilters.topic_id) {
    qs.set('topic_id', state.bankFilters.topic_id);
    qs.set('limit', '100');
  }
  if (state.bankFilters.difficulty) qs.set('difficulty', state.bankFilters.difficulty);
  qs.set('offset', String(offset));
  const query = '?' + qs.toString();
  state.lastTotalCount = null;
  const res = await api(`/api/tasks${query}`);
  const arr = Array.isArray(res) ? res : (res.items || res.tasks || []);
  state.bankTotalCount = Number.isFinite(state.lastTotalCount) ? state.lastTotalCount : arr.length;
  for (const task of arr) {
    if (task.solved) state.bankAttempts[task.id] = {...state.bankAttempts[task.id], solved:true};
  }
  return arr;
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
  resetLectureQuestion();
  state.segCheckResult = null;
  try {
    const data = await api(`/api/topics/${encodeURIComponent(topicId)}`);
    const baseTopic = data.topic || data;
    state.activeTopic = Object.assign({}, baseTopic, {
      id: baseTopic.id || baseTopic.topic_id || topicId,
      requiresAudioRelease: Boolean(data.lecture?.requires_audio_release),
      quick: data.lecture?.quick,
      segments: data.lecture?.segments || baseTopic.segments || [],
      practice_tasks: data.practice_tasks || []
    });
    state.quickOpen = false;
    state.quickResult = null;
    state.activeSegmentIdx = 0;
    const savedPos = _getSavedLecturePos(state.activeTopic.id);
    const totalSegs = (state.activeTopic.segments || []).length;
    const firstAvailable = state.activeTopic.segments.findIndex(s => !s.withdrawn);
    state.lectureResumeIdx = savedPos > 0 && savedPos < totalSegs &&
      !state.activeTopic.segments[savedPos].withdrawn ? savedPos : null;
    state.activeSegmentIdx = Math.max(0, firstAvailable);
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
    state.lecturePlaying = false;
    state.lectureLoadingAudio = false;
    render();
    if (firstAvailable >= 0) playSegment(firstAvailable, 0);
  } catch (err) {
    toast(err.message || 'Не удалось открыть лекцию', 'error');
  }
}

async function startTopicTest(topicId, practiceOnly = false) {
  stopSpeech();
  stopExamTimer();
  state.activeTopic = null;
  state.testResult = null;
  try {
    const qs = practiceOnly ? '?practice_only=true' : '';
    const data = await api(`/api/topics/${encodeURIComponent(topicId)}/test${qs}`);
    const matchedTopic = (state.topics || []).find((t) => String(t.topic_id || t.id) === String(topicId));
    state.activeTest = {
      topicId,
      assessmentId: data.assessment_id ?? null,
      isSpacedReview: Boolean(data.is_spaced_review),
      isGraded: data.is_graded !== false,
      practiceOnly: Boolean(data.practice_only || practiceOnly),
      expectedCount: data.expected_count ?? 9,
      incompleteNotice: data.incomplete_notice || null,
      topicTitle: data.title || data.topic_title || matchedTopic?.title || (practiceOnly ? 'Тренировка без зачёта' : 'Контрольная работа'),
      subject: data.subject || matchedTopic?.subject || 'math',
      tasks: data.tasks || data.items || (Array.isArray(data) ? data : []),
      passThreshold: data.threshold_pct || data.pass_threshold || 70
    };
    state.testAnswers = _loadDraftMap(`bsp_test_draft_${topicId}`);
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
    activateExam(data);
  } catch (err) {
    toast(err.message || 'Не удалось запустить пробник', 'error');
  }
}

async function submitActiveExam(auto = false) {
  if (!state.activeExam || state.examSubmitting) return;
  if (examSavePromise) await examSavePromise;
  clearTimeout(examSaveTimer);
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
      body: { answers, expected_revision: exam.draft_revision }
    });
    state.examResult = res;
    _clearDraftMap(`bsp_exam_draft_${exam.exam_id}`);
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
    toast(auto ? 'Время вышло. Проверены ответы, сохранённые до окончания времени.' : 'Пробник проверен! Посмотри подробный разбор.', auto ? 'warning' : 'success');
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
// A guest gets no token or server account. The selected file lives only in this dialog.
function openLocalSlides(library, setupGuestFile = null) {
  if (document.getElementById('guest-player')) return;
  const dialog = document.createElement('dialog');
  dialog.id = 'guest-player';
  dialog.innerHTML = `
    <div class="guest-row"><b>${setupGuestFile ? 'Демо ученика' : 'Черновик · Только для владельца'}</b><button class="btn btn-ghost" data-exit>Выйти</button></div>
    <p>${setupGuestFile ? 'Примеры без регистрации. Для личной проверки можно открыть файл лекций с устройства. Он не отправляется на сервер.' : 'Внутренняя проверка без публикации. Голос устройства может отличаться от диктора.'}</p>
    <div class="guest-row"><select aria-label="Тема"></select><select aria-label="Блок"></select>
      ${setupGuestFile ? '<label class="btn btn-soft">Открыть файл лекций<input type="file" accept=".json" hidden></label>' : ''}</div>
    <div class="guest-board"></div>
    <input type="range" min="0" max="100" step="0.1" value="0" aria-label="Позиция в блоке">
    <div class="guest-row"><button class="btn btn-primary" data-read>Озвучить</button>
    <button class="btn btn-soft" data-stop>Стоп</button>
    <button class="btn btn-soft" data-prev>Назад</button><button class="btn btn-soft" data-next>Далее</button></div>
    <p role="status"></p><p data-text></p>`;
  document.body.append(dialog);
  const [course, slide] = dialog.querySelectorAll('select');
  const get = selector => dialog.querySelector(selector);
  const seek = get('input[type=range]');
  const message = get('[role=status]');
  let utter = null;
  function stop() {
    if (utter) { utter = null; window.speechSynthesis.cancel(); }
  }
  function move(pct) {
    seek.value = pct;
    currentAudio.currentTime = pct;
    updateLectureProgressDOM();
  }
  function show() {
    stop();
    const topic = library[course.selectedIndex];
    const idx = slide.selectedIndex;
    const seg = topic.segments[idx];
    state.activeTopic = topic;
    state.activeSegmentIdx = idx;
    state.lectureBoardStep = 0;
    state.lectureDurations = topic.segments.map(()=>100);
    currentAudio = {duration:100, currentTime:0, paused:true, pause:stop};
    get('.guest-board').innerHTML = renderLectureVisualBoard(seg,topic,0);
    get('[data-text]').textContent = seg.speech;
    _ensureMathLineTokensDOM(get('#lecture-visual-board'));
    _calibrateBoardAndSubtitlesToTimings(seg,{d:100000,c:[[0,100000,seg.narration_text || seg.speech]]});
    get('[data-prev]').disabled = idx===0;
    get('[data-next]').disabled = idx===topic.segments.length-1;
    message.textContent = 'Для озвучки нужен локальный русский голос устройства.';
    move(0);
  }
  function selectTopic() {
    slide.replaceChildren(...library[course.selectedIndex].segments.map((s,i)=>new Option((i+1)+'. '+s.title)));
    show();
  }
  function load() {
    course.replaceChildren(...library.map(t=>new Option(t.title)));
    selectTopic();
  }
  if (setupGuestFile) setupGuestFile(get, message, topics => { library = topics; load(); });
  dialog.onkeydown = e => e.stopPropagation();
  dialog.onclick = e => {
    e.stopPropagation();
    const item = e.target.closest('[data-vb-step],[data-vb-line]');
    if (!item) return;
    stop();
    const token = Number(e.target.closest('[data-vb-tok]')?.dataset.tokPct);
    const idx = Number(item.dataset.vbStep ?? item.dataset.vbLine);
    const cues = JSON.parse(get('#lecture-visual-board').dataset.cues || '[]');
    if (cues[idx] <= 100) move(token >= 0 && token <= 100 ? token : Number(cues[idx]));
  };
  course.onchange = selectTopic;
  slide.onchange = show;
  get('[data-prev]').onclick = ()=>{slide.selectedIndex--;show()};
  get('[data-next]').onclick = ()=>{slide.selectedIndex++;show()};
  seek.oninput = ()=>{stop();move(Number(seek.value))};
  get('[data-stop]').onclick = stop;
  window.speechSynthesis?.getVoices();
  get('[data-read]').onclick = ()=>{
    stop();
    const voice = window.speechSynthesis?.getVoices().find(v=>v.localService && /^ru/i.test(v.lang));
    if (!voice) {message.textContent='Русский голос не найден. Можно перемещаться по тексту ползунком.';return}
    const text = state.activeTopic.segments[state.activeSegmentIdx].narration_text || get('[data-text]').textContent;
    const u = new SpeechSynthesisUtterance(text);
    utter = u;
    u.voice = voice;
    u.lang = voice.lang;
    move(0);
    u.onboundary = e=>{if(utter===u) move(_spokenWordPct(text,e.charIndex))};
    u.onend = ()=>{if(utter===u){move(100);utter=null}};
    u.onerror = ()=>{if(utter===u)message.textContent='Не удалось запустить озвучку.'};
    window.speechSynthesis.speak(u);
  };
  get('[data-exit]').onclick = ()=>dialog.close();
  dialog.onclose = ()=>{
    stop();
    currentAudio = null;
    state.activeTopic = null;
    state.activeSegmentIdx = state.lectureBoardStep = 0;
    state.lectureDurations = [];
    dialog.remove();
  };
  dialog.showModal();
  load();
}

function openGuestPlayer() {
  if (!state.idOptions || state.idOptions.beta) return;
  if (state.token || document.getElementById('guest-player')) return;
  let library = [{
    title:'Математика · Вычисления', subject:'math', segments:[
      {id:'guest-sum', title:'Сложение дробей', formula_or_code:'$1/4 + 1/2$\n$1/4 + 2/4$\n$3/4$',
       speech:'Сложим одну четвёртую и одну вторую. Заменим одну вторую двумя четвёртыми. Получаем три четвёртых.',
       line_anchors:['сложим','заменим','получаем'].map(x=>({phrases:[x]}))},
      {id:'guest-percent', title:'Проценты', formula_or_code:'$15\\% = 15/100$\n$80 \\cdot 15/100 = 12$',
       speech:'Пятнадцать процентов это пятнадцать сотых. Умножаем восемьдесят на пятнадцать сотых и получаем двенадцать.',
       line_anchors:[{phrases:['пятнадцать']},{phrases:['умножаем']}]}
    ]}, {title:'Информатика · Логика', subject:'inf', segments:[
      {id:'guest-logic', title:'Отрицание', formula_or_code:'a = True\nprint(not a)',
       speech:'Присвоим переменной а значение истина. Выведем отрицание этой переменной. Получим ложь.',
       line_anchors:[{phrases:['присвоим']},{phrases:['выведем']}]}
    ]}];
  openLocalSlides(library, (get, message, replaceLibrary) => {
    get('input[type=file]').onchange = async e => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        if (file.size > 8000000) throw Error();
        const raw = JSON.parse(await file.text());
        if (!dialog.open) return;
        if (!Array.isArray(raw) || !raw.length || raw.length>100) throw Error();
        const str = v => {
          if (typeof v !== 'string' || !v.trim() || v.length>6000) throw Error();
          return v;
        };
        const topics = raw.map(t=>{
          if (!Array.isArray(t.segments) || !t.segments.length || t.segments.length>100) throw Error();
          return {subject:t.subject==='inf'?'inf':'math',title:str(t.title),segments:t.segments.map(s=>({
            id:str(s.id), title:str(s.title), speech:str(s.speech), narration_text:s.narration_text ? str(s.narration_text) : null, formula_or_code:str(s.formula_or_code),
            line_anchors:s.line_anchors.slice(0,100).map(a=>({
              phrases:a.phrases.slice(0,8).map(str),
              ...('narration' in a ? {narration:a.narration === null ? null : str(a.narration)} : {})
            }))
          }))};
        });
        replaceLibrary(topics);
      } catch { message.textContent='Не удалось открыть файл. Выберите JSON с лекциями.'; }
    };
  });
}

function renderBetaAuthView() {
  const reg = state.authMode === 'register' && state.idOptions?.registration_open;
  const opts = state.idOptions || {};
  return `<div class="auth-shell"><div class="auth-layout"><section class="auth-hero">
    <div><span class="logo logo-dark"><span class="logo-mark">${ICONS.zap}</span><span class="logo-txt">без <s>Шпор</s></span></span>
      <h1>Закрытая бета</h1><p>Индивидуальные кабинеты учеников и родителей. Учебный доступ без заказов и оплаты.</p>
      ${opts.synthetic_only ? '<div class="notice notice-info">Только вымышленные данные. Внешний ИИ и серверная озвучка отключены.</div>' : ''}</div>
      <div class="auth-mascots">${mascotSVG('pifagor','idle',70)}${mascotSVG('bayt','happy',70)}</div></section>
    <section class="auth-card"><h2>${reg ? 'Регистрация по приглашению' : 'Вход в кабинет'}</h2>
      ${state.idError ? `<p role="alert">${esc(state.idError)}</p>` : ''}
      ${!opts.registration_open ? '<p class="small muted">Новые приглашения пока закрыты.</p>' : ''}
      <form id="beta-auth-form" data-mode="${reg ? 'register' : 'login'}">
        ${reg ? `<div class="field"><label for="beta-code">Код приглашения от владельца</label><input id="beta-code" name="beta_invitation" required autocomplete="off" maxlength="128"></div>
          <div class="field"><label for="beta-name">Имя или псевдоним</label><input id="beta-name" name="name" required maxlength="120" autocomplete="nickname"></div>
          <div class="field"><label for="beta-role">Роль из приглашения</label><select id="beta-role" name="role"><option value="student">Ученик</option><option value="parent">Родитель</option><option value="admin">Администратор</option></select></div>
          <div class="field"><label for="beta-age">Возраст</label><select id="beta-age" name="age_category" required><option value="">Выберите</option><option value="age_14_17">14–17 лет (с подтверждённым согласием представителя)</option><option value="adult_18_plus">18 лет и старше</option></select></div>
          <div class="field-row"><div class="field"><label for="beta-grade">Класс (для ученика)</label><select id="beta-grade" name="grade">${[8,9,10,11,12].map(g=>`<option value="${g}" ${g===11?'selected':''}>${g}</option>`).join('')}</select></div><div class="field"><label for="beta-exam">Экзамен</label><select id="beta-exam" name="exam_type"><option value="ege">ЕГЭ</option><option value="oge">ОГЭ</option></select></div></div>` : ''}
        <div class="field"><label for="beta-email">Email</label><input id="beta-email" name="email" type="email" required maxlength="255" autocomplete="username"></div>
        <div class="field"><label for="beta-password">Пароль${reg?' (не менее 12 символов)':''}</label><input id="beta-password" name="password" type="password" required ${reg?'minlength="12" autocomplete="new-password"':'autocomplete="current-password"'} maxlength="128"></div>
        ${reg ? `<label class="check-line"><input type="checkbox" name="offer_accepted" required><span>Принимаю <a href="./beta-legal.html?doc=terms" target="_blank" rel="noopener">условия беты</a> (${esc(opts.version)}).</span></label>
          <label class="check-line"><input type="checkbox" name="consent_pdn" required><span>Даю отдельное <a href="./beta-legal.html?doc=consent" target="_blank" rel="noopener">согласие на обработку данных</a>. <a href="./beta-legal.html?doc=privacy" target="_blank" rel="noopener">Политика приватности</a>.</span></label>` : ''}
        <button type="submit" class="btn btn-primary btn-lg btn-block">${reg?'Создать аккаунт':'Войти'}</button>
      </form>
      ${opts.registration_open ? `<button type="button" class="btn btn-ghost btn-block" data-auth-mode="${reg?'login':'register'}">${reg?'Уже есть аккаунт':'У меня есть приглашение'}</button>` : ''}
      <details><summary>\u0423 \u043c\u0435\u043d\u044f \u0435\u0441\u0442\u044c \u043a\u043e\u0434 \u0432\u043e\u0441\u0441\u0442\u0430\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u044f</summary><form id="beta-recovery-form"><div class="field"><label>Email<input name="email" type="email" required maxlength="255" autocomplete="username"></label></div><div class="field"><label>\u041e\u0434\u043d\u043e\u0440\u0430\u0437\u043e\u0432\u044b\u0439 \u043a\u043e\u0434<input name="code" required minlength="20" maxlength="128" autocomplete="off"></label></div><div class="field"><label>\u041d\u043e\u0432\u044b\u0439 \u043f\u0430\u0440\u043e\u043b\u044c<input name="password" type="password" required minlength="12" maxlength="128" autocomplete="new-password"></label></div><button class="btn btn-primary" type="submit">\u0421\u043c\u0435\u043d\u0438\u0442\u044c \u043f\u0430\u0440\u043e\u043b\u044c</button></form></details>
      <p class="xs muted">Для восстановления доступа обратитесь к владельцу беты. Демо-вход и внешние провайдеры отключены.</p>
    </section></div></div>`;
}

function renderAuthView() {
  if (!state.idOptions) return `<div class="auth-shell"><section class="card"><h2>Сервис входа временно недоступен</h2><p>Проверьте соединение и обновите страницу.</p><button class="btn btn-primary" data-beta-retry>Повторить</button></section></div>`;
  if (state.idOptions?.beta) return renderBetaAuthView();
  const refCode = extractRefParam() || sessionStorage.getItem('id_ref') || '';
  const isReg = Boolean(state.idRegistration && !state.token);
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

        <details class="demo-box" open ${state.idOptions?.demo ? "" : "hidden"} style="margin-top:12px">
          <summary class="demo-box-head" style="cursor:pointer;list-style:none">
            <b>⚡ Демо-режим (тестовые данные)</b>
            <span class="chip chip-lime">в 1 клик</span>
          </summary>
          <p class="xs" style="color:#A3ACD6;margin:8px 0">Синтетические профили для ознакомления. Реальные данные и права методиста в демо не открываются.</p>
          <div class="demo-box-btns">
            <button type="button" class="demo-btn" data-demo-role="student">
              <span>🎓 Демо: ученик · Артём Соколов</span>
              <span>лекции, тесты, ИИ →</span>
            </button>
            <button type="button" class="demo-btn" data-demo-role="parent">
              <span>👨‍👩‍👧 Демо: родитель</span>
              <span>отчёт и оплата →</span>
            </button>
          </div>
        </details>
      </section>

      <section class="auth-card">
        ${isReg ? '<h2>Завершите регистрацию</h2>' : '<h2>Вход и регистрация</h2>'}

        ${isReg ? `
        ${state.authDiagDraft ? `
          <div class="notice notice-ok" style="margin-bottom:12px">
            <span>🎯 Черновик диагностики подхвачен: <b>${state.authDiagDraft.exam_type === 'oge' ? 'ОГЭ' : 'ЕГЭ'}</b> · ${esc((state.authDiagDraft.subjects || []).map(subjLabel).join(' + '))} · цель <b>${esc(state.authDiagDraft.target)}</b>. Сохраним в маршрут сразу после регистрации!</span>
          </div>
        ` : ''}
        <form id="auth-form">
          <div class="field-row">
            <div class="field">
              <label for="reg-role">Роль</label>
              <select id="reg-role" name="role">
                <option value="student" ${state.authRole === 'student' ? 'selected' : ''}>Ученик</option>
                <option value="parent" ${state.authRole === 'parent' ? 'selected' : ''}>Родитель</option>
              </select>
            </div>
            ${state.authRole !== 'parent' ? `
              <div class="field">
                <label for="reg-grade">Класс</label>
                <select id="reg-grade" name="grade">
                  ${[8, 9, 10, 11].map((g) => `<option value="${g}" ${Number(state.authGrade) === g ? 'selected' : ''}>${g} класс</option>`).join('')}
                  <option value="12" ${Number(state.authGrade) === 12 ? 'selected' : ''}>Выпускник</option>
                </select>
              </div>
            ` : `
              <div class="field" style="display:flex;align-items:flex-end">
                <span class="xs muted" style="padding-bottom:10px">После входа вы привяжете аккаунт ребёнка по коду.</span>
              </div>
            `}
          </div>
          <div class="field">
            <label for="reg-name">Имя</label>
            <input id="reg-name" name="name" type="text" required placeholder="Имя или псевдоним">
          </div>
          ${state.authRole !== 'parent' ? `
            <div class="field-row">
              <div class="field">
                <label for="reg-exam">Экзамен</label>
                <select id="reg-exam" name="exam_type">
                  <option value="ege" ${state.authExam === 'ege' ? 'selected' : ''}>ЕГЭ (баллы 40–100)</option>
                  <option value="oge" ${state.authExam === 'oge' ? 'selected' : ''}>ОГЭ (оценка 3–5)</option>
                </select>
              </div>
              <div class="field">
                <label for="reg-target">${state.authExam === 'oge' ? 'Цель оценки ОГЭ (3–5)' : 'Цель баллов ЕГЭ (40–100)'}</label>
                <input id="reg-target" name="target_score" type="number" min="${state.authExam === 'oge' ? 3 : 40}" max="${state.authExam === 'oge' ? 5 : 100}" value="${state.authExam === 'oge' ? Math.min(5, Math.max(3, Number(state.authTarget) || 4)) : Math.min(100, Math.max(40, Number(state.authTarget) || 80))}">
              </div>
            </div>
            <div class="field">
              <span class="xs" style="font-weight:700;color:var(--mut);display:block;margin-bottom:6px">Предметы</span>
              <div class="pill-checks">
                <label class="pill-check"><input type="checkbox" name="subj_math" ${(!state.authDiagDraft || (state.authDiagDraft.subjects || []).includes('math')) ? 'checked' : ''}> Математика</label>
                <label class="pill-check"><input type="checkbox" name="subj_inf" ${(!state.authDiagDraft || (state.authDiagDraft.subjects || []).includes('inf')) ? 'checked' : ''}> Информатика</label>
              </div>
            </div>
          ` : ''}
          <div class="field">
            <label for="reg-ref">Реферальный код (если есть)</label>
            <input id="reg-ref" name="ref_code" type="text" placeholder="BEZSHPOR-XXXX" value="${esc(refCode)}">
          </div>
          <div class="field">
            <label for="reg-age-cat">Ваш возраст</label>
            <select id="reg-age-cat" name="age_category" required data-reg-age-cat>
              <option value="">Выберите возраст</option>
              ${state.authRole !== 'parent' ? `<option value="age_14_17" ${state.authAgeCategory === 'age_14_17' ? 'selected' : ''}>14–17 лет</option>` : ''}
              <option value="adult_18_plus" ${state.authAgeCategory === 'adult_18_plus' ? 'selected' : ''}>18 лет и старше</option>
            </select>
            <small>Самостоятельная регистрация с 14 лет. Родительский кабинет доступен взрослым.</small>
          </div>
          <label class="check-line">
            <input name="offer_accepted" type="checkbox" required>
            <span>Принимаю <a href="/#/legal?doc=offer" target="_blank" rel="noopener">условия сервиса</a> (${esc(state.idOptions.version)}).</span>
          </label>
          <label class="check-line">
            <input name="consent_pdn" type="checkbox" required>
            <span>Даю <a href="/#/legal?doc=consent" target="_blank" rel="noopener">согласие на обработку персональных данных</a>. <a href="/#/legal?doc=privacy" target="_blank" rel="noopener">Политика</a></span>
          </label>
          <button type="submit" class="btn btn-primary btn-lg btn-block">${ICONS.arrowR} Создать аккаунт</button>
        </form>
        <a class="btn btn-ghost btn-block" href="/app/">Сменить аккаунт</a>
        ` : `
          <button type="button" class="btn ${state.idOptions?.demo ? 'btn-soft' : 'btn-primary'} btn-lg btn-block" data-guest-player>${state.idOptions?.demo ? 'Гостевой плеер (без аккаунта)' : 'Войти в демо ученика'}</button>
          <p class="xs muted" style="margin:8px 0">Плеер лекций без регистрации. Прогресс не сохраняется.</p>
          <p class="small muted" style="margin:14px 0">${state.idOptions?.providers?.length
            ? 'Выберите способ входа. Для нового профиля укажите возраст и имя после входа. Самостоятельная регистрация с 14 лет.'
            : 'Вход в личный кабинет временно недоступен. Демо работает без аккаунта.'}</p>
          ${state.idError ? `<p role="alert">${esc(state.idError)}</p>` : ''}
          ${[['vk','VK ID'],['yandex','Яндекс ID']].map(([key,label]) =>
            state.idOptions?.providers.includes(key)
            ? `<a class="btn btn-primary btn-lg btn-block" style="margin-bottom:12px" href="/api/auth/id/${key}/start">Войти через ${label}</a>`
            : `<button class="btn btn-soft btn-lg btn-block" disabled style="margin-bottom:12px">${label} · пока недоступен</button>`
          ).join('')}
          <p class="xs muted">Используйте тот же способ при следующем входе. У разных сервисов отдельные профили. <a href="/#/legal?doc=privacy">Политика обработки данных</a></p>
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
      ...(!state.idOptions?.beta ? [{ id: 'billing', label: 'Оплата подписки', icon: ICONS.wallet }] : []),
      { id: 'profile', label: 'Профиль', icon: ICONS.user }
    ];
  }
  if (role === 'admin' || role === 'methodist') {
    return [
      {id:'content-review',label:'Выпуск лекций',icon:ICONS.book},
      { id: 'admin', label: 'Админка методиста', icon: ICONS.shield },
      ...(state.idOptions?.beta && state.user?.is_owner ? [{id:'beta-admin',label:'Управление бетой',icon:ICONS.users}] : []),
      { id: 'lectures', label: 'Лекции (предпросмотр)', icon: ICONS.play },
      { id: 'bank', label: 'Банк заданий', icon: ICONS.book },
      ...(!state.idOptions?.beta ? [{ id: 'tutor', label: 'ИИ-репетитор', icon: ICONS.bot }] : []),
      { id: 'profile', label: 'Профиль', icon: ICONS.user }
    ];
  }
  const openMistakes = Number(state.dashboard?.personal_route?.open_mistakes_count ?? state.mistakesData?.open_count ?? 0);
  return [
    { id: 'today', label: 'Сегодня', icon: ICONS.home },
    { id: 'lectures', label: 'Лекции и темы', icon: ICONS.play },
    { id: 'bank', label: 'Банк заданий', icon: ICONS.book },
    { id: 'mistakes', label: 'Мои ошибки', icon: ICONS.sparkles, badge: openMistakes > 0 ? openMistakes : 0 },
    { id: 'bookmarks', label: 'Конспект', icon: ICONS.book },
    { id: 'exams', label: 'Пробники', icon: ICONS.timer },
    { id: 'tutor', label: 'ИИ-репетитор', icon: ICONS.bot },
    { id: 'progress', label: 'Успеваемость', icon: ICONS.chart },
    { id: 'achievements', label: 'Достижения и бонусы', icon: ICONS.award },
    ...(!state.idOptions?.beta ? [{ id: 'billing', label: 'Подписка и заказы', icon: ICONS.wallet }] : []),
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
          <span>${esc((state.user?.is_owner ? 'Владелец' : roleLabel(state.user?.role)))}${state.user?.exam_type ? ` · ${String(state.user.exam_type).toUpperCase()}` : ''}</span>
        </div>
      </div>
      <nav class="sb-nav">
        ${nav.map((item) => `
          <button type="button" class="sb-item ${state.tab === item.id ? 'on' : ''}" data-tab="${item.id}">
            ${item.icon}
            <span>${esc(item.label)}</span>
            ${item.badge ? `<span class="sb-badge">${item.badge}</span>` : ''}
          </button>
        `).join('')}
      </nav>
      <div class="sb-foot">
        ${state.idOptions?.beta ? `<span class="xs muted">${state.idOptions.synthetic_only ? "Тестовые данные" : "Закрытая бета"}${state.user?.beta_access_until ? ` · до ${esc(fmtDate(state.user.beta_access_until))}` : ""}</span>` : `<a href="../" class="sb-link">${ICONS.arrowL} На лендинг</a>`}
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
            <span class="chip chip-blue">${esc((state.user?.is_owner ? 'Владелец' : roleLabel(state.user?.role)))}</span>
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
function _ruBlockWord(n) {
  const a = Math.abs(Math.floor(Number(n) || 0));
  if (a % 100 >= 11 && a % 100 <= 14) return 'блоков';
  const r = a % 10;
  return r === 1 ? 'блок' : (r >= 2 && r <= 4 ? 'блока' : 'блоков');
}

function _fallbackStepCategory(kind) {
  if (kind === 'lecture') return 'Теория · Лекция';
  if (kind === 'review') return 'Повторение теории';
  if (kind === 'practice') return 'Практика · Задачи';
  if (kind === 'mistake') return 'Разбор ошибок';
  if (kind === 'check') return 'Проверка знаний';
  return 'Шаг плана';
}

function _formatRouteStepHeading(st) {
  const topicTitle = st.topic_title || '';
  if (st.kind === 'practice' && topicTitle) {
    const cnt = st.practice_count || 5;
    const w = ruPlural(cnt, 'задачу', 'задачи', 'задач');
    return `Решить ${cnt} ${w}: «${topicTitle}»`;
  }
  if (st.kind === 'check' && topicTitle) {
    return `Проверка знаний: «${topicTitle}»`;
  }
  return st.title || 'Шаг плана';
}

function renderTodayInteractiveSlot() {
  if (state.activeDiag) {
    const tasks = state.activeDiag.tasks || [];
    return `
    <section class="card diag-card" id="today-interactive-slot" style="margin-bottom:18px">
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
          ${state.diagExamType === 'oge' ? 'Целевая оценка (3–5):' : 'Цель баллов:'}
          <input type="number" id="diag-target-input" min="${state.diagExamType === 'oge' ? 3 : 40}" max="${state.diagExamType === 'oge' ? 5 : 100}" value="${esc(clampTargetScore(state.diagExamType, state.diagTarget))}" style="width:68px;padding:5px 8px;border:1px solid var(--line2);border-radius:8px;background:var(--bg)">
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
    <section class="card diag-card" id="today-interactive-slot" style="margin-bottom:18px">
      <div class="card-head">
        <div>
          <h3 class="card-title">✅ Персональный план обновлён!</h3>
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
  if (state.activeSprint) {
    return `
    <section class="card diag-card" id="today-interactive-slot" style="margin-bottom:18px">
      <div class="card-head">
        <div>
          <h3 class="card-title">⚡ Спринт слабых мест (${(state.activeSprint.tasks || []).length} задач)</h3>
          <span class="xs muted">Реши 5 коротких задач — за 5/5 начислим +8 бонусов (раз в день) и закроем шаг разминки</span>
        </div>
        <button type="button" class="btn btn-ghost btn-sm" data-close-sprint>Закрыть</button>
      </div>
      <form id="sprint-submit-form" style="display:flex;flex-direction:column;gap:10px">
        ${(state.activeSprint.tasks || []).map((t, i) => `
          <div class="diag-q-card">
            <div style="display:flex;justify-content:space-between;gap:8px;margin-bottom:4px">
              <span class="xs" style="font-weight:800">${i + 1}. ${esc(t.topic_title)}</span>
              <span class="chip ${isInf(t.subject) ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(t.subject))}</span>
            </div>
            <div class="small" style="margin-bottom:6px">${fmtMd(t.statement_md)}</div>
            <input type="text" data-sprint-ans="${esc(t.id)}" value="${esc(state.sprintAnswers[t.id] || '')}" placeholder="Твой ответ">
          </div>
        `).join('')}
        <button type="submit" class="btn btn-lime btn-sm" style="align-self:flex-start">Проверить спринт</button>
      </form>
    </section>`;
  }
  if (state.sprintResult) {
    return `
    <section class="card" id="today-interactive-slot" style="margin-bottom:18px">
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
    </section>`;
  }
  return '';
}

function renderTodayTab() {
  const d = state.dashboard || {};
  const st = d.stats || {};
  const route = d.personal_route || null;
  const diagSaved = d.diagnostic || state.user?.diag || null;
  const mathScore = st.predicted_scores?.math ?? 0;
  const infScore = st.predicted_scores?.inf ?? 0;
  const mathUntested = Boolean(st.predicted_untested?.math) && Number(mathScore) === 0;
  const infUntested = Boolean(st.predicted_untested?.inf) && Number(infScore) === 0;
  const streak = st.streak_days ?? 0;
  const bonus = getBonusBalance();
  const mockExamsCount = Number(st.mock_exams_count ?? 0);
  const reviews = d.spaced_reviews || [];
  const dueReviews = reviews.filter((r) => r.due_now);
  const userSubjs = Array.isArray(state.user?.subjects) && state.user.subjects.length ? state.user.subjects : ['math', 'inf'];
  const showMath = userSubjs.includes('math');
  const showInf = userSubjs.includes('inf');

  const steps = (route && route.enabled && Array.isArray(route.today_steps)) ? route.today_steps : [];
  const doneCount = steps.filter((s) => s.done).length;
  const curStep = steps.find((s) => s.is_current) || steps.find((s) => !s.done) || null;
  const dayPct = steps.length ? Math.round((doneCount / steps.length) * 100) : 0;
  const goalLbl = route
    ? (route.exam_type === 'oge' && Number(route.target_score) <= 5
      ? `Оценка ${route.target_score}`
      : `${route.target_score} ${ruPlural(route.target_score, 'балл', 'балла', 'баллов')}`)
    : '—';

  const heroGuide = (route && route.enabled && steps.length)
    ? (curStep
      ? `Иди по блокам по порядку (1 → ${steps.length}). Сейчас начни с блока «Шаг ${curStep.step_num || 1}: ${curStep.category || _fallbackStepCategory(curStep.kind)}».`
      : `🎉 Все ${steps.length} ${_ruBlockWord(steps.length)} плана на сегодня закрыты! Можешь отдохнуть или решить пробник.`)
    : 'Рекомендации маршрута отключены — выбирай любую лекцию или задачи в свободном режиме.';

  return `
  <section class="today-hero-card">
    <div class="today-hero-left">
      <div class="today-hero-pills">
        <span class="chip chip-lime">План на сегодня</span>
        ${route ? `<span class="chip chip-dark" style="max-width:100%;white-space:normal">Маршрут ИИ ${esc(route.source_label || 'по темам курса')}</span>` : ''}
      </div>
      <h2>Привет, ${esc(state.user?.name || 'ученик')}! Вот твой план на сегодня</h2>
      <p class="today-hero-sub">${esc(heroGuide)}</p>
      ${steps.length ? `
        <div class="today-hero-prog">
          <div class="today-hero-prog-top">
            <span>Выполнено сегодня: <b>${doneCount} из ${steps.length}</b> ${steps.length === 1 ? 'блока' : 'блоков'}</span>
            <span>~${route?.total_minutes || 0} мин на весь план</span>
          </div>
          <div class="prog-bar dark lime"><i style="width:${dayPct}%"></i></div>
        </div>
      ` : ''}
    </div>
    <div class="today-hero-right">
      <div class="today-hero-mascots">
        ${showMath ? mascotSVG('pifagor', 'happy', 52) : ''}
        ${showInf ? mascotSVG('bayt', 'idle', 52) : ''}
      </div>
      ${route ? `
        <div class="today-hero-stats">
          <div class="ths-tile">
            <span>🎯 Цель</span>
            <b>${esc(goalLbl)}</b>
          </div>
          <div class="ths-tile">
            <span>⏳ До экзамена</span>
            <b>${route.days_left !== null && route.days_left !== undefined
              ? `${route.days_left} дн.`
              : `<button type="button" class="ths-link" data-route-edit-toggle>Указать дату</button>`}</b>
          </div>
          <div class="ths-tile">
            <span>⚡ Темп · ~${route.total_minutes || 0} мин</span>
            <b>${esc(route.intensity_label || 'Обычный')}</b>
          </div>
        </div>
        <button type="button" class="btn ${state.routeEditOpen ? 'btn-lime' : 'btn-dark-ghost'} btn-sm" data-route-edit-toggle>
          ${state.routeEditOpen ? '✓ Готово' : '⚙️ Настроить план'}
        </button>
      ` : ''}
    </div>
  </section>

  ${renderPersonalRouteCard(route, { diagSaved })}
  ${renderTodayInteractiveSlot()}

  <div class="today-overview-grid">
    <section class="today-ov-card">
      <div class="today-ov-head">
        <span class="today-ov-ic">📊</span>
        <h3>Статистика и прогноз</h3>
      </div>
      <div class="today-ov-metrics">
        ${showMath ? `
          <div class="tov-stat">
            <span class="xs muted">Математика</span>
            <b class="blue">${mathUntested ? '—' : `${mathScore}/100`}</b>
          </div>` : ''}
        ${showInf ? `
          <div class="tov-stat">
            <span class="xs muted">Информатика</span>
            <b class="violet">${infUntested ? '—' : `${infScore}/100`}</b>
          </div>` : ''}
        <div class="tov-stat">
          <span class="xs muted">Серия</span>
          <b>🔥 ${streak} дн.</b>
        </div>
        <div class="tov-stat">
          <span class="xs muted">Бонусы</span>
          <b class="teal">${bonus}</b>
        </div>
      </div>
      <p class="xs muted" style="margin-top:4px">${(showMath && mathUntested) || (showInf && infUntested) ? 'Данные появятся после первых ответов. Учебная точность — не официальный экзаменационный балл.' : state.idOptions?.beta ? 'Бонусы отмечают учебные достижения.' : '1 бонус = 1 ₽ скидки на подписку (до 15%).'}</p>
      <button type="button" class="btn btn-soft btn-sm today-ov-btn" data-tab="progress">Вся успеваемость →</button>
    </section>

    <section class="today-ov-card ${diagSaved?.completed_at ? 'exam' : 'diag'}">
      ${diagSaved?.completed_at ? `
        <div class="today-ov-head">
          <span class="today-ov-ic">⏱️</span>
          <h3>Пробный экзамен</h3>
        </div>
        <p class="small" style="color:var(--txt);margin-bottom:6px"><b>${mockExamsCount > 0 ? `Сдано пробников: ${mockExamsCount}` : 'Проверь силы в формате экзамена'}</b></p>
        <p class="xs muted">Короткий (10 задач · 30 мин) или расширенный (18 задач · 90 мин) с разбором слабых тем. Диагностика: ${diagSaved.correct_count ?? 0}/${diagSaved.total ?? 0} (${diagSaved.accuracy_pct ?? 0}%).</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:auto">
          <button type="button" class="btn btn-primary btn-sm" data-tab="exams">К пробникам →</button>
          <button type="button" class="btn btn-ghost btn-sm" data-start-diag>Обновить диагностику</button>
        </div>
      ` : `
        <div class="today-ov-head">
          <span class="today-ov-ic">🎯</span>
          <h3>Входная диагностика</h3>
        </div>
        <p class="small" style="color:var(--txt);margin-bottom:6px"><b>6 коротких задач · ~5 минут</b></p>
        <p class="xs muted">Узнаем твой текущий уровень, поднимем слабые темы в Шаг 1–2 плана и начислим <b>+15 бонусов</b>.</p>
        <button type="button" class="btn btn-lime btn-sm today-ov-btn" data-start-diag>Пройти диагностику →</button>
      `}
    </section>

    <section class="today-ov-card">
      <div class="today-ov-head">
        <span class="today-ov-ic">🔁</span>
        <h3>Повторения по расписанию</h3>
      </div>
      ${dueReviews.length ? `
        <div class="tov-review-list">
          ${dueReviews.slice(0, 2).map((r) => `
            <div class="tov-review-row">
              <div>
                <b>${esc(r.title || r.topic_title || 'Тема')}</b>
                <span class="xs muted">${esc(subjLabel(r.subject))} · интервал ${r.interval_days || 1} дн.</span>
              </div>
              <button type="button" class="btn btn-primary btn-sm" data-start-test="${esc(r.topic_id)}">Повторить</button>
            </div>
          `).join('')}
        </div>
      ` : `
        <p class="small" style="color:var(--teal);font-weight:700">На сегодня долгов нет ✓</p>
        <p class="xs muted">После сдачи контрольной темы сами попадают сюда через 1 → 3 → 7 → 14 → 30 дней.</p>
      `}
      <button type="button" class="btn btn-ghost btn-sm today-ov-btn" data-tab="mistakes">Журнал ошибок →</button>
    </section>
  </div>

  ${renderWeeklyChallengesSection(d.weekly_challenges)}`;
}

function renderLecturesTab() {
  if (state.activeTest) return renderControlTestView();
  if (state.activeTopic) return renderLecturePlayerView();

  const ownerPreview = state.idOptions?.beta && state.user?.is_owner;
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
            const tState = t.topic_state || (isDone ? 'good' : isCur ? 'recommended' : 'not_started');
            const tStateLbl = t.topic_state_label || (isDone ? 'Хороший результат' : isCur ? 'Рекомендуемая' : 'Не изучалась');
            const paidLocked = t.accessible_by_tariff === false;
            return `
            <div class="skill-node ${isDone ? 'done' : isCur ? 'active' : ''}">
              <div class="skill-node-top">
                <span class="xs" style="font-weight:800">${esc(tStateLbl)}</span>
                <span class="skill-gain">${paidLocked ? 'По тарифу' : `+${gain} б.`}</span>
              </div>
              <b class="small" style="line-height:1.3">${esc(t.title)}</b>
              <div class="xs muted">${esc(examTypeLabel(t.exam_type))} · ${esc(subjLabel(t.subject))}${t.kim_number ? ` · КИМ №${esc(t.kim_number)}` : ''}</div>
              <div class="prog-bar ${inf ? 'inf' : ''}" style="margin:2px 0"><i style="width:${pct}%"></i></div>
              <div style="display:flex;gap:6px;margin-top:4px">
                <button type="button" class="btn ${inf ? 'btn-violet' : 'btn-primary'} btn-sm" style="flex:1;padding:6px 10px" ${ownerPreview ? 'data-preview-draft' : 'data-open-topic'}="${esc(tid)}">${ICONS.play} ${ownerPreview ? 'Черновик' : paidLocked ? 'Тариф' : 'Лекция'}</button>
                <button type="button" class="btn btn-ghost btn-sm" style="padding:6px 10px" data-start-test="${esc(tid)}">Проверка</button>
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
          <button type="button" class="btn ${inf ? 'btn-violet' : 'btn-primary'} btn-sm" ${ownerPreview ? 'data-preview-draft' : 'data-open-topic'}="${esc(tid)}">${ICONS.play} ${ownerPreview ? 'Черновик' : 'Лекция'}</button>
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

function _computeBoardLineCues(seg, lines) {
  const n = lines.length;
  if (!n) return [0];
  const srcCues = (Array.isArray(seg?._calLineCues) && seg._calLineCues.length === n)
    ? seg._calLineCues
    : seg?.line_cues;
  if (Array.isArray(srcCues) && srcCues === seg?._calLineCues && seg?.line_anchors?.[0]?.narration !== undefined) return srcCues;
  if (Array.isArray(srcCues) && srcCues.length === n) {
    let prev = 0;
    return srcCues.map((v, i) => {
      const raw = Number(v);
      if (i === 0) return 0;
      const gap = Math.min(1, 98 / Math.max(1, n - 1));
      const ceiling = 98 - gap * (n - 1 - i);
      const value = Number.isFinite(raw) ? raw : (i / n) * 98;
      const clamped = Math.min(ceiling, Math.max(prev + gap, value));
      prev = clamped;
      return clamped;
    });
  }
  const speech = _segSpeechText(seg).toLowerCase();
  const speechLen = Math.max(1, speech.length);
  let cursor = 0;
  const rawCues = lines.map((line, i) => {
    if (i === 0) return 0;
    const clean = String(line || '')
      .replace(/\\[a-z]+/g, ' ')
      .replace(/[{}^_]/g, ' ')
      .trim()
      .toLowerCase();
    const tokens = (clean.match(/[a-zа-яё0-9]{2,}|\d+/g) || [])
      .filter((t) => !['dfrac', 'frac', 'sqrt', 'cdot', 'text', 'left', 'right', 'imes', 'pm', 'leq', 'geq'].includes(t))
      .slice(0, 4);
    let found = -1;
    for (const tok of tokens) {
      const pos = speech.indexOf(tok, cursor);
      if (pos >= 0 && pos < speechLen) {
        found = pos;
        break;
      }
    }
    if (found >= 0) {
      cursor = found + 1;
      return Math.round((found / speechLen) * 100);
    }
    return Math.round((i / n) * 100);
  });
  let prev = 0;
  return rawCues.map((c, i) => {
    if (i === 0) return 0;
    const gap = Math.min(2, 96 / Math.max(1, n - 1));
    const val = Math.min(96 - gap * (n - 1 - i), Math.max(prev + gap, c));
    prev = val;
    return val;
  });
}

function renderSnowLine() {
  return '«' + ['Л·Ё·Д', '␣', 'И', '␣', 'С·Н·Е·Г'].map((word,i) =>
    '<span class="vb-tok" data-vb-tok="0:' + i + '" data-tok-pct="101" data-tok-label="' +
    (word === '␣' ? 'Пробел' : word.replaceAll('·','')) + '">' + word + '</span>').join('·') + '»';
}

function renderLectureVisualBoard(seg, topic, stepIdx) {
  const inf = isInf(topic?.subject);
  const raw = String(seg?.formula_or_code || seg?.formula || seg?.code || '').trim();
  let lines = raw ? raw.split('\n').map((l) => l.trimEnd()).filter((l) => l.trim().length > 0) : [];
  if (!lines.length) {
    lines = _segSpeechText(seg)
      .split(/(?<=[.!?])\s+/)
      .filter(Boolean)
      .slice(0, 4);
  }
  const focusIdx = lines.length ? Math.max(0, Math.min(lines.length - 1, Number(stepIdx) || 0)) : 0;
  const baseTips = _buildBoardTips(seg, inf);
  const tips = Array.from({ length: Math.max(lines.length, 3) }, (_, i) => baseTips[i % baseTips.length]);
  const cues = _computeBoardLineCues(seg, lines);
  const tokenPlan = _computeBoardTokenPlan(seg, lines, cues, inf);
  const diagHTML = renderBoardVisualDiagram(seg, topic, focusIdx);
  const miniSvg = diagHTML ? '' : _renderBoardMiniDiagram(seg, topic, inf);
  const isWorked = seg?.segment_role === 'worked_example';
  const badgeText = isWorked
    ? `🧑‍🏫 Разбор задачи ${seg.example_num || 1} из ${seg.example_total || 1}${seg.difficulty_label ? ` · ${seg.difficulty_label}` : ''}`
    : (inf ? 'Трассировка и код' : 'Пошаговый разбор');

  return `
    <div class="visual-board ${inf ? 'inf' : ''} ${isWorked ? 'is-worked' : ''}" id="lecture-visual-board" data-spoken-plan="${_spokenBoardPlan(seg.id) ? 1 : ''}" data-step="${focusIdx}" data-focus="${focusIdx}" data-cues="${esc(JSON.stringify(cues))}" data-tips="${esc(JSON.stringify(tips))}" data-token-plan="${esc(JSON.stringify(tokenPlan))}">
      <div class="vb-head">
        <div class="vb-head-left">
          <span class="vb-badge ${isWorked ? 'worked' : ''}">${esc(badgeText)}</span>
          <span class="vb-live-tok" id="vb-live-tok" style="visibility:hidden"></span>
        </div>
        ${miniSvg}
      </div>

      ${seg?.problem_statement ? `
        <div class="vb-problem-card">
          <div class="vb-prob-head">
            <span>📌 Условие задачи ${seg.example_num || 1}/${seg.example_total || 1}</span>
            ${seg.example_num === 1 && seg.example_total ? `<small>По сложности темы разбираем ${seg.example_total} ${ruPlural(seg.example_total, 'задачу', 'задачи', 'задач')}</small>` : ''}
          </div>
          <div class="vb-prob-body">${fmtMd(seg.problem_statement)}</div>
        </div>
      ` : ''}

      <div class="vb-workspace ${diagHTML ? '' : 'no-diag'}">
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
                ${inf ? `<span class="vb-ln">${i + 1}</span><code>${(seg.id === 'oge-inf-1-ex1' ? (i === 0 ? renderSnowLine() : esc(line)) : _renderTokenizedCodeLine(line, i, tokenPlan[i]))}</code>` : `<span class="vb-expr">${typeof window !== 'undefined' && window.katex ? renderMathHTML(line, { auto: true }) : _highlightMathLine(line)}</span>`}
              </div>
            `).join('')}
          </div>
        </div>
        ${diagHTML ? `<div class="vb-diagram-slot" id="vb-diagram-slot">${diagHTML}</div>` : ''}
      </div>

      <div class="vb-footer">
        <div class="vb-callout">
          <span class="vb-callout-dot"></span>
          <span id="vb-callout-text">${esc(tips[focusIdx % tips.length] || tips[0])}</span>
        </div>
        ${inf ? `<button type="button" class="vb-sandbox-btn" data-board-to-sandbox title="Скопировать код с доски в песочницу Python и запустить">💻 В песочницу</button>` : ''}
        <div class="vb-steps" role="group" aria-label="Акцент на строке">
          ${lines.map((_, s) => `<button type="button" class="vb-step-dot ${s === focusIdx ? 'on' : ''}" data-vb-step="${s}">${s + 1}</button>`).join('')}
        </div>
      </div>
    </div>`;
}

function checkBeforeAttempt(seg) {
  return seg?.check && !(state.segCheckAttempts[seg.id] > 0) && seg.segment_role !== 'worked_example';
}

let qaRequestId = 0;

function lectureQuestionHTML() {
  if (!state.qaOpen || !state.activeTopic) return '';
  const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
  const mascot = MASCOTS[_segMascot(state.activeTopic)];
  const altSimpler = seg.alt?.simpler || seg.alt_simpler || 'Объясним проще: разбей шаг на два маленьких действия и проверь знак на каждом.';
  const altExample = seg.alt?.example || seg.alt_example || 'Пример: подставь конкретное число и проследи результат — так формула запомнится сразу.';
  const faqs = seg.faq || seg.faqs || [];
  return `      <section class="qa-drawer" id="qa-drawer">
        <div class="qa-drawer-head">
          <h3>Вопрос по этому шагу</h3>
          <button type="button" class="btn btn-teal btn-sm" data-close-qa>Продолжить ▶</button>
        </div>
        <form id="qa-free-form" class="qa-input-row">
          <input name="question" id="qa-question-input" maxlength="2000" type="text" aria-label="Вопрос по текущему шагу" required placeholder="Свой вопрос по этому блоку лекции…">
          <button type="button" id="btn-qa-voice" class="btn btn-ghost btn-sm mic-btn ${state.qaListening ? 'recording' : ''}" data-qa-voice title="Задать вопрос голосом (STT)">${state.qaListening ? '🔴 Слушаю…' : '🎙️ Голос'}</button>
          <button type="submit" ${state.qaLoading ? 'disabled' : ''} class="btn btn-primary btn-sm">${ICONS.send} Спросить</button>
        </form>
        <div aria-live="polite">
        ${state.qaLoading ? `<div class="qa-answer">Думаю над объяснением…</div>` : ''}
        ${state.qaAnswer ? `<div class="qa-answer"><b>${esc(mascot.shortName)}:</b> ${fmtMd(state.qaAnswer)} <div style="margin-top:8px"><button type="button" class="btn btn-soft btn-sm" data-speak-qa>🔊 Прослушать ответ</button>${state.idOptions?.beta && state.qaMessageId ? `<button type="button" class="btn btn-ghost btn-sm" data-beta-feedback="tutor" data-message="${esc(state.qaMessageId)}">Отметить ошибку</button>` : ''}</div></div>` : ''}
        </div>
        <div class="qa-quick">
          <button type="button" class="btn btn-soft btn-sm" data-qa-alt="simpler">Объяснить проще (0 ₽)</button>
          <button type="button" class="btn btn-soft btn-sm" data-qa-alt="example">Покажи на примере (0 ₽)</button>
          <button type="button" class="btn btn-soft btn-sm" data-qa-steps>Разбери по шагам</button>
          ${faqs.map((f, fi) => `
            <button type="button" class="qa-faq-btn" data-qa-faq="${fi}">FAQ (0 ₽): ${esc(f.q || f.question)}</button>
          `).join('')}
        </div>
        <input type="hidden" id="qa-alt-simpler-text" value="${esc(altSimpler)}">
        <input type="hidden" id="qa-alt-example-text" value="${esc(altExample)}">
      </section>
`;
}

function pinLectureStep() {
  const stage = document.getElementById('lecture-stage');
  const line = stage?.querySelector('.vb-line.is-focus');
  if (!line || !state.qaOpen) return;
  for (const selector of ['.vb-lines', '.cinema-content-col']) {
    const box = line.closest(selector);
    if (!box) continue;
    const rect = line.getBoundingClientRect();
    const area = box.getBoundingClientRect();
    if (rect.top < area.top || rect.bottom > area.bottom) {
      box.scrollTop += rect.top - area.top - Math.max(0, (box.clientHeight - rect.height) / 2);
    }
  }
}

function updateLectureQuestion(focus = false) {
  const host = document.getElementById('lecture-question');
  if (!host) return;
  const draft = host.querySelector('input[name="question"]')?.value || '';
  const stage = host.closest('#lecture-stage');
  if (state.qaOpen && !stage.classList.contains('asking')) {
    const top = Math.max(0, stage.getBoundingClientRect().top);
    stage.style.setProperty('--qa-offset', (top + 12) + 'px');
  }
  stage.classList.toggle('asking', state.qaOpen);
  host.scrollTop = 0;
  host.innerHTML = lectureQuestionHTML();
  const field = host.querySelector('input[name="question"]');
  if (field) {
    field.value = draft;
    if (focus) field.focus({preventScroll:true});
  }
  pinLectureStep();
  updateMascotDOM();
}

function resetLectureQuestion() {
  ++qaRequestId;
  _stopQaAudio();
  if (state.qaListening) {
    const rec = window._egeSttRec;
    if (rec) {
      rec.onresult = rec.onerror = rec.onend = null;
      try { rec.abort(); } catch {}
      window._egeSttRec = null;
    }
    state.qaListening = false;
  }
  state.qaLoading = false;
  state.qaAnswer = null;
  state.qaMessageId = null;
  state.qaOpen = false;
}

function renderLecturePlayerView() {
  const topic = state.activeTopic;
  if (topic.segments?.every(s => s.withdrawn)) {
    return `<section class="card" role="status">
      <h2>${esc(topic.title)}</h2>
      <p>Лекция пока недоступна. Материалы проходят проверку перед публикацией.</p>
      <button type="button" class="btn btn-ghost" data-back-topics>${ICONS.arrowL} Ко всем темам</button>
    </section>`;
  }
  const inf = isInf(topic.subject);
  const kind = inf ? 'bayt' : 'pifagor';
  const mascot = MASCOTS[kind];
  const segs = getSegments(topic);
  const idx = Math.max(0, Math.min(state.activeSegmentIdx, segs.length - 1));
  const seg = segs[idx];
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
  const stepIdx = Math.max(0, Number(state.lectureBoardStep) || 0);

  const isFs = Boolean(document.fullscreenElement);
  const statusLabel = state.lectureLoadingAudio
    ? 'Готовим озвучку…'
    : state.lecturePlaying
      ? '⏸ Идёт лекция'
      : state.qaOpen
        ? '▶ Пауза · вопрос'
        : state.lectureFinished
          ? '↻ Лекция завершена'
          : '▶ Пауза';
  const trCues = _buildSubtitleCues(speechText, seg?.subtitle_cues);
  const exampleIdx = segs.findIndex(s => !s.withdrawn && s.segment_role === 'worked_example');
  const firstIdx = segs.findIndex(s => !s.withdrawn);
  const quick = topic.quick;
  const showLab = inf
    ? ['inf-1','inf-2','inf-3','inf-5','inf-7','inf-8','inf-9','inf-11','inf-12','inf-13','inf-14','oge-inf-11'].includes(topic.id)
    : widgetKind !== 'quad' || ['math-1','oge-math-2','math-14'].includes(topic.id);

  return `
  <div class="player-shell cinema-shell">
    <div class="player-head">
      <button type="button" class="btn btn-ghost btn-sm" data-back-topics>${ICONS.arrowL} Ко всем темам</button>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <span class="chip ${inf ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(topic.subject))} · ${esc(examTypeLabel(topic.exam_type))}</span>
        ${state.idOptions?.beta ? `<button type="button" class="btn btn-ghost btn-sm" data-beta-feedback="lecture">Сообщить о проблеме</button>` : ""}
        <button type="button" class="btn btn-lime btn-sm" data-complete-lecture="${esc(topic.id)}">Отметить (+5)</button>
        <button type="button" class="btn btn-primary btn-sm" data-start-test="${esc(topic.id)}">Проверить знания</button>
      </div>
    </div>
    <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px" aria-label="Формат изучения темы">
      ${firstIdx >= 0 ? `<button type="button" class="btn btn-soft btn-sm" data-seg-idx="${firstIdx}">Изучить подробно</button>` : ''}
      ${quick ? `<button type="button" class="btn btn-ghost btn-sm" data-quick-toggle aria-expanded="${!!state.quickOpen}">${state.quickOpen ? 'Свернуть объяснение' : 'Краткое объяснение'}</button>` : ''}
      ${exampleIdx >= 0 ? `<button type="button" class="btn btn-ghost btn-sm" data-seg-idx="${exampleIdx}">Посмотреть примеры</button>` : ''}
      ${topic.practice_tasks?.length ? '<button type="button" class="btn btn-ghost btn-sm" data-lec-scroll-practice>Сразу к практике</button>' : ''}
      <button type="button" class="btn btn-ghost btn-sm" data-start-practice-test="${esc(topic.id)}">Проверить свои знания</button>
      <button type="button" class="btn btn-ghost btn-sm" data-open-qa>Задать вопрос ИИ</button>
    </div>

    ${quick && state.quickOpen ? `
      <section id="quick-lesson" class="card" style="margin-bottom:16px;line-height:1.55">
        <h3 class="card-title">Главная идея</h3>
        <p style="margin:8px 0 12px">${esc(quick.idea)}</p>
        <div class="hint-box"><b>Разберём пример</b><p>${esc(quick.example)}</p></div>
        <h4 style="margin:14px 0 4px">Теперь попробуй сам</h4>
        <p>${esc(quick.question)}</p>
        <form id="quick-check" class="qa-input-row" style="margin:10px 0;flex-wrap:wrap">
          <input required name="ans" aria-label="Ответ на разминку" autocomplete="off" placeholder="${quick.answer.includes('/') ? 'Дробь a/b' : 'Целое число'}" value="${esc(state.quickResult?.input || '')}">
          <button type="submit" class="btn btn-primary btn-sm">Проверить</button>
        </form>
        <div role="status">${state.quickResult ? `<div class="attempt-box ${state.quickResult.ok ? 'ok' : 'bad'}">${esc(state.quickResult.msg)}</div>` : ''}</div>
        <small class="muted">Разминка без оценки. Результат не влияет на прогресс.</small>
      </section>
    ` : ''}
    ${state.lectureResumeIdx !== null && state.lectureResumeIdx > 0 && state.activeSegmentIdx === 0 ? `
      <div class="lec-resume-bar">
        <span>В прошлый раз ты остановился на <b>блоке ${state.lectureResumeIdx + 1}</b> из ${segs.length}.</span>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <button type="button" class="btn btn-primary btn-sm" data-resume-saved-seg="${state.lectureResumeIdx}">⏮ Продолжить с блока ${state.lectureResumeIdx + 1}</button>
          <button type="button" class="btn btn-ghost btn-sm" data-dismiss-resume>С начала</button>
        </div>
      </div>
    ` : ''}

    <section class="stage-card cinema ${state.qaOpen ? 'asking' : ''} ${inf ? 'inf' : ''}" id="lecture-stage">
      <div class="stage-top">
        <div class="stage-top-left">
          <div class="cinema-mascot-pip">
            <div id="stage-mascot-slot">${mascotSVG(kind, state.mascotState, 46)}</div>
            <div class="cinema-mascot-pip-meta">
              <b>${esc(mascot.shortName || mascot.name)}</b>
              <span id="stage-eq" class="speech-eq ${state.speaking ? 'on' : ''}"><i></i><i></i><i></i><i></i></span>
            </div>
          </div>
          <div class="stage-meta">
            <b>${esc(topic.title)}</b>
            <span>Блок ${idx + 1} из ${segs.length} · ${esc(seg.title || topic.title)}${seg.module_part ? ` <em class="chip xs" style="margin-left:6px;background:rgba(255,255,255,.16);color:#fff">${esc(seg.module_part)}</em>` : ''}</span>
          </div>
        </div>
        <div class="stage-controls">
          <button type="button" class="lec-status-pill" id="lec-status-pill" data-lec-toggle-play title="Пауза / продолжить (Пробел)">${esc(statusLabel)}</button>
          <button type="button" class="btn btn-stop-q btn-sm" data-open-qa>✋ Стоп, есть вопрос!</button>
          <button type="button" class="btn btn-dark-ghost btn-sm" id="btn-lec-fs" data-lec-fullscreen title="На весь экран (F)">
            ${isFs ? '🗗 Выйти' : '⛶ На весь экран'}
          </button>
        </div>
      </div>

      <div class="cinema-body">
        <div class="cinema-content-col">
          ${seg.withdrawn
            ? `<div class="notice notice-warn" style="margin:24px auto;max-width:560px"><span>⛔ Этот блок временно снят с показа (${esc(seg.withdrawn_reason || 'проверка материалов')}). Переходи к следующему блоку.</span></div>`
            : renderLectureVisualBoard(seg, topic, stepIdx)}
        </div>
        <div id="lecture-question">${lectureQuestionHTML()}</div>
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
            <p class="xs">Закрепи тему — забери +5 бонусных баллов или переходи сразу к контрольной из 9 задач.</p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button type="button" class="btn btn-dark-ghost btn-sm" data-seg-idx="0">↻ Повторить сначала</button>
            <button type="button" class="btn btn-lime btn-sm" data-complete-lecture="${esc(topic.id)}">Завершить (+5)</button>
            <button type="button" class="btn btn-primary btn-sm" data-start-test="${esc(topic.id)}">Контрольная (9) →</button>
            <button type="button" class="btn btn-soft btn-sm" data-request-next-topic="${esc(topic.id)}">Следующая тема →</button>
          </div>
        </div>
      ` : ''}

      <div class="yt-controls">
        <div class="yt-chapters ${segs.length > 6 ? 'compact' : ''}" role="tablist" aria-label="Блоки лекции">
          ${segs.map((s, i) => {
            const isEx = s.segment_role === 'worked_example';
            const lbl = segs.length > 6
              ? (isEx ? `🎯${s.example_num || ''}` : `${i + 1}`)
              : (isEx ? `🎯 ${esc(s.title || `Задача ${s.example_num || ''}`)}` : `${i + 1}. ${esc(s.title || `Блок ${i + 1}`)}`);
            return `
            <button type="button" class="yt-chapter ${isEx ? 'is-example' : ''} ${i === idx ? 'active' : i < idx ? 'done' : ''}" style="flex-grow:${Math.max(1, Math.round(tl.durs[i] || 10))}" data-seg-idx="${i}" title="${i + 1}. ${esc(s.title || `Блок ${i + 1}`)}">
              <span class="yt-ch-track">
                <i class="yt-ch-fill" style="width:${i < idx ? '100' : i === idx ? tl.segPct.toFixed(2) : '0'}%"></i>
              </span>
              <span class="yt-ch-label">${lbl}</span>
            </button>`;
          }).join('')}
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
            <button type="button" class="yt-btn yt-btn-text ${state.lectureTranscriptOpen ? 'active' : ''}" data-lec-transcript title="Интерактивный текст блока (клик по фразе перематывает)">📜 Текст</button>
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

    ${state.lectureTranscriptOpen && trCues.length ? `
      <section class="lec-transcript-box" id="lec-transcript-box">
        <div class="lec-tr-head">
          <b>📜 Текст блока ${idx + 1} · кликни по любой фразе, чтобы перемотать</b>
          <button type="button" class="btn btn-ghost btn-sm" data-lec-transcript>Скрыть</button>
        </div>
        <div class="lec-tr-list">
          ${trCues.map((c, ci) => `<button type="button" class="lec-tr-cue ${ci === activeCue.idx ? 'active' : ''}" data-seek-seg-pct="${c.startPct.toFixed(1)}">${esc(c.text)}</button>`).join('')}
        </div>
      </section>
    ` : ''}

    ${state.ttsWithdrawnNotice ? `<div class="attempt-box" style="margin-bottom:10px;border-color:var(--amber,#d97706);background:rgba(245,158,11,.1)"><b>Озвучка остановлена:</b> ${esc(state.ttsWithdrawnNotice)}</div>` : ''}
    ${check ? `
      <section class="check-box">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:6px">
          <h4 style="margin:0">Проверь себя</h4>
          ${(check.step_hint || check.hint) ? `<button type="button" class="btn btn-soft btn-sm" data-seg-hint-toggle>${state.segHintOpen[seg.id] ? 'Скрыть подсказку' : '💡 Подсказка'}</button>` : ''}
        </div>
        <p style="font-size:.9rem;margin-bottom:10px">${fmtMd(check.q || check.question || check.prompt)}</p>
        ${state.segHintOpen[seg.id] && (check.step_hint || check.hint) ? `<div class="hint-box" style="margin-bottom:10px"><b>Подсказка (первый шаг):</b> ${fmtMd(check.step_hint || check.hint)}</div>` : ''}
        ${Array.isArray(check.options) && check.options.length ? `
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            ${check.options.map((opt, oi) => `
              <button type="button" class="btn btn-ghost btn-sm" data-check-opt="${oi}">${esc(opt)}</button>
            `).join('')}
          </div>
        ` : `
          <form id="seg-check-form" class="qa-input-row">
            <input name="ans" type="text" required placeholder="${check.answer_type === 'ordered_tuple' ? 'Сначала x, затем y через ;' : 'Твой ответ'}">
            <button type="submit" class="btn btn-primary btn-sm">Проверить</button>
          </form>
          ${renderAnswerQuickPad(inf ? 'inf' : 'math')}
        `}
        ${state.segCheckResult ? `<div class="attempt-box ${state.segCheckResult.ok ? 'ok' : 'bad'}">${fmtMd(state.segCheckResult.msg)}${!state.segCheckResult.ok && (state.segCheckAttempts[seg.id] || 0) >= 2 ? `<div style="margin-top:8px"><button type="button" class="btn btn-soft btn-sm" data-seg-replay-step>↩ Вернуться к шагу объяснения</button></div>` : ''}</div>` : ''}
        ${check.transfer?.q && (state.segCheckResult?.ok || (state.segCheckAttempts[seg.id] || 0) >= 3) ? `
          <div class="hint-box" style="margin-top:12px">
            <b>Попробуй на другой задаче</b>
            <p class="small" style="margin:6px 0">${fmtMd(check.transfer.q)}</p>
            <form id="seg-transfer-form" class="qa-input-row">
              <input name="ans" type="text" required placeholder="${check.transfer.answer_type === 'ordered_tuple' ? 'x и y через ;' : 'Ответ на задачу закрепления'}">
              <button type="submit" class="btn btn-teal btn-sm">Проверить ответ</button>
            </form>
            ${state.segTransferResult?.[seg.id] ? `<div class="attempt-box ${state.segTransferResult[seg.id].ok ? 'ok' : 'bad'}" style="margin-top:8px">${fmtMd(state.segTransferResult[seg.id].msg)}</div>` : ''}
          </div>
        ` : ''}
        <div class="signal-row" aria-label="Что именно непонятно?">
          <span class="xs muted" style="align-self:center;font-weight:700">Что именно непонятно?</span>
          <button type="button" class="btn btn-ghost btn-sm" data-seg-signal="why_formula">Откуда формула</button>
          <button type="button" class="btn btn-ghost btn-sm" data-seg-signal="steps">Промежуточные шаги</button>
          <button type="button" class="btn btn-ghost btn-sm" data-seg-signal="example">Конкретный пример</button>
          <button type="button" class="btn btn-ghost btn-sm" data-seg-signal="simpler">Простыми словами</button>
        </div>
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
          <h3 class="card-title">🤖 Пошаговый исполнитель Робот (ОГЭ №15 (Робот))</h3>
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

    ${showLab ? `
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
    ` : ''}

    ${(() => {
      const pTasks = topic.practice_tasks || [];
      if (!pTasks.length) return '';
      const solvedCnt = pTasks.filter(solvedTask).length;
      return `
      <section class="card lec-practice-box">
        <div class="card-head">
          <div>
            <h3 class="card-title">✍️ Закрепи тему · заданий в подборке ${pTasks.length}</h3>
            <span class="xs muted">Решай задачи без перехода в общий банк — с подсказками и проверкой формул</span>
          </div>
          <span class="chip ${solvedCnt === pTasks.length ? 'chip-lime' : 'chip-blue'}">Решено ${solvedCnt}/${pTasks.length}</span>
        </div>
        <div style="display:flex;flex-direction:column;gap:12px">
          ${pTasks.map((task, idx) => {
            const hints = state.bankHints[task.id] || [];
            const attempt = state.bankAttempts[task.id];

            return `
            <article class="lec-prac-item">
              <div class="test-item-head" style="margin-bottom:6px">
                <span class="chip chip-blue">Задача ${idx + 1}</span>
                ${feedbackTaskButton(task, topic.id)}
                <span class="stars-diff">${diffStars(task.difficulty)}</span>
                <button type="button" class="bm-btn ${state.bookmarkKeys.includes(`task:${task.id}`) ? 'saved' : ''}" data-bookmark-toggle data-bm-kind="task" data-bm-ref="${esc(task.id)}" data-bm-topic="${esc(topic.id)}" data-bm-title="${esc(topic.title)}" title="Сохранить задачу в конспект">${state.bookmarkKeys.includes(`task:${task.id}`) ? '🔖 В конспекте' : '🔖 Сохранить'}</button>
              </div>
              <div style="font-size:.93rem;margin-bottom:10px;white-space:pre-wrap">${fmtMd(task.statement_md || '')}</div>
              <form class="qa-input-row" data-task-attempt="${esc(task.id)}">
                ${renderTaskAnswerInput(task,{name:'answer',scope:'inline',required:true,value:state.bankDrafts[task.id]})}
                <button type="submit" class="btn btn-primary btn-sm">Проверить</button>
                ${practiceHint(task,hints)}
              </form>
              ${renderAnswerQuickPad(isInf(task.subject || topic.subject) ? 'inf' : 'math')}
              ${hints.map((h, i) => `<div class="hint-box"><b>Подсказка ${i + 1}:</b> ${fmtMd(h)}</div>`).join('')}
              ${practiceFeedback(attempt)}
            </article>`;
          }).join('')}
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:14px">
          <button type="button" class="btn btn-primary btn-sm" data-start-test="${esc(topic.id)}">Контрольная (9 задач) →</button>
          <button type="button" class="btn btn-ghost btn-sm" data-start-practice-test="${esc(topic.id)}">Тренировка без зачёта</button>
          <button type="button" class="btn btn-soft btn-sm" data-request-next-topic="${esc(topic.id)}">Перейти к следующей теме маршрута →</button>
        </div>
      </section>
      <section class="card note-box" style="margin-top:14px">
        <div class="card-head" style="margin-bottom:8px">
          <h3 class="card-title">📝 Моя заметка к лекции</h3>
          <span class="chip ${state.bookmarkKeys.includes(`lecture:${topic.id}`) ? 'chip-teal' : ''}">${state.bookmarkKeys.includes(`lecture:${topic.id}`) ? 'Сохранено в конспекте' : 'Личный конспект'}</span>
        </div>
        <form id="lecture-note-form" data-note-topic="${esc(topic.id)}" data-note-title="${esc(topic.title)}">
          <textarea name="note" rows="3" placeholder="Запиши формулу, лайфхак или ловушку по теме «${esc(topic.title)}»…" class="route-inp" style="width:100%;resize:vertical">${esc(((state.bookmarks || []).find((b) => b.kind === 'lecture' && String(b.ref_id) === String(topic.id))?.note) || '')}</textarea>
          <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap">
            <button type="submit" class="btn btn-primary btn-sm">Сохранить заметку</button>
            <button type="button" class="btn btn-ghost btn-sm" data-tab="bookmarks">Открыть весь конспект →</button>
          </div>
        </form>
      </section>`;
    })()}
  </div>`;
}

function renderControlTestView() {
  const test = state.activeTest;
  const inf = isInf(test.subject);
  const mascotKind = inf ? 'bayt' : 'pifagor';
  const res = state.testResult;

  if (res) {
    if (res.invalidated_by_withdrawal) {
      return `
      <div class="player-shell">
        <div class="player-head">
          <button type="button" class="btn btn-ghost btn-sm" data-exit-test>${ICONS.arrowL} Вернуться к лекции</button>
          <button type="button" class="btn btn-primary btn-sm" data-tab="today">На главную →</button>
        </div>
        <div class="test-result-hero" style="border-color:var(--amber,#d97706)">
          ${mascotSVG(mascotKind, 'thinking', 80)}
          <div style="flex:1;min-width:220px">
            <span class="chip chip-amber">Контрольная прервана без штрафа</span>
            <h2 style="font-family:var(--fd);font-size:1.35rem;margin:8px 0">Одно из заданий отозвано на проверку</h2>
            <p>${esc(res.notice || 'Результат не засчитан и не влияет на расписание повторений. Доступна бесплатная замена варианта.')}</p>
            <div style="margin-top:12px">
              <button type="button" class="btn btn-primary" data-start-test="${esc(test.topicId)}">Начать новый вариант</button>
            </div>
          </div>
        </div>
      </div>`;
    }
    const score = Number(res.score_pct ?? res.score ?? 0);
    const passed = res.passed ?? score >= (test.passThreshold || 70);
    const items = res.items || res.results || [];
    const correctN = res.correct_count ?? res.correct ?? 0;
    const statusLabel = res.result_status_label || (score >= 90 ? 'Отличный результат' : score >= 70 ? 'Уверенное владение' : score >= 50 ? 'Хороший результат' : score >= 25 ? 'Рекомендуем повторить' : 'Начальный результат');
    const recText = res.recommendation_text || res.mascot_summary || (passed ? 'Уверенный уровень владения темой!' : `Ты правильно решил ${correctN} из ${res.total ?? test.tasks.length} заданий. Для уверенного владения темой попробуй достичь результата 70% и выше.`);
    return `
    <div class="player-shell">
      <div class="player-head">
        <button type="button" class="btn btn-ghost btn-sm" data-exit-test>${ICONS.arrowL} Вернуться к теме</button>
        <button type="button" class="btn btn-primary btn-sm" data-tab="today">На главную →</button>
      </div>
      <div class="test-result-hero ${passed ? 'pass' : ''}">
        ${mascotSVG(mascotKind, passed ? 'happy' : 'thinking', 80)}
        <div style="flex:1;min-width:220px">
          <span class="chip ${score >= 70 ? 'chip-teal' : score >= 50 ? 'chip-blue' : 'chip-amber'}">${esc(statusLabel)}</span>
          <h2 style="font-family:var(--fd);font-size:1.5rem;margin:8px 0">${Math.round(score)}% (${correctN}/${res.total ?? test.tasks.length})</h2>
          <p style="font-weight:600">${esc(recText)}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px">
            <span class="chip chip-blue">${state.idOptions?.beta ? "Учебный доступ беты" : "Доступ ко всем темам тарифа открыт"}</span>
            ${res.next_review_days ? `<span class="chip chip-teal">Рекомендуем повторить через ${res.next_review_days} дн.</span>` : ''}
            ${res.bonus_awarded ? `<span class="chip chip-lime">+${res.bonus_awarded} бонусных баллов</span>` : ''}
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px">
            <button type="button" class="btn btn-soft btn-sm" data-scroll-test-breakdown>Разобрать ошибки</button>
            <button type="button" class="btn btn-ghost btn-sm" data-open-topic="${esc(test.topicId)}">Повторить сложные моменты</button>
            <button type="button" class="btn btn-primary btn-sm" data-start-test="${esc(test.topicId)}">Попробовать ещё раз</button>
            <button type="button" class="btn btn-lime btn-sm" data-request-next-topic="${esc(test.topicId)}">Продолжить маршрут</button>
            <button type="button" class="btn btn-ghost btn-sm" data-tab="lectures">Выбрать другую тему</button>
          </div>
        </div>
      </div>

      <section class="card" id="test-breakdown-section">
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
      </section>
    </div>`;
  }

  return `
  <div class="player-shell">
    <div class="player-head">
      <button type="button" class="btn btn-ghost btn-sm" data-exit-test>${ICONS.arrowL} Назад к лекции</button>
      <span class="chip ${test.isGraded === false ? 'chip-amber' : 'chip-blue'}">${test.isGraded === false ? `Тренировка без оценки (${test.tasks.length} из ${test.expectedCount || 9})` : `9 задач: 4 + 3 + 2 · порог ${test.passThreshold || 70}%`}</span>
    </div>
    ${test.isGraded === false || test.isSpacedReview ? `<div class="notice notice-warn" style="margin-bottom:12px"><span>${esc(test.incompleteNotice || 'Пока не хватает новых задач для зачёта. Можно потренироваться без оценки. Твой прогресс сохранится.')}</span></div>` : ''}
    <form id="control-test-form">
      ${test.tasks.map((task, idx) => `
        <div class="test-item">
          <div class="test-item-head">
            <span class="chip chip-blue">Задача ${idx + 1}</span>
            <span class="stars-diff">${diffStars(task.difficulty)}</span>
          </div>
          <p style="font-size:.95rem;margin-bottom:10px;white-space:pre-wrap">${fmtMd(task.statement_md || task.prompt || task.question)}</p>
          ${renderTaskAnswerInput(task, { scope: 'test', name: `test_${task.id}`, extraAttr: `data-test-task="${esc(task.id)}"`, cls: 'field-input', value: state.testAnswers[task.id] || '', style: 'width:100%;max-width:340px;background:var(--bg);border:1.5px solid var(--line2);border-radius:11px;padding:10px 13px' }, 'Введи ответ')}
          ${renderAnswerQuickPad(inf ? 'inf' : 'math')}
          ${feedbackTaskButton(task, task.topic_id || test.topicId)}
        </div>
      `).join('')}
      <button type="submit" class="btn btn-lime btn-lg">${test.isGraded === false ? 'Завершить тренировку →' : 'Сдать контрольную на проверку →'}</button>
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
    <span>Выбери формат тренировки: <b>${isFull ? 'расширенная тренировка (18 задач · 90 мин)' : 'короткая тренировка (10 задач · 30 мин)'}</b>. Это подборка по навыкам, а не официальный КИМ. Результат показывает долю верных ответов в этой тренировке.</span>
    <div class="seg-filter" role="group" aria-label="Режим тренировки">
      <button type="button" class="${!isFull ? 'on' : ''}" data-exam-mode="quick">Короткая (10 · 30м)</button>
      <button type="button" class="${isFull ? 'on' : ''}" data-exam-mode="full">Расширенная (18 · 90м)</button>
    </div>
  </div>

  ${(state.examOpen || []).length ? `<section class="card" id="exam-resume-list">
    <h3>Незавершённые пробники</h3>
    <p class="small muted">Перерыв не останавливает таймер. Ответы сохраняются автоматически при наличии связи.</p>
    ${(state.examOpen || []).map(e => `<div class="notice" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
      <span>${esc(examTypeLabel(e.exam_type))} · ${esc(subjLabel(e.subject))} · ${e.answered_count}/${e.total} ответов · ${e.expired ? 'время вышло' : fmtTimer(e.remaining_sec)}</span>
      <button class="btn btn-primary btn-sm" data-exam-resume="${e.exam_id}">Продолжить</button>
      <button class="btn btn-ghost btn-sm" data-exam-abandon="${e.exam_id}">Завершить без оценки</button>
    </div>`).join('')}
  </section>` : ''}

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
        <p class="exam-track-info">${isFull ? '18 задач · 90 мин · расширенный разбор' : '10 задач · 30 мин'} · +15 бонусов (от 50%)</p>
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
              const scoreText = `${pct}% верных`;
              const scoreSub = `<div class="xs muted">${correct} из ${total}</div>`;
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
      <button type="button" class="btn btn-danger btn-sm" data-exam-exit ${state.examSubmitting ? 'disabled' : ''}>Сохранить и выйти</button>
    </div>

    <div class="notice notice-info" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <span id="exam-save-status" role="status" aria-live="polite">${esc(state.examSaveStatus || '')}</span>
      <button class="btn btn-ghost btn-sm" data-exam-save>Повторить сохранение</button>
      <button class="btn btn-ghost btn-sm" data-exam-reload>Загрузить сохранённое</button>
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
          ${task.kim_number ? `<span class="chip">Ориентир №${esc(task.kim_number)}</span>` : ''}
          ${task.topic_title ? `<span class="chip chip-violet">${esc(task.topic_title)}</span>` : ''}
        </div>
        <span class="stars-diff">${diffStars(task.difficulty)}</span>
        <button type="button" class="bm-btn ${state.bookmarkKeys.includes(`task:${task.id}`) ? 'saved' : ''}" data-bookmark-toggle data-bm-kind="task" data-bm-ref="${esc(task.id)}" data-bm-topic="${esc(task.topic_id || '')}" data-bm-title="${esc(task.kim_number ? `Ориентир №${task.kim_number}` : 'Задача')}" title="Сохранить задачу в конспект">${state.bookmarkKeys.includes(`task:${task.id}`) ? '🔖 В конспекте' : '🔖 Сохранить'}</button>
      </div>
      <div class="exam-statement">${fmtMd(task.statement_md || '')}</div>
      <div class="exam-answer-row">
        <label for="exam-answer-input">Твой ответ</label>
        <input id="exam-answer-input" type="text" data-exam-answer="${esc(task.id)}" value="${esc(state.examAnswers[task.id] || '')}" placeholder="Введи ответ" autocomplete="off">
      </div>
      ${renderAnswerQuickPad(isInf(exam.subject) ? 'inf' : 'math')}
      ${feedbackTaskButton(task, task.topic_id)}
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
  const good = isOge ? (res.grade_oge != null ? Number(res.grade_oge) >= 4 : pct >= 70) : Number(res.scaled_score || 0) >= 60;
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
        <div class="exam-score-num">${pct}%</div>
        <div class="exam-score-sub">Верно ${correct} из ${total} · тренировка</div>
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

function solvedTask(task) {
  const local = state.bankAttempts[task.id];
  return Boolean(task.solved || local?.solved || local?.ok);
}

function practiceFeedback(attempt) {
  if (!attempt?.msg) return '';
  const review = attempt.solution || attempt.expected;
  return `<div class="attempt-box ${attempt.ok ? 'ok' : 'bad'}" role="status">
    ${esc(attempt.msg)}
    ${review ? `<details style="margin-top:8px">
      <summary style="cursor:pointer;font-weight:700">Показать разбор и ответ</summary>
      <div style="white-space:pre-wrap;overflow-wrap:anywhere">${fmtMd(attempt.solution || '')}</div>
      ${attempt.expected && !attempt.solution?.endsWith('Ответ: '+attempt.expected+'.') ? `<b>Ответ: ${esc(attempt.expected)}</b>` : ''}
    </details>` : ''}
  </div>`;
}

function practiceHint(task, hints) {
  const max = Math.min(3,Number(task.hints_count ?? 3));
  if (!max) return '';
  const step = hints.length+1;
  return `<button type="button" class="btn btn-soft btn-sm" data-task-hint="${esc(task.id)}" data-hint-step="${step}" ${step>max?'disabled':''}>
    ${step>max?'Подсказки открыты':max===1?'Подсказка':`Подсказка ${step}/${max}`}
  </button>`;
}

function renderBankTab() {
  const allTasks = state.bankTasks || [];
  const fExam = state.bankFilters.exam_type;
  const fSubj = state.bankFilters.subject;
  const filteredTopics = (state.topics || []).filter((t) =>
    (!fExam || String(t.exam_type || '').toLowerCase() === fExam) &&
    (!fSubj || String(t.subject || '').toLowerCase() === fSubj)
  );
  const series = state.bankSeries && state.bankSeries.topicId === state.bankFilters.topic_id ? state.bankSeries : null;
  const solvedInSeries = series ? (series.solvedIds || []).length : 0;
  const targetN = series ? Number(series.targetCount || 5) : 0;
  const baseTasks = series && !series.showAll && allTasks.length > targetN ? allTasks.slice(0, targetN) : allTasks;
  const statusFilter = state.bankFilters.status || 'all';
  const solvedCount = baseTasks.filter((t) => solvedTask(t)).length;
  const unsolvedCount = Math.max(0, baseTasks.length - solvedCount);
  const tasks = statusFilter === 'solved'
    ? baseTasks.filter((t) => solvedTask(t))
    : statusFilter === 'unsolved'
      ? baseTasks.filter((t) => !solvedTask(t))
      : baseTasks;
  const srcLabel = (task) => {
    if (task && typeof task === 'object' && task.origin_label) return task.origin_label;
    return 'На проверке';
  };
  return `
  <div class="filter-bar">
    <div class="field">
      <label for="bank-filter-exam">Экзамен</label>
      <select id="bank-filter-exam">
        <option value="">Все</option>
        <option value="ege" ${fExam === 'ege' ? 'selected' : ''}>ЕГЭ</option>
        <option value="oge" ${fExam === 'oge' ? 'selected' : ''}>ОГЭ</option>
      </select>
    </div>
    <div class="field">
      <label for="bank-filter-subject">Предмет</label>
      <select id="bank-filter-subject">
        <option value="">Все предметы</option>
        <option value="math" ${fSubj === 'math' ? 'selected' : ''}>Математика</option>
        <option value="inf" ${fSubj === 'inf' ? 'selected' : ''}>Информатика</option>
      </select>
    </div>
    <div class="field">
      <label for="bank-filter-topic">Тема</label>
      <select id="bank-filter-topic">
        <option value="">Все темы</option>
        ${filteredTopics.map((t) => `<option value="${esc(t.topic_id || t.id)}" ${String(state.bankFilters.topic_id) === String(t.topic_id || t.id) ? 'selected' : ''}>${esc(t.title)}</option>`).join('')}
      </select>
    </div>
    <div class="field">
      <label for="bank-filter-diff">Сложность</label>
      <select id="bank-filter-diff">
        <option value="">Любая</option>
        <option value="1" ${state.bankFilters.difficulty === '1' ? 'selected' : ''}>★ Лёгкая</option>
        <option value="2" ${state.bankFilters.difficulty === '2' ? 'selected' : ''}>★★ Средняя</option>
        <option value="3" ${state.bankFilters.difficulty === '3' ? 'selected' : ''}>★★★ Сложная</option>
      </select>
    </div>
    <button type="button" class="btn btn-primary" data-apply-bank-filter>Найти</button>
    <button type="button" class="btn btn-ghost" data-reset-bank-filters>Сбросить</button>
  </div>

  ${baseTasks.length > 0 ? `
    <div class="bank-status-row" style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
      <div class="seg-filter" role="group" aria-label="Статус задач">
        <button type="button" class="${statusFilter === 'all' ? 'on' : ''}" data-bank-status="all">Показано (${baseTasks.length})</button>
        <button type="button" class="${statusFilter === 'unsolved' ? 'on' : ''}" data-bank-status="unsolved">Нерешённые (${unsolvedCount})</button>
        <button type="button" class="${statusFilter === 'solved' ? 'on' : ''}" data-bank-status="solved">Решённые (${solvedCount})</button>
      </div>
      <span class="xs muted">Тренировка отдельных навыков. После попытки можно открыть разбор. Это не официальные задания ФИПИ.</span>
      <span class="xs muted">Загружено ${baseTasks.length} из ${state.bankTotalCount ?? baseTasks.length}</span>
    </div>
  ` : ''}

  ${series && allTasks.length > 0 ? `
    <div class="card" style="margin-bottom:14px;padding:12px 16px;border:1.5px solid #A5B4FC;background:#EEF2FF">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
        <div>
          <b>🎯 Серия маршрута: зачтено ${solvedInSeries} из ${targetN}</b>
          <div class="xs muted">Засчитывается верный ответ на задачу по теме «${esc(series.topicTitle || '')}».</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          ${allTasks.length > targetN ? `<button type="button" class="btn btn-soft btn-sm" data-toggle-series-all>${series.showAll ? `Показать только ${targetN}` : `Показать все (${allTasks.length})`}</button>` : ''}
          ${solvedInSeries >= targetN ? `<button type="button" class="btn btn-lime btn-sm" data-request-next-topic="${esc(series.topicId)}">К следующей теме →</button>` : ''}
        </div>
      </div>
      <div class="ach-prog" style="margin-top:8px"><i style="width:${Math.min(100, Math.round(solvedInSeries / Math.max(1, targetN) * 100))}%"></i></div>
    </div>
  ` : ''}

  ${tasks.length ? tasks.map((task) => {
    const hints = state.bankHints[task.id] || [];
    const attempt = state.bankAttempts[task.id];

    const tExam = String(task.exam_type || '').toLowerCase();
    return `
    <article class="task-card" data-bank-item="${esc(task.id)}">
      <div class="test-item-head">
        <div style="display:flex;gap:7px;flex-wrap:wrap;align-items:center">
          <span class="chip ${isInf(task.subject) ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(task.subject))}</span>
          ${tExam ? `<span class="chip ${tExam === 'oge' ? 'chip-amber' : 'chip-teal'}">${examTypeLabel(tExam)}</span>` : ''}
          ${task.kim_number ? `<span class="chip">Ориентир №${esc(task.kim_number)}</span>` : ''}
          ${task.topic_title ? `<span class="chip">${esc(task.topic_title)}</span>` : ''}
          ${task.answer_checked ? '<span class="chip xs" title="Ответ сверен контрольным расчётом. Задание создано с помощью ИИ.">Тренировка · ответ проверен расчётом · ИИ</span>' : `<span class="chip xs">${esc(srcLabel(task))}</span>`}
          ${solvedTask(task) ? '<span class="chip chip-teal">Решено</span>' : ''}
        </div>
        <span class="stars-diff">${diffStars(task.difficulty)}</span>
        <button type="button" class="bm-btn ${state.bookmarkKeys.includes(`task:${task.id}`) ? 'saved' : ''}" data-bookmark-toggle data-bm-kind="task" data-bm-ref="${esc(task.id)}" data-bm-topic="${esc(task.topic_id || '')}" data-bm-title="${esc(task.kim_number ? `Ориентир №${task.kim_number}` : 'Задача')}" title="Сохранить задачу в конспект">${state.bookmarkKeys.includes(`task:${task.id}`) ? '🔖 В конспекте' : '🔖 Сохранить'}</button>
        ${feedbackTaskButton(task, task.topic_id)}
        <button type="button" class="btn btn-ghost btn-sm" style="padding:2px 7px;font-size:.72rem" data-report-task="${esc(task.id)}" data-report-ver="${esc(task.content_version_id || '')}" title="Сообщить об ошибке в задании">🚩 Ошибка?</button>
      </div>
      <div style="font-size:.95rem;margin-bottom:12px;white-space:pre-wrap;overflow-wrap:anywhere">${fmtMd((task.statement_md || task.prompt || task.title || "").replaceAll("=A1*2+$A$1", "`=A1*2+$A$1`"))}</div>
      <form class="qa-input-row" data-task-attempt="${esc(task.id)}">
        ${renderTaskAnswerInput(task, { scope: 'bank', name: 'answer', required: true, value:state.bankDrafts[task.id] }, task.answer_type==='integer'?'Целое число':task.answer_type==='digit_string'?'Цифры подряд':'Введи ответ')}
        <button type="submit" class="btn btn-primary btn-sm">Проверить</button>
        ${practiceHint(task,hints)}
      </form>
      ${String(state.issueDraft?.taskId) === String(task.id) ? `
        <form class="issue-inline-form" data-issue-form style="margin-top:10px;padding:10px;border:1px solid var(--line2);border-radius:10px;background:var(--bg);display:flex;gap:8px;flex-wrap:wrap;align-items:center">
          <input type="hidden" name="task_id" value="${esc(task.id)}">
          <input type="hidden" name="content_version_id" value="${esc(task.content_version_id || '')}">
          <select name="reason" style="padding:6px 8px;border:1px solid var(--line2);border-radius:8px;background:var(--sur)">
            <option value="wrong_key">Неверный ответ/ключ</option>
            <option value="typo">Опечатка</option>
            <option value="unclear">Непонятное условие</option>
            <option value="formatting">Ошибка оформления</option>
            <option value="other">Другое</option>
          </select>
          <input type="text" name="comment" placeholder="Комментарий (необязательно)" style="flex:1;min-width:160px;padding:6px 8px;border:1px solid var(--line2);border-radius:8px;background:var(--sur)">
          <button type="submit" class="btn btn-primary btn-sm">Отправить</button>
          <button type="button" class="btn btn-ghost btn-sm" data-cancel-issue>Отмена</button>
        </form>
      ` : ''}
      ${renderAnswerQuickPad(isInf(task.subject) ? 'inf' : 'math')}
      ${hints.map((h, i) => `<div class="hint-box"><b>Подсказка ${i + 1}:</b> ${fmtMd(h)}</div>`).join('')}
      ${practiceFeedback(attempt)}
    </article>`;
  }).join('') : `
    <div class="empty-state">
      <b>${baseTasks.length ? "Среди загруженных задач таких пока нет" : "Задач по выбранным фильтрам не нашлось"}</b>
      <p class="small muted" style="margin:6px 0 12px">Попробуй ослабить фильтр экзамена, предмета или темы.</p>
      <button type="button" class="btn btn-soft btn-sm" data-reset-bank-filters>Сбросить фильтры</button>
    </div>
  `}
  ${(!series || series.showAll) && allTasks.length < state.bankTotalCount ? `
    <button type="button" class="btn btn-soft btn-block" data-bank-more>Показать ещё · осталось ${state.bankTotalCount-allTasks.length}</button>
  ` : ''}`;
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
      ${msgs.length ? msgs.map((m, mIdx) => {
        const isUser = m.role === 'user';
        const isRefusal = /без шпор|не выдаю|не дам|памятка откроется/i.test(m.content || m.text || '');
        const speaking = state.tutorSpeakingIdx === mIdx;
        return `
        <div class="chat-msg ${isUser ? 'user' : 'assistant'} ${!isUser && isRefusal ? 'refusal' : ''}">
          ${!isUser ? mascotSVG(kind, isRefusal ? 'strict' : (speaking ? 'speaking' : 'idle'), 34) : ''}
          <div class="chat-bub">${fmtMd(m.content || m.text || m.reply || '')}${!isUser ? `<div style="margin-top:6px"><button type="button" class="btn btn-ghost btn-sm tutor-speak-btn" data-speak-tutor="${mIdx}">${speaking ? '⏹ Стоп' : '🔊 Озвучить'}</button>${state.idOptions?.beta && m.id ? `<button type="button" class="btn btn-ghost btn-sm" data-beta-feedback="tutor" data-message="${esc(m.id)}">Отметить ошибку</button>` : ''}</div>` : ''}${m.created_at ? `<span class="chat-meta">${fmtDateTime(m.created_at)}${m.tier ? ` · ${esc(m.tier)}` : ''}</span>` : ''}</div>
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
      <textarea name="message" rows="1" required placeholder="Вопрос ${esc(mascot.shortName)}… (Enter)"></textarea>
      <button type="button" class="btn btn-lime" data-tutor-send aria-label="Отправить сообщение" ${state.tutorSending ? 'disabled' : ''}>${ICONS.send}</button>
    </form>
  </section>

  <section class="card part2-card" style="margin-top:18px">
    <div class="card-head">
      <h3 class="card-title">📝 Учебный разбор решения второй части</h3>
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
          <option value="2" ${state.part2Draft.max_points===2 ? "selected" : ""}>Макс. 2 балла</option>
          <option value="3" ${state.part2Draft.max_points===3 ? "selected" : ""}>Макс. 3 балла</option>
          <option value="4" ${state.part2Draft.max_points===4 ? "selected" : ""}>Макс. 4 балла</option>
        </select>
      </div>
      <textarea name="statement" class="py-editor" style="min-height:64px;background:var(--bg);color:var(--ink);border-color:var(--line);font-family:var(--fb)" placeholder="Условие задачи (необязательно, но помогает точнее проверить)…">${esc(state.part2Draft.statement)}</textarea>
      <textarea name="solution" class="py-editor" style="min-height:110px;background:var(--bg);color:var(--ink);border-color:var(--line);font-family:var(--fm)" placeholder="Твоё решение по шагам, ОДЗ и строка «Ответ: …» (или приложи фото ниже)">${esc(state.part2Draft.solution)}</textarea>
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
        ` : `<span class="xs muted">Обрежь снимок до условия. Убери имя, школу и другие личные данные. ${state.idOptions?.beta ? "Снимок обрабатывается внутренним сервисом беты и не отправляется облачному ИИ. Сначала проверь текст распознавания." : "Распознавание выполняется настроенным OCR-провайдером."} Фото не сохраняется в общий банк (JPG/PNG/WEBP до 5 МБ).</span>`}
      </div>
      ${state.part2FromOcr && !state.part2PhotoB64 ? `<label class="small"><input type="checkbox" name="ocr_confirmed" required ${state.part2OcrConfirmed ? 'checked' : ''}> Я проверил текст, исправил числа и математические знаки.</label>` : ''}
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
        <button type="submit" class="btn btn-primary btn-sm" ${state.part2Loading ? 'disabled' : ''}>${state.part2Loading ? 'Обрабатываю…' : state.part2PhotoB64 ? 'Распознать и проверить текст' : 'Получить разбор'}</button>
        <span class="xs muted">Не отправляй личные данные. Автоматическое удаление контактов не гарантирует полного обезличивания.</span>
      </div>
    </form>
    ${state.part2Result ? (() => {
      const p2 = state.part2Result;
      const isUnavailable = p2.verification_status === 'unavailable' || p2.score === null || p2.score === undefined;
      return `
      <div class="attempt-box ${p2.blocked_cheatsheet ? 'bad' : isUnavailable ? '' : p2.score >= p2.max_points ? 'ok' : ''}" style="margin-top:12px">
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:6px">
          ${isUnavailable
            ? `<span class="chip chip-amber">Правильность решения не оценена. Балл не выставлен, квота не списана.</span>`
            : `<span class="chip ${p2.score >= p2.max_points ? 'chip-teal' : p2.score > 0 ? 'chip-amber' : 'chip-coral'}">${p2.verification_status === 'model_feedback' ? 'Предварительная оценка модели' : 'Балл'}: ${p2.score} / ${p2.max_points}</span>`}
          <b>${esc(p2.verdict || (isUnavailable ? 'Проверка правильности временно недоступна' : ''))}</b>
          ${p2.free_demo ? '<span class="chip chip-blue">Демо-проверка</span>' : ''}
        </div>
        <div class="small" style="white-space:pre-line">${fmtMd(p2.criteria_md || '')}</div>
        ${isUnavailable ? `<button type="button" class="btn btn-soft btn-sm" style="margin-top:8px" data-part2-retry>↻ Проверить позже</button>` : ''}
      </div>`;
    })() : ''}
  </section>`;
}

function renderProgressTab() {
  const d = state.dashboard || {};
  const st = d.stats || {};
  const math = Number(st.predicted_scores?.math ?? 0);
  const inf = Number(st.predicted_scores?.inf ?? 0);
  const mathUntested = Boolean(st.predicted_untested?.math) && math === 0;
  const infUntested = Boolean(st.predicted_untested?.inf) && inf === 0;
  const accuracy = Number(st.accuracy_pct ?? 0);
  const solved = Number(st.solved_total ?? 0);
  const topics = d.topics_progress || [];
  const reviews = d.spaced_reviews || [];
  const ins = d.progress_insights || null;
  const heatmap = ins?.kim_heatmap || [];
  const boosters = ins?.top_boosters || [];
  const mathHm = heatmap.filter((h) => h.subject === 'math');
  const infHm = heatmap.filter((h) => h.subject === 'inf');

  return `
  <div class="kpi-grid">
    <div class="kpi"><span class="kpi-label">${state.idOptions?.beta ? 'Точность' : 'Прогноз'} · Математика</span><span class="kpi-val blue">${mathUntested ? '—' : math}</span><span class="kpi-sub">${mathUntested ? 'Ещё не проверено — пройди диагностику' : state.idOptions?.beta ? '% верных учебных ответов' : 'из 100 баллов'}</span></div>
    <div class="kpi"><span class="kpi-label">${state.idOptions?.beta ? 'Точность' : 'Прогноз'} · Информатика</span><span class="kpi-val violet">${infUntested ? '—' : inf}</span><span class="kpi-sub">${infUntested ? 'Ещё не проверено — пройди диагностику' : state.idOptions?.beta ? '% верных учебных ответов' : 'из 100 баллов'}</span></div>
    <div class="kpi"><span class="kpi-label">Точность</span><span class="kpi-val teal">${Math.round(accuracy)}%</span><span class="kpi-sub">верных попыток</span></div>
    <div class="kpi"><span class="kpi-label">Решено задач</span><span class="kpi-val">${solved}</span><span class="kpi-sub">в банке и контрольных</span></div>
  </div>

  ${ins && !state.idOptions?.beta ? (() => {
    const bySubj = ins.by_subject && typeof ins.by_subject === 'object' ? Object.entries(ins.by_subject) : [];
    if (bySubj.length) {
      return `
      <div class="${bySubj.length > 1 ? 'grid-even' : ''}" style="margin-bottom:16px;gap:14px">
        ${bySubj.map(([sKey, s]) => {
          const sBoosters = s.top_boosters || [];
          const accent = sKey === 'inf' ? 'var(--violet2, #7C3AED)' : 'var(--blue2)';
          return `
          <section class="card booster-card" data-booster-subject="${esc(sKey)}">
            <div class="card-head" style="margin-bottom:8px;align-items:flex-start">
              <div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
                  <span class="chip chip-lime">🚀 Симулятор · ${esc(s.subject_label || subjLabel(sKey))}</span>
                  ${s.low_confidence ? `<span class="chip chip-amber" style="white-space:normal;line-height:1.25;max-width:100%">Предварительный прогноз (пока ${Number(s.attempts_count || 0)} попыт. — реши ещё задачи)</span>` : ''}
                </div>
                <h3 class="card-title" style="margin-top:8px">${esc(s.summary_text || '')}</h3>
              </div>
              <div class="booster-jump">
                <span>${s.current_score}</span>
                <span class="muted">→</span>
                <b style="color:${accent}">${s.projected_score}</b>
                <span class="xs muted">/ ${s.target_score}</span>
              </div>
            </div>
            ${sBoosters.length ? `
              <div class="booster-chips">
                ${sBoosters.map((b) => `
                  <button type="button" class="booster-chip" data-open-topic="${esc(b.topic_id)}">
                    <b>№ ${esc(b.kim_number)} · ${esc(b.title)}</b>
                    <span class="chip chip-teal">+${b.potential_gain} баллов</span>
                  </button>
                `).join('')}
              </div>
            ` : `<p class="small muted">Все основные темы предмета закрыты!</p>`}
          </section>`;
        }).join('')}
      </div>`;
    }
    return `
    <section class="card booster-card" style="margin-bottom:16px">
      <div class="card-head" style="margin-bottom:8px">
        <div>
          <span class="chip chip-lime">🚀 Симулятор роста к цели</span>
          <h3 class="card-title" style="margin-top:8px">${esc(ins.summary_text || '')}</h3>
        </div>
        <div class="booster-jump">
          <span>${ins.current_score}</span>
          <span class="muted">→</span>
          <b style="color:var(--blue2)">${ins.projected_score}</b>
          <span class="xs muted">/ ${ins.target_score}</span>
        </div>
      </div>
      ${boosters.length ? `
        <div class="booster-chips">
          ${boosters.map((b) => `
            <button type="button" class="booster-chip" data-open-topic="${esc(b.topic_id)}">
              <b>№ ${esc(b.kim_number)} · ${esc(b.title)}</b>
              <span class="chip chip-teal">+${b.potential_gain} баллов</span>
            </button>
          `).join('')}
        </div>
      ` : ''}
    </section>`;
  })() : ''}

  <div class="grid-2">
    <section class="card">
      <h3 class="card-title" style="margin-bottom:12px">Фактическая точность за 4 недели</h3>
      ${ins?.weekly_dynamics ? renderParentDynamicsSVG(ins.weekly_dynamics) : `<p class="small muted">Решай задачи, чтобы построить график роста.</p>`}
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

  ${heatmap.length ? `
    <section class="card" style="margin-bottom:16px">
      <div class="card-head">
        <h3 class="card-title">🗺️ Тепловая карта номеров КИМ (${esc(String(ins?.exam_type || 'ege').toUpperCase())})</h3>
        <div style="display:flex;gap:8px;flex-wrap:wrap" class="xs muted">
          <span>🟢 уверенно</span><span>🟡 в работе</span><span>🔴 пробел</span>
        </div>
      </div>
      ${mathHm.length ? `
        <div class="xs muted" style="font-weight:800;margin:6px 0">Математика</div>
        <div class="kim-grid">
          ${mathHm.map((k) => `
            <button type="button" class="kim-tile ${esc(k.status)}" data-open-topic="${esc(k.topic_id)}" title="${esc(k.title)} — ${k.progress_pct}%">
              <span class="kim-num">№ ${esc(k.kim_number)}</span>
              <span class="kim-pct">${k.progress_pct}%</span>
            </button>
          `).join('')}
        </div>
      ` : ''}
      ${infHm.length ? `
        <div class="xs muted" style="font-weight:800;margin:12px 0 6px">Информатика</div>
        <div class="kim-grid">
          ${infHm.map((k) => `
            <button type="button" class="kim-tile ${esc(k.status)}" data-open-topic="${esc(k.topic_id)}" title="${esc(k.title)} — ${k.progress_pct}%">
              <span class="kim-num">№ ${esc(k.kim_number)}</span>
              <span class="kim-pct">${k.progress_pct}%</span>
            </button>
          `).join('')}
        </div>
      ` : ''}
    </section>
  ` : ''}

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
      ${state.idOptions?.beta ? `<p class="small" style="color:#A3ACD6">Учебные бонусы, без денежного эквивалента в бете.</p>` : `<p class="small" style="color:#A3ACD6">1 балл = 1 ₽ скидки. Можно списать до <b>15%</b> от чека подписки. Оплата по СБП даёт ещё <b>+15 бонусов</b>.</p>
      <button type="button" class="btn btn-lime btn-sm" style="margin-top:14px" data-tab="billing">Использовать при оплате →</button>`}
    </section>

    ${state.idOptions?.beta ? "" : `<section class="card-dark" style="background:linear-gradient(155deg,#25195E,#121B3F)">
      <span class="chip chip-violet">🎁 Подари +80 бонусов другу</span>
      <h3 style="font-family:var(--fd);font-size:1.05rem;margin:10px 0">Зови друзей — +80 бонусов обоим</h3>
      <div class="ref-box">
        <code style="color:var(--lime);font-size:.95rem;font-weight:700">${esc(refCode)}</code>
        <button type="button" class="btn btn-dark-ghost btn-sm" data-copy="${esc(refCode)}">${ICONS.copy} Код</button>
        <button type="button" class="btn btn-lime btn-sm" data-copy="${esc(`Готовлюсь к ЕГЭ/ОГЭ в «без Шпор» — живые лекции с котом и бобром без шпаргалок! По моему коду ${refCode} обоим +80 бонусов: ${refLink}`)}">📋 Приглашение</button>
      </div>
      <div style="display:flex;gap:14px;flex-wrap:wrap;margin-top:12px" class="small">
        <span>Приглашено: <b>${ref.invited_count ?? 0}</b></span>
        <span>Начислено: <b>${ref.earned_points ?? 0} баллов</b></span>
      </div>
    </section>`}
  </div>

  ${renderWeeklyChallengesSection(state.bonuses?.weekly_challenges || state.dashboard?.weekly_challenges)}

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
  const maxBonus20 = Math.floor(subtotal * 0.15);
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
  const isParent = String(state.user?.role || '').toLowerCase() === 'parent';
  const children = state.children || [];
  const selectedChild = children.find((x) => String(x.id) === String(state.billingTargetChildId)) || (children.length === 1 ? children[0] : null);
  const subPlans = BILLING_PLANS.filter((p) => !p.oneTime);
  const boosterPlans = BILLING_PLANS.filter((p) => p.oneTime);
  const durDays = calc.plan.code === 'bundle_12m' ? 365 : (calc.plan.code === 'bundle_3m' ? 90 : (calc.plan.oneTime ? 0 : 30));
  const endDateStr = durDays > 0 ? new Date(Date.now() + durDays * 86400000).toLocaleDateString('ru-RU') : '';
  const canCreate = !isParent || Boolean(selectedChild);

  const planCardHTML = (p) => `
      <div class="plan-card ${p.pro ? 'pro' : ''} ${state.billingPlanId === p.id ? 'selected' : ''}" data-bill-plan="${p.id}" role="radio" tabindex="0" aria-checked="${state.billingPlanId === p.id ? 'true' : 'false'}">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
          <span class="chip ${p.pro ? 'chip-lime' : p.oneTime ? 'chip-amber' : 'chip-blue'}">${p.oneTime ? 'Разовый пакет' : 'Подписка'}</span>
          ${state.billingPlanId === p.id ? `<span class="chip chip-teal">Выбрано</span>` : ''}
        </div>
        <h3 style="font-family:var(--fd);font-size:1rem">${esc(p.title)}</h3>
        <span class="xs" style="opacity:.75">${esc(p.subtitle)}</span>
        <div class="plan-price">${fmtMoney(p.basePrice)}</div>
        <ul style="list-style:none;display:flex;flex-direction:column;gap:6px;font-size:.82rem;margin-top:4px">
          ${p.features.map((f) => `<li>✓ ${esc(f)}</li>`).join('')}
        </ul>
      </div>`;

  return `
  ${state.activeSub ? `
    <div class="notice notice-ok">
      <span>Активная подписка: <b>${esc(state.activeSub.tariff_code)}</b> до ${fmtDate(state.activeSub.expires_at)} · автопродление: <b>${state.activeSub.auto_renew ? 'вкл' : 'выкл'}</b></span>
    </div>
  ` : ''}

  ${isParent ? `
    <section class="card" style="margin-bottom:14px;padding:12px 16px;border:1.5px solid ${selectedChild ? '#86EFAC' : '#FCD34D'};background:${selectedChild ? '#F0FDF4' : '#FFFBEB'}">
      ${children.length === 0 ? `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
          <span><b>Получатель не выбран:</b> сначала привяжите профиль ребёнка, чтобы подписка зачислилась точно ему.</span>
          <button type="button" class="btn btn-primary btn-sm" data-tab="parent">Привязать ребёнка →</button>
        </div>
      ` : children.length === 1 ? `
        <div><b>Получатель подписки:</b> ${esc(selectedChild.name)} (${selectedChild.grade ? `${selectedChild.grade} класс · ` : ''}${examTypeLabel(selectedChild.exam_type)})</div>
      ` : `
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
          <label for="billing-child-select"><b>Получатель подписки:</b></label>
          <select id="billing-child-select" class="route-inp">
            ${children.map((c) => `<option value="${esc(c.id)}" ${String(selectedChild?.id) === String(c.id) ? 'selected' : ''}>${esc(c.name)} (${c.grade ? `${c.grade} кл. · ` : ''}${examTypeLabel(c.exam_type)})</option>`).join('')}
          </select>
        </div>
      `}
    </section>
  ` : ''}

  <h3 class="small muted" style="font-weight:800;margin-bottom:8px">ПОДПИСКИ</h3>
  <div class="plan-grid" role="radiogroup" aria-label="Выбор тарифа подписки">
    ${subPlans.map(planCardHTML).join('')}
  </div>

  <h3 class="small muted" style="font-weight:800;margin:14px 0 8px">РАЗОВЫЙ ДОПОЛНИТЕЛЬНЫЙ ПАКЕТ (БЕЗ АВТОПРОДЛЕНИЯ)</h3>
  <div class="plan-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr));margin-bottom:16px">
    ${boosterPlans.map(planCardHTML).join('')}
  </div>

  <section class="card" style="margin-bottom:16px">
    <h3 class="card-title" style="margin-bottom:12px">Оформление заказа</h3>
    <div class="pay-toggle" style="margin-bottom:16px">
      <button type="button" class="pay-opt ${state.billingMethod === 'sbp' ? 'on' : ''}" data-pay-method="sbp">
        <span>СБП (мгновенно)</span>
        <span class="chip chip-lime">+15 бонусов</span>
      </button>
      <button type="button" class="pay-opt ${state.billingMethod === 'card' ? 'on' : ''}" data-pay-method="card">
        <span>Банковская карта</span>
        <span class="chip">54-ФЗ чек</span>
      </button>
    </div>

    <div class="slider-row" style="margin-bottom:16px">
      <label for="billing-bonus-input">
        <span>Списать бонусные баллы (баланс: ${balance}, лимит 15% = ${calc.maxBonus20} ₽)</span>
        <span class="mono">−${calc.bonusUsed} ₽</span>
      </label>
      <div style="display:flex;gap:10px;align-items:center">
        <input type="range" id="billing-bonus-range" min="0" max="${calc.maxUsable}" value="${calc.bonusUsed}" aria-label="Ползунок списания бонусов" ${calc.maxUsable === 0 ? 'disabled' : ''}>
        <input type="number" id="billing-bonus-input" min="0" max="${calc.maxUsable}" value="${calc.bonusUsed}" ${calc.maxUsable === 0 ? 'disabled' : ''} style="width:92px;background:var(--bg);border:1.5px solid var(--line2);border-radius:10px;padding:7px 10px">
      </div>
    </div>

    <div style="background:var(--bg);border:1px solid var(--line2);border-radius:12px;padding:12px 14px;margin-bottom:14px;font-size:.86rem;display:grid;gap:4px">
      <div><b>Сегодня спишется:</b> ${fmtMoney(calc.total)} за ${esc(calc.plan.title)}${durDays > 0 ? ` (${durDays} дн., доступ до ${endDateStr})` : ' (разовое начисление)'}.</div>
      <div><b>Получатель:</b> ${isParent ? (selectedChild ? esc(`${selectedChild.name}${selectedChild.grade ? ` (${selectedChild.grade} кл.)` : ''}`) : 'не выбран') : esc(state.user?.name || 'Текущий аккаунт')}</div>
      <div><b>Полная цена:</b> ${fmtMoney(calc.subtotal)} · <b>Бонусы:</b> −${calc.bonusUsed} ₽</div>
      <div><b>Продление:</b> ${calc.plan.oneTime ? 'Без автопродления (разовая покупка).' : 'Автопродление можно выключить в 1 клик в истории заказов.'}</div>
      <div class="xs muted"><b>Условия и возврат:</b> версия тарифа <code>2026-03</code>, условий <code>draft-2026-03.1</code> фиксируются при заказе. Отказ от договора и электронное обращение за возвратом доступны без ограничения по объёму использованных лимитов (ст. 32 ЗоЗПП РФ / ст. 782 ГК РФ).</div>
      <div class="xs muted">Тестовый режим — реального списания нет, квитанция не является фискальным чеком 54-ФЗ.</div>
    </div>

    <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;padding-top:12px;border-top:1px solid var(--line)">
      <div>
        <div class="xs muted">Итого к оплате сейчас</div>
        <div style="font-family:var(--fd);font-size:1.55rem;font-weight:800;color:var(--ink)">${fmtMoney(calc.total)}</div>
      </div>
      <button type="button" class="btn btn-primary btn-lg" data-create-order ${canCreate ? '' : 'disabled'}>Создать заказ</button>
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
                <td><b>${esc(o.tariff_title || o.tariff_code)}</b><div class="xs muted">тариф ${esc(o.tariff_version || '2026-03')} · условия ${esc(o.terms_version || 'draft-2026-03.1')}</div></td>
                <td><b>${fmtMoney(o.final_price_rub ?? o.base_price_rub)}</b>${o.bonus_used ? `<div class="xs muted">−${o.bonus_used} бонус.</div>` : ''}</td>
                <td>${esc(String(o.payment_method || 'sbp').toUpperCase())}</td>
                <td><span class="chip ${paid ? 'chip-teal' : 'chip-amber'}">${paid ? 'Оплачен' : 'Ожидает оплаты'}</span></td>
                <td>
                  <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
                    ${!paid ? `<button type="button" class="btn btn-lime btn-sm" data-confirm-order="${esc(o.id)}">Подтвердить тест-оплату</button>` : ''}
                    ${paid && o.auto_renew ? `<button type="button" class="btn btn-danger btn-sm" data-cancel-order-renew="${esc(o.id)}">Отменить продление</button>` : ''}
                    ${paid && !o.auto_renew ? `<span class="xs muted">Продление выкл.</span>` : ''}
                    ${paid && !o.payment_method_revoked ? `<button type="button" class="btn btn-ghost btn-sm" data-revoke-order-pm="${esc(o.id)}">Отозвать реквизиты</button>` : ''}
                    ${paid && o.payment_method_revoked ? `<span class="xs muted">Реквизиты отозваны</span>` : ''}
                    ${paid && !o.refund_status ? `<button type="button" class="btn btn-soft btn-sm" data-refund-order="${esc(o.id)}">Запросить возврат</button>` : ''}
                    ${paid && o.refund_status ? `<span class="chip chip-amber xs">Возврат: ${esc(o.refund_status)}</span>` : ''}
                  </div>
                </td>
              </tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
    ` : `<p class="muted small">Заказов пока нет.</p>`}
  </section>`;
}

function renderFamilyRequests(student) {
  const items=state.familyRequests||[];
  const labels={pending:'Ожидает подтверждения',approved:'Связь подтверждена',rejected:'Отклонён',revoked:'Отозван'};
  return `<div style="margin:12px 0;display:grid;gap:8px">${items.map(r=>`<div class="hint-box"><b>${esc(r.name||'Запрос на связь')}</b>${student&&r.email?` · ${esc(r.email)}`:''}<p>${esc(labels[r.status]||r.status)}</p><div style="display:flex;gap:8px;flex-wrap:wrap">${student&&r.status==='pending'?`<button class="btn btn-primary btn-sm" data-family-decision="approve" data-id="${r.id}">Разрешить статистику</button><button class="btn btn-ghost btn-sm" data-family-decision="reject" data-id="${r.id}">Отклонить</button>`:''}${student&&r.status==='approved'?`<button class="btn btn-ghost btn-sm" data-family-revoke="${r.other_id}">Отозвать связь</button>`:''}</div></div>`).join('') || '<p class="small muted">Запросов пока нет.</p>'}</div>`;
}
function feedbackTaskButton(task,topicId) {
  return state.idOptions?.beta ? `<button type="button" class="btn btn-ghost btn-sm" data-beta-feedback="task" data-task="${esc(task.id)}" data-topic="${esc(topicId||task.topic_id||'')}" data-version="${esc(task.content_version_id||'')}">Сообщить о проблеме</button>` : '';
}
function openContextFeedback(btn) {
  if(document.getElementById('context-feedback'))return;
  const lecture=btn.dataset.betaFeedback==='lecture';
  const tutor=btn.dataset.betaFeedback==='tutor';
  const topic=state.activeTopic;
  const seg=lecture&&topic?getSegments(topic)[state.activeSegmentIdx]:null;
  const context=tutor?{area:'tutor',tutor_message_id:Number(btn.dataset.message)}:lecture?{area:'lectures',topic_id:topic?.id,segment_id:seg?.id,second:Math.round(getLectureTimeline().segTime*10)/10,content_version_id:seg?.content_version_id||null}:{area:'tasks',topic_id:btn.dataset.topic||null,task_id:Number(btn.dataset.task),content_version_id:Number(btn.dataset.version)||null};
  state.feedbackContext=context;
  const dialog=document.createElement('dialog');dialog.id='context-feedback';dialog.className='beta-dialog';
  dialog.innerHTML=`<form id="context-feedback-form"><h3>Сообщить о проблеме</h3><p class="small muted">Будут переданы только технические данные: ${esc(context.topic_id||'')}${tutor?` · ответ №${context.tutor_message_id}`:lecture?` · ${esc(context.segment_id||'')} · ${context.second} сек`:` · задача №${context.task_id}${context.content_version_id?` · версия ${context.content_version_id}`:''}`}, версия приложения. ${tutor?'Нажимая «Отправить», ты передашь на разбор только этот ответ помощника. Твои сообщения и остальной чат не передаются.':'Переписка и ответы автоматически не отправляются.'}</p><div class="field"><label>Оценка<select name="rating">${[1,2,3,4,5].map(n=>`<option ${n===3?'selected':''}>${n}</option>`).join('')}</select></label></div><div class="field"><label>Комментарий<textarea name="message" required minlength="3" maxlength="2000" rows="4" placeholder="Не указывайте имя, контакты, школу или другие личные данные"></textarea></label></div><button type="submit" class="btn btn-primary">Отправить</button> <button type="button" class="btn btn-ghost" data-close-feedback>Отмена</button></form>`;
  document.body.append(dialog);dialog.querySelector('[data-close-feedback]').onclick=()=>dialog.close();dialog.addEventListener('close',()=>{dialog.remove();state.feedbackContext=null;},{once:true});dialog.showModal();
}
function renderBetaAdminTab(){
  if(!state.user?.is_owner)return '<p>Требуются права владельца.</p>';
  const spend=state.betaSpend||{}, ready=state.betaReadiness;
  const inviteAllowed=!!ready && !!(ready.synthetic_only || (ready.release_acknowledged && ready.content?.ready)) && !ready.emergency?.invitations_paused && !ready.critical_issues?.length;
  const gate = `<section class="card" id="beta-release-gate"><h3>Владелец / Допуск беты</h3><p>${inviteAllowed?'Приглашения доступны':'Приглашения закрыты'}</p><p class="small muted">${!ready?'Готовность не подтверждена':ready.synthetic_only?'Только синтетические данные':!ready.release_acknowledged?'Нет подтверждения выпуска владельцем':''}</p>${ready?.content?`<p>Заблокировано тем: ${ready.content.blocked_topics.length}. Пробников готово: ${(ready.content.exams||[]).filter(e=>e.ready).length}/8.</p>`:''}<button class="btn btn-soft" data-tab="content-review">К проверке материалов</button><button class="btn btn-ghost" data-beta-action="readiness">Обновить проверку</button>${ready?`<details><summary>Причины блокировки</summary><pre class="content-review-pre">${esc(JSON.stringify(ready.content,null,2))}</pre></details>`:''}</section>`;
  const controls = `<section class="card"><h3>\u0410\u0432\u0430\u0440\u0438\u0439\u043d\u0430\u044f \u043e\u0441\u0442\u0430\u043d\u043e\u0432\u043a\u0430</h3><p class="small muted">\u041d\u043e\u0432\u044b\u0435 \u043e\u043f\u0435\u0440\u0430\u0446\u0438\u0438 \u0431\u043b\u043e\u043a\u0438\u0440\u0443\u044e\u0442\u0441\u044f \u0431\u0435\u0437 \u043f\u0435\u0440\u0435\u0437\u0430\u043f\u0443\u0441\u043a\u0430. \u0423\u0436\u0435 \u043e\u0442\u043f\u0440\u0430\u0432\u043b\u0435\u043d\u043d\u044b\u0435 \u0437\u0430\u043f\u0440\u043e\u0441\u044b \u043d\u0435 \u043e\u0442\u043c\u0435\u043d\u044f\u044e\u0442\u0441\u044f.</p><form id="beta-controls-form"><fieldset ${ready?'':'disabled'} style="border:0;min-width:0"><label class="content-review-check"><input type="checkbox" name="invitations_paused" ${ready?.emergency?.invitations_paused?'checked':''}>\u041f\u0440\u0438\u043e\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c \u043f\u0440\u0438\u0433\u043b\u0430\u0448\u0435\u043d\u0438\u044f</label><label class="content-review-check"><input type="checkbox" name="external_calls_paused" ${ready?.emergency?.external_calls_paused?'checked':''}>\u041f\u0440\u0438\u043e\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c \u0432\u043d\u0435\u0448\u043d\u0438\u0435 \u0418\u0418/\u0430\u0443\u0434\u0438\u043e\u0432\u044b\u0437\u043e\u0432\u044b</label><div class="field"><label>\u041f\u0440\u0438\u0447\u0438\u043d\u0430<input name="reason" minlength="3" maxlength="1000" required></label></div><button class="btn btn-primary" type="submit">\u0421\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c</button></fieldset></form></section>`;
  const operations=state.betaOperations;
  const operationsCard=`<section class="card" id="beta-operations"><h3>Состояние системы</h3><p class="small muted">Локальная диагностика. Проверка доступности извне и доставка внешних уведомлений настраиваются отдельно.</p>${operations?`<p>${operations.ok?'Локальные проверки пройдены':'Есть замечания'}</p><ul>${operations.checks.map(c=>`<li><b>${esc(c.label)}</b>: ${esc(c.status)} — ${esc(c.detail)}</li>`).join('')}</ul><p class="small muted">UTC: ${esc(operations.checked_at)}</p>`:'<p>Нет свежих данных.</p>'}<button class="btn btn-soft" data-beta-action="operations">Проверить и уведомить владельца</button></section>`;
  const erasureCard=`<section class="card" id="beta-erasure-requests"><h3>Запросы на удаление данных</h3><p class="small muted">Не путайте со сбросом прогресса. Выполнение удаляет аккаунт, его учебные записи, чат, обращения и управляемые файлы. Журналы внешних сервисов и сроки копий требуют утверждённой политики.</p>${(state.betaErasures||[]).map(r=>`<div class="beta-admin-row"><span><code>${esc(r.id)}</code> · ${esc(r.state)}${r.user_id?` · участник #${r.user_id}`:''}${r.error_code?` · ${esc(r.error_code)}`:''}</span>${r.state!=='completed'?`<button class="btn btn-ghost btn-sm" data-beta-action="erasure" data-id="${esc(r.id)}">Проверить личность и удалить</button>`:`<details><summary>Квитанция</summary><pre class="content-review-pre">${esc(JSON.stringify(r.receipt,null,2))}</pre></details>`}</div>`).join('')||'<p class="muted">Запросов нет.</p>'}</section>`;
  return `${gate}${controls}${operationsCard}${erasureCard}${state.betaRecoveryCode?`<section class="card" id="beta-recovery-issued"><h3>\u041e\u0434\u043d\u043e\u0440\u0430\u0437\u043e\u0432\u044b\u0439 \u043a\u043e\u0434 \u0432\u043e\u0441\u0441\u0442\u0430\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u044f</h3><p style="overflow-wrap:anywhere"><code>${esc(state.betaRecoveryCode.code)}</code></p><p>\u0423\u0447\u0430\u0441\u0442\u043d\u0438\u043a #${state.betaRecoveryCode.user_id}; \u0441\u0440\u043e\u043a UTC: ${esc(state.betaRecoveryCode.expires_at)}</p><p>\u041f\u0435\u0440\u0435\u0434\u0430\u0439\u0442\u0435 \u043a\u043e\u0434 \u043b\u0438\u0447\u043d\u043e \u0447\u0435\u0440\u0435\u0437 \u043f\u0440\u043e\u0432\u0435\u0440\u0435\u043d\u043d\u044b\u0439 \u043a\u0430\u043d\u0430\u043b, \u043d\u0435 \u0432 \u043e\u0431\u0449\u0438\u0439 \u0447\u0430\u0442.</p></section>`:''}<section class="card"><h3>Индивидуальное приглашение</h3><p class="small muted">Код показывается один раз. Для несовершеннолетних владелец заранее проверяет полномочия представителя и хранит подтверждение отдельно; укажите только идентификатор документа.</p>
    <form id="beta-invite-form"><fieldset ${inviteAllowed?'':'disabled'} style="border:0;padding:0;min-width:0"><div class="field"><label>Email участника<input name="email" type="email" required></label></div><div class="field-row"><div class="field"><label>Роль<select name="role"><option value="student">Ученик</option><option value="parent">Родитель</option><option value="admin">Администратор</option></select></label></div><div class="field"><label>Возраст<select name="age_category"><option value="adult_18_plus">18+</option><option value="age_14_17">14–17</option></select></label></div></div>
    <div class="field"><label>Email подтверждённого представителя (14–17 лет)<input name="guardian_email" type="email"></label></div><div class="field"><label>Ссылка/ID подтверждённого согласия (14–17 лет)<input name="consent_ref" maxlength="120"></label></div><div class="field-row"><div class="field"><label>Срок доступа, дней<input type="number" name="access_days" min="1" max="180" value="30" required></label></div><div class="field"><label>Срок кода, дней<input type="number" name="invitation_days" min="1" max="30" value="7" required></label></div></div><button class="btn btn-primary" type="submit">Создать приглашение</button></fieldset></form>
    ${state.betaIssuedCode?`<div class="notice notice-ok" style="overflow-wrap:anywhere"><b>Код:</b> <code>${esc(state.betaIssuedCode.code)}</code> <button class="btn btn-soft btn-sm" data-copy="${esc(state.betaIssuedCode.code)}">Копировать</button></div>`:''}</section>
    <section class="card"><h3>Приглашения</h3>${(state.betaInvites||[]).map(r=>`<div class="beta-admin-row"><span>${esc(r.email)} · ${esc(r.role)} · ${esc(r.status)} · до ${esc(fmtDate(r.expires_at))}</span>${r.status==='pending'?`<button class="btn btn-ghost btn-sm" data-beta-action="invite-revoke" data-id="${r.id}">Отозвать</button>`:''}</div>`).join('')||'<p class="muted">Нет приглашений.</p>'}</section>
    <section class="card"><h3>Аккаунты</h3>${(state.betaAccounts||[]).map(u=>`<div class="beta-admin-row"><span>${esc(u.email)} · ${u.is_owner?'владелец':esc(u.role)} · ${u.access_allowed?'доступен':'нет доступа'}</span>${u.is_owner?'':`<div style="display:flex;gap:6px;flex-wrap:wrap"><button class="btn btn-soft btn-sm" data-beta-action="access" data-id="${u.id}" data-active="${!u.is_active}">${u.is_active?'Отключить':'Включить'}</button>${u.is_active?`<button class="btn btn-ghost btn-sm" data-beta-action="recovery" data-id="${u.id}">\u0412\u043e\u0441\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c \u0432\u0445\u043e\u0434</button>`:''}<button class="btn btn-ghost btn-sm" data-beta-action="sessions" data-id="${u.id}">Отозвать сессии</button>${u.role==='student'&&!u.is_active?`<button class="btn btn-ghost btn-sm" data-beta-action="reset" data-id="${u.id}">Сбросить прогресс</button>`:''}</div>`}</div>`).join('')}</section>
    <section class="card"><h3>Лимиты расходов (UTC)</h3><p>ИИ-репетитор: ${spend.external_llm_enabled?"облачный с лимитом":"локальный"}. Распознавание фото без внешней отправки. Озвучка: ${spend.tts_enabled?'включена':'выключена'}. Лимит: ${(spend.daily_limit_kopeks||0)/100} ₽ в день; на участника ${(spend.user_daily_limit_kopeks||0)/100} ₽.</p>${(spend.items||[]).map(r=>`<p>${r.user_id===0?'Всего':`Участник #${r.user_id}`}: резерв ${(r.reserved_kopeks/100).toFixed(2)} ₽ · ${r.calls} вызовов</p>`).join('')}</section>
    <section class="card"><h3>Проверка готовности материалов</h3><button class="btn btn-soft" data-beta-action="readiness">Проверить выпуск</button>${ready?`<p>${ready.content.ready?'Набор прошёл автоматическую проверку':'Выпуск заблокирован: тем с недостающими материалами '+ready.content.blocked_topics.length}. ${ready.synthetic_only?'Синтетический стенд.':''}</p><details><summary>Подробности</summary><pre style="white-space:pre-wrap;overflow-wrap:anywhere">${esc(JSON.stringify(ready.content,null,2))}</pre></details>`:''}</section>`;
}
function renderProfileTab() {
  const u = state.user || {};
  const subj = Array.isArray(u.subjects) ? u.subjects : String(u.subjects || 'math,inf').split(',');
  const inviteCode = u.parent_invite_code || u.invite_code || state.dashboard?.parent_invite_code || '';
  const isOge = String(u.exam_type || 'ege').toLowerCase() === 'oge';
  const curTarget = isOge ? Math.min(5, Math.max(3, Number(u.target_score) || 4)) : Math.min(100, Math.max(40, Number(u.target_score) || 82));

  return `
  <div class="grid-2">
    <section class="card">
      <h3 class="card-title" style="margin-bottom:14px">Личные данные</h3>
      <form id="profile-form">
        <div class="field">
          <label for="profile-name">Имя</label>
          <input id="profile-name" name="name" type="text" required value="${esc(u.name || '')}">
        </div>
        <div class="field-row">
          <div class="field">
            <label for="profile-grade">Класс</label>
            <select id="profile-grade" name="grade">
              ${[8, 9, 10, 11].map((g) => `<option value="${g}" ${Number(u.grade) === g ? 'selected' : ''}>${g} класс</option>`).join('')}
              <option value="12" ${Number(u.grade) === 12 ? 'selected' : ''}>Выпускник</option>
            </select>
          </div>
          <div class="field">
            <label for="profile-exam-type">Экзамен</label>
            <select id="profile-exam-type" name="exam_type">
              <option value="ege" ${!isOge ? 'selected' : ''}>ЕГЭ (40–100)</option>
              <option value="oge" ${isOge ? 'selected' : ''}>ОГЭ (3–5)</option>
            </select>
          </div>
        </div>
        <div class="field">
          <label id="profile-target-label" for="profile-target-score">${isOge ? 'Цель оценки ОГЭ (3–5)' : 'Цель баллов ЕГЭ (40–100)'}</label>
          <input id="profile-target-score" name="target_score" type="number" min="${isOge ? 3 : 40}" max="${isOge ? 5 : 100}" value="${curTarget}">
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

    ${!state.idOptions?.beta || u.role === "student" ? `    <section class="card">
      <h3 class="card-title" style="margin-bottom:10px">Привязка родителя</h3>
      <p class="small muted" style="margin-bottom:14px">${state.idOptions?.beta ? "Передай код родителю. После запроса отдельно подтверди конкретную связь и показ статистики." : "Передай этот код родителю, чтобы он видел твой прогресс, прогноз баллов и еженедельные отчёты."} Переписка с ИИ-помощником остаётся приватной.</p>
      ${inviteCode ? `
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;background:var(--bg);border:1.5px dashed var(--blue);border-radius:13px;padding:12px 14px">
          <code style="font-size:1.1rem;font-weight:800;color:var(--blue);min-width:0;max-width:100%;overflow-wrap:anywhere;white-space:normal">${esc(inviteCode)}</code>
          <button type="button" class="btn btn-soft btn-sm" data-copy="${esc(inviteCode)}">${ICONS.copy} Скопировать</button>
        </div>
      ` : `<p class="small muted">Код приглашения генерируется сервером в профиле ученика.</p>`}
      <div style="margin-top:12px;display:flex;flex-direction:column;gap:8px">
        <label class="check-line">
          <input type="checkbox" data-toggle-parent-stats ${u.parent_stats_enabled !== false ? 'checked' : ''}>
          <span>Показывать привязанному родителю подробную статистику (можно выключить в любой момент).</span>
        </label>
        <div class="xs muted">
          ${u.login_provider ? 'Вход через ' + (u.login_provider === 'vk' ? 'VK ID' : 'Яндекс ID') + ' ·' : ''}
          Версия документов: <code>${esc(u.docs_accepted_version || u.offer_version || 'draft-2026-03.1')}</code> ·
          Возраст: ${({under_14:'до 14 лет', age_14_17:'14–17 лет', adult_18_plus:'18 лет и старше'})[u.age_category] || 'не указан'}
        </div>
      </div>
      ${state.idOptions?.beta ? `<button type="button" class="btn btn-soft btn-sm" data-family-rotate>Обновить код</button>${renderFamilyRequests(true)}` : ""}
    </section>` : ""}

    ${state.idOptions?.beta && ['student','parent'].includes(u.role) ? `<section class="card" style="grid-column:1/-1" id="privacy-erasure">
      <h3>Удаление аккаунта и данных</h3><p>Это не сброс прогресса: после проверки владельцем будут удалены аккаунт, учебные результаты, переписка, обращения и управляемые файлы. Данные другого участника семьи не удаляются. Срок очистки резервных копий и внешних журналов уточняется у владельца.</p>
      <form id="privacy-erasure-form"><div class="field"><label>Текущий пароль<input name="password" type="password" autocomplete="current-password" required maxlength="128"></label></div><label class="check-line"><input type="checkbox" name="confirm_erasure" required>Понимаю, что запрос относится к удалению аккаунта, а не только прогресса.</label><button class="btn btn-ghost" type="submit">Запросить удаление данных</button></form><button class="btn btn-soft btn-sm" type="button" data-privacy-status>Проверить статус запроса</button><p id="privacy-erasure-status" role="status" aria-live="polite"></p>
    </section>` : ''}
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
      <button type="submit" class="btn btn-primary">${state.idOptions?.beta ? "Запросить связь" : "Привязать"}</button>
    </form>
    ${state.idOptions?.beta ? `<p class="small muted">Отчёт появится только после подтверждения учеником и разрешения передачи статистики.</p>${renderFamilyRequests(false)}` : ""}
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
      const subLabel = state.idOptions?.beta ? 'Учебный доступ беты' : sub ? (sub.tariff_code === 'pro_both' || (Array.isArray(sub.subjects) && sub.subjects.length >= 2) ? 'PRO · 2 предмета' : 'PRO · 1 предмет') : 'Бесплатный тариф';
      const tpList = Array.isArray(c.topics_progress) ? c.topics_progress : [];
      const doneTopics = tpList.filter((t) => t.progress_pct > 0 || t.attempts_total > 0 || t.lecture_completed);
      return `
      <article class="card">
        <div class="card-head">
          <div>
            <h3 class="card-title">${esc(c.name || 'Ученик')}</h3>
            <span class="xs muted">${c.grade ? `${c.grade} класс · ` : ''}${String(c.exam_type || 'ЕГЭ').toUpperCase()}${c.access_basis ? ` · ${esc(c.access_basis)}` : ''}</span>
          </div>
          <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;justify-content:flex-end">
            <span class="chip ${sub ? 'chip-teal' : ''}">${esc(subLabel)}</span>
            <span class="chip chip-coral">🔥 ${c.stats?.streak_days ?? 0} дн.</span>
          </div>
        </div>
        <div class="kpi-grid" style="grid-template-columns:1fr 1fr;margin-bottom:12px">
          ${c.stats_enabled === false ? `
            <div class="notice notice-info" style="grid-column:1/-1;margin:0"><span>${esc(c.stats_hidden_notice || 'Ученик ограничил показ подробной статистики.')}</span></div>
          ` : `
          <div class="kpi" style="box-shadow:none;background:var(--bg)">
            <span class="kpi-label">Математика</span>
            <span class="kpi-val blue">${observedPercent(c.stats?.training_accuracy?.math)}</span>
          </div>
          <div class="kpi" style="box-shadow:none;background:var(--bg)">
            <span class="kpi-label">Информатика</span>
            <span class="kpi-val violet">${observedPercent(c.stats?.training_accuracy?.inf)}</span>
          </div>`}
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
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <button type="button" class="btn btn-soft btn-sm" data-copy-parent-report="${esc(c.id)}">📋 Скопировать сводку</button>
              <button type="button" class="btn btn-primary btn-sm" data-print-parent-report="${esc(c.id)}">🖨️ Печать / PDF</button>
            </div>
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
        <p class="xs muted">Показана точность учебных ответов, не официальный балл или оценка экзамена.</p><div class="parent-exam-list">
          <b class="small" style="display:block;margin-bottom:6px">История пробников</b>
          ${Array.isArray(c.mock_exams) && c.mock_exams.length ? c.mock_exams.slice(0, 6).map((ex) => `
            <div class="parent-exam-row">
              <div>
                <b class="xs">${esc(String(ex.exam_type || 'ege').toUpperCase())} · ${esc(subjLabel(ex.subject))}</b>
                <div class="xs muted">${fmtDate(ex.finished_at)} · верных ${ex.correct_count ?? 0}/${ex.total ?? 10}</div>
              </div>
              <span class="chip ${isInf(ex.subject) ? 'chip-violet' : 'chip-blue'}">${observedPercent(ex.training_percent ?? ex.scaled_score)} верных</span>
            </div>
          `).join('') : `<p class="xs muted">Пробники пока не сдавались.</p>`}
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          ${state.idOptions?.beta ? "" : `<button type="button" class="btn btn-lime" style="flex:1" data-pay-for-child="${esc(c.id)}">Оплатить подписку за ребёнка</button>`}
          <button type="button" class="btn btn-ghost btn-sm" data-unlink-child="${esc(c.id)}">Отвязать</button>
        </div>
      </article>`;
    }).join('') : `<div class="empty-state" style="grid-column:1/-1"><b>Дети пока не привязаны</b><p class="small">Введите код приглашения ученика в форме выше.</p></div>`}
  </div>`;
}

// =========================================================================
// Tab Views: Admin / Methodist
// =========================================================================
const LEGAL_BASIS_LABELS = {
  self_created: 'self_created — создано самостоятельно (декларация без договора с самим собой)',
  employee_work: 'employee_work — служебное произведение',
  commissioned_work: 'commissioned_work — по договору заказа',
  licensed_content: 'licensed_content — лицензионный контент',
  ai_assisted: 'ai_assisted — с участием ИИ (требуется вклад человека)',
  unprotected_method: 'unprotected_method — неохраняемый метод / формула',
  public_domain: 'public_domain — общественное достояние',
  statutory_exception: 'statutory_exception — исключение по закону',
  unknown: 'unknown — не подтверждено'
};

function renderAdminFamiliesPanel() {
  const families = state.adminFamilies || [];
  const d = state.adminFamilyDetail;
  const basisSel = state.adminFamilyBasisType || 'self_created';
  const showSelfFields = basisSel === 'self_created' || basisSel === 'ai_assisted';
  const showContractField = basisSel === 'employee_work' || basisSel === 'commissioned_work' || basisSel === 'licensed_content' || basisSel === 'ai_assisted';

  return `
  <section class="card" style="margin-bottom:16px" id="admin-families-section">
    <div class="card-head">
      <h3 class="card-title">⚖️ Пакетная проверка семейств генераторов (${families.length})</h3>
      <span class="chip chip-amber">Без автоодобрения · 5 обязательных пунктов</span>
    </div>
    <p class="small muted" style="margin-bottom:12px">Одобрение семейства фиксирует правовое основание только для не отозванных задач выбранной темы после ручной проверки всех компонентов. Предметная и редакционная проверки остаются отдельными.</p>
    ${families.length ? `
      <div class="table-wrap" style="max-height:300px;overflow:auto">
        <table class="tbl">
          <thead><tr><th>Тема</th><th>Файл / функция</th><th>Задач</th><th>Основание</th><th>Статус</th><th></th></tr></thead>
          <tbody>
            ${families.map((f) => `
              <tr>
                <td><b>${esc(f.topic_id)}</b><div class="xs muted">${esc(f.title)}</div></td>
                <td class="mono xs">${esc(f.generator_file)}<div class="muted">${esc(f.generator_function || '—')}</div></td>
                <td class="xs">${f.tasks_total ?? 0}${f.tasks_withdrawn ? ` (отз.: ${f.tasks_withdrawn})` : ''}</td>
                <td><span class="chip ${f.legal_basis_type === 'unknown' ? 'chip-amber' : 'chip-blue'} xs">${esc(f.legal_basis_type || 'unknown')}</span></td>
                <td><span class="chip ${f.commercial_status === 'verified' ? 'chip-teal' : (f.commercial_status === 'partial' ? 'chip-blue' : 'chip-coral')} xs">${esc(f.commercial_status || 'unverified')}</span></td>
                <td><button type="button" class="btn btn-soft btn-sm" data-inspect-family="${esc(f.topic_id)}">Проверить</button></td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    ` : `<p class="muted small">Список семейств загружается…</p>`}

    ${state.adminFamilyLoading ? `<p class="small muted" style="margin-top:12px">Загружаю шаблон, 10 примеров генерации и пересечения…</p>` : ''}

    ${d ? `
      <div class="card" style="margin-top:16px;background:var(--bg);border:1px solid var(--line)">
        <div class="card-head">
          <div>
            <h4 class="card-title">Семейство: ${esc(d.topic_id)} — ${esc(d.title)}</h4>
            <div class="xs muted">${esc(d.generator_file)} :: <code>${esc(d.generator_function || '—')}</code> · КИМ №${esc(d.kim_number || '—')}</div>
          </div>
          <button type="button" class="btn btn-ghost btn-sm" data-close-family-detail>Закрыть</button>
        </div>

        <div class="kpi-grid" style="margin:10px 0">
          <div class="kpi" style="box-shadow:none;background:var(--surface)"><span class="kpi-label">Дублей в банке</span><b class="kpi-val">${d.potential_overlaps?.duplicate_db_statements ?? 0}</b></div>
          <div class="kpi" style="box-shadow:none;background:var(--surface)"><span class="kpi-label">Пересеч. с лекцией</span><b class="kpi-val">${(d.potential_overlaps?.sample_indices_sharing_lecture_family || []).length}</b></div>
          <div class="kpi" style="box-shadow:none;background:var(--surface)"><span class="kpi-label">Комм. статус</span><b class="kpi-val">${esc(d.commercial_status || 'unverified')}</b></div>
          <div class="kpi" style="box-shadow:none;background:var(--surface)"><span class="kpi-label">Правовое основание</span><b class="kpi-val">${esc(d.legal_basis?.type || 'unknown')}</b></div>
        </div>

        <details style="margin:8px 0"><summary class="small" style="cursor:pointer;font-weight:700">1. Исходный текстовый шаблон и подсемейства (${(d.subfamily_functions || []).length})</summary>
          <pre class="mono xs" style="overflow:auto;max-height:240px;padding:10px;background:var(--surface);border-radius:8px;margin-top:6px">${esc(d.source_template || 'Не найдено')}</pre>
          ${(d.subfamily_functions || []).length ? `<div class="xs muted" style="margin-top:4px">${d.subfamily_functions.map((sf) => `${esc(sf.kind)} d=${esc(sf.difficulty)}: ${esc(sf.file)}:${esc(sf.function)}`).join(' · ')}</div>` : ''}
        </details>

        <details style="margin:8px 0"><summary class="small" style="cursor:pointer;font-weight:700">2. Варианты сюжетов и скелетов (${(d.plot_variants || []).length})</summary>
          <ul class="xs" style="margin:6px 0 0 18px">${(d.plot_variants || []).slice(0, 20).map((pv) => `<li>${esc(pv)}</li>`).join('') || '<li>Не выделено</li>'}</ul>
        </details>

        <details open style="margin:8px 0"><summary class="small" style="cursor:pointer;font-weight:700">3. 10 примеров генерации, ответы и решения</summary>
          <div style="display:grid;gap:8px;margin-top:8px;max-height:360px;overflow:auto">
            ${(d.sample_generations || []).map((s) => `
              <div style="padding:10px;border:1px solid var(--line);border-radius:8px;background:var(--surface)">
                <div class="xs muted"><b>#${s.index}</b> · d=${s.difficulty} · КИМ ${esc(s.kim_number || '—')} · seed=${s.seed} · family=<code>${esc(s.family_id)}</code></div>
                <div class="small" style="margin:4px 0">${fmtMd(s.statement_md)}</div>
                <div class="xs"><b>Ответ:</b> <code>${esc(s.answer)}</code> (${esc(s.answer_type || '')})</div>
                <div class="xs muted" style="margin-top:3px"><b>Решение:</b> ${fmtMd(s.solution_md)}</div>
              </div>
            `).join('')}
          </div>
        </details>

        <details style="margin:8px 0"><summary class="small" style="cursor:pointer;font-weight:700">4. Используемые материалы и история изменений</summary>
          <ul class="xs" style="margin:6px 0 0 18px">${(d.used_materials || []).map((m) => `<li><b>${esc(m.component)}</b>: ${esc(m.ref)} — ${esc(m.rights_note)}</li>`).join('')}</ul>
          <div class="xs muted" style="margin-top:6px"><b>История Git:</b> ${(d.change_history || []).map((h) => `${esc(h.commit)} ${esc(h.date)} ${esc(h.subject)}`).join(' | ') || 'нет данных'}</div>
        </details>

        <form id="admin-family-approve-form" data-family-topic="${esc(d.topic_id)}" style="margin-top:14px;padding-top:12px;border-top:1px solid var(--line)">
          <h5 class="small" style="font-weight:800;margin-bottom:8px">Фиксация правового основания и одобрение семейства</h5>
          <div class="field-row">
            <div class="field">
              <label>Правовое основание (9 типов)</label>
              <select name="basis_type" data-family-basis-select>
                ${Object.entries(LEGAL_BASIS_LABELS).map(([k, lbl]) => `<option value="${k}" ${basisSel === k ? 'selected' : ''}>${esc(lbl)}</option>`).join('')}
              </select>
            </div>
            <div class="field">
              <label>Правообладатель (holder)</label>
              <input name="holder" type="text" required placeholder="[ЗАПОЛНИТЬ ПРАВООБЛАДАТЕЛЯ]">
            </div>
          </div>
          ${showContractField ? `
            <div class="field">
              <label>Номер/ссылка на договор (agreement_ref, для employee/commissioned/licensed)</label>
              <input name="agreement_ref" type="text" placeholder="Реальный номер договора (не INTERNAL-TEMPLATE-2026)">
            </div>
          ` : ''}
          ${showSelfFields ? `
            <div class="field-row-3">
              <div class="field"><label>owner_declaration_ref</label><input name="owner_declaration_ref" type="text" placeholder="DECL-2026-..."></div>
              <div class="field"><label>creation_date</label><input name="creation_date" type="text" placeholder="2026-12-27"></div>
              <div class="field"><label>source_commit</label><input name="source_commit" type="text" placeholder="commit SHA"></div>
            </div>
            <div class="field-row-3">
              <div class="field"><label>evidence_ref</label><input name="evidence_ref" type="text" placeholder="docs/..."></div>
              <div class="field"><label>review_date</label><input name="review_date" type="text" placeholder="2026-12-27"></div>
              <div class="field"><label>reviewer_id</label><input name="reviewer_id" type="text" placeholder="reviewer-id"></div>
            </div>
            <div class="field">
              <label>human_contribution (творческий вклад человека)</label>
              <textarea name="human_contribution" rows="2" placeholder="Опишите фактический вклад автора/редактора без вымысла"></textarea>
            </div>
            <div class="field">
              <label>third_party_components (через запятую)</label>
              <input name="third_party_components" type="text" placeholder="python-stdlib (PSF), ...">
            </div>
          ` : `
            <div class="field-row-3">
              <div class="field"><label>evidence_ref</label><input name="evidence_ref" type="text" placeholder="Ссылка на доказательство/источник"></div>
              <div class="field"><label>review_date</label><input name="review_date" type="text" placeholder="2026-12-27"></div>
              <div class="field"><label>reviewer_id</label><input name="reviewer_id" type="text" placeholder="reviewer-id"></div>
            </div>
          `}
          <div class="field-row-3">
            <div class="field"><label>Территория</label><input name="territory" type="text" value="RU"></div>
            <div class="field"><label>Срок</label><select name="term_type"><option value="perpetual">perpetual</option><option value="fixed">fixed</option></select></div>
            <div class="field"><label>Причина / комментарий</label><input name="reason" type="text" placeholder="Основание решения"></div>
          </div>
          <div style="display:grid;gap:6px;margin:10px 0">
            <label class="check-line"><input type="checkbox" name="checked_template" required><span>Проверен исходный текстовый шаблон и функции генератора</span></label>
            <label class="check-line"><input type="checkbox" name="checked_samples" required><span>Проверены 10 примеров генерации, ответы и решения</span></label>
            <label class="check-line"><input type="checkbox" name="checked_overlaps" required><span>Проверены возможные совпадения с лекциями и дубли в банке</span></label>
            <label class="check-line"><input type="checkbox" name="checked_third_party" required><span>Зафиксированы сторонние компоненты / материалы</span></label>
            <label class="check-line"><input type="checkbox" name="checked_legal_basis" required><span>Подтверждено правовое основание (без заглушек и вымысла)</span></label>
            <label class="check-line"><input type="checkbox" name="commercial_publish_allowed"><span>Разрешить коммерческую публикацию (после предметной/редакционной проверки)</span></label>
            <label class="check-line"><input type="checkbox" name="external_ai_allowed"><span>Разрешить передачу условий во внешний ИИ (external_ai)</span></label>
          </div>
          <button type="submit" class="btn btn-primary btn-sm">Зафиксировать основание для семейства ${esc(d.topic_id)}</button>
        </form>
      </div>
    ` : ''}
  </section>`;
}

function renderAdminNpdFinancePanel() {
  const f = state.adminNpdFinance;
  if (!f) return '';
  const fmtRub = (n) => `${Number(n || 0).toLocaleString('ru-RU')} ₽`;
  const warnings = f.limit_warnings || [];
  const ext = f.external_incomes || [];
  const recs = f.recent_receipts || [];
  const nowYr = new Date().getFullYear();
  const nowMo = new Date().getMonth() + 1;

  return `
  <section class="card" style="margin-bottom:16px" id="admin-npd-finance-section">
    <div class="card-head">
      <h3 class="card-title">💳 Финансы → Самозанятость (НПД, 422-ФЗ)</h3>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <span class="chip ${f.payments_paused_npd ? 'chip-coral' : 'chip-teal'}">${f.payments_paused_npd ? 'Новые оплаты приостановлены' : 'Приём оплат открыт (демо)'}</span>
        <span class="chip chip-blue">Автопродление: ${f.auto_renew_enabled ? 'вкл' : 'выкл (разовая оплата)'}</span>
        <button type="button" class="btn ${f.payments_paused_npd ? 'btn-lime' : 'btn-danger'} btn-sm" data-npd-pause="${f.payments_paused_npd ? 'off' : 'on'}">
          ${f.payments_paused_npd ? 'Возобновить новые оплаты' : 'Приостановить новые оплаты'}
        </button>
      </div>
    </div>

    ${warnings.length ? `
      <div class="notice notice-warn" style="margin-bottom:12px;display:flex;flex-direction:column;gap:4px">
        ${warnings.map((w) => `<span>⚠️ <b>${w.threshold_pct}%:</b> ${esc(w.message)}</span>`).join('')}
      </div>
    ` : ''}

    <div class="kpi-grid" style="margin-bottom:10px">
      <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Налоговый доход НПД (мес.)</span><b class="kpi-val">${fmtRub(f.current_month_income_rub)}</b><span class="xs muted">422-ФЗ, ст. 8 ч. 3</span></div>
      <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Доход НПД за год (нетто)</span><b class="kpi-val blue">${fmtRub(f.net_year_income_rub)}</b><span class="xs muted">Платформа: ${fmtRub(f.platform_year_income_rub)} · Другое: ${fmtRub(f.external_year_income_rub)}</span></div>
      <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Корректировки возвратов</span><b class="kpi-val coral">${fmtRub(f.refunds_total_rub)}</b><span class="xs muted">в исходный период оплаты</span></div>
      <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Остаток лимита НПД (${f.limit_used_pct}%)</span><b class="kpi-val teal">${fmtRub(f.remaining_limit_rub)}</b><span class="xs muted">из ${fmtRub(f.npd_annual_limit_rub)}</span></div>
    </div>
    ${f.cash_flow ? `
      <div class="xs muted" style="margin-bottom:8px;padding:8px 10px;border-radius:8px;background:var(--bg);border:1px solid var(--line)">
        <b>Cash Flow (фактическое движение денег, МСК):</b>
        Месяц: приход <b>${fmtRub(f.cash_flow.month_inflow_rub)}</b> · возврат <b>${fmtRub(f.cash_flow.month_outflow_rub)}</b> · нетто <b>${fmtRub(f.cash_flow.month_net_rub)}</b> |
        Год: приход <b>${fmtRub(f.cash_flow.year_inflow_rub)}</b> · возврат <b>${fmtRub(f.cash_flow.year_outflow_rub)}</b> · нетто <b>${fmtRub(f.cash_flow.year_net_rub)}</b>
        ${f.cash_flow.cross_year_refund_outflows_rub ? ` · Возвраты прошлых лет: <b>${fmtRub(f.cash_flow.cross_year_refund_outflows_rub)}</b>` : ''}
      </div>
    ` : ''}
    ${f.npd_status_lost ? `
      <div class="notice notice-warn" style="margin-bottom:10px;border-color:var(--coral)">
        🚫 <b>Зафиксирована утрата права на НПД</b> (${esc(f.npd_status_lost_info?.year || f.year)}). Автоматическое восстановление при возвратах запрещено.
      </div>
    ` : ''}
    <div class="xs muted" style="margin-bottom:8px">
      Контур расчёта: <b>только production</b> · Часовой пояс: <b>${esc(f.timezone || 'Europe/Moscow (UTC+3)')}</b> ·
      Платежей: <b>${f.payments_count}</b> · Ошибок оплаты: <b>${f.failed_payments_count || 0}</b> · Чеков сформировано: <b>${f.receipts_issued_count}</b> · Оплат без подтверждённого чека: <b>${f.payments_without_receipt_count}</b> · Ошибок чеков: <b>${f.receipt_errors_count}</b>
      ${f.cross_year_refunds_rub ? ` · Межгодовые возвраты: <b>${fmtRub(f.cross_year_refunds_rub)}</b>` : ''}
    </div>
    ${(f.demo_summary || f.sandbox_summary) ? `
      <div class="xs muted" style="margin-bottom:10px;padding:8px 10px;border-radius:8px;background:var(--bg);border:1px solid var(--line)">
        <b>Исключено из реальных доходов НПД:</b>
        Demo — ${f.demo_summary?.payments_count || 0} оплат (${fmtRub(f.demo_summary?.net_income_rub || 0)}) ·
        Sandbox — ${f.sandbox_summary?.payments_count || 0} оплат (${fmtRub(f.sandbox_summary?.net_income_rub || 0)})
      </div>
    ` : ''}
    ${f.official_fns_disclaimer ? `<div class="xs muted" style="margin-bottom:12px">ℹ️ ${esc(f.official_fns_disclaimer)}</div>` : ''}

    <div class="grid-2">
      <form id="npd-external-income-form" style="padding:12px;background:var(--bg);border-radius:10px">
        <div class="xs" style="font-weight:800;margin-bottom:8px">Добавить доход НПД от другой деятельности</div>
        <div class="field-row-3">
          <div class="field"><label>Год</label><input name="year" type="number" value="${f.year || nowYr}" min="2019" max="2100" required></div>
          <div class="field"><label>Месяц</label><input name="month" type="number" value="${f.month || nowMo}" min="1" max="12" required></div>
          <div class="field"><label>Сумма (₽)</label><input name="amount_rub" type="number" min="1" required placeholder="50000"></div>
        </div>
        <div class="field"><label>Комментарий</label><input name="description" type="text" placeholder="Сторонняя деятельность на НПД"></div>
        <button type="submit" class="btn btn-primary btn-sm">Учесть доход</button>
      </form>
      <div style="padding:12px;background:var(--bg);border-radius:10px;max-height:220px;overflow:auto">
        <div class="xs" style="font-weight:800;margin-bottom:6px">Внешние доходы (${ext.length})</div>
        ${ext.length ? ext.map((e) => `
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:4px 0;border-bottom:1px solid var(--line)" class="xs">
            <span>${e.year}-${String(e.month).padStart(2, '0')} · <b>${fmtRub(e.amount_rub)}</b> · ${esc(e.description)}</span>
            <button type="button" class="btn btn-ghost btn-sm" data-npd-ext-del="${e.id}">✕</button>
          </div>
        `).join('') : '<div class="xs muted">Пока нет записей от другой деятельности.</div>'}
      </div>
    </div>

    ${recs.length ? `
      <details style="margin-top:12px">
        <summary class="small" style="cursor:pointer;font-weight:700">Журнал событий чеков НПД (${recs.length})</summary>
        <div class="table-wrap" style="margin-top:8px">
          <table class="tbl">
            <thead><tr><th>Заказ</th><th>Услуга</th><th>Сумма</th><th>Возврат</th><th>Статус</th><th></th></tr></thead>
            <tbody>
              ${recs.slice(0, 20).map((r) => `
                <tr>
                  <td class="mono xs">#${r.order_id}</td>
                  <td class="xs">${esc(r.service_name)}</td>
                  <td class="xs"><b>${fmtRub(r.amount_rub)}</b></td>
                  <td class="xs">${r.refund_amount_rub ? fmtRub(r.refund_amount_rub) : '—'}</td>
                  <td><span class="chip xs ${r.status === 'issued' ? 'chip-teal' : r.status === 'error' ? 'chip-coral' : 'chip-amber'}">${esc(r.status)}</span></td>
                  <td>${r.status === 'pending_manual_or_partner' ? `<button type="button" class="btn btn-soft btn-sm" data-npd-receipt-issue="${r.id}">Отметить выданным</button>` : ''}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </details>
    ` : ''}
  </section>`;
}

function renderAdminTab() {
  const ov = state.adminOverview || {};
  const tasks = state.adminTasks || [];
  const leads = state.adminLeads || [];

  return `
  <div class="kpi-grid">
    <div class="kpi"><span class="kpi-label">Пользователей</span><span class="kpi-val blue">${ov.users_total ?? 0}</span></div>
    <div class="kpi"><span class="kpi-label">Задач в банке</span><span class="kpi-val violet">${ov.tasks_total ?? tasks.length}</span></div>
    ${state.idOptions?.beta ? `<div class="kpi"><span class="kpi-label">Попыток участников</span><span class="kpi-val teal">${ov.attempts_total ?? 0}</span></div>` : `<div class="kpi"><span class="kpi-label">Оплаченных заказов</span><span class="kpi-val teal">${ov.orders_paid ?? 0}</span></div>`}
    <div class="kpi"><span class="kpi-label">${state.idOptions?.beta ? "Отзывы беты" : "Заявки с лендинга"}</span><span class="kpi-val">${ov.leads_total ?? leads.length}</span></div>
  </div>
  ${state.adminFunnel ? `
    <section class="card" style="margin-bottom:16px">
      <h3 class="card-title" style="margin-bottom:10px">📊 ${state.idOptions?.beta ? `Когорта: ${esc(state.adminFunnel.cohort || "beta")}` : "Воронка и активность (Этап 7)"}</h3>
      <div class="kpi-grid" style="margin-bottom:0">
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Визитов лендинга</span><b class="kpi-val">${state.adminFunnel.landing_views ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Диагностик</span><b class="kpi-val blue">${state.adminFunnel.diagnostic_complete ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Лекций / тестов</span><b class="kpi-val violet">${state.adminFunnel.lectures_completed ?? 0} / ${state.adminFunnel.tests_passed ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Пробников / отзывов</span><b class="kpi-val teal">${state.adminFunnel.mock_exams_finished ?? 0} / ${state.adminFunnel.feedback_total ?? 0}</b></div>
      </div>
    </section>
  ` : ''}

  ${state.idOptions?.beta && state.adminFunnel?.tracks ? `<section class="card" id="beta-track-analytics" style="margin-bottom:16px">
    <h3 class="card-title">Четыре направления · наблюдаемые данные</h3>
    <p class="small muted">Только ученики текущей когорты, без сотрудников. Открытая без завершения лекция и последний этап не доказывают уход ученика. Расходы — верхняя граница резерва за сохранённую историю, не счёт провайдера.</p>
    <div class="grid-2">${state.adminFunnel.tracks.map(t=>`<div class="card" style="background:var(--bg);box-shadow:none">
      <h4>${esc(t.exam_type.toUpperCase())} · ${t.subject==='math'?'Математика':'Информатика'}</h4>
      <p class="small">Участников с действиями: ${t.active_students}. Диагностика: ${t.diagnostics_opened} открытий / ${t.diagnostics_completed} завершений.</p>
      <p class="small">Лекции: ${t.lectures_opened_unique} открытых пар ученик–тема / ${t.lectures_completed} завершённых. Без завершения: ${t.lectures_open_without_completion}.</p>
      <p class="small">Контрольные: ${t.controls_started} / ${t.controls_completed}; повторения: ${t.reviews_completed}. Пробники: ${t.mocks_started} / ${t.mocks_finished}.</p>
      <p class="small">Попытки: ${t.practice_attempts}; ошибки: ${t.incorrect_attempts}; отзывы: ${t.feedback_total}.</p>
      <p class="small">Резерв ИИ: ${(t.llm_reserved_kopeks/100).toFixed(2)} ₽; озвучки: ${(t.tts_reserved_kopeks/100).toFixed(2)} ₽.</p>
      <p class="xs muted">Последний этап: ${Object.entries(t.last_observed_stage||{}).map(([k,v])=>`${esc(k)}: ${v}`).join(' · ')||'Нет данных'}.</p>
    </div>`).join('')}</div>
    <p class="xs muted">Без достоверной привязки к направлению: ${state.adminFunnel.unassigned_events} событий. Исторический контекст не придумывается.</p>
  </section>` : ''}

  ${state.adminInventory ? `
    <section class="card" style="margin-bottom:16px">
      <div class="card-head">
        <h3 class="card-title">🗂 Инвентаризация контента (без ПДн)</h3>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <span class="chip ${state.adminInventory.publication_mode === 'commercial' ? 'chip-teal' : 'chip-amber'}">Режим: ${esc(state.adminInventory.publication_mode || 'development')}</span>
          <span class="chip ${state.adminInventory.commercial_ready ? 'chip-lime' : 'chip-coral'}">${state.adminInventory.commercial_ready ? 'Готово к коммерции' : 'Не готово к коммерции'}</span>
          <span class="chip chip-blue">Тем: ${state.adminInventory.topics_total ?? 52} · Сегментов: ${state.adminInventory.lecture_segments_total ?? 484}</span>
        </div>
      </div>
      <div class="kpi-grid" style="margin-bottom:8px">
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Всего / активных</span><b class="kpi-val">${state.adminInventory.tasks_total ?? 0} / ${state.adminInventory.tasks_active ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Скрытых / черновиков</span><b class="kpi-val">${state.adminInventory.tasks_inactive ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Опубликовано live</span><b class="kpi-val teal">${state.adminInventory.by_publish_status?.live ?? 0}</b></div>
        <div class="kpi" style="box-shadow:none;background:var(--bg)"><span class="kpi-label">Комм. / External AI</span><b class="kpi-val">${state.adminInventory.commercial_publish_allowed_count ?? 0} / ${state.adminInventory.external_ai_allowed_count ?? 0}</b></div>
      </div>
      <div class="xs muted">Права: ${Object.entries(state.adminInventory.by_rights_status || {}).map(([k, v]) => `${esc(k)}=${v}`).join(' · ')} · Предметн.: ${Object.entries(state.adminInventory.by_subject_review_status || {}).map(([k, v]) => `${esc(k)}=${v}`).join(' · ')} · Ред.: ${Object.entries(state.adminInventory.by_editorial_review_status || {}).map(([k, v]) => `${esc(k)}=${v}`).join(' · ')} · Аудио: ${Object.entries(state.adminInventory.by_audio_review_status || {}).map(([k, v]) => `${esc(k)}=${v}`).join(' · ')}</div>
    </section>
  ` : ''}

  ${renderAdminNpdFinancePanel()}

  ${renderAdminFamiliesPanel()}

  <div class="grid-2">
    <section class="card">
      <div class="card-head">
        <h3 class="card-title">Генератор задач</h3>
        <span class="chip chip-lime">Safe-by-Design</span>
      </div>
      <p class="small muted" style="margin-bottom:12px">Создаёт новые параметрические задачи по внутреннему шаблону команды (с метаданными версии и хеша).</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <button type="button" class="btn btn-primary" data-admin-generate="math">${ICONS.sparkles} Сгенерировать задачи (математика)</button>
        <button type="button" class="btn btn-violet" data-admin-generate="inf">${ICONS.sparkles} Сгенерировать задачи (информатика)</button>
      </div>
    </section>

    <section class="card">
      <h3 class="card-title" style="margin-bottom:12px">Создать черновик задачи (без автопубликации)</h3>
      <form id="admin-task-form">
        <div class="field-row-3">
          <div class="field"><label>Тема</label><select name="topic_id">${state.topics.map((tp) => `<option value="${esc(tp.topic_id || tp.id)}">${esc(tp.title)}</option>`).join('')}</select></div>
          <div class="field"><label>Сложность</label><select name="difficulty"><option value="1">★ 1</option><option value="2">★★ 2</option><option value="3">★★★ 3</option></select></div>
          <div class="field"><label>Происхождение</label><select name="origin"><option value="staff">staff</option><option value="contractor">contractor</option><option value="internal_template">internal_template</option><option value="licensed">licensed</option><option value="ai_assisted">ai_assisted</option></select></div>
        </div>
        <div class="field-row">
          <div class="field"><label>КИМ № (или OUT_OF_KIM)</label><input name="kim_number" type="text" value="OUT_OF_KIM" placeholder="OUT_OF_KIM"></div>
          <div class="field"><label>Тип ответа</label><select name="answer_type"><option value="">Авто</option><option value="integer">integer</option><option value="decimal">decimal</option><option value="exact_fraction">exact_fraction</option><option value="ordered_tuple">ordered_tuple</option><option value="set">set</option><option value="digit_string">digit_string</option><option value="boolean">boolean</option><option value="text">text</option></select></div>
        </div>
        <div class="field"><label>Условие</label><textarea name="statement_md" rows="2" required placeholder="Текст задания"></textarea></div>
        <div class="field-row">
          <div class="field"><label>Ответ</label><input name="answer" type="text" required placeholder="42"></div>
          <div class="field"><label>Подсказка</label><input name="hint" type="text" placeholder="Первый шаг решения"></div>
        </div>
        <div class="field"><label>Решение</label><input name="solution_md" type="text" required placeholder="Краткий разбор решения"></div>
        <button type="submit" class="btn btn-teal btn-sm">Сохранить как черновик</button>
      </form>
    </section>
  </div>

  <section class="card" style="margin-bottom:16px">
    <h3 class="card-title" style="margin-bottom:12px">Банк задач и допуск (${tasks.length})</h3>
    <div class="table-wrap">
      <table class="tbl">
        <thead><tr><th>ID</th><th>Предмет</th><th>Условие</th><th>Происх. / Статусы</th><th>Действия</th></tr></thead>
        <tbody>
          ${tasks.slice(0, 60).map((t) => `
            <tr>
              <td class="mono xs">#${esc(t.id)}<div class="xs muted">${t.content_version_id ? `v${esc(t.content_version_id)}` : ''}</div></td>
              <td><span class="chip ${isInf(t.subject) ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(t.subject))}</span><div class="xs muted">${diffStars(t.difficulty)}</div></td>
              <td style="max-width:260px">${esc(String(t.statement_md || t.prompt || '').slice(0, 110))}</td>
              <td>
                <div style="display:flex;gap:4px;flex-wrap:wrap">
                  <span class="chip xs">${esc(t.origin || t.source || 'legacy_unknown')}</span>
                  <span class="chip xs ${t.subject_review_status === 'reviewed' ? 'chip-teal' : 'chip-amber'}">предм: ${esc(t.subject_review_status || t.review_status || 'draft')}</span>
                  <span class="chip xs ${t.editorial_review_status === 'reviewed' ? 'chip-teal' : 'chip-amber'}">ред: ${esc(t.editorial_review_status || 'draft')}</span>
                  <span class="chip xs ${t.audio_review_status === 'reviewed' ? 'chip-teal' : 'chip-amber'}">аудио: ${esc(t.audio_review_status || 'draft')}</span>
                  <span class="chip xs ${t.rights_status === 'approved' || t.rights_status === 'limited' ? 'chip-teal' : 'chip-coral'}">права: ${esc(t.rights_status || 'unknown')}</span>
                  <span class="chip xs ${t.commercial_publish_allowed ? 'chip-lime' : ''}">комм: ${t.commercial_publish_allowed ? 'да' : 'нет'}</span>
                  <span class="chip xs ${t.external_ai_allowed ? 'chip-lime' : ''}">ИИ: ${t.external_ai_allowed ? 'да' : 'нет'}</span>
                  <span class="chip xs ${t.publish_status === 'live' ? 'chip-lime' : ''}">${esc(t.publish_status || 'blocked')}</span>
                </div>
              </td>
              <td>
                <div style="display:flex;gap:4px;flex-wrap:wrap">
                  ${t.review_status !== 'reviewed' ? `<button type="button" class="btn btn-soft btn-sm" data-admin-gov="review" data-tid="${esc(t.id)}">Проверить</button>` : ''}
                  ${t.rights_status !== 'approved' && t.rights_status !== 'limited' ? `<button type="button" class="btn btn-soft btn-sm" data-admin-gov="rights" data-tid="${esc(t.id)}">Права</button>` : ''}
                  ${t.publish_status !== 'live' ? `<button type="button" class="btn btn-teal btn-sm" data-admin-gov="publish" data-tid="${esc(t.id)}">Опубликовать</button>` : ''}
                  ${t.publish_status !== 'withdrawn' ? `<button type="button" class="btn btn-danger btn-sm" data-admin-gov="withdraw" data-tid="${esc(t.id)}">Отозвать</button>` : ''}
                </div>
              </td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  </section>

  ${(state.adminIssues || []).length ? `
    <section class="card" style="margin-bottom:16px">
      <h3 class="card-title" style="margin-bottom:12px">Сообщения об ошибках в заданиях (${state.adminIssues.length})</h3>
      <div class="table-wrap">
        <table class="tbl">
          <thead><tr><th>Тикет</th><th>Версия</th><th>Причина</th><th>Комментарий</th><th>Статус</th></tr></thead>
          <tbody>
            ${state.adminIssues.map((iss) => `
              <tr>
                <td class="mono xs">${esc(iss.ticket_number)}</td>
                <td class="xs">${iss.content_version_id ? `v${esc(iss.content_version_id)}` : (iss.task_id ? `#${esc(iss.task_id)}` : esc(iss.lecture_segment_id || '—'))}</td>
                <td><span class="chip chip-amber xs">${esc(iss.reason)}</span></td>
                <td class="small">${esc(iss.comment || '—')}</td>
                <td>
                  <select data-admin-issue-status="${esc(iss.id)}" style="padding:4px 6px;border:1px solid var(--line2);border-radius:6px;background:var(--bg)">
                    ${['new', 'reviewing', 'resolved', 'rejected'].map((st) => `<option value="${st}" ${iss.status === st ? 'selected' : ''}>${st}</option>`).join('')}
                  </select>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </section>
  ` : ''}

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
                <td>${esc(l.message || l.comment || '')}${state.idOptions?.beta?`<details><summary>${esc(l.ticket_number)} / ${esc(l.status)}</summary><pre class="content-review-pre">${esc(JSON.stringify(l.meta,null,2))}</pre><form data-feedback-triage="${l.id}"><div class="field"><label>Шаги воспроизведения<textarea name="reproduction_steps" minlength="3" maxlength="2000" required>${esc(l.meta?.triage?.reproduction_steps||'')}</textarea></label></div><div class="field"><label>ID ответственного администратора<input name="assignee_id" type="number" min="1" required value="${esc(l.meta?.triage?.assignee_id||state.user.id)}"></label></div><label>\u0421\u0442\u0430\u0442\u0443\u0441<select name="status"><option value="in_progress">\u0412 \u0440\u0430\u0431\u043e\u0442\u0435 / \u043e\u0442\u043a\u0440\u044b\u0442\u044c \u0437\u0430\u043d\u043e\u0432\u043e</option><option value="fixed">\u0418\u0441\u043f\u0440\u0430\u0432\u043b\u0435\u043d\u043e</option><option value="verified">\u041f\u0435\u0440\u0435\u043f\u0440\u043e\u0432\u0435\u0440\u0435\u043d\u043e</option></select></label><label>\u041f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442<select name="priority">${['normal','high','critical','low'].map(p=>`<option ${p===l.meta?.triage?.priority?'selected':''}>${p}</option>`).join('')}</select></label><div class="field"><label>\u041e\u0441\u043d\u043e\u0432\u0430\u043d\u0438\u0435<textarea name="reason" minlength="3" maxlength="1000" required></textarea></label></div><div class="field"><label>\u0421\u0441\u044b\u043b\u043a\u0430 \u043d\u0430 \u0438\u0441\u043f\u0440\u0430\u0432\u043b\u0435\u043d\u0438\u0435<input name="fix_ref" maxlength="255"></label></div><div class="field"><label>\u0420\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442 \u043f\u0435\u0440\u0435\u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0438<textarea name="verification" maxlength="1000"></textarea></label></div><button class="btn btn-soft" type="submit">\u0421\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c</button></form></details>`:''}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    ` : `<p class="muted small">Обращений пока нет.</p>`}
  </section>`;
}

function renderPersonalRouteCard(route, opts = {}) {
  if (!route) return '';
  const rMode = route.mode || (route.enabled ? 'personal' : 'free');
  const deferred = route.deferred_topics || [];
  const modeBar = `
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;justify-content:space-between;margin-bottom:12px">
      <div class="seg-filter" role="group" aria-label="Режим подготовки">
        <button type="button" class="${rMode === 'personal' && route.enabled ? 'on' : ''}" data-route-mode="personal">Персональный маршрут</button>
        <button type="button" class="${rMode === 'free' || !route.enabled ? 'on' : ''}" data-route-mode="free">Свободная подготовка</button>
        <button type="button" class="${rMode === 'custom' && route.enabled ? 'on' : ''}" data-route-mode="custom">Собственный маршрут</button>
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap">
        <button type="button" class="btn btn-soft btn-sm" data-tab="lectures">Открыть все темы</button>
        ${route.enabled && rMode !== 'free'
          ? `<button type="button" class="btn btn-ghost btn-sm" data-route-toggle="off">Отключить рекомендации</button>`
          : `<button type="button" class="btn btn-primary btn-sm" data-route-toggle="on">Восстановить рекомендации</button>`}
      </div>
    </div>`;

  if (!route.enabled || rMode === 'free') {
    return `
    <section class="card route-card disabled" style="margin-bottom:18px" id="personal-route-card">
      ${modeBar}
      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap">
        <div>
          <b>🧭 Свободная подготовка — рекомендации отключены</b>
          <div class="xs muted">Вы самостоятельно выбираете любые доступные темы, задания и порядок работы. Весь прогресс полностью сохранён.</div>
        </div>
        <button type="button" class="btn btn-primary btn-sm" data-route-mode="personal">Вернуть персональный маршрут</button>
      </div>
    </section>`;
  }

  const steps = route.today_steps || [];
  const seq = route.sequence || [];
  const skipped = route.skipped_topics || [];
  const alts = route.available_alternatives || [];
  const diagSaved = opts.diagSaved || null;
  const customIds = Array.isArray(route.custom_topics) ? route.custom_topics : [];
  const customSet = new Set(customIds);
  const addableTopics = alts.filter((a) => !customSet.has(a.topic_id));

  const customBuilderHTML = rMode === 'custom' ? `
    <div class="card" style="margin-bottom:16px;padding:16px" id="custom-route-builder">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px">
        <div>
          <h3 style="margin:0;font-size:1.02rem">🛠️ Конструктор собственного маршрута</h3>
          <div class="xs muted">Здесь только выбранные вами темы (${customIds.length}). Остальные темы всегда доступны в общем каталоге «Лекции и темы».</div>
        </div>
        ${customIds.length ? `<button type="button" class="btn btn-ghost btn-sm" data-custom-route-clear>Очистить (с нуля)</button>` : ''}
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px">
        <select id="custom-route-add-select" class="route-inp" style="flex:1;min-width:220px">
          ${addableTopics.length
            ? addableTopics.map((a) => `<option value="${esc(a.topic_id)}">${esc(a.exam_type ? a.exam_type.toUpperCase() + ' · ' : '')}${isInf(a.subject) ? 'Инф' : 'Мат'} · №${esc(a.kim_number || '—')} — ${esc(a.title)}</option>`).join('')
            : `<option value="">Все доступные темы уже добавлены</option>`}
        </select>
        <button type="button" class="btn btn-primary btn-sm" data-custom-route-add ${addableTopics.length ? '' : 'disabled'}>+ Добавить тему</button>
      </div>
      ${seq.length ? `
        <div class="route-seq" id="custom-route-list">
          ${seq.map((item, idx) => `
            <div class="route-seq-item ${esc(item.status)}" data-custom-item="${esc(item.topic_id)}">
              <span class="route-seq-num">${idx + 1}</span>
              <div class="route-seq-body">
                <b>${esc(item.title)} <span class="xs muted">· ${isInf(item.subject) ? 'Инф' : 'Мат'} · № ${esc(item.kim_number || '—')}</span></b>
                <span class="xs muted">${esc(item.topic_state_label || item.reason || '')}</span>
              </div>
              <div class="route-seq-acts">
                <button type="button" class="btn btn-ghost btn-sm" data-custom-route-move="up" data-custom-idx="${idx}" ${idx === 0 ? 'disabled' : ''} title="Выше">↑</button>
                <button type="button" class="btn btn-ghost btn-sm" data-custom-route-move="down" data-custom-idx="${idx}" ${idx === seq.length - 1 ? 'disabled' : ''} title="Ниже">↓</button>
                <button type="button" class="btn btn-soft btn-sm" data-open-topic="${esc(item.topic_id)}">Открыть</button>
                <button type="button" class="btn btn-danger btn-sm" data-custom-route-remove="${esc(item.topic_id)}" title="Убрать из маршрута">✕</button>
              </div>
            </div>
          `).join('')}
        </div>
      ` : `
        <div class="notice" style="background:var(--bg);border:1px dashed var(--line)">
          Маршрут пока пуст — добавьте нужные темы из списка выше или откройте любую тему через общий каталог.
        </div>
      `}
    </div>
  ` : '';

  return `
  <section class="route-blocks-section" id="personal-route-card">
    ${modeBar}
    ${customBuilderHTML}
    ${state.routeEditOpen ? `
      <div class="route-editor">
        <div class="route-editor-grid">
          <form id="route-goal-form" class="route-editor-box">
            <div class="xs" style="font-weight:800;margin-bottom:8px">Цель и дата экзамена</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:flex-end">
              <label class="xs muted" style="display:flex;flex-direction:column;gap:4px">
                Цель (${route.exam_type === 'oge' ? '3–5' : 'баллы ЕГЭ'})
                <input type="number" name="target_score" min="${route.exam_type === 'oge' ? 3 : 40}" max="${route.exam_type === 'oge' ? 5 : 100}" value="${esc(route.target_score || (route.exam_type === 'oge' ? 4 : 80))}" class="route-inp" style="width:110px">
              </label>
              <label class="xs muted" style="display:flex;flex-direction:column;gap:4px">
                Дата экзамена
                <input type="date" name="exam_date" value="${esc(route.exam_date || '')}" class="route-inp">
              </label>
              <button type="submit" class="btn btn-primary btn-sm">Сохранить</button>
            </div>
          </form>

          <div class="route-editor-box">
            <div class="xs" style="font-weight:800;margin-bottom:8px">Интенсивность и предметы</div>
            <div class="seg-filter" style="flex-wrap:wrap">
              <button type="button" class="${route.intensity === 'light' ? 'on' : ''}" data-route-intensity="light">Лёгкий · 15м</button>
              <button type="button" class="${route.intensity === 'normal' ? 'on' : ''}" data-route-intensity="normal">Обычный · 25м</button>
              <button type="button" class="${route.intensity === 'intense' ? 'on' : ''}" data-route-intensity="intense">Интенсив · 45м</button>
            </div>
            <div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap;align-items:center">
              <span class="xs muted" style="font-weight:700">Предметы:</span>
              <button type="button" class="btn ${(route.subjects || state.user?.subjects || ['math','inf']).includes('math') ? 'btn-primary' : 'btn-ghost'} btn-sm" data-route-subj-toggle="math">📐 Математика</button>
              <button type="button" class="btn ${(route.subjects || state.user?.subjects || ['math','inf']).includes('inf') ? 'btn-violet' : 'btn-ghost'} btn-sm" data-route-subj-toggle="inf">💻 Информатика</button>
            </div>
            <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">
              <button type="button" class="btn btn-soft btn-sm" data-open-onboarding>🧭 Мастер настройки</button>
              <button type="button" class="btn btn-ghost btn-sm" data-route-toggle="off">Отключить рекомендации</button>
            </div>
          </div>
        </div>

        ${skipped.length ? `
          <div style="margin-top:10px">
            <div class="xs muted" style="font-weight:800;margin-bottom:6px">Пропущенные темы (${skipped.length}):</div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
              ${skipped.map((sk) => `
                <button type="button" class="chip" data-route-unskip="${esc(sk.topic_id)}" style="cursor:pointer">↩ ${esc(sk.title)}</button>
              `).join('')}
              <button type="button" class="btn btn-ghost btn-sm" data-route-reset-skipped>Вернуть все</button>
            </div>
          </div>
        ` : ''}
      </div>
    ` : ''}

    <div class="plan-blocks-head">
      <div>
        <h3>📋 Шаги на сегодня</h3>
        <span class="xs muted">${(() => {
          const rs = route.subjects || state.user?.subjects || ['math', 'inf'];
          return rs.includes('math') && rs.includes('inf')
            ? 'Сбалансированный план по 2 предметам: Математика + Информатика'
            : 'Крупные блоки по порядку: теория → практика → проверка';
        })()}</span>
      </div>
      ${!diagSaved?.completed_at ? `
        <button type="button" class="btn btn-soft btn-sm" data-start-diag>🎯 Уточнить план диагностикой (+15)</button>
      ` : ''}
    </div>

    <div class="plan-blocks-grid">
      ${steps.map((st, idx) => {
        const sNum = st.step_num || idx + 1;
        const cat = st.category || _fallbackStepCategory(st.kind);
        const heading = _formatRouteStepHeading(st);
        const subjTxt = isInf(st.subject) ? '💻 Информатика' : '📐 Математика';
        const kimTxt = st.kim_number ? ` · Задание № ${esc(st.kim_number)}` : '';
        const isCurrent = Boolean(st.is_current) && !st.done;
        const isDone = Boolean(st.done);
        return `
        <article class="plan-block-card kind-${esc(st.kind || 'lecture')} ${isCurrent ? 'is-current' : ''} ${isDone ? 'is-done' : ''}">
          <div class="pbc-top">
            <div class="pbc-step-badge">
              <span class="pbc-num">ШАГ ${sNum}</span>
              <span class="pbc-cat">${esc(cat)}</span>
            </div>
            ${isDone
              ? `<span class="pbc-status done">✓ Выполнено</span>`
              : isCurrent
                ? `<span class="pbc-status current">● Начни сейчас · ${st.minutes} мин</span>`
                : `<span class="pbc-status">⏱ ${st.minutes} мин</span>`}
          </div>

          <div class="pbc-meta">
            <span class="chip ${isInf(st.subject) ? 'chip-violet' : 'chip-blue'}">${subjTxt}</span>
            ${kimTxt ? `<span>${kimTxt.replace(/^\s*·\s*/, '')}</span>` : ''}
          </div>

          <div class="pbc-body">
            <h4>${esc(heading)}</h4>
            <p class="pbc-sub">${esc(st.subtitle || '')}</p>
            ${st.progress_label ? `<div class="pbc-progress">${esc(st.progress_label)}</div>` : ''}
          </div>

          <div class="pbc-foot">
            <button type="button" class="btn ${isDone ? 'btn-soft' : isCurrent ? 'btn-primary' : 'btn-outline-primary'} pbc-cta" data-route-run-step="${esc(st.id)}" data-route-action="${esc(st.action)}" data-route-topic="${esc(st.topic_id)}" data-route-count="${esc(st.practice_count || '')}">
              ${esc(st.cta_label || 'Начать')} →
            </button>
            <div class="pbc-sec-acts">
              <button type="button" class="pbc-link" data-route-why-toggle="${esc(st.id)}" title="Почему эта тема?">Почему эта тема?</button>
              <button type="button" class="pbc-link" data-route-defer="${esc(st.topic_id)}" title="Вернуться позже">Вернуться позже</button>
              <button type="button" class="pbc-link" data-route-swap-open="${esc(st.id)}" title="Выбрать другую тему">Другая тема</button>
              <button type="button" class="pbc-link" data-route-skip="${esc(st.topic_id)}" title="Пропустить эту тему">Пропустить</button>
            </div>
          </div>
          ${state.routeWhyOpen?.[st.id] ? `
            <div class="hint-box" style="margin-top:8px;font-size:.82rem">
              <b>Почему рекомендуем:</b> ${esc(st.why_recommended || 'Рекомендация строится по выбранному предмету и активности. Вы всегда можете выбрать любую другую тему.')}
            </div>
          ` : ''}

          ${state.routeSwapStepId === st.id ? `
            <form class="route-swap-form" data-route-swap-form="${esc(st.id)}">
              <select name="topic_id" class="route-inp" style="flex:1;min-width:160px">
                ${alts.map((a) => `<option value="${esc(a.topic_id)}" ${a.topic_id === st.topic_id ? 'selected' : ''}>${esc(a.title)} (№ ${esc(a.kim_number || '—')})</option>`).join('')}
              </select>
              <button type="submit" class="btn btn-lime btn-sm">Заменить</button>
              <button type="button" class="btn btn-ghost btn-sm" data-route-swap-cancel>Отмена</button>
            </form>
          ` : ''}
        </article>`;
      }).join('')}
    </div>

    ${seq.length ? `
      <details class="card route-seq-card" ${state.routeEditOpen ? 'open' : ''}>
        <summary class="small" style="cursor:pointer;font-weight:800;color:var(--ink)">🗺️ Что дальше по маршруту (${seq.length} тем)</summary>
        <div class="route-seq">
          ${seq.slice(0, 8).map((item, idx) => `
            <div class="route-seq-item ${esc(item.status)}">
              <span class="route-seq-num">${item.status === 'done' ? '✓' : idx + 1}</span>
              <div class="route-seq-body">
                <b>${esc(item.title)} <span class="xs muted">· № ${esc(item.kim_number || '—')}</span></b>
                <span class="xs muted">${esc(item.reason)}</span>
              </div>
              <div class="route-seq-acts">
                ${state.routeEditOpen ? `
                  <button type="button" class="btn btn-ghost btn-sm" data-route-move="up" data-route-idx="${idx}" ${idx === 0 ? 'disabled' : ''} title="Поднять выше">↑</button>
                  <button type="button" class="btn btn-ghost btn-sm" data-route-move="down" data-route-idx="${idx}" ${idx === Math.min(seq.length, 8) - 1 ? 'disabled' : ''} title="Опустить ниже">↓</button>
                  <button type="button" class="btn btn-ghost btn-sm" data-route-skip="${esc(item.topic_id)}" title="Пропустить">✕</button>
                ` : `
                  <button type="button" class="btn btn-soft btn-sm" data-open-topic="${esc(item.topic_id)}">Открыть</button>
                `}
              </div>
            </div>
          `).join('')}
        </div>
      </details>
    ` : ''}
  </section>`;
}

function renderTransitionModal() {
  const m = state.transitionModal;
  if (!m) return '';
  const data = m.data;
  const mascot = data?.mascot || (isInf(state.activeTopic?.subject) ? 'bayt' : 'pifagor');
  const nextTopic = data?.next_topic;
  const curTopic = data?.current_topic;

  return `
  <div class="modal-backdrop" id="transition-modal-backdrop">
    <div class="transition-modal" role="dialog" aria-modal="true" aria-labelledby="tm-title">
      <button type="button" class="tm-close" data-transition-close aria-label="Закрыть">✕</button>
      <div class="tm-head">
        ${mascotSVG(mascot, 'strict', 72)}
        <div>
          <span class="chip chip-amber">🧠 Совет ИИ-репетитора</span>
          <h3 id="tm-title" style="font-family:var(--fd);font-size:1.12rem;margin-top:8px;line-height:1.3">
            ${esc(data?.headline || 'Ты уверен, что хочешь сразу перейти к освоению следующего задания?')}
          </h3>
          <p class="xs muted" style="margin-top:4px">${esc(data?.subheadline || 'Резкий переход без закрепления может снизить усвоение знаний и продуктивность.')}</p>
        </div>
      </div>

      ${m.loading ? `
        <div class="notice notice-info" style="margin:14px 0"><span>${mascot === 'bayt' ? 'Бобёр Байт' : 'Кот Пифагор'} анализирует твой прогресс по теме…</span></div>
      ` : `
        ${curTopic ? `
          <div class="tm-pills">
            <span class="chip ${curTopic.lecture_completed ? 'chip-teal' : ''}">${curTopic.lecture_completed ? '✓ Лекция пройдена' : '○ Лекция в процессе'}</span>
            <span class="chip ${curTopic.solved_count > 0 ? 'chip-blue' : ''}">Решено задач: ${curTopic.solved_count}</span>
            <span class="chip ${curTopic.test_passed ? 'chip-lime' : 'chip-amber'}">${curTopic.test_passed ? '✓ Контрольная сдана' : '○ Контрольная ещё не сдана'}</span>
          </div>
        ` : ''}

        <div class="tm-advice">${fmtMd(data?.advice_md || '')}</div>

        ${(data?.science_bullets || []).length ? `
          <ul class="tm-bullets">
            ${data.science_bullets.map((b) => `<li>${esc(b)}</li>`).join('')}
          </ul>
        ` : ''}

        <div class="tm-actions">
          <button type="button" class="btn btn-primary" data-transition-reinforce="${esc(m.currentTopicId)}" data-transition-rec="${esc(data?.recommended_action || 'test')}">
            ${curTopic && !curTopic.test_passed ? 'Закрепить контрольной (10 мин)' : 'Сделать паузу и открыть маршрут'}
          </button>
          <button type="button" class="btn btn-soft" data-transition-close-home>К маршруту на сегодня</button>
          ${nextTopic ? `
            <button type="button" class="btn btn-ghost" data-transition-confirm="${esc(nextTopic.id)}">
              Всё равно перейти к «${esc(nextTopic.title)}» →
            </button>
          ` : `
            <button type="button" class="btn btn-ghost" data-transition-close>Остаться здесь</button>
          `}
        </div>
      `}
    </div>
  </div>`;
}

async function openTransitionGuard(currentTopicId, nextTopicId = null) {
  if (!currentTopicId) return;
  state.transitionModal = { loading: true, data: null, currentTopicId, nextTopicId };
  render();
  try {
    const data = await api('/api/route/transition-advice', {
      method: 'POST',
      body: { current_topic_id: currentTopicId, next_topic_id: nextTopicId },
    });
    if (state.transitionModal && state.transitionModal.currentTopicId === currentTopicId) {
      state.transitionModal.loading = false;
      state.transitionModal.data = data;
      render();
    }
  } catch (err) {
    state.transitionModal = null;
    toast(err.message || 'Не удалось получить рекомендацию репетитора', 'error');
    render();
  }
}

function openOnboardingWizard(isAuto = false) {
  state.onboardingOpen = true;
  state.onboardingStep = 1;
  state.obExamType = state.user?.exam_type || 'ege';
  state.obSubjects = Array.isArray(state.user?.subjects) && state.user.subjects.length ? [...state.user.subjects] : ['math', 'inf'];
  state.obTarget = Number(state.user?.target_score || (state.obExamType === 'oge' ? 5 : 80));
  state.obExamDate = state.user?.exam_date || '';
  state.obIntensity = state.dashboard?.personal_route?.intensity || 'normal';
  state.obDiagTasks = [];
  state.obDiagAnswers = {};
  if (!isAuto) render();
}

function renderOnboardingModal() {
  if (!state.onboardingOpen) return '';
  const step = state.onboardingStep || 1;
  const isOge = state.obExamType === 'oge';
  const hasMath = state.obSubjects.includes('math');
  const hasInf = state.obSubjects.includes('inf');

  return `
  <div class="modal-backdrop" id="onboarding-modal-backdrop">
    <div class="transition-modal ob-modal" role="dialog" aria-modal="true" aria-labelledby="ob-title">
      <button type="button" class="tm-close" data-ob-close aria-label="Закрыть">✕</button>
      <div class="ob-steps">
        <span class="chip ${step >= 1 ? 'chip-blue' : ''}">1. Экзамен</span>
        <span class="chip ${step >= 2 ? 'chip-blue' : ''}">2. Цель и темп</span>
        <span class="chip ${step >= 3 ? 'chip-blue' : ''}">3. Мини-диагностика</span>
      </div>

      ${step === 1 ? `
        <h3 id="ob-title" style="font-family:var(--fd);font-size:1.2rem;margin:10px 0 6px">Давай определим, с чего тебе лучше начать.</h3>
        <p class="small muted" style="margin-bottom:10px">Пройди небольшую диагностику, чтобы мы смогли подобрать подходящие темы и задания. Это займёт несколько минут. Ты также можешь самостоятельно выбрать интересующие темы.</p>
        <div class="xs" style="font-weight:800;margin-bottom:6px">Формат экзамена</div>
        <div class="ob-choice-grid" style="margin-bottom:14px">
          <button type="button" class="ob-choice ${state.obExamType === 'ege' ? 'on' : ''}" data-ob-exam="ege">
            <b>ЕГЭ (10–11 класс)</b>
            <span class="xs muted">Шкала 0–100 баллов</span>
          </button>
          <button type="button" class="ob-choice ${state.obExamType === 'oge' ? 'on' : ''}" data-ob-exam="oge">
            <b>ОГЭ (8–9 класс)</b>
            <span class="xs muted">Оценка 2–5</span>
          </button>
        </div>
        <div class="xs" style="font-weight:800;margin-bottom:6px">Какие предметы готовим?</div>
        <div class="ob-choice-grid">
          <button type="button" class="ob-choice ${hasMath ? 'on' : ''}" data-ob-subj="math">
            <b>📐 Математика</b>
            <span class="xs muted">Кот Пифагор</span>
          </button>
          <button type="button" class="ob-choice ${hasInf ? 'on' : ''}" data-ob-subj="inf">
            <b>💻 Информатика</b>
            <span class="xs muted">Бобёр Байт</span>
          </button>
        </div>
        <div class="tm-actions" style="margin-top:18px;justify-content:space-between;flex-wrap:wrap;gap:8px">
          <button type="button" class="btn btn-ghost" data-ob-close>Пропустить</button>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button type="button" class="btn btn-soft" data-ob-pick-topics>Выбрать темы самостоятельно</button>
            <button type="button" class="btn btn-primary" data-ob-to-diag ${state.obLoading ? 'disabled' : ''}>Пройти диагностику</button>
          </div>
        </div>
      ` : step === 2 ? `
        <h3 id="ob-title" style="font-family:var(--fd);font-size:1.18rem;margin:10px 0 6px">Твоя цель и комфортный темп</h3>
        <p class="small muted" style="margin-bottom:14px">Поможем распределить нагрузку до дня экзамена без выгорания.</p>
        <div class="xs" style="font-weight:800;margin-bottom:6px">Цель ${isOge ? '(оценка 3–5 или баллы)' : '(баллы ЕГЭ)'}</div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:14px">
          ${(isOge ? [4, 5] : [70, 80, 90]).map((v) => `
            <button type="button" class="btn btn-sm ${Number(state.obTarget) === v ? 'btn-lime' : 'btn-soft'}" data-ob-target="${v}">${v}</button>
          `).join('')}
          <input type="number" id="ob-target-input" min="2" max="100" value="${esc(state.obTarget)}" class="route-inp" style="width:92px">
        </div>
        <div class="xs" style="font-weight:800;margin-bottom:6px">Дата экзамена (необязательно)</div>
        <input type="date" id="ob-date-input" value="${esc(state.obExamDate)}" class="route-inp" style="margin-bottom:14px;width:100%;max-width:220px">
        <div class="xs" style="font-weight:800;margin-bottom:6px">Интенсивность в день</div>
        <div class="seg-filter" style="flex-wrap:wrap">
          <button type="button" class="${state.obIntensity === 'light' ? 'on' : ''}" data-ob-intensity="light">Лёгкий · 15м</button>
          <button type="button" class="${state.obIntensity === 'normal' ? 'on' : ''}" data-ob-intensity="normal">Обычный · 25м</button>
          <button type="button" class="${state.obIntensity === 'intense' ? 'on' : ''}" data-ob-intensity="intense">Интенсив · 45м</button>
        </div>
        <div class="tm-actions" style="margin-top:18px;justify-content:space-between">
          <button type="button" class="btn btn-ghost" data-ob-step="1">← Назад</button>
          <button type="button" class="btn btn-primary" data-ob-to-diag ${state.obLoading ? 'disabled' : ''}>${state.obLoading ? 'Готовим задачи…' : 'К мини-диагностике →'}</button>
        </div>
      ` : `
        <h3 id="ob-title" style="font-family:var(--fd);font-size:1.15rem;margin:10px 0 6px">Мини-диагностика (${state.obDiagTasks.length} задач)</h3>
        <p class="small muted" style="margin-bottom:12px">Реши сколько успеешь — за завершение начислим <b>+15 бонусов</b> и сразу поднимем слабые темы в начало маршрута.</p>
        <form id="ob-diag-form" style="display:flex;flex-direction:column;gap:10px;max-height:46vh;overflow-y:auto;padding-right:4px">
          ${state.obDiagTasks.map((t, i) => `
            <div class="diag-q-card">
              <div style="display:flex;justify-content:space-between;gap:8px;margin-bottom:4px;flex-wrap:wrap">
                <span class="xs" style="font-weight:800">${i + 1}. ${esc(t.topic_title)} <span class="muted">· № ${esc(t.kim_number)}</span></span>
                <span class="chip ${isInf(t.subject) ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(t.subject))}</span>
              </div>
              <div class="small" style="margin-bottom:6px">${fmtMd(t.statement_md || '')}</div>
              <input type="text" data-ob-ans="${esc(t.id)}" value="${esc(state.obDiagAnswers[t.id] || '')}" placeholder="Ответ">
            </div>
          `).join('')}
        </form>
        <div class="tm-actions" style="margin-top:14px;justify-content:space-between">
          <button type="button" class="btn btn-ghost" data-ob-skip-diag ${state.obLoading ? 'disabled' : ''}>Пропустить и открыть маршрут</button>
          <button type="submit" form="ob-diag-form" class="btn btn-lime" ${state.obLoading ? 'disabled' : ''}>${state.obLoading ? 'Собираем…' : 'Завершить и собрать маршрут (+35)'}</button>
        </div>
      `}
    </div>
  </div>`;
}

function renderMistakesTab() {
  const md = state.mistakesData || { open_count: 0, resolved_count: 0, total_count: 0, items: [] };
  const items = md.items || [];
  return `
  <div class="kpi-grid" style="grid-template-columns:repeat(3,1fr);margin-bottom:16px">
    <div class="kpi">
      <span class="kpi-label">Открытых ошибок</span>
      <span class="kpi-val ${md.open_count > 0 ? 'coral' : 'teal'}">${md.open_count}</span>
      <span class="kpi-sub">Ждут повторного решения</span>
    </div>
    <div class="kpi">
      <span class="kpi-label">Исправлено</span>
      <span class="kpi-val teal">${md.resolved_count}</span>
      <span class="kpi-sub">Решил верно после ошибки</span>
    </div>
    <div class="kpi" style="justify-content:center;gap:8px">
      <span class="kpi-label">Быстрая отработка</span>
      <button type="button" class="btn btn-primary btn-sm" data-tab="today">⚡ Спринт на «Сегодня»</button>
    </div>
  </div>

  <div class="card" style="margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:12px 14px">
    <div class="seg-filter">
      <button type="button" class="${state.mistakesFilters.status === 'all' ? 'on' : ''}" data-mistake-status="all">Все (${md.total_count})</button>
      <button type="button" class="${state.mistakesFilters.status === 'open' ? 'on' : ''}" data-mistake-status="open">Открытые (${md.open_count})</button>
      <button type="button" class="${state.mistakesFilters.status === 'resolved' ? 'on' : ''}" data-mistake-status="resolved">Исправленные (${md.resolved_count})</button>
    </div>
    <div class="seg-filter">
      <button type="button" class="${state.mistakesFilters.subject === '' ? 'on' : ''}" data-mistake-subj="">Все предметы</button>
      <button type="button" class="${state.mistakesFilters.subject === 'math' ? 'on' : ''}" data-mistake-subj="math">Математика</button>
      <button type="button" class="${state.mistakesFilters.subject === 'inf' ? 'on' : ''}" data-mistake-subj="inf">Информатика</button>
    </div>
  </div>

  ${items.length ? items.map((it) => {
    const hints = state.bankHints[it.task_id] || [];
    const att = state.mistakeAttempts[it.task_id];

    const inf = isInf(it.subject);
    return `
    <article class="card mistake-card ${it.resolved ? 'resolved' : ''}">
      <div class="test-item-head" style="margin-bottom:8px;flex-wrap:wrap;gap:6px">
        <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
          <span class="chip ${it.resolved ? 'chip-teal' : 'chip-coral'}">${it.resolved ? '✅ Исправлена' : '🔴 Открыта'}</span>
          <span class="chip ${inf ? 'chip-violet' : 'chip-blue'}">${esc(subjLabel(it.subject))}</span>
          <span class="chip">№ ${esc(it.kim_number || '—')} · ${esc(it.topic_title)}</span>
          <span class="xs muted">ошибок: ${it.wrong_count}</span>
        </div>
        <button type="button" class="btn btn-ghost btn-sm" data-open-topic="${esc(it.topic_id)}">Лекция →</button>
        <button type="button" class="bm-btn ${state.bookmarkKeys.includes(`task:${it.task_id}`) ? 'saved' : ''}" data-bookmark-toggle data-bm-kind="task" data-bm-ref="${esc(it.task_id)}" data-bm-topic="${esc(it.topic_id)}" data-bm-title="${esc(it.topic_title)}" title="Сохранить задачу в конспект">${state.bookmarkKeys.includes(`task:${it.task_id}`) ? '🔖 В конспекте' : '🔖 Сохранить'}</button>
      </div>
      <div style="font-size:.94rem;margin-bottom:8px;white-space:pre-wrap">${fmtMd(it.statement_md || '')}</div>
      <div class="xs muted" style="margin-bottom:10px">Прошлый неверный ответ: <b>${esc(it.last_wrong_answer || '—')}</b>${it.last_wrong_at ? ` · ${fmtDateTime(it.last_wrong_at)}` : ''}</div>
      <form class="qa-input-row" data-mistake-attempt="${esc(it.task_id)}">
        <input name="answer" type="text" required placeholder="${it.resolved ? 'Повторить ещё раз…' : 'Введи исправленный ответ'}">
        <button type="submit" class="btn btn-primary btn-sm">Проверить</button>
        ${practiceHint({id:it.task_id,hints_count:it.hints_count},hints)}
      </form>
      ${hints.map((h, i) => `<div class="hint-box"><b>Подсказка ${i + 1}:</b> ${fmtMd(h)}</div>`).join('')}
      ${att ? `<div class="attempt-box ${att.ok ? 'ok' : 'bad'}">${fmtMd(att.msg)}</div>` : ''}
    </article>`;
  }).join('') : `
    <div class="empty-state">
      <b>Ошибок по выбранным фильтрам нет 🎉</b>
      <p class="small" style="margin-top:6px">Все задачи, где случилась ошибка, будут автоматически попадать сюда для разбора и закрепления.</p>
    </div>
  `}`;
}

async function loadBookmarksSilent() {
  if (!state.token || !state.user) return;
  try {
    const res = await api('/api/bookmarks?kind=all');
    state.bookmarks = res?.items || [];
    state.bookmarkKeys = res?.ref_keys || [];
  } catch {
    // Non-blocking
  }
}

function renderWeeklyChallengesSection(wc) {
  if (!wc || !Array.isArray(wc.items) || !wc.items.length) return '';
  return `
  <section class="card" style="margin-bottom:16px">
    <div class="card-head" style="margin-bottom:10px">
      <div>
        <h3 class="card-title">🏆 Недельные челленджи</h3>
        <span class="xs muted">Неделя ${esc(wc.week_key || '')} · выполняй и забирай бонусы на скидку</span>
      </div>
    </div>
    <div class="challenge-grid">
      ${wc.items.map((c) => `
        <div class="challenge-card ${c.claimed ? 'claimed' : (c.claimable ? 'ready' : '')}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
            <span style="font-size:1.25rem">${c.icon || '🎯'}</span>
            <span class="chip ${c.claimed ? 'chip-teal' : 'chip-lime'}">+${c.reward} бонусов</span>
          </div>
          <b class="small" style="display:block;margin-top:6px">${esc(c.title)}</b>
          <span class="xs muted">${esc(c.description)}</span>
          <div class="ach-prog" style="margin:8px 0 4px"><i style="width:${c.pct}%"></i></div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
            <span class="xs muted">${c.current} / ${c.target}</span>
            ${c.claimed
              ? `<span class="xs" style="color:var(--teal);font-weight:800">✅ Получено</span>`
              : c.claimable
                ? `<button type="button" class="btn btn-lime btn-sm" data-claim-challenge="${esc(c.code)}">Забрать +${c.reward} 🎁</button>`
                : `<span class="xs muted">${c.pct}%</span>`}
          </div>
        </div>
      `).join('')}
    </div>
  </section>`;
}

function renderBookmarksTab() {
  const items = state.bookmarks || [];
  const f = state.bookmarkFilter || 'all';
  return `
  <div class="card" style="margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:12px 14px">
    <div>
      <h3 class="card-title">🔖 Личный конспект</h3>
      <span class="xs muted">Сохранённые задачи и твои заметки к лекциям для быстрого повторения</span>
    </div>
    <div class="seg-filter">
      <button type="button" class="${f === 'all' ? 'on' : ''}" data-bm-filter="all">Все</button>
      <button type="button" class="${f === 'task' ? 'on' : ''}" data-bm-filter="task">Задачи</button>
      <button type="button" class="${f === 'lecture' ? 'on' : ''}" data-bm-filter="lecture">Заметки к лекциям</button>
    </div>
  </div>
  ${items.length ? items.map((b) => `
    <article class="card" style="margin-bottom:12px">
      <div class="test-item-head" style="margin-bottom:8px;flex-wrap:wrap;gap:6px">
        <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
          <span class="chip ${b.kind === 'task' ? 'chip-blue' : 'chip-violet'}">${b.kind === 'task' ? '🔖 Задача' : '📝 Заметка к лекции'}</span>
          ${b.kim_number ? `<span class="chip">№ ${esc(b.kim_number)}</span>` : ''}
          <b class="small">${esc(b.topic_title || b.title || '')}</b>
        </div>
        <div style="display:flex;gap:6px">
          ${b.topic_id ? `<button type="button" class="btn btn-soft btn-sm" data-open-topic="${esc(b.topic_id)}">Открыть тему →</button>` : ''}
          <button type="button" class="btn btn-ghost btn-sm" data-bookmark-delete="${b.id}">Удалить</button>
        </div>
      </div>
      ${b.statement_md ? `<div class="small" style="background:var(--bg);padding:10px 12px;border-radius:10px;margin-bottom:8px;white-space:pre-wrap">${fmtMd(b.statement_md)}</div>` : ''}
      ${b.note ? `<div class="small" style="border-left:3px solid var(--violet);padding:6px 10px;background:#F6F3FF;border-radius:8px;white-space:pre-wrap">${esc(b.note)}</div>` : ''}
      <div class="xs muted" style="margin-top:6px">Сохранено: ${fmtDateTime(b.created_at)}</div>
    </article>
  `).join('') : `
    <div class="empty-state">
      <b>Конспект пока пуст 🔖</b>
      <p class="small" style="margin-top:6px">Нажимай «🔖 Сохранить» на задачах или пиши заметки прямо под лекцией — всё соберётся здесь.</p>
    </div>
  `}`;
}

function openParentPrintReport(child) {
  if (!child) return;
  const wr = child.weekly_report && typeof child.weekly_report === 'object' ? child.weekly_report : {};
  const wrSummary = typeof child.weekly_report === 'string' ? child.weekly_report : (wr.summary_text || '');
  const weak = (child.weak_topics || []).map((w) => esc(typeof w === 'string' ? w : w.title)).join(', ') || 'не выявлены';
  const examsHtml = (child.mock_exams || []).slice(0, 6).map((ex) =>
    `<tr><td>${esc(fmtDate(ex.finished_at))}</td><td>${esc(String(ex.exam_type || 'ege').toUpperCase())} · ${esc(subjLabel(ex.subject))}</td><td>${ex.correct_count ?? 0}/${ex.total ?? 10}</td><td><b>${observedPercent(ex.training_percent ?? ex.scaled_score)} верных</b></td></tr>`
  ).join('') || '<tr><td colspan="4">Пробники пока не сдавались</td></tr>';
  const html = `<!DOCTYPE html><html lang="ru"><head><meta charset="UTF-8"><title>Отчёт — ${esc(child.name)}</title>
    <style>
      body{font-family:system-ui,-apple-system,sans-serif;color:#0B1230;max-width:740px;margin:24px auto;padding:0 20px;line-height:1.5}
      h1{font-size:20px;margin:0 0 4px} .mut{color:#5B6284;font-size:13px}
      .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:16px 0}
      .kpi{border:1px solid #D6DCF0;border-radius:10px;padding:10px;background:#F8F9FC}
      .kpi b{display:block;font-size:18px;margin-top:2px}
      table{width:100%;border-collapse:collapse;margin-top:10px;font-size:13px}
      th,td{border:1px solid #E5E9F5;padding:7px 9px;text-align:left}
      th{background:#F0F4FF}
      .note{margin-top:18px;padding:10px 12px;border-radius:8px;background:#EEF2FF;font-size:12px;color:#374151}
      @media print{button{display:none}}
    </style></head><body>
    <div style="display:flex;justify-content:space-between;align-items:center">
      <div><h1>«без Шпор» · Отчёт для родителя</h1><div class="mut">${esc(child.name)} · ${child.grade ? `${child.grade} класс · ` : ''}${esc(String(child.exam_type || 'ege').toUpperCase())} · ${esc(fmtDate(new Date().toISOString()))}</div></div>
      <button onclick="window.print()">🖨️ Печать / PDF</button>
    </div>
    <div class="kpis">
      <div class="kpi"><span class="mut">Математика</span><b>${observedPercent(child.stats?.training_accuracy?.math)}</b></div>
      <div class="kpi"><span class="mut">Информатика</span><b>${observedPercent(child.stats?.training_accuracy?.inf)}</b></div>
      <div class="kpi"><span class="mut">Точность</span><b>${child.stats?.accuracy_pct ?? 0}%</b></div>
      <div class="kpi"><span class="mut">Серия дней</span><b>${child.stats?.streak_days ?? 0}</b></div>
    </div>
    <p class="mut">Проценты учебных ответов не являются официальным баллом или оценкой экзамена.</p><p><b>Еженедельная сводка:</b> ${esc(wrSummary)}</p>
    ${child.pace_status ? `<p><b>Темп подготовки:</b> ${esc(child.pace_status.label)} — ${esc(child.pace_status.hint)}</p>` : ''}
    <p><b>Слабые темы:</b> ${weak}</p>
    <h3 style="margin-top:18px;font-size:15px">История пробников</h3>
    <table><thead><tr><th>Дата</th><th>Экзамен</th><th>Верных</th><th>Итог</th></tr></thead><tbody>${examsHtml}</tbody></table>
    <div class="note">🔒 Личная переписка ученика с ИИ-репетитором скрыта для соблюдения приватности.</div>
    <script>setTimeout(function(){window.print()},350)</script>
  </body></html>`;
  const w = window.open('', '_blank', 'width=820,height=900');
  if (w) {
    w.document.open();
    w.document.write(html);
    w.document.close();
  } else {
    window.print();
  }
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
      case 'mistakes': view = renderMistakesTab(); break;
      case 'bookmarks': view = renderBookmarksTab(); break;
      case 'exams': view = renderExamsTab(); break;
      case 'tutor': view = renderTutorTab(); break;
      case 'progress': view = renderProgressTab(); break;
      case 'achievements': view = renderAchievementsTab(); break;
      case 'billing': view = state.idOptions?.beta ? '<p>Учебный доступ уже включён в бету.</p>' : renderBillingTab(); break;
      case 'beta-admin': view = renderBetaAdminTab(); break;
      case 'content-review': view = renderContentReview(state, esc, renderLectureVisualBoard); break;
      case 'profile': view = renderProfileTab(); break;
      case 'parent': view = renderParentTab(); break;
      case 'admin': view = renderAdminTab(); break;
      default: view = renderTodayTab();
    }
    const stage = document.fullscreenElement;
    if (stage?.id === 'lecture-stage' && state.tab === 'lectures' && state.activeTopic && !state.activeTest) {
      const fragment = document.createElement('template');
      fragment.innerHTML = view;
      const next = fragment.content.querySelector('#lecture-stage');
      if (next) {
        stage.className = next.className;
        stage.replaceChildren(...next.childNodes);
        updateBoardTokenDOM(getLectureTimeline().segPct);
        pinLectureStep();
        return;
      }
    }
    root.innerHTML = renderShell(view) + renderTransitionModal() + renderOnboardingModal();
    syncHashFromState();
    if (state.tab === 'tutor') {
      const box = document.getElementById('tutor-msgs');
      if (box) box.scrollTop = box.scrollHeight;
    }
    if (document.getElementById('lecture-visual-board')) {
      const tl = getLectureTimeline();
      updateBoardTokenDOM(tl.syncPct ?? tl.segPct);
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
  const fab = document.getElementById('assistant-fab');
  if (fab) fab.style.display = state.idOptions?.beta ? 'none' : '';
  if (state.idOptions?.beta) { panel.hidden = true; return; }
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
        <input name="contact" required maxlength="120" minlength="3" placeholder="Контакт для ответа, например VK">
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
        if (inp && window._egeSttRec === rec && state.qaListening) inp.value = transcript.trim();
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

  const printParentBtn = target.closest('[data-print-parent-report]');
  if (printParentBtn) {
    const cid = printParentBtn.getAttribute('data-print-parent-report');
    const child = (state.children || []).find((x) => String(x.id) === String(cid));
    if (child) openParentPrintReport(child);
    return;
  }

  // Bookmarks toggle / filter / delete
  const bmToggle = target.closest('[data-bookmark-toggle]');
  if (bmToggle) {
    const kind = bmToggle.getAttribute('data-bm-kind') || 'task';
    const refId = bmToggle.getAttribute('data-bm-ref') || '';
    const topicId = bmToggle.getAttribute('data-bm-topic') || null;
    const title = bmToggle.getAttribute('data-bm-title') || '';
    const key = `${kind}:${refId}`;
    try {
      if (state.bookmarkKeys.includes(key)) {
        let bm = (state.bookmarks || []).find((x) => x.kind === kind && String(x.ref_id) === String(refId));
        if (!bm) {
          await loadBookmarksSilent();
          bm = (state.bookmarks || []).find((x) => x.kind === kind && String(x.ref_id) === String(refId));
        }
        if (bm) {
          const del = await api(`/api/bookmarks/${bm.id}`, { method: 'DELETE' });
          state.bookmarkKeys = del.ref_keys || state.bookmarkKeys.filter((k) => k !== key);
          state.bookmarks = (state.bookmarks || []).filter((x) => x.id !== bm.id);
          toast('Убрано из конспекта', 'info');
        }
      } else {
        const res = await api('/api/bookmarks', {
          method: 'POST',
          body: { kind, ref_id: refId, topic_id: topicId, title, note: '' },
        });
        state.bookmarkKeys = res.ref_keys || [...state.bookmarkKeys, key];
        if (res.item) state.bookmarks = [res.item, ...(state.bookmarks || [])];
        toast('Сохранено в конспект 🔖', 'success');
      }
      render();
    } catch (err) {
      toast(err.message || 'Не удалось обновить конспект', 'error');
    }
    return;
  }
  const bmFilter = target.closest('[data-bm-filter]');
  if (bmFilter) {
    state.bookmarkFilter = bmFilter.getAttribute('data-bm-filter') || 'all';
    await loadCurrentTabData();
    return;
  }
  const bmDel = target.closest('[data-bookmark-delete]');
  if (bmDel) {
    const id = Number(bmDel.getAttribute('data-bookmark-delete'));
    try {
      const res = await api(`/api/bookmarks/${id}`, { method: 'DELETE' });
      state.bookmarks = (state.bookmarks || []).filter((x) => Number(x.id) !== id);
      state.bookmarkKeys = res.ref_keys || state.bookmarkKeys;
      toast('Удалено из конспекта', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось удалить закладку', 'error');
    }
    return;
  }

  // Weekly challenge claim
  const claimBtn = target.closest('[data-claim-challenge]');
  if (claimBtn) {
    const code = claimBtn.getAttribute('data-claim-challenge');
    try {
      const res = await api('/api/challenges/claim', { method: 'POST', body: { code } });
      if (state.dashboard) {
        state.dashboard.weekly_challenges = res.weekly_challenges;
        if (state.dashboard.stats) state.dashboard.stats.bonus_points = res.bonus_points;
      }
      if (state.bonuses) {
        state.bonuses.weekly_challenges = res.weekly_challenges;
        state.bonuses.bonus_points = res.bonus_points;
      }
      if (state.user) state.user.bonus_points = res.bonus_points;
      fireConfetti();
      toast(`Награда получена: +${res.bonus_awarded} бонусов 🎉`, 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось забрать награду', 'error');
    }
    return;
  }

  // Tutor chat message TTS
  const speakTutorBtn = target.closest('[data-speak-tutor]');
  if (speakTutorBtn) {
    const idx = Number(speakTutorBtn.getAttribute('data-speak-tutor'));
    if (state.tutorSpeakingIdx === idx) {
      _stopQaAudio();
      state.tutorSpeakingIdx = null;
      render();
      return;
    }
    const msg = (state.tutorHistory || [])[idx];
    const txt = String(msg?.content || msg?.text || msg?.reply || '').trim();
    if (!txt) return;
    _stopQaAudio();
    state.tutorSpeakingIdx = idx;
    render();
    const mascotKind = isInf(state.tutorSubject) ? 'bayt' : 'pifagor';
    try {
      const url = await fetchSegmentAudioUrl(txt.slice(0, 1200), mascotKind);
      if (url && state.tutorSpeakingIdx === idx) {
        const audio = new Audio(url);
        qaAudio = audio;
        audio.onended = () => {
          qaAudio = null;
          state.tutorSpeakingIdx = null;
          render();
        };
        audio.onerror = () => {
          qaAudio = null;
          state.tutorSpeakingIdx = null;
          render();
        };
        await audio.play();
      } else {
        state.tutorSpeakingIdx = null;
        render();
      }
    } catch {
      state.tutorSpeakingIdx = null;
      render();
      toast('Не удалось озвучить ответ сейчас', 'warning');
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
        `Точность учебных ответов: Математика ${observedPercent(child.stats?.training_accuracy?.math)} · Информатика ${observedPercent(child.stats?.training_accuracy?.inf)}. Не экзаменационный балл.`,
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
    if (typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(() => document.getElementById('today-interactive-slot')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }));
    }
    return;
  }
  const diagExBtn = target.closest('[data-diag-exam]');
  if (diagExBtn) {
    const ex = diagExBtn.getAttribute('data-diag-exam');
    state.diagTarget = clampTargetScore(ex, ex === 'oge' ? 4 : 80);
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

  // Personal route controls
  if (target.closest('[data-route-edit-toggle]')) {
    state.routeEditOpen = !state.routeEditOpen;
    state.routeSwapStepId = null;
    render();
    return;
  }
  const routeToggle = target.closest('[data-route-toggle]');
  if (routeToggle) {
    const enable = routeToggle.getAttribute('data-route-toggle') === 'on';
    try {
      const res = await api('/api/route/preferences', { method: 'PATCH', body: { enabled: enable } });
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      if (res.user) state.user = res.user;
      toast(enable ? 'Рекомендации маршрута включены' : 'Рекомендации маршрута отключены', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось обновить настройки маршрута', 'error');
    }
    return;
  }
  const routeSubjBtn = target.closest('[data-route-subj-toggle]');
  if (routeSubjBtn) {
    const subj = routeSubjBtn.getAttribute('data-route-subj-toggle');
    const cur = new Set(state.dashboard?.personal_route?.subjects || state.user?.subjects || ['math', 'inf']);
    if (cur.has(subj)) {
      if (cur.size <= 1) {
        toast('Оставь хотя бы один предмет в плане.', 'info');
        return;
      }
      cur.delete(subj);
    } else {
      cur.add(subj);
    }
    try {
      const res = await api('/api/route/preferences', { method: 'PATCH', body: { subjects: Array.from(cur) } });
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      if (res.user) state.user = res.user;
      toast('Предметы маршрута обновлены!', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось обновить предметы', 'error');
    }
    return;
  }
  const routeInt = target.closest('[data-route-intensity]');
  if (routeInt) {
    const intensity = routeInt.getAttribute('data-route-intensity');
    try {
      const res = await api('/api/route/preferences', { method: 'PATCH', body: { intensity } });
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      if (res.user) state.user = res.user;
      toast(`Интенсивность изменена: ${res.personal_route?.intensity_label || intensity}`, 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось изменить интенсивность', 'error');
    }
    return;
  }
  const routeSkip = target.closest('[data-route-skip]');
  if (routeSkip) {
    const topicId = routeSkip.getAttribute('data-route-skip');
    try {
      const res = await api('/api/route/skip', { method: 'POST', body: { topic_id: topicId, skip: true } });
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      toast('Тема пропущена и убрана из маршрута', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось пропустить тему', 'error');
    }
    return;
  }
  const routeUnskip = target.closest('[data-route-unskip]');
  if (routeUnskip) {
    const topicId = routeUnskip.getAttribute('data-route-unskip');
    try {
      const res = await api('/api/route/skip', { method: 'POST', body: { topic_id: topicId, skip: false } });
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      toast('Тема возвращена в маршрут', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось вернуть тему', 'error');
    }
    return;
  }
  if (target.closest('[data-route-reset-skipped]')) {
    try {
      const res = await api('/api/route/preferences', { method: 'PATCH', body: { reset_skipped: true } });
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      toast('Все пропущенные темы возвращены', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось вернуть темы', 'error');
    }
    return;
  }
  const routeSwapOpen = target.closest('[data-route-swap-open]');
  if (routeSwapOpen) {
    const sid = routeSwapOpen.getAttribute('data-route-swap-open');
    state.routeSwapStepId = state.routeSwapStepId === sid ? null : sid;
    render();
    return;
  }
  if (target.closest('[data-route-swap-cancel]')) {
    state.routeSwapStepId = null;
    render();
    return;
  }
  const routeMove = target.closest('[data-route-move]');
  if (routeMove) {
    const dir = routeMove.getAttribute('data-route-move');
    const idx = Number(routeMove.getAttribute('data-route-idx'));
    const seq = (state.dashboard?.personal_route?.sequence || []).map((x) => x.topic_id);
    const swapWith = dir === 'up' ? idx - 1 : idx + 1;
    if (swapWith >= 0 && swapWith < seq.length) {
      [seq[idx], seq[swapWith]] = [seq[swapWith], seq[idx]];
      try {
        const res = await api('/api/route/reorder', { method: 'POST', body: { topic_ids: seq } });
        if (state.dashboard) state.dashboard.personal_route = res.personal_route;
        render();
      } catch (err) {
        toast(err.message || 'Не удалось изменить порядок тем', 'error');
      }
    }
    return;
  }
  const routeRun = target.closest('[data-route-run-step]');
  if (routeRun) {
    const act = routeRun.getAttribute('data-route-action');
    const tid = routeRun.getAttribute('data-route-topic');
    if (act === 'lecture' && tid) {
      await openTopicLecture(tid);
    } else if (act === 'test' && tid) {
      await startTopicTest(tid);
    } else if (act === 'bank' && tid) {
      const tpObj = (state.dashboard?.topics_progress || []).find((x) => x.topic_id === tid)
        || (state.topics || []).find((x) => x.id === tid);
      const pr = state.dashboard?.personal_route || {};
      const stepObj = (pr.today_steps || []).find((x) => x.topic_id === tid && x.action === 'bank');
      const mCount = stepObj?.title?.match(/Решить\s+(\d+)/);
      const attrCount = Number(routeRun.getAttribute('data-route-count'));
      const targetCount = attrCount > 0 ? attrCount : (mCount ? Number(mCount[1]) : 5);
      state.bankSeries = {
        topicId: tid,
        topicTitle: tpObj?.title || stepObj?.title || tid,
        targetCount,
        solvedIds: [],
        showAll: false
      };
      saveBankSeries();
      state.bankFilters.topic_id = tid;
      state.bankFilters.exam_type = tpObj?.exam_type || '';
      state.bankFilters.subject = tpObj?.subject || '';
      state.bankFilters.difficulty = '';
      state.tab = 'bank';
      render();
      await loadCurrentTabData();
    } else if (act === 'sprint') {
      state.sprintLoading = true;
      state.sprintResult = null;
      state.sprintAnswers = {};
      render();
      try {
        state.activeSprint = await api('/api/sprint/start', { method: 'POST', body: {} });
      } catch (err) {
        toast(err.message || 'Не удалось собрать спринт', 'error');
      } finally {
        state.sprintLoading = false;
        render();
        if (typeof requestAnimationFrame === 'function') {
          requestAnimationFrame(() => document.getElementById('today-interactive-slot')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }));
        }
      }
    }
    return;
  }

  // AI Transition Guard Modal controls
  const reqNext = target.closest('[data-request-next-topic]');
  if (reqNext) {
    await openTransitionGuard(reqNext.getAttribute('data-request-next-topic'));
    return;
  }
  if (target.closest('[data-transition-close]') || (target.id === 'transition-modal-backdrop')) {
    state.transitionModal = null;
    render();
    return;
  }
  if (target.closest('[data-transition-close-home]')) {
    state.transitionModal = null;
    state.activeTopic = null;
    state.activeTest = null;
    state.testResult = null;
    state.tab = 'today';
    render();
    await loadCurrentTabData();
    return;
  }
  const tmReinforce = target.closest('[data-transition-reinforce]');
  if (tmReinforce) {
    const tid = tmReinforce.getAttribute('data-transition-reinforce');
    const rec = tmReinforce.getAttribute('data-transition-rec');
    state.transitionModal = null;
    if (rec === 'test' && tid) {
      await startTopicTest(tid);
    } else {
      state.activeTopic = null;
      state.activeTest = null;
      state.testResult = null;
      state.tab = 'today';
      render();
      await loadCurrentTabData();
    }
    return;
  }
  const tmConfirm = target.closest('[data-transition-confirm]');
  if (tmConfirm) {
    const nextTid = tmConfirm.getAttribute('data-transition-confirm');
    state.transitionModal = null;
    state.activeTest = null;
    state.testResult = null;
    await openTopicLecture(nextTid);
    return;
  }

  // Onboarding wizard controls
  if (target.closest('[data-open-onboarding]')) {
    openOnboardingWizard(false);
    return;
  }
  if (target.closest('[data-ob-close]') || target.id === 'onboarding-modal-backdrop') {
    state.onboardingOpen = false;
    state.onboardingDismissed = true;
    render();
    if (state.user) {
      api('/api/route/preferences', { method: 'PATCH', body: { onboarding_done: true } }).then((res) => {
        if (res?.user) state.user = res.user;
        if (state.dashboard && res?.personal_route) state.dashboard.personal_route = res.personal_route;
      }).catch(() => {});
    }
    return;
  }
  const obExam = target.closest('[data-ob-exam]');
  if (obExam) {
    const et = obExam.getAttribute('data-ob-exam');
    state.obExamType = et;
    state.obTarget = et === 'oge' ? 5 : 80;
    render();
    return;
  }
  const obSubj = target.closest('[data-ob-subj]');
  if (obSubj) {
    const s = obSubj.getAttribute('data-ob-subj');
    const cur = new Set(state.obSubjects || []);
    if (cur.has(s) && cur.size > 1) cur.delete(s);
    else cur.add(s);
    state.obSubjects = [...cur];
    render();
    return;
  }
  const obTargetBtn = target.closest('[data-ob-target]');
  if (obTargetBtn) {
    state.obTarget = Number(obTargetBtn.getAttribute('data-ob-target'));
    render();
    return;
  }
  const obIntBtn = target.closest('[data-ob-intensity]');
  if (obIntBtn) {
    state.obIntensity = obIntBtn.getAttribute('data-ob-intensity');
    render();
    return;
  }
  const obStepBtn = target.closest('[data-ob-step]');
  if (obStepBtn) {
    state.onboardingStep = Number(obStepBtn.getAttribute('data-ob-step')) || 1;
    render();
    return;
  }
  if (target.closest('[data-ob-to-diag]')) {
    const tInp = document.getElementById('ob-target-input');
    const dInp = document.getElementById('ob-date-input');
    if (tInp) state.obTarget = Math.min(100, Math.max(2, Number(tInp.value || state.obTarget || 80)));
    if (dInp) state.obExamDate = String(dInp.value || '').trim();
    state.obLoading = true;
    render();
    try {
      const diagData = await api(`/api/diagnostic/start?exam_type=${encodeURIComponent(state.obExamType)}`);
      state.obDiagTasks = diagData.tasks || [];
      state.obDiagAnswers = {};
      state.onboardingStep = 3;
    } catch (err) {
      toast(err.message || 'Не удалось загрузить диагностику', 'error');
    } finally {
      state.obLoading = false;
      render();
    }
    return;
  }
  if (target.closest('[data-ob-skip-diag]')) {
    state.obLoading = true;
    render();
    try {
      const res = await api('/api/route/preferences', {
        method: 'PATCH',
        body: {
          onboarding_done: true,
          exam_type: state.obExamType,
          subjects: state.obSubjects,
          target_score: Number(state.obTarget || 80),
          exam_date: state.obExamDate || null,
          intensity: state.obIntensity,
          enabled: true,
        },
      });
      if (res.user) state.user = res.user;
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      state.onboardingOpen = false;
      state.onboardingDismissed = true;
      toast('Маршрут настроен! Можно начинать 🚀', 'success');
      state.dashboard = await api('/api/dashboard');
    } catch (err) {
      toast(err.message || 'Не удалось сохранить настройки', 'error');
    } finally {
      state.obLoading = false;
      render();
    }
    return;
  }

  // Mistakes journal filters
  const mStatus = target.closest('[data-mistake-status]');
  if (mStatus) {
    state.mistakesFilters.status = mStatus.getAttribute('data-mistake-status') || 'all';
    await loadCurrentTabData();
    return;
  }
  const mSubj = target.closest('[data-mistake-subj]');
  if (mSubj) {
    state.mistakesFilters.subject = mSubj.getAttribute('data-mistake-subj') || '';
    await loadCurrentTabData();
    return;
  }

  // Copy helper
  const cp = target.closest('[data-copy]');
  if (cp) {
    copyText(cp.getAttribute('data-copy'));
    return;
  }

  const fb = target.closest('[data-beta-feedback]');
  if (fb) { openContextFeedback(fb); return; }
  const contentButton=target.closest('[data-content-action]');
  if(contentButton){
    contentButton.disabled=true;
    try { await contentAction(contentButton,state,api); render(); }
    catch(err){toast(err.message,'error');}
    finally {contentButton.disabled=false;}
    return;
  }
  if(target.closest('[data-privacy-status]')) {
    try {const r=await api('/api/privacy/erasure'); const el=document.getElementById('privacy-erasure-status'); if(el)el.textContent=r.request_id?`Запрос ${r.request_id}: ${r.state}`:'Запрос не подан.';}
    catch(err){toast(err.message,'error');}return;
  }
  const betaAction=target.closest('[data-beta-action]');
  if(betaAction){
    const id=betaAction.dataset.id, action=betaAction.dataset.betaAction;
    try {
      if(action==='operations') {state.betaOperations=await api('/api/beta/operations/check',{method:'POST'});render();return;}
      if(action==='erasure') {
        if(prompt('Личность заявителя проверена отдельно? Для необратимого удаления его аккаунта и данных введите DELETE:')!=='DELETE')return;
        await api(`/api/beta/erasure-requests/${id}/execute`,{method:'POST',body:{identity_verified:true,confirmation:'DELETE'}});
      }
      if(action==='recovery') {
        const reason=prompt('\u041f\u043e\u0434\u0442\u0432\u0435\u0440\u0434\u0438\u0442\u0435 \u043b\u0438\u0447\u043d\u043e\u0441\u0442\u044c \u0437\u0430\u044f\u0432\u0438\u0442\u0435\u043b\u044f. \u0423\u043a\u0430\u0436\u0438\u0442\u0435 \u043e\u0441\u043d\u043e\u0432\u0430\u043d\u0438\u0435 \u0431\u0435\u0437 \u043b\u0438\u0448\u043d\u0438\u0445 \u043f\u0435\u0440\u0441\u043e\u043d\u0430\u043b\u044c\u043d\u044b\u0445 \u0434\u0430\u043d\u043d\u044b\u0445:');
        if(!reason || reason.trim().length<3)return;
        state.betaRecoveryCode=await api(`/api/beta/accounts/${id}/password-reset`,{method:'POST',body:{identity_verified:true,reason:reason.trim()}});
      }
      if(action==='access') { if(!confirm('Изменить доступ участника? Все его текущие сессии будут отозваны.'))return; await api(`/api/beta/accounts/${id}`,{method:'PATCH',body:{active:betaAction.dataset.active==='true'}}); }
      if(action==='sessions') { await api(`/api/beta/accounts/${id}/revoke-sessions`,{method:'POST'}); }
      if(action==='reset') { if(!confirm('Сбросить учебный прогресс только этого ученика? Отменить нельзя.'))return; await api(`/api/beta/accounts/${id}/reset-progress`,{method:'POST',body:{confirm:true}}); }
      if(action==='invite-revoke') await api(`/api/beta/invitations/${id}`,{method:'DELETE'});
      if(action==='readiness'){ state.betaReadiness=await api('/api/beta/readiness'); render(); return; }
      await loadCurrentTabData(); toast('Изменение сохранено','success');
    } catch(err){toast(err.message,'error');} return;
  }
  const familyAction=target.closest('[data-family-decision],[data-family-revoke],[data-family-rotate]');
  if(familyAction){
    try {
      if(familyAction.hasAttribute('data-family-decision')) {
        const approve=familyAction.dataset.familyDecision==='approve';
        if(approve && !confirm('Разрешить указанному родителю видеть прогресс и получать уведомления? Переписка останется приватной.'))return;
        await api(`/api/beta/family/${familyAction.dataset.id}/decision`,{method:'POST',body:{approve,share_statistics:approve}});
      } else if(familyAction.hasAttribute('data-family-revoke')) {
        if(!confirm('Отозвать связь и доступ к отчётам?'))return;
        await api(`/api/parent/children/${familyAction.dataset.familyRevoke}`,{method:'DELETE'});
      } else await api('/api/beta/family/rotate-code',{method:'POST'});
      await loadCurrentTabData(); await loadNotifications();
    } catch(err){toast(err.message,'error');} return;
  }
  // Auth mode toggle & password reset toggle
  const authMode = target.closest('[data-auth-mode]');
  if (authMode) {
    state.authMode = authMode.getAttribute('data-auth-mode');
    state.authResetOpen = false;
    render();
    return;
  }
  if (target.closest('[data-auth-reset-toggle]')) {
    state.authResetOpen = !state.authResetOpen;
    render();
    return;
  }

  if (target.closest('[data-beta-retry]')) { location.reload(); return; }
  if (target.closest('[data-guest-player]')) { openGuestPlayer(); return; }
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
    if (state.idOptions?.beta) { location.reload(); return; }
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
    const nextTab = tabBtn.getAttribute('data-tab');
    if (state.idOptions?.beta && !getNavItems().some(n => n.id === nextTab)) return;
    state.tab = nextTab;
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

  if (target.closest('[data-exam-resume]')) {
    await resumeMockExam(target.closest('[data-exam-resume]').dataset.examResume); return;
  }
  if (target.closest('[data-exam-reload]') && state.activeExam) {
    if (confirm('Заменить ответы в этой вкладке сохранённой серверной версией?'))
      await resumeMockExam(state.activeExam.exam_id, false);
    return;
  }
  if (target.closest('[data-exam-save]')) { await persistExamDraft(); return; }
  if (target.closest('[data-exam-abandon]')) {
    const id = target.closest('[data-exam-abandon]').dataset.examAbandon;
    if (!confirm('Завершить этот пробник без оценки? Ответы будут удалены.')) return;
    try { await api(`/api/exams/${id}/abandon`, {method:'POST', body:{}}); await loadCurrentTabData(); }
    catch (error) { toast(error.message, 'error'); }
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
    const saved = await persistExamDraft();
    if (!saved) { toast('Ответы ещё не сохранены. Повторите сохранение после восстановления связи.', 'warning'); return; }
    stopExamTimer(); clearTimeout(examSaveTimer);
    state.activeExam = null; state.examAnswers = {}; state.examResult = null;
    state.examSubmitting = false;
    await loadCurrentTabData();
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
  const preview = target.closest('[data-preview-draft]');
  if (preview) {
    const token = state.token;
    preview.disabled = true;
    try {
      const topic = await api('/api/admin/lectures/preview/' + encodeURIComponent(preview.dataset.previewDraft));
      if (token && token === state.token && state.user?.is_owner && state.tab === 'lectures' &&
          !state.activeTopic && !state.activeTest && preview.isConnected) openLocalSlides([topic]);
    } catch (error) {
      toast(error.message, 'error');
    } finally { preview.disabled = false; }
    return;
  }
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
  if (target.closest('[data-quick-toggle]') && state.activeTopic?.quick) {
    state.quickOpen = !state.quickOpen;
    if (state.quickOpen) {
      if (state.lectureLoadingAudio) stopSpeech();
      else pauseLecture();
    }
    render();
    document.querySelector('#quick-lesson')?.scrollIntoView({block:'nearest'});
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
    if (state.qaOpen) {
      document.querySelector('#lecture-stage [data-close-qa]')?.click();
    } else if (state.lecturePlaying) {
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
  if (target.closest('[data-lec-transcript]')) {
    state.lectureTranscriptOpen = !state.lectureTranscriptOpen;
    render();
    updateBoardStepDOM(state.lectureBoardStep);
    return;
  }
  const resumeSegBtn = target.closest('[data-resume-saved-seg]');
  if (resumeSegBtn && state.activeTopic) {
    const rIdx = Number(resumeSegBtn.getAttribute('data-resume-saved-seg')) || 0;
    state.lectureResumeIdx = null;
    await playSegment(rIdx, 0);
    return;
  }
  if (target.closest('[data-dismiss-resume]')) {
    state.lectureResumeIdx = null;
    if (state.activeTopic) _saveLecturePos(state.activeTopic.id, 0, getSegments(state.activeTopic).length);
    render();
    return;
  }
  const seekSegBtn = target.closest('[data-seek-seg-pct]');
  if (seekSegBtn && state.activeTopic) {
    const pct = Math.max(0, Math.min(99.5, Number(seekSegBtn.getAttribute('data-seek-seg-pct')) || 0));
    if (currentAudio && Number.isFinite(currentAudio.duration) && currentAudio.duration > 0.5) {
      currentAudio.currentTime = Math.min(currentAudio.duration - 0.1, (pct / 100) * currentAudio.duration);
      state.lecturePausedAt = currentAudio.currentTime;
    } else {
      const tl = getLectureTimeline();
      state.lecturePausedAt = (pct / 100) * tl.segDur;
    }
    updateLectureProgressDOM();
    return;
  }
  if (target.closest('[data-board-to-sandbox]') && state.activeTopic) {
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const raw = String(seg?.formula_or_code || seg?.code || '').trim();
    const codeLines = raw.split('\n').filter((ln) => {
      const tr = ln.trim();
      return tr && !/^[а-яёА-ЯЁ]/.test(tr);
    });
    if (codeLines.length) {
      state.pyCode = codeLines.join('\n');
      const ed = document.getElementById('py-editor');
      if (ed) ed.value = state.pyCode;
      document.getElementById('py-editor')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      const runBtn = document.querySelector('[data-run-python]');
      if (runBtn) runBtn.click();
      toast('Код с доски скопирован в песочницу и запущен!', 'success');
    } else {
      toast('На этом блоке нет запускаемого Python-кода.', 'info');
    }
    return;
  }
  const insertSymBtn = target.closest('[data-insert-sym]');
  if (insertSymBtn) {
    const sym = insertSymBtn.getAttribute('data-insert-sym') || '';
    const pad = insertSymBtn.closest('[data-ans-pad]');
    const prev = pad?.previousElementSibling;
    const inp = prev?.matches?.('input[type="text"]') ? prev : prev?.querySelector?.('input[type="text"]');
    if (inp) {
      const st = typeof inp.selectionStart === 'number' ? inp.selectionStart : inp.value.length;
      const en = typeof inp.selectionEnd === 'number' ? inp.selectionEnd : inp.value.length;
      inp.value = inp.value.slice(0, st) + sym + inp.value.slice(en);
      try { inp.setSelectionRange(st + sym.length, st + sym.length); } catch { /* ignore */ }
      inp.focus();
      inp.dispatchEvent(new Event('input', { bubbles: true }));
    }
    return;
  }
  const bankStatusBtn = target.closest('[data-bank-status]');
  if (bankStatusBtn) {
    state.bankFilters.status = bankStatusBtn.getAttribute('data-bank-status') || 'all';
    render();
    return;
  }
  const vbTokEl = target.closest('[data-vb-tok]');
  if (vbTokEl) {
    e.stopPropagation();
    const parts = String(vbTokEl.getAttribute('data-vb-tok') || '0:0').split(':');
    const lineIdx = Number(parts[0]) || 0;
    const tokPct = Number(vbTokEl.getAttribute('data-tok-pct') || 0);
    if (tokPct > 100) return;
    state.lectureBoardStep = lineIdx;
    updateBoardStepDOM(lineIdx);
    updateBoardTokenDOM(tokPct);
    if (currentAudio && Number.isFinite(currentAudio.duration) && currentAudio.duration > 0.5) {
      currentAudio.currentTime = Math.min(currentAudio.duration - 0.1, Math.max(0, (tokPct / 100) * currentAudio.duration));
      updateLectureProgressDOM();
    } else if (state.activeTopic) {
      const tl = getLectureTimeline();
      state.lecturePausedAt = Math.max(0, (tokPct / 100) * tl.segDur);
    }
    return;
  }
  const vbStepBtn = target.closest('[data-vb-step]');
  const vbLineBtn = target.closest('[data-vb-line]');
  if (vbStepBtn || vbLineBtn) {
    const step = Number((vbStepBtn || vbLineBtn).getAttribute(vbStepBtn ? 'data-vb-step' : 'data-vb-line')) || 0;
    const board = document.getElementById('lecture-visual-board');
    let cues = [];
    try { cues = board?.dataset?.cues ? JSON.parse(board.dataset.cues) : []; } catch { cues = []; }
    const pct = Number(cues[step] ?? 0);
    if (pct > 100) return;
    state.lectureBoardStep = _boardStepAt(cues, pct);
    updateBoardStepDOM(state.lectureBoardStep);
    if (currentAudio && Number.isFinite(currentAudio.duration) && currentAudio.duration > 0.5) {
      currentAudio.currentTime = Math.min(currentAudio.duration - 0.1, Math.max(0, (pct / 100) * currentAudio.duration));
      updateLectureProgressDOM();
    } else if (state.activeTopic) {
      const tl = getLectureTimeline();
      state.lecturePausedAt = Math.max(0, (pct / 100) * tl.segDur);
    }
    updateBoardTokenDOM(pct);
    return;
  }
  if (target.closest('[data-seg-hint-toggle]') && state.activeTopic) {
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    if (seg) {
      state.segHintOpen[seg.id] = !state.segHintOpen[seg.id];
      render();
    }
    return;
  }
  const segSig = target.closest('[data-seg-signal], [data-qa-steps]');
  if (segSig && state.activeTopic) {
    const sig = segSig.getAttribute('data-seg-signal') || 'steps';
    if (state.lectureLoadingAudio) stopSpeech(); else pauseLecture();
    ++qaRequestId;
    state.qaLoading = false;
    _stopQaAudio();
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const altSimpler = seg?.alt?.simpler || seg?.alt_simpler || 'Разбей задачу на маленькие шаги и проверь знак на каждом.';
    const altExample = seg?.alt?.example || seg?.alt_example || 'Подставь простой числовой пример и проследи каждое действие.';
    api('/api/events', {
      method: 'POST',
      body: { event: 'lecture_unclear', path: `/app/lectures/${state.activeTopic.id}`, meta: { reason: sig, topic_id: state.activeTopic.id, seg_id: seg?.id || '' } }
    }).catch(() => {});
    if (sig === 'why_formula') {
      state.qaOpen = true;
      state.qaAnswer = `Откуда формула: ${seg?.why_formula || altSimpler}`;
      state.qaMessageId = null;
      state.mascotState = 'thinking';
      updateLectureQuestion();
    } else if (sig === 'steps' || sig === 'where_number') {
      const stepsTxt = Array.isArray(seg?.intermediate_steps) && seg.intermediate_steps.length
        ? seg.intermediate_steps.map((s, idx) => `${idx + 1}. ${s}`).join('\n')
        : (seg?.concrete_example || altExample);
      state.qaOpen = true;
      state.qaAnswer = checkBeforeAttempt(seg) ? (seg.check.step_hint || seg.check.hint || altSimpler) : `Промежуточные шаги:\n${stepsTxt}`;
      state.qaMessageId = null;
      state.mascotState = 'thinking';
      updateLectureQuestion();
    } else if (sig === 'example' || sig === 'show_visual') {
      state.qaOpen = true;
      state.qaAnswer = `Конкретный пример: ${seg?.concrete_example || altExample}`;
      state.qaMessageId = null;
      state.mascotState = 'happy';
      updateLectureQuestion();
    } else if (sig === 'simpler') {
      state.qaOpen = true;
      state.qaAnswer = seg?.plain_explanation || altSimpler;
      state.qaMessageId = null;
      state.mascotState = 'happy';
      updateLectureQuestion();
    }
    return;
  }
  if (target.closest('[data-seg-replay-step]') && state.activeTopic) {
    seekLectureToSegTime(state.activeSegmentIdx, 0, true);
    toast('Возвращаемся к началу объяснения этого шага', 'info');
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

  // Keep the board, audio element and fullscreen root mounted.
  if (target.closest('[data-open-qa]')) {
    if (state.lectureLoadingAudio) stopSpeech();
    pauseLecture();
    state.qaOpen = true;
    state.mascotState = 'thinking';
    updateLectureQuestion(true);
    return;
  }
  if (target.closest('[data-close-qa]')) {
    resetLectureQuestion();
    window.speechSynthesis?.cancel();
    state.mascotState = 'idle';
    updateLectureQuestion();
    document.querySelector('#lecture-stage [data-open-qa]')?.focus({preventScroll:true});
    await resumeLecture();
    return;
  }
  const qaAlt = target.closest('[data-qa-alt]');
  if (qaAlt) {
    ++qaRequestId;
    state.qaLoading = false;
    const mode = qaAlt.getAttribute('data-qa-alt');
    const txt = document.getElementById(mode === 'simpler' ? 'qa-alt-simpler-text' : 'qa-alt-example-text')?.value || '';
    state.qaAnswer = txt;
    state.qaMessageId = null;
    state.mascotState = 'happy';
    updateLectureQuestion();
    if (!state.lectureMuted && txt) speakQaText(txt);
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
    ++qaRequestId;
    state.qaLoading = false;
    _stopQaAudio();
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const f = (seg.faq || seg.faqs || [])[fi];
    state.qaAnswer = f?.a || f?.answer || '';
    state.qaMessageId = null;
    state.mascotState = 'happy';
    updateLectureQuestion();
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
    const att = (state.segCheckAttempts[seg.id] || 0) + 1;
    state.segCheckAttempts[seg.id] = att;
    const msg = ok
      ? `✅ Верно! ${chk.explanation || chk.hint || ''}`
      : att === 1
        ? `Пока неверно. 💡 Шаг: ${chk.step_hint || chk.hint || chk.explanation || 'Проверь знак и промежуточное вычисление на доске.'}`
        : `Пока неверно. Разбор: ${chk.explanation || chk.hint || chk.step_hint || 'Сверь каждое действие с формулой на доске выше.'}`;
    state.segCheckResult = { ok, msg };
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
      toast(res.message || `Лекция завершена! +${res.bonus_awarded ?? 5} бонусных баллов 🎉`, 'success');
      state.mascotState = 'happy';
      if (state.dashboard?.stats && res.bonus_awarded) {
        state.dashboard.stats.bonus_points = (Number(state.dashboard.stats.bonus_points) || 0) + Number(res.bonus_awarded);
      }
      const tp = (state.dashboard?.topics_progress || []).find((x) => x.topic_id === tid);
      if (tp) tp.lecture_completed = true;
      render();
      const solvedCnt = Number(tp?.solved_tasks ?? tp?.solved_count ?? 0);
      if (tp && solvedCnt >= 1 && !state.transitionPromptedTopics[tid]) {
        state.transitionPromptedTopics[tid] = true;
        openTransitionGuard(tid);
      }
    } catch (err) {
      toast(err.message || 'Не удалось отметить завершение лекции', 'error');
    }
    return;
  }

  // Start / exit control test or practice-only quiz (without mandatory attestation)
  const startPracticeTest = target.closest('[data-start-practice-test]');
  if (startPracticeTest) {
    await startTopicTest(startPracticeTest.getAttribute('data-start-practice-test'), true);
    return;
  }
  const startTest = target.closest('[data-start-test]');
  if (startTest) {
    await startTopicTest(startTest.getAttribute('data-start-test'), false);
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

  // Task bank filter, series toggle, report issue & hints
  const moreTasks = target.closest('[data-bank-more]');
  if (moreTasks) {
    const current = state.bankTasks;
    moreTasks.disabled = true;
    try {
      const extra = await fetchBankTasks(current.length);
      if (state.bankTasks !== current || state.tab !== 'bank') return;
      const seen = new Set(current.map(t => t.id));
      state.bankTasks = current.concat(extra.filter(t => !seen.has(t.id)));
      if (state.bankTasks.length === current.length) state.bankTotalCount = current.length;
      render();
    } catch (err) {
      moreTasks.disabled = false;
      toast(err.message, 'error');
    }
    return;
  }
  if (target.closest('[data-apply-bank-filter]')) {
    const newTopicId = document.getElementById('bank-filter-topic')?.value || '';
    state.bankFilters = {
      exam_type: document.getElementById('bank-filter-exam')?.value || '',
      subject: document.getElementById('bank-filter-subject')?.value || '',
      topic_id: newTopicId,
      difficulty: document.getElementById('bank-filter-diff')?.value || '',
      status: state.bankFilters.status || 'all'
    };
    if (state.bankSeries && state.bankSeries.topicId !== newTopicId) {
      state.bankSeries = null;
      saveBankSeries();
    }
    try {
      state.bankTasks = await fetchBankTasks();
      render();
    } catch (err) {
      toast(err.message, 'error');
    }
    return;
  }
  if (target.closest('[data-reset-bank-filters]')) {
    state.bankFilters = { exam_type: '', subject: '', topic_id: '', difficulty: '', status: 'all' };
    state.bankSeries = null;
    saveBankSeries();
    try {
      state.bankTasks = await fetchBankTasks();
      render();
    } catch (err) {
      toast(err.message, 'error');
    }
    return;
  }
  if (target.closest('[data-toggle-series-all]') && state.bankSeries) {
    state.bankSeries.showAll = !state.bankSeries.showAll;
    saveBankSeries();
    render();
    return;
  }
  const repTask = target.closest('[data-report-task]');
  if (repTask) {
    const tid = repTask.getAttribute('data-report-task');
    const verId = repTask.getAttribute('data-report-ver') || null;
    state.issueDraft = { taskId: tid, versionId: verId };
    render();
    return;
  }
  if (target.closest('[data-cancel-issue]')) {
    state.issueDraft = null;
    render();
    return;
  }
  const hintBtn = target.closest('[data-task-hint]');
  if (hintBtn) {
    if (hintBtn.disabled) return;
    hintBtn.disabled=true;
    const tid = hintBtn.getAttribute('data-task-hint');
    const step = Number(hintBtn.getAttribute('data-hint-step')) || 1;
    try {
      const res = await api(`/api/tasks/${encodeURIComponent(tid)}/hint`, { method: 'POST', body: { step } });
      if (!state.bankHints[tid]) state.bankHints[tid] = [];
      state.bankHints[tid][(res.step || step)-1] = res.hint || res.text || res.message;
      render();
    } catch (err) {
      hintBtn.disabled=false;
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
  if (target.closest('[data-part2-retry]')) {
    const p2Form = document.getElementById('part2-form');
    if (p2Form && typeof p2Form.requestSubmit === 'function') p2Form.requestSubmit();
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
      toast('Продление отключено. Следующего списания по этой подписке не будет.', 'info');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Автопродление не удалось отключить', 'error');
    }
    return;
  }
  if (target.closest('[data-revoke-order-pm]')) {
    const oid = target.closest('[data-revoke-order-pm]').getAttribute('data-revoke-order-pm');
    try {
      await api(`/api/orders/${encodeURIComponent(oid)}/revoke-payment-method`, { method: 'POST', body: {} });
      toast('Сохранённые реквизиты отозваны, автопродление отключено.', 'info');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Не удалось отозвать реквизиты', 'error');
    }
    return;
  }
  if (target.closest('[data-refund-order]')) {
    const oid = target.closest('[data-refund-order]').getAttribute('data-refund-order');
    try {
      const res = await api(`/api/orders/${encodeURIComponent(oid)}/refund-request`, {
        method: 'POST',
        body: { reason: 'Запрос возврата из личного кабинета' }
      });
      toast(res.message || 'Заявка на возврат зарегистрирована.', 'info');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Не удалось оформить запрос возврата', 'error');
    }
    return;
  }
  const unlinkBtn = target.closest('[data-unlink-child]');
  if (unlinkBtn) {
    const cid = unlinkBtn.getAttribute('data-unlink-child');
    try {
      await api(`/api/parent/children/${encodeURIComponent(cid)}`, { method: 'DELETE' });
      toast('Связь с профилем ученика отозвана на всех устройствах.', 'info');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Не удалось отвязать профиль', 'error');
    }
    return;
  }
  const adminGovBtn = target.closest('[data-admin-gov]');
  if (adminGovBtn) {
    const action = adminGovBtn.getAttribute('data-admin-gov');
    const tid = adminGovBtn.getAttribute('data-tid');
    try {
      if (action === 'review') {
        await api(`/api/admin/tasks/${encodeURIComponent(tid)}/review`, { method: 'POST', body: { subject_status: 'reviewed', editorial_status: 'reviewed', comment: 'Проверено в админ-панели' } });
        toast(`Задача #${tid}: предметная проверка пройдена`, 'success');
      } else if (action === 'rights') {
        const agreementRef = window.prompt('Укажите реальный номер договора/основания прав (agreement_ref). Пусто или INTERNAL-TEMPLATE-2026 не принимаются:', '');
        if (!agreementRef || !agreementRef.trim()) {
          toast('Подтверждение прав отменено: требуется действительный agreement_ref.', 'info');
          return;
        }
        await api(`/api/admin/tasks/${encodeURIComponent(tid)}/rights`, { method: 'POST', body: { rights_status: 'approved', basis_type: 'staff', holder: 'Команда «без Шпор»', agreement_ref: agreementRef.trim(), territory: 'RU', term_type: 'perpetual', allowed_channels: ['free_practice', 'assessment', 'exam', 'parent', 'audio'], commercial: true, commercial_publish_allowed: true, external_ai_allowed: false, reason: 'Подтверждено редактором с договором' } });
        toast(`Задача #${tid}: права подтверждены`, 'success');
      } else if (action === 'publish') {
        await api(`/api/admin/tasks/${encodeURIComponent(tid)}/publish`, { method: 'POST', body: { channel: 'free_practice', status: 'live', reason: 'Допущено к публикации' } });
        toast(`Задача #${tid}: опубликована`, 'success');
      } else if (action === 'withdraw') {
        await api(`/api/admin/tasks/${encodeURIComponent(tid)}/withdraw`, { method: 'POST', body: { reason: 'Отозвано администратором', revoke_rights: false } });
        toast(`Задача #${tid}: отозвана`, 'info');
      }
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Действие отклонено правилами допуска', 'error');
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

  if (target.closest('[data-ob-pick-topics]')) {
    state.onboardingOpen = false;
    state.onboardingDismissed = true;
    await api('/api/route/preferences', { method: 'PATCH', body: { onboarding_done: true, mode: 'free', enabled: false } }).catch(() => {});
    state.tab = 'lectures';
    await loadCurrentTabData();
    return;
  }
  if (target.closest('[data-lec-scroll-practice]')) {
    if (state.lectureLoadingAudio) stopSpeech();
    else pauseLecture();
    render();
    const el = document.querySelector('.lec-practice-box');
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return;
  }
  if (target.closest('[data-scroll-test-breakdown]')) {
    const el = document.getElementById('test-breakdown-section');
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return;
  }
  const routeModeBtn = target.closest('[data-route-mode]');
  if (routeModeBtn) {
    const mode = routeModeBtn.getAttribute('data-route-mode');
    try {
      const res = await api('/api/route/preferences', {
        method: 'PATCH',
        body: { mode, enabled: mode !== 'free' }
      });
      if (state.dashboard && res.personal_route) state.dashboard.personal_route = res.personal_route;
      if (res.user) state.user = res.user;
      toast(mode === 'free' ? 'Включён режим свободной подготовки' : mode === 'custom' ? 'Включён собственный маршрут' : 'Включён персональный рекомендуемый маршрут', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось сменить режим маршрута', 'error');
    }
    return;
  }
  if (target.closest('[data-custom-route-add]')) {
    const sel = document.getElementById('custom-route-add-select');
    const tid = sel ? String(sel.value || '').trim() : '';
    if (!tid) return;
    const cur = Array.isArray(state.dashboard?.personal_route?.custom_topics) ? [...state.dashboard.personal_route.custom_topics] : [];
    if (!cur.includes(tid)) cur.push(tid);
    try {
      const res = await api('/api/route/preferences', { method: 'PATCH', body: { mode: 'custom', enabled: true, custom_topics: cur } });
      if (state.dashboard && res.personal_route) state.dashboard.personal_route = res.personal_route;
      if (res.user) state.user = res.user;
      toast('Тема добавлена в собственный маршрут', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось добавить тему', 'error');
    }
    return;
  }
  if (target.closest('[data-custom-route-clear]')) {
    try {
      const res = await api('/api/route/preferences', { method: 'PATCH', body: { mode: 'custom', enabled: true, custom_topics: [] } });
      if (state.dashboard && res.personal_route) state.dashboard.personal_route = res.personal_route;
      if (res.user) state.user = res.user;
      toast('Собственный маршрут очищен. Общий каталог остаётся доступен.', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось очистить маршрут', 'error');
    }
    return;
  }
  const crRemBtn = target.closest('[data-custom-route-remove]');
  if (crRemBtn) {
    const tid = crRemBtn.getAttribute('data-custom-route-remove');
    const cur = (state.dashboard?.personal_route?.custom_topics || []).filter((id) => id !== tid);
    try {
      const res = await api('/api/route/preferences', { method: 'PATCH', body: { mode: 'custom', enabled: true, custom_topics: cur } });
      if (state.dashboard && res.personal_route) state.dashboard.personal_route = res.personal_route;
      if (res.user) state.user = res.user;
      toast('Тема убрана из маршрута', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось убрать тему', 'error');
    }
    return;
  }
  const crMoveBtn = target.closest('[data-custom-route-move]');
  if (crMoveBtn) {
    const dir = crMoveBtn.getAttribute('data-custom-route-move');
    const idx = Number(crMoveBtn.getAttribute('data-custom-idx'));
    const cur = [...(state.dashboard?.personal_route?.custom_topics || [])];
    const swapIdx = dir === 'up' ? idx - 1 : idx + 1;
    if (swapIdx >= 0 && swapIdx < cur.length) {
      [cur[idx], cur[swapIdx]] = [cur[swapIdx], cur[idx]];
      try {
        const res = await api('/api/route/preferences', { method: 'PATCH', body: { mode: 'custom', enabled: true, custom_topics: cur } });
        if (state.dashboard && res.personal_route) state.dashboard.personal_route = res.personal_route;
        if (res.user) state.user = res.user;
        render();
      } catch (err) {
        toast(err.message || 'Не удалось изменить порядок', 'error');
      }
    }
    return;
  }
  const routeWhyBtn = target.closest('[data-route-why-toggle]');
  if (routeWhyBtn) {
    const sid = routeWhyBtn.getAttribute('data-route-why-toggle');
    state.routeWhyOpen = Object.assign({}, state.routeWhyOpen || {});
    state.routeWhyOpen[sid] = !state.routeWhyOpen[sid];
    render();
    return;
  }
  const routeDeferBtn = target.closest('[data-route-defer]');
  if (routeDeferBtn) {
    const tid = routeDeferBtn.getAttribute('data-route-defer');
    try {
      const res = await api('/api/route/defer', { method: 'POST', body: { topic_id: tid, defer: true } });
      if (state.dashboard && res.personal_route) state.dashboard.personal_route = res.personal_route;
      toast('Тема отложена — она остаётся доступной в любое время', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось отложить тему', 'error');
    }
    return;
  }
  const npdPauseBtn = target.closest('[data-npd-pause]');
  if (npdPauseBtn) {
    const paused = npdPauseBtn.getAttribute('data-npd-pause') === 'on';
    try {
      const res = await api('/api/admin/finance/npd-pause', { method: 'POST', body: { paused } });
      state.adminNpdFinance = res.summary;
      toast(paused ? 'Новые оплаты приостановлены (существующий доступ сохранён)' : 'Приём новых оплат возобновлён', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Ошибка обновления режима оплат', 'error');
    }
    return;
  }
  const npdExtDel = target.closest('[data-npd-ext-del]');
  if (npdExtDel) {
    const iid = npdExtDel.getAttribute('data-npd-ext-del');
    try {
      const res = await api(`/api/admin/finance/external-income/${encodeURIComponent(iid)}`, { method: 'DELETE' });
      state.adminNpdFinance = res.summary;
      toast('Запись внешнего дохода удалена', 'info');
      render();
    } catch (err) {
      toast(err.message || 'Ошибка удаления записи', 'error');
    }
    return;
  }
  const npdRecIssue = target.closest('[data-npd-receipt-issue]');
  if (npdRecIssue) {
    const rid = npdRecIssue.getAttribute('data-npd-receipt-issue');
    try {
      await api(`/api/admin/finance/receipts/${encodeURIComponent(rid)}/status`, {
        method: 'POST',
        body: { status: 'issued', receipt_number: `MY-NALOG-${Date.now().toString().slice(-6)}` }
      });
      state.adminNpdFinance = await api('/api/admin/finance/npd-summary');
      toast('Статус чека НПД обновлён', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Ошибка обновления чека', 'error');
    }
    return;
  }

  // Admin batch generator family inspection
  const inspFam = target.closest('[data-inspect-family]');
  if (inspFam) {
    const tid = inspFam.getAttribute('data-inspect-family');
    state.adminSelectedFamily = tid;
    state.adminFamilyLoading = true;
    state.adminFamilyDetail = null;
    render();
    try {
      state.adminFamilyDetail = await api(`/api/admin/families/${encodeURIComponent(tid)}`);
      state.adminFamilyBasisType = state.adminFamilyDetail?.legal_basis?.type && state.adminFamilyDetail.legal_basis.type !== 'unknown'
        ? state.adminFamilyDetail.legal_basis.type
        : 'self_created';
    } catch (err) {
      toast(err.message || 'Не удалось загрузить данные семейства', 'error');
    } finally {
      state.adminFamilyLoading = false;
      render();
    }
    return;
  }
  if (target.closest('[data-close-family-detail]')) {
    state.adminSelectedFamily = null;
    state.adminFamilyDetail = null;
    render();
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
    if (state.activeTest?.topicId) _saveDraftMap(`bsp_test_draft_${state.activeTest.topicId}`, state.testAnswers);
    return;
  }
  if (t.matches('[data-exam-answer]')) {
    const tid = t.getAttribute('data-exam-answer');
    state.examAnswers[tid] = t.value;
    if (state.activeExam?.exam_id) scheduleExamSave();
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

// Admin toggles, auth/profile/billing/bank dynamic selects
document.addEventListener('change', async (e) => {
  const t = e.target;
  if (t.matches('[data-toggle-parent-stats]')) {
    try {
      const res = await api('/api/profile', { method: 'PATCH', body: { parent_stats_enabled: Boolean(t.checked) } });
      if (res.user) state.user = res.user;
      toast(t.checked ? 'Показ подробной статистики родителю включён' : 'Подробная статистика скрыта от родителя', 'info');
    } catch (err) {
      toast(err.message || 'Не удалось обновить настройку приватности', 'error');
    }
    return;
  }
  if (t.matches('[data-reg-age-cat]')) {
    state.authAgeCategory = t.value;
    return;
  }
  if (t.matches('[data-family-basis-select]')) {
    state.adminFamilyBasisType = String(t.value || 'self_created');
    render();
    return;
  }
  if (t.id === 'reg-role') {
    state.authRole = t.value === 'parent' ? 'parent' : 'student';
    render();
    return;
  }
  if (t.id === 'reg-grade') {
    state.authGrade = Number(t.value) || 11;
    if (state.authGrade <= 9) {
      state.authExam = 'oge';
      if (state.authTarget < 3 || state.authTarget > 5) state.authTarget = 4;
    } else {
      state.authExam = 'ege';
      if (state.authTarget < 40) state.authTarget = 80;
    }
    render();
    return;
  }
  if (t.id === 'reg-exam') {
    state.authExam = t.value === 'oge' ? 'oge' : 'ege';
    if (state.authExam === 'oge') {
      if (state.authTarget < 3 || state.authTarget > 5) state.authTarget = 4;
    } else {
      if (state.authTarget < 40) state.authTarget = 80;
    }
    render();
    return;
  }
  if (t.id === 'profile-exam-type' || t.id === 'profile-grade') {
    const examSel = document.getElementById('profile-exam-type');
    const targetInp = document.getElementById('profile-target-score');
    const targetLbl = document.getElementById('profile-target-label');
    if (t.id === 'profile-grade' && examSel) {
      const g = Number(t.value) || 11;
      examSel.value = g <= 9 ? 'oge' : 'ege';
    }
    if (examSel && targetInp) {
      const isOge = examSel.value === 'oge';
      targetInp.min = isOge ? '3' : '40';
      targetInp.max = isOge ? '5' : '100';
      const v = Number(targetInp.value) || 0;
      if (isOge && (v < 3 || v > 5)) targetInp.value = '4';
      if (!isOge && v < 40) targetInp.value = '80';
      if (targetLbl) targetLbl.textContent = isOge ? 'Цель оценки ОГЭ (3–5)' : 'Цель баллов ЕГЭ (40–100)';
    }
    return;
  }
  if (t.id === 'billing-child-select') {
    state.billingTargetChildId = t.value || null;
    render();
    return;
  }
  if (t.id === 'bank-filter-exam' || t.id === 'bank-filter-subject') {
    state.bankFilters.exam_type = document.getElementById('bank-filter-exam')?.value || '';
    state.bankFilters.subject = document.getElementById('bank-filter-subject')?.value || '';
    const curTid = state.bankFilters.topic_id;
    if (curTid) {
      const matchTopic = (state.topics || []).find((tp) => tp.id === curTid);
      if (matchTopic && (
        (state.bankFilters.exam_type && matchTopic.exam_type !== state.bankFilters.exam_type)
        || (state.bankFilters.subject && matchTopic.subject !== state.bankFilters.subject)
      )) {
        state.bankFilters.topic_id = '';
        state.bankSeries = null;
        saveBankSeries();
      }
    }
    render();
    return;
  }
  if (t.matches('[data-tuple-x], [data-tuple-y]')) {
    const key = t.getAttribute('data-tuple-x') || t.getAttribute('data-tuple-y');
    const wrap = t.closest('[data-tuple-wrap]');
    if (wrap) {
      const xv = (wrap.querySelector(`[data-tuple-x="${key}"]`)?.value || '').trim();
      const yv = (wrap.querySelector(`[data-tuple-y="${key}"]`)?.value || '').trim();
      const hid = wrap.querySelector(`[data-tuple-hidden="${key}"]`);
      if (hid) {
        hid.value = (xv || yv) ? `${xv}; ${yv}` : '';
        const testId = hid.getAttribute('data-test-task');
        if (testId && state.activeTest) {
          state.testAnswers[testId] = hid.value;
          _saveDraftMap(`bsp_test_draft_${state.activeTest.topicId}`, state.testAnswers);
        }
      }
    }
    return;
  }
  if (t.matches('[data-admin-issue-status]')) {
    const iid = t.getAttribute('data-admin-issue-status');
    try {
      await api(`/api/admin/issues/${encodeURIComponent(iid)}`, { method: 'PATCH', body: { status: t.value } });
      toast(`Статус обращения #${iid} обновлён: ${t.value}`, 'success');
    } catch (err) {
      toast(err.message, 'error');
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
      id: res.message_id,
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

document.addEventListener('input', (e) => {
  const form = e.target.closest('form[data-task-attempt]');
  if (!form) return;
  const pair = form.querySelector('[data-tuple-wrap]');
  state.bankDrafts[form.dataset.taskAttempt] = pair
    ? [pair.querySelector('[data-tuple-x]').value, pair.querySelector('[data-tuple-y]').value].join('; ')
    : form.elements.answer.value;
});

document.addEventListener('submit', async (e) => {
  const form = e.target;


  if (['content-filter-form','content-decision-form','content-rights-form'].includes(form.id)) {
    e.preventDefault(); const btn=e.submitter; if(btn)btn.disabled=true;
    try { await contentSubmit(form,btn,state,api); render(); }
    catch(err){toast(err.message,'error');}
    finally {if(btn)btn.disabled=false;}
    return;
  }
  if (form.matches('form[data-feedback-triage]')) {
    e.preventDefault(); const fd=new FormData(form), btn=e.submitter; if(btn)btn.disabled=true;
    const body=Object.fromEntries(fd.entries()); body.assignee_id=Number(body.assignee_id); for(const k of ['fix_ref','verification']) if(!body[k]?.trim())body[k]=null;
    try { await api('/api/admin/feedback/'+form.dataset.feedbackTriage,{method:'PATCH',body}); await loadCurrentTabData(); }
    catch(err){toast(err.message,'error');}
    finally{if(btn)btn.disabled=false;}
    return;
  }
  if (form.id === 'beta-recovery-form') {
    e.preventDefault(); const fd=new FormData(form), btn=e.submitter; if(btn)btn.disabled=true;
    try {
      await api('/api/beta/password-reset',{method:'POST',ignoreAuth:true,body:{email:String(fd.get('email')||'').trim(),code:String(fd.get('code')||'').trim(),password:String(fd.get('password')||'')}});
      form.reset(); toast('\u041f\u0430\u0440\u043e\u043b\u044c \u0438\u0437\u043c\u0435\u043d\u0451\u043d. \u0412\u043e\u0439\u0434\u0438\u0442\u0435 \u0441 \u043d\u043e\u0432\u044b\u043c \u043f\u0430\u0440\u043e\u043b\u0435\u043c.','success');
    } catch(err){toast(err.message,'error');}
    finally {if(btn)btn.disabled=false;}
    return;
  }
  if (form.id === 'beta-auth-form') {
    e.preventDefault();
    const fd = new FormData(form), reg = form.dataset.mode === 'register';
    const body = {email: String(fd.get('email')||'').trim(), password: String(fd.get('password')||'')};
    if (reg) Object.assign(body, {beta_invitation: String(fd.get('beta_invitation')||'').trim(), name: String(fd.get('name')||'').trim(), role: fd.get('role'), age_category: fd.get('age_category'), grade: Number(fd.get('grade')), exam_type: fd.get('exam_type'), subjects:['math','inf'], target_score:fd.get('exam_type')==='oge'?4:80, offer_accepted:fd.has('offer_accepted'), consent_pdn:fd.has('consent_pdn'), offer_version:state.idOptions.version});
    const btn=form.querySelector('button[type=submit]'); btn.disabled=true;
    try {
      const res = await api(`/api/auth/${reg?'register':'login'}`, {method:'POST',body,ignoreAuth:true});
      saveSession(res.token,res.user);
      state.authMode='login'; state.authDiagDraft=null; state.bankSeries=null;
      history.replaceState(null,'',location.pathname);
      state.tab=res.user.role==='parent'?'parent':res.user.role==='admin'?(res.user.is_owner?'beta-admin':'admin'):'today';
      await loadCurrentTabData(); loadNotifications();
    } catch(err) { toast(err.message,'error'); }
    finally { btn.disabled=false; }
    return;
  }
  if (form.id === 'beta-controls-form') {
    e.preventDefault(); const fd=new FormData(form); const btn=e.submitter; if(btn)btn.disabled=true;
    try {
      await api('/api/beta/controls',{method:'PATCH',body:{invitations_paused:fd.has('invitations_paused'),external_calls_paused:fd.has('external_calls_paused'),reason:String(fd.get('reason')||'').trim()}});
      await loadCurrentTabData(); render();
    } catch(err){toast(err.message,'error');}
    finally {if(btn)btn.disabled=false;}
    return;
  }
  if (form.id === 'beta-invite-form') {
    e.preventDefault();
    if(!state.betaReadiness || !(state.betaReadiness.synthetic_only || (state.betaReadiness.release_acknowledged && state.betaReadiness.content?.ready)) || state.betaReadiness.emergency?.invitations_paused)return;
    const fd=new FormData(form), body=Object.fromEntries(fd.entries());
    body.access_days=Number(body.access_days); body.invitation_days=Number(body.invitation_days);
    body.guardian_email=body.guardian_email.trim()||null; body.consent_ref=body.consent_ref.trim()||null;
    const btn=form.querySelector('button[type=submit]'); btn.disabled=true;
    try { state.betaIssuedCode=await api('/api/beta/invitations',{method:'POST',body}); await loadCurrentTabData(); }
    catch(err){toast(err.message,'error');} finally {btn.disabled=false;}
    return;
  }
  if (form.id === 'context-feedback-form') {
    e.preventDefault(); const fd=new FormData(form);
    try { const r=await api('/api/feedback',{method:'POST',body:{...state.feedbackContext,rating:Number(fd.get('rating')),message:String(fd.get('message')).trim()}});
      form.closest('dialog').close(); toast(`Отзыв отправлен: ${r.ticket_number}`,'success');
    } catch(err){toast(err.message,'error');}
    return;
  }
  if (form.id === 'auth-form') {
    e.preventDefault();
    const fd = new FormData(form);
    try {
      if (state.authMode === 'register') {
        if (!fd.get('offer_accepted')) {
          toast('Для регистрации необходимо принять условия оферты', 'error');
          return;
        }
        if (!fd.get('consent_pdn')) {
          toast('Необходимо согласие на обработку ПДн (152-ФЗ)', 'error');
          return;
        }
        const role = String(fd.get('role') || state.authRole || 'student');
        const isParentReg = role === 'parent';
        const ageCategory = String(fd.get('age_category') || '');
        if (!ageCategory || !state.idRegistration) return;
        const subjects = [];
        if (!isParentReg) {
          if (fd.get('subj_math')) subjects.push('math');
          if (fd.get('subj_inf')) subjects.push('inf');
        }
        if (!subjects.length) subjects.push('math', 'inf');
        const examType = isParentReg ? 'ege' : String(fd.get('exam_type') || state.authExam || 'ege');
        const rawTarget = Number(fd.get('target_score'));
        const targetScore = isParentReg
          ? 80
          : (examType === 'oge'
            ? Math.min(5, Math.max(3, rawTarget || 4))
            : Math.min(100, Math.max(40, rawTarget || 80)));
        const draft = state.authDiagDraft;
        const payload = {
          name: String(fd.get('name') || '').trim(),
          role,
          grade: isParentReg ? 11 : Number(fd.get('grade') || state.authGrade || 11),
          exam_type: examType,
          subjects,
          target_score: targetScore,
          age_category: ageCategory,
          offer_accepted: true,
          offer_version: state.idOptions.version,
          consent_pdn: true,
          referral_code: String(fd.get('ref_code') || '').trim() || undefined,
          diag: (!isParentReg && draft) ? {
            exam_type: draft.exam_type || examType,
            subjects: draft.subjects || subjects,
            target: draft.target || targetScore,
            score_pct: draft.score_pct,
            weak_topics: draft.weak_topics || []
          } : undefined
        };
        const res = await api('/api/auth/id/finish', {method:'POST', body:payload});
        sessionStorage.removeItem('id_ref');
        state.idRegistration = null;
        state.authMode = 'login';
        saveSession(res.token || res.access_token, res.user);
        if (draft) {
          try { localStorage.removeItem('bsp_diag_draft'); } catch { /* ignore */ }
          state.authDiagDraft = null;
          if (!isParentReg) {
            try {
              await api('/api/route/preferences', {
                method: 'PATCH',
                body: { target_score: targetScore, onboarding_done: true }
              });
            } catch { /* ignore */ }
          }
        }
        state.tab = isParentReg ? 'parent' : 'today';
        toast('Аккаунт создан! Добро пожаловать в «без Шпор» 🎉', 'success');
      }
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Ошибка авторизации', 'error');
    }
    return;
  }

  if (form.id === 'qa-free-form') {
    e.preventDefault();
    if (!state.qaOpen || state.qaLoading) return;
    const requestId = ++qaRequestId;
    _stopQaAudio();
    state.qaAnswer = null;
    state.qaMessageId = null;
    const q = new FormData(form).get('question');
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    state.qaLoading = true;
    state.mascotState = 'thinking';
    updateLectureQuestion();
    try {
      const res = await api('/api/tutor/chat', {
        method: 'POST',
        body: {
          subject: isInf(state.activeTopic.subject) ? 'inf' : 'math',
          message: String(q || '').trim(),
          lecture_segment_id: seg.id,
          topic_id: state.activeTopic.id
        }
      });
      if (requestId !== qaRequestId) return;
      state.qaAnswer = res.reply || res.message || res.content || '';
      state.qaMessageId = res.message_id || null;
      state.mascotState = /без шпор|не выдаю|не дам/i.test(state.qaAnswer) ? 'strict' : 'happy';
    } catch (err) {
      if (requestId !== qaRequestId) return;
      state.qaAnswer = `Не удалось получить ответ: ${err.message}`;
      state.qaMessageId = null;
      state.mascotState = 'strict';
    } finally {
      if (requestId !== qaRequestId) return;
      state.qaLoading = false;
      updateLectureQuestion();
      if (!state.lectureMuted && state.qaAnswer && state.mascotState === 'happy') speakQaText(state.qaAnswer);
    }
    return;
  }

  if (form.id === 'quick-check') {
    e.preventDefault();
    const quick = state.activeTopic?.quick;
    if (!quick) return;
    const input = String(new FormData(form).get('ans') || '').trim();
    const result = checkTypedAnswer(input, quick.answer, quick.answer.includes('/') ? 'exact_fraction' : 'integer');
    const attempts = (state.quickResult?.attempts || 0) + (result.formatHint ? 0 : 1);
    const msg = result.ok ? 'Верно! ' + quick.solution
      : result.formatHint || (attempts < 2 ? 'Попробуй ещё раз. ' + quick.hint : 'Разберём решение. ' + quick.solution);
    state.quickResult = { input, attempts, ok:result.ok, msg };
    render();
    document.querySelector('#quick-check input')?.select();
    return;
  }
  if (form.id === 'seg-check-form') {
    e.preventDefault();
    const ans = String(new FormData(form).get('ans') || '').trim();
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const chk = seg.check || seg.mini_check;
    const evalRes = checkTypedAnswer(ans, chk.answer ?? '', chk.answer_type);
    const ok = Boolean(evalRes?.ok);
    const att = (state.segCheckAttempts[seg.id] || 0) + 1;
    state.segCheckAttempts[seg.id] = att;
    const normKey = ans.replace(/\s*;\s*/g, '; ').replace(/,/g, '.').trim();
    const wfMap = chk.wrong_answer_feedback && typeof chk.wrong_answer_feedback === 'object' ? chk.wrong_answer_feedback : null;
    const tailored = !ok && wfMap ? (wfMap[normKey] || wfMap[ans] || wfMap[normKey.replace(/\s+/g, '')]) : null;
    const mistakeText = [chk.typical_mistake, chk.mistake_reason].filter(Boolean).join(' ') || chk.mistake_guide || chk.hint || '';
    const msg = ok
      ? `✅ Верно! ${chk.explanation || chk.hint || ''}`
      : att >= 3 && chk.explanation ? 'Разбор решения. ' + chk.explanation
      : tailored
        ? `Пока неверно. ${tailored}`
        : att === 1
          ? `Пока неверно.${evalRes?.formatHint ? ' ' + evalRes.formatHint : ''} 💡 Первый шаг: ${chk.step_hint || chk.hint || 'Выпиши исходные данные условия и выполни первое преобразование.'}`
          : att === 2
            ? `Снова не сходится. ${mistakeText}`
            : `Разбор решения: ${chk.explanation || mistakeText}`;
    state.segCheckResult = { ok, msg };
    state.mascotState = ok ? 'happy' : 'strict';
    if (ok) fireConfetti();
    render();
    return;
  }

  if (form.id === 'seg-transfer-form') {
    e.preventDefault();
    const ans = String(new FormData(form).get('ans') || '').trim();
    const seg = getSegments(state.activeTopic)[state.activeSegmentIdx];
    const tr = seg?.check?.transfer;
    if (!tr) return;
    const evalRes = checkTypedAnswer(ans, tr.answer ?? '', tr.answer_type);
    const ok = Boolean(evalRes?.ok);
    const attempts = (state.segTransferResult?.[seg.id]?.attempts || 0) + (evalRes.formatHint ? 0 : 1);
    state.segTransferResult = {
      ...(state.segTransferResult || {}),
      [seg.id]: {
        ok, attempts,
        msg: ok
          ? `✅ Верно! ${tr.explanation || ''}`
          : evalRes.formatHint || (attempts >= 2 ? 'Разберём решение. ' + tr.explanation : 'Подсказка. ' + tr.step_hint)
      }
    };
    state.mascotState = ok ? 'happy' : 'thinking';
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
        body: { answers, assessment_id: state.activeTest.assessmentId ?? null }
      });
      state.testResult = res;
      _clearDraftMap(`bsp_test_draft_${state.activeTest.topicId}`);
      if (res.passed) fireConfetti();
      toast(res.graded === false ? 'Тренировка без оценки завершена' : (res.passed ? 'Контрольная сдана! 🎉' : 'Контрольная проверена — посмотри разбор ошибок'), res.passed ? 'success' : 'info');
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
    if (!ans || form.dataset.busy) return;
    form.dataset.busy='1';
    state.bankDrafts[tid]=ans;
    try {
      const res = await api(`/api/tasks/${encodeURIComponent(tid)}/attempt`, {
        method: 'POST',
        body: { answer: ans, used_hints: (state.bankHints[tid] || []).length }
      });
      const ok = Boolean(res.is_correct ?? res.correct ?? res.ok);
      const solved = Boolean(state.bankAttempts[tid]?.solved || state.bankAttempts[tid]?.ok);
      state.bankAttempts[tid] = {
        solved: solved || ok, solution:res.solution_md, expected:res.expected_answer,
        ok,
        msg: res.format_hint || res.feedback || res.message || (ok ? 'Верно!' : 'Пока не сходится. Попробуй ещё раз или открой разбор.')
      };
      render();
      if (ok) {
        const taskObj = (state.bankTasks || []).find((x) => String(x.id) === String(tid))
          || (state.activeTopic?.practice_tasks || []).find((x) => String(x.id) === String(tid));
        const topicId = taskObj?.topic_id || state.activeTopic?.id || state.bankFilters.topic_id;
        if (state.bankSeries && state.bankSeries.topicId === topicId) {
          const sid = String(tid);
          if (!Array.isArray(state.bankSeries.solvedIds)) state.bankSeries.solvedIds = [];
          if (!state.bankSeries.solvedIds.includes(sid)) {
            state.bankSeries.solvedIds.push(sid);
            saveBankSeries();
            render();
          }
        }
        const tp = topicId ? (state.dashboard?.topics_progress || []).find((x) => x.topic_id === topicId) : null;
        if (tp && !solved) tp.solved_tasks = Number(tp.solved_tasks ?? tp.solved_count ?? 0) + 1;
        const inlineTasks = state.activeTopic?.id === topicId ? (state.activeTopic.practice_tasks || []) : [];
        const allInlineSolved = inlineTasks.length > 0 && inlineTasks.every((pt) => state.bankAttempts[pt.id]?.ok);
        if (topicId && (tp?.lecture_completed || allInlineSolved) && !state.transitionPromptedTopics[topicId]) {
          state.transitionPromptedTopics[topicId] = true;
          openTransitionGuard(topicId);
        }
      }
    } catch (err) {
      delete form.dataset.busy;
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
    state.part2Draft = {statement,solution,max_points:maxPts};
    state.part2OcrConfirmed = fd.has('ocr_confirmed');
    if (!state.part2PhotoB64 && solution.length > 4000) { toast('В решении больше 4000 символов. Сократи его вручную; черновик сохранён на экране.'); return; }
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
          from_ocr: state.part2FromOcr,
          ocr_confirmed: state.part2OcrConfirmed,
          max_points: maxPts,
        },
      });
      state.part2Result = res;
      if (res.requires_confirmation && res.recognized_text) {
        state.part2Draft.solution = [solution, res.recognized_text].filter(Boolean).join('\n\n');
        state.part2FromOcr = true; state.part2OcrConfirmed = false;
        state.part2PhotoB64 = null; state.part2PhotoName = '';
      }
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

  if (form.id === 'privacy-erasure-form') {
    e.preventDefault(); const fd=new FormData(form),btn=e.submitter;if(!fd.has('confirm_erasure'))return;
    if(!confirm('Передать владельцу запрос на удаление вашего аккаунта и данных? Это не сброс прогресса.'))return;
    if(btn)btn.disabled=true;
    try {const r=await api('/api/privacy/erasure',{method:'POST',body:{password:String(fd.get('password')||''),confirmation:'DELETE'}});form.reset();const el=document.getElementById('privacy-erasure-status');if(el)el.textContent=`${r.message} Номер: ${r.request_id}`;toast('Запрос зарегистрирован','success');}
    catch(err){toast(err.message,'error');}finally{if(btn)btn.disabled=false;}return;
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
      toast(state.idOptions?.beta ? 'Запрос отправлен. Ученик должен подтвердить связь.' : 'Ребёнок успешно привязан!', 'success');
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Не удалось привязать код', 'error');
    }
    return;
  }

  if (form.matches('[data-issue-form]')) {
    e.preventDefault();
    const fd = new FormData(form);
    const tidRaw = fd.get('task_id');
    const verRaw = fd.get('content_version_id');
    try {
      const res = await api('/api/content/issues', {
        method: 'POST',
        body: {
          task_id: tidRaw ? Number(tidRaw) : null,
          content_version_id: verRaw ? Number(verRaw) : null,
          reason: String(fd.get('reason') || 'other'),
          comment: String(fd.get('comment') || '').trim() || null
        },
        ignoreAuth: true
      });
      state.issueDraft = null;
      toast(res.message || `Спасибо, замечание зарегистрировано (#${res.ticket_number}).`, 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось отправить замечание', 'error');
    }
    return;
  }

  if (form.id === 'npd-external-income-form') {
    e.preventDefault();
    const fd = new FormData(form);
    try {
      const res = await api('/api/admin/finance/external-income', {
        method: 'POST',
        body: {
          year: Number(fd.get('year')),
          month: Number(fd.get('month')),
          amount_rub: Number(fd.get('amount_rub')),
          description: String(fd.get('description') || 'Доход от иной деятельности на НПД').trim()
        }
      });
      state.adminNpdFinance = res.summary;
      toast('Внешний доход НПД учтён', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось добавить внешний доход', 'error');
    }
    return;
  }

  if (form.id === 'admin-family-approve-form') {
    e.preventDefault();
    const tid = form.getAttribute('data-family-topic');
    const fd = new FormData(form);
    const tpRaw = String(fd.get('third_party_components') || '').trim();
    const extAi = Boolean(fd.get('external_ai_allowed'));
    const channels = ['free_practice', 'paid_practice', 'assessment', 'exam', 'parent'];
    if (extAi) channels.push('external_ai');
    const body = {
      basis_type: String(fd.get('basis_type') || 'unknown'),
      holder: String(fd.get('holder') || '').trim(),
      agreement_ref: String(fd.get('agreement_ref') || '').trim() || null,
      owner_declaration_ref: String(fd.get('owner_declaration_ref') || '').trim() || null,
      creation_date: String(fd.get('creation_date') || '').trim() || null,
      source_commit: String(fd.get('source_commit') || '').trim() || null,
      evidence_ref: String(fd.get('evidence_ref') || '').trim() || null,
      human_contribution: String(fd.get('human_contribution') || '').trim() || null,
      third_party_components: tpRaw ? tpRaw.split(',').map((s) => s.trim()).filter(Boolean) : [],
      review_date: String(fd.get('review_date') || '').trim() || null,
      reviewer_id: String(fd.get('reviewer_id') || '').trim() || null,
      territory: String(fd.get('territory') || 'RU').trim() || 'RU',
      term_type: String(fd.get('term_type') || 'perpetual'),
      reason: String(fd.get('reason') || '').trim() || null,
      allowed_channels: channels,
      commercial_publish_allowed: Boolean(fd.get('commercial_publish_allowed')),
      external_ai_allowed: extAi,
      checked_template: Boolean(fd.get('checked_template')),
      checked_samples: Boolean(fd.get('checked_samples')),
      checked_overlaps: Boolean(fd.get('checked_overlaps')),
      checked_third_party: Boolean(fd.get('checked_third_party')),
      checked_legal_basis: Boolean(fd.get('checked_legal_basis'))
    };
    try {
      const res = await api(`/api/admin/families/${encodeURIComponent(tid)}/approve`, { method: 'POST', body });
      toast(`Семейство ${tid} зафиксировано (обновлено задач: ${res.updated_tasks_count ?? 0})`, 'success');
      state.adminFamilyDetail = await api(`/api/admin/families/${encodeURIComponent(tid)}`);
      await loadCurrentTabData();
    } catch (err) {
      toast(err.message || 'Не удалось одобрить семейство', 'error');
    }
    return;
  }

  if (form.id === 'admin-task-form') {
    e.preventDefault();
    const fd = new FormData(form);
    const payload = {
      topic_id: String(fd.get('topic_id') || ''),
      difficulty: Number(fd.get('difficulty') || 1),
      origin: String(fd.get('origin') || 'staff'),
      kim_number: String(fd.get('kim_number') || 'OUT_OF_KIM').trim() || 'OUT_OF_KIM',
      answer_type: String(fd.get('answer_type') || '').trim() || null,
      statement_md: String(fd.get('statement_md') || '').trim(),
      answer: String(fd.get('answer') || '').trim(),
      solution_md: String(fd.get('solution_md') || '').trim(),
      hints: fd.get('hint') ? [String(fd.get('hint')).trim()] : [],
      is_active: false
    };
    try {
      await api('/api/admin/tasks', { method: 'POST', body: payload });
      toast('Черновик сохранён (не опубликован до проверки и прав)', 'success');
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

  if (form.id === 'lecture-note-form') {
    e.preventDefault();
    const topicId = form.getAttribute('data-note-topic') || '';
    const title = form.getAttribute('data-note-title') || '';
    const note = String(new FormData(form).get('note') || '').trim();
    try {
      const res = await api('/api/bookmarks', {
        method: 'POST',
        body: { kind: 'lecture', ref_id: topicId, topic_id: topicId, title, note },
      });
      state.bookmarkKeys = res.ref_keys || state.bookmarkKeys;
      const existingIdx = (state.bookmarks || []).findIndex((b) => b.kind === 'lecture' && String(b.ref_id) === String(topicId));
      if (existingIdx >= 0) state.bookmarks[existingIdx] = Object.assign({}, state.bookmarks[existingIdx], res.item);
      else if (res.item) state.bookmarks = [res.item, ...(state.bookmarks || [])];
      toast('Заметка сохранена в конспект 📝', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось сохранить заметку', 'error');
    }
    return;
  }

  if (form.id === 'ob-diag-form') {
    e.preventDefault();
    const answers = (state.obDiagTasks || []).map((t) => {
      const el = form.querySelector(`[data-ob-ans="${t.id}"]`);
      const val = String(el?.value ?? state.obDiagAnswers[t.id] ?? '').trim();
      state.obDiagAnswers[t.id] = val;
      return { task_id: t.id, answer: val };
    });
    state.obLoading = true;
    render();
    try {
      const cleanTarget = state.obExamType === 'oge'
        ? Math.min(5, Math.max(3, Number(state.obTarget) || 4))
        : Math.min(100, Math.max(40, Number(state.obTarget) || 80));
      const prefRes = await api('/api/route/preferences', {
        method: 'PATCH',
        body: {
          onboarding_done: true,
          exam_type: state.obExamType,
          subjects: state.obSubjects,
          target_score: cleanTarget,
          exam_date: state.obExamDate || null,
          intensity: state.obIntensity,
          enabled: true,
        },
      });
      if (prefRes.user) state.user = prefRes.user;
      const dRes = await api('/api/diagnostic/submit', {
        method: 'POST',
        body: {
          exam_type: state.obExamType,
          target_score: cleanTarget,
          hours_per_week: state.obIntensity === 'intense' ? 8 : (state.obIntensity === 'light' ? 3 : 5),
          answers,
        },
      });
      if (state.user) state.user.diag = dRes.diag;
      state.onboardingOpen = false;
      state.onboardingDismissed = true;
      state.diagResult = dRes;
      fireConfetti();
      toast(dRes.bonus_awarded ? `Маршрут готов! +${dRes.bonus_awarded} бонусов 🎉` : 'Персональный маршрут собран!', 'success');
      state.dashboard = await api('/api/dashboard');
      loadNotifications();
    } catch (err) {
      toast(err.message || 'Не удалось завершить мастер настройки', 'error');
    } finally {
      state.obLoading = false;
      render();
    }
    return;
  }

  if (form.matches('[data-mistake-attempt]')) {
    e.preventDefault();
    const tid = form.getAttribute('data-mistake-attempt');
    const ans = String(new FormData(form).get('answer') || '').trim();
    try {
      const res = await api(`/api/tasks/${encodeURIComponent(tid)}/attempt`, {
        method: 'POST',
        body: { answer: ans },
      });
      const ok = Boolean(res.is_correct ?? res.correct ?? res.ok);
      state.mistakeAttempts[tid] = {
        ok,
        msg: res.feedback || res.message || (ok ? '✅ Верно! Ошибка закрыта.' : '❌ Пока не сходится — попробуй подсказку.'),
      };
      if (ok) {
        fireConfetti();
        toast('Ошибка закрыта! Отличная работа ✅', 'success');
        const params = new URLSearchParams();
        if (state.mistakesFilters.status && state.mistakesFilters.status !== 'all') params.set('status', state.mistakesFilters.status);
        if (state.mistakesFilters.subject) params.set('subject', state.mistakesFilters.subject);
        const qs = params.toString();
        state.mistakesData = await api(`/api/mistakes${qs ? `?${qs}` : ''}`).catch(() => state.mistakesData);
        if (state.dashboard?.personal_route && state.mistakesData) {
          state.dashboard.personal_route.open_mistakes_count = state.mistakesData.open_count;
        }
      }
      render();
    } catch (err) {
      toast(err.message || 'Не удалось проверить ответ', 'error');
    }
    return;
  }

  if (form.id === 'route-goal-form') {
    e.preventDefault();
    const fd = new FormData(form);
    const targetScore = Number(fd.get('target_score') || 80);
    const examDateRaw = String(fd.get('exam_date') || '').trim();
    try {
      const res = await api('/api/route/preferences', {
        method: 'PATCH',
        body: {
          target_score: targetScore,
          exam_date: examDateRaw || null
        }
      });
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      if (res.user) state.user = res.user;
      toast('Цель и дата экзамена сохранены', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось сохранить цель', 'error');
    }
    return;
  }

  if (form.matches('[data-route-swap-form]')) {
    e.preventDefault();
    const stepId = form.getAttribute('data-route-swap-form');
    const topicId = String(new FormData(form).get('topic_id') || '').trim();
    if (!topicId) return;
    try {
      const res = await api('/api/route/swap-step', {
        method: 'POST',
        body: { step_id: stepId, topic_id: topicId }
      });
      if (state.dashboard) state.dashboard.personal_route = res.personal_route;
      state.routeSwapStepId = null;
      toast('Задание в маршруте заменено', 'success');
      render();
    } catch (err) {
      toast(err.message || 'Не удалось заменить задание', 'error');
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
    state.diagTarget = clampTargetScore(state.diagExamType, tInp?.value ?? state.diagTarget);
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
        state.user.target_score = res.diag?.target_score ?? state.diagTarget;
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
          contact: String(fd.get('contact') || '').trim(),
          message: String(fd.get('message') || '').trim(),
          topic: 'Помощник по сайту (передача человеку)'
        },
        ignoreAuth: true
      });
      state.assistantHandoffOpen = false;
      state.assistantMsgs.push({ role: 'bot', text: 'Заявка передана команде! Свяжемся по указанному контакту.' });
      toast('Обращение передано оператору', 'success');
      renderAssistantPanel();
    } catch (err) {
      toast(err.message || 'Не удалось отправить обращение', 'error');
    }
  }
});

// Enter-to-send in tutor textarea + keyboard radio cards + YouTube-like lecture hotkeys
document.addEventListener('keydown', (e) => {
  const planRadio = e.target?.closest?.('.plan-card[role="radio"]');
  if (planRadio && (e.key === 'Enter' || e.key === ' ')) {
    e.preventDefault();
    state.billingPlanId = planRadio.getAttribute('data-bill-plan');
    render();
    return;
  }
  if (e.key === 'Enter' && !e.shiftKey && e.target.closest('#tutor-form textarea')) {
    e.preventDefault();
    e.target.closest('#tutor-form').requestSubmit();
    return;
  }
  if (state.tab === 'lectures' && state.activeTopic) {
    const tag = (e.target && e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
    if (state.qaOpen && e.code !== 'KeyF') return;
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
  if (!isFs && state.tab === 'lectures' && state.activeTopic && !state.qaOpen) render();
  if (state.qaOpen) pinLectureStep();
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

// URL hash navigation support (BS-16)
window.addEventListener('hashchange', async () => {
  if (!state.token) return;
  if (applyHashRoute()) {
    render();
    await loadCurrentTabData();
  }
});

// Boot
bootstrap();

// Solution drafts stay in memory only, never localStorage or analytics.
document.addEventListener('input', event => {
  const el=event.target;
  if(el?.closest?.('#part2-form')) {
    if(el.name==='solution'||el.name==='statement')state.part2Draft[el.name]=el.value;
    if(el.name==='max_points')state.part2Draft.max_points=Number(el.value);
    if(el.name==='ocr_confirmed')state.part2OcrConfirmed=el.checked;
  }
});
