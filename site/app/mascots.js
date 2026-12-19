// Expressive lightweight SVG mascots for «без Шпор» (zero-build ES module)
// See docs/decisions/009-repetitory-maskoty.md, docs/characters/pifagor.md, docs/characters/bayt.md

export const MASCOTS = {
  pifagor: {
    id: 'pifagor',
    subject: 'math',
    name: 'Кот Пифагор',
    shortName: 'Пиф',
    role: 'Математика · ЕГЭ и ОГЭ',
    accent: '#315CFF',
    accent2: '#C5F467',
    bgSoft: '#E8EDFF',
    tagline: 'Спокойный кот-геометр: чертежи, знаки, ОДЗ и пифагоровы тройки.',
    refusalQuotes: [
      'Мяу, без шпор! Списать я не дам — зато за пару минут разберём так, что формула сама запомнится. Краткую памятку откроем только перед самим экзаменом. Скажи, на каком шаге застрял?',
      'Шпаргалки в портфель не кладём, у меня лапки только для чертежей и честных решений. Давай начнём с первого шага: что нам известно из условия?'
    ]
  },
  bayt: {
    id: 'bayt',
    subject: 'inf',
    name: 'Бобёр Байт',
    shortName: 'Байт',
    role: 'Информатика · ЕГЭ и ОГЭ',
    accent: '#7054F6',
    accent2: '#12B886',
    bgSoft: '#EFEBFF',
    tagline: 'Инженер алгоритмов в худи: Python, range(), трассировка и тесты.',
    refusalQuotes: [
      'Стоп-кран! Плотина из шпор на экзамене протекает — не выдаю. Краткая памятка откроется только перед самим ЕГЭ/ОГЭ. Лучше покажи свой код или идею, и разберёмся вместе!',
      'Готовый ответ без попытки — как программа без тестов: красиво, но бесполезно. Давай пройдёмся по шагам: какие входные данные у задачи?'
    ]
  }
};

export function normalizeMascot(kind) {
  const k = String(kind || '').toLowerCase();
  if (k === 'inf' || k === 'informatics' || k === 'cs' || k === 'bayt') return 'bayt';
  return 'pifagor';
}

export function mascotQuote(kind, type = 'refusal') {
  const id = normalizeMascot(kind);
  const quotes = MASCOTS[id].refusalQuotes;
  if (type === 'refusal') return quotes[Math.floor(Math.random() * quotes.length)];
  return MASCOTS[id].tagline;
}

function pifagorSVG(state) {
  const isSpeaking = state === 'speaking';
  const isHappy = state === 'happy';
  const isThinking = state === 'thinking';
  const isStrict = state === 'strict';

  const leftEye = isHappy
    ? `<path d="M31 49q4.5-6 9 0" fill="none" stroke="#0B1230" stroke-width="3" stroke-linecap="round"/>`
    : `<circle class="m-eye" cx="35.5" cy="48.5" r="4.2" fill="#0B1230"/><circle cx="37" cy="46.8" r="1.4" fill="#FFFFFF"/>`;

  const rightEye = isHappy
    ? `<path d="M60 49q4.5-6 9 0" fill="none" stroke="#0B1230" stroke-width="3" stroke-linecap="round"/>`
    : `<circle class="m-eye" cx="64.5" cy="48.5" r="4.2" fill="#0B1230"/><circle cx="66" cy="46.8" r="1.4" fill="#FFFFFF"/>`;

  const brows = isStrict
    ? `<path d="M27 38l14 4.5M73 38l-14 4.5" stroke="#0B1230" stroke-width="2.8" stroke-linecap="round"/>`
    : isThinking
    ? `<path d="M28 38.5l12-3M59 40l13 1" stroke="#0B1230" stroke-width="2.6" stroke-linecap="round"/>`
    : isHappy
    ? `<path d="M28 37q7-4 13 0M59 37q6-4 13 0" fill="none" stroke="#0B1230" stroke-width="2.2" stroke-linecap="round"/>`
    : `<path d="M29 38.5q6-2.5 11.5 0M59.5 38.5q5.5-2.5 11.5 0" fill="none" stroke="#0B1230" stroke-width="2" stroke-linecap="round" opacity=".55"/>`;

  const mouth = isSpeaking
    ? `<ellipse class="m-mouth-talk" cx="50" cy="64" rx="5.5" ry="4.5" fill="#0B1230"/><ellipse cx="50" cy="65.5" rx="3.2" ry="1.8" fill="#FF7EB6"/>`
    : isHappy
    ? `<path d="M41.5 61.5q8.5 9.5 17 0" fill="none" stroke="#0B1230" stroke-width="2.8" stroke-linecap="round"/><path d="M45 64q5 5.5 10 0" fill="#FF7EB6" opacity=".7"/>`
    : isStrict
    ? `<path d="M42.5 64.5q7.5-3.2 15 0" fill="none" stroke="#0B1230" stroke-width="2.8" stroke-linecap="round"/>`
    : isThinking
    ? `<path d="M44 63.5q5.5 1 11-2" fill="none" stroke="#0B1230" stroke-width="2.6" stroke-linecap="round"/>`
    : `<path d="M50 58.5v3M43 62.5q3.5 3.2 7 0q3.5 3.2 7 0" fill="none" stroke="#0B1230" stroke-width="2.4" stroke-linecap="round"/>`;

  const badge = isStrict
    ? `<g class="m-fx-strict"><circle cx="84" cy="20" r="9.5" fill="#FF5C5C" stroke="#FFFFFF" stroke-width="2"/><path d="M84 14.5v6M84 24v.5" stroke="#FFFFFF" stroke-width="2.5" stroke-linecap="round"/></g>`
    : isThinking
    ? `<g class="m-fx-think"><circle cx="82" cy="22" r="3" fill="#C5F467"/><circle cx="88" cy="14" r="4.2" fill="#C5F467"/><circle cx="76" cy="29" r="2" fill="#FFFFFF"/></g>`
    : isHappy
    ? `<g class="m-fx-happy"><path d="M83 12l1.8 4.2L89 18l-4.2 1.8L83 24l-1.8-4.2L77 18l4.2-1.8z" fill="#C5F467"/><path d="M18 19l1.2 2.8 2.8 1.2-2.8 1.2L18 27l-1.2-2.8L14 23l2.8-1.2z" fill="#C5F467"/></g>`
    : isSpeaking
    ? `<g class="m-fx-wave"><path d="M84 44q6 6 0 12" fill="none" stroke="#C5F467" stroke-width="2.8" stroke-linecap="round"/><path d="M89 39q10 11 0 22" fill="none" stroke="#C5F467" stroke-width="2.4" stroke-linecap="round" opacity=".75"/></g>`
    : '';

  return `<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Кот Пифагор">
    <defs>
      <linearGradient id="pifBg" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#315CFF"/>
        <stop offset="100%" stop-color="#1A2C7C"/>
      </linearGradient>
    </defs>
    <rect width="100" height="100" rx="28" fill="url(#pifBg)"/>
    <circle cx="50" cy="54" r="39" fill="#0B1230" opacity=".2"/>
    <!-- Subtle geometric grid / compass triangle accent -->
    <polygon points="13,84 27,60 41,84" fill="none" stroke="#C5F467" stroke-width="2" stroke-linejoin="round" opacity=".32"/>
    <path d="M77 77L86 64l6 13" fill="none" stroke="#C5F467" stroke-width="2" opacity=".32"/>
    <!-- Shoulders / sweater -->
    <path d="M18 100c2-18 16-24 32-24s30 6 32 24z" fill="#0B1230"/>
    <path d="M35 79l15 15 15-15" fill="none" stroke="#C5F467" stroke-width="2.5" stroke-linejoin="round"/>
    <!-- Right triangle tie/pin -->
    <polygon points="46,90 54,90 46,83" fill="#C5F467"/>
    <!-- Cat ears -->
    <polygon points="22,40 19,14 40,26" fill="#F4F6FF"/>
    <polygon points="25,35 23,20 36,27" fill="#7EA2FF"/>
    <polygon points="78,40 81,14 60,26" fill="#F4F6FF"/>
    <polygon points="75,35 77,20 64,27" fill="#7EA2FF"/>
    <!-- Head -->
    <ellipse class="m-head" cx="50" cy="51" rx="30" ry="27" fill="#F8FAFF"/>
    <!-- Forehead geometric mark (blue stripes) -->
    <path d="M44 26l6 8 6-8" fill="none" stroke="#315CFF" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M50 24v7" stroke="#315CFF" stroke-width="2.6" stroke-linecap="round"/>
    <!-- Whiskers -->
    <path d="M23 55l-9-2M23 59l-10 1M77 55l9-2M77 59l10 1" stroke="#B4C0E8" stroke-width="1.8" stroke-linecap="round"/>
    <!-- Cheeks -->
    <circle cx="29" cy="57" r="4" fill="#FFB4A2" opacity="${isHappy ? '.55' : '.28'}"/>
    <circle cx="71" cy="57" r="4" fill="#FFB4A2" opacity="${isHappy ? '.55' : '.28'}"/>
    <!-- Round glasses with lime frame/temple -->
    <path d="M20 46l5 1M80 46l-5 1" stroke="#C5F467" stroke-width="3.2" stroke-linecap="round"/>
    <circle cx="35.5" cy="48.5" r="11" fill="#E8EDFF" fill-opacity=".35" stroke="#0B1230" stroke-width="2.6"/>
    <circle cx="64.5" cy="48.5" r="11" fill="#E8EDFF" fill-opacity=".35" stroke="#0B1230" stroke-width="2.6"/>
    <path d="M46.5 48q3.5-3.2 7 0" fill="none" stroke="#C5F467" stroke-width="3" stroke-linecap="round"/>
    <!-- Eyes -->
    ${leftEye}
    ${rightEye}
    ${brows}
    <!-- Nose -->
    <polygon points="46.5,55.5 53.5,55.5 50,59.5" fill="#FF8DA1"/>
    <!-- Mouth -->
    ${mouth}
    <!-- State FX -->
    ${badge}
  </svg>`;
}

function baytSVG(state) {
  const isSpeaking = state === 'speaking';
  const isHappy = state === 'happy';
  const isThinking = state === 'thinking';
  const isStrict = state === 'strict';

  const leftEye = isHappy
    ? `<path d="M33 49q4.5-6 9 0" fill="none" stroke="#0B1230" stroke-width="3" stroke-linecap="round"/>`
    : `<circle class="m-eye" cx="37.5" cy="48.5" r="4.2" fill="#0B1230"/><circle cx="39" cy="46.8" r="1.4" fill="#FFFFFF"/>`;

  const rightEye = isHappy
    ? `<path d="M58 49q4.5-6 9 0" fill="none" stroke="#0B1230" stroke-width="3" stroke-linecap="round"/>`
    : `<circle class="m-eye" cx="62.5" cy="48.5" r="4.2" fill="#0B1230"/><circle cx="64" cy="46.8" r="1.4" fill="#FFFFFF"/>`;

  const brows = isStrict
    ? `<path d="M30 39l12 4M70 39l-12 4" stroke="#3A2216" stroke-width="2.8" stroke-linecap="round"/>`
    : isThinking
    ? `<path d="M31 39l11-2.5M58 40l12 1" stroke="#3A2216" stroke-width="2.6" stroke-linecap="round"/>`
    : isHappy
    ? `<path d="M31 38q6-4 11 0M58 38q6-4 11 0" fill="none" stroke="#3A2216" stroke-width="2.2" stroke-linecap="round"/>`
    : '';

  const teeth = `<rect x="46.2" y="61" width="3.4" height="5.5" rx="1" fill="#FFFFFF" stroke="#0B1230" stroke-width="1"/><rect x="50.4" y="61" width="3.4" height="5.5" rx="1" fill="#FFFFFF" stroke="#0B1230" stroke-width="1"/>`;

  const mouth = isSpeaking
    ? `<ellipse class="m-mouth-talk" cx="50" cy="64" rx="6.2" ry="4.8" fill="#0B1230"/>${teeth}`
    : isHappy
    ? `<path d="M40.5 60.5q9.5 10.5 19 0" fill="#0B1230" stroke="#0B1230" stroke-width="1.5"/>${teeth}`
    : isStrict
    ? `<path d="M42.5 64q7.5-2.8 15 0" fill="none" stroke="#0B1230" stroke-width="2.8" stroke-linecap="round"/><rect x="46.5" y="63.5" width="3.2" height="3.6" rx=".8" fill="#FFFFFF" stroke="#0B1230" stroke-width=".9"/><rect x="50.3" y="63.5" width="3.2" height="3.6" rx=".8" fill="#FFFFFF" stroke="#0B1230" stroke-width=".9"/>`
    : isThinking
    ? `<path d="M43 62.5h13" stroke="#0B1230" stroke-width="2.6" stroke-linecap="round"/>${teeth}`
    : `<path d="M42.5 60.5q3.7 3 7.5 0q3.8 3 7.5 0" fill="none" stroke="#0B1230" stroke-width="2.2" stroke-linecap="round"/>${teeth}`;

  const badge = isStrict
    ? `<g class="m-fx-strict"><circle cx="84" cy="20" r="9.5" fill="#FF5C5C" stroke="#FFFFFF" stroke-width="2"/><path d="M84 14.5v6M84 24v.5" stroke="#FFFFFF" stroke-width="2.5" stroke-linecap="round"/></g>`
    : isThinking
    ? `<g class="m-fx-think"><circle cx="82" cy="22" r="3" fill="#C5F467"/><circle cx="88" cy="14" r="4.2" fill="#12B886"/><circle cx="76" cy="29" r="2" fill="#FFFFFF"/></g>`
    : isHappy
    ? `<g class="m-fx-happy"><path d="M83 12l1.8 4.2L89 18l-4.2 1.8L83 24l-1.8-4.2L77 18l4.2-1.8z" fill="#C5F467"/><path d="M18 19l1.2 2.8 2.8 1.2-2.8 1.2L18 27l-1.2-2.8L14 23l2.8-1.2z" fill="#12B886"/></g>`
    : isSpeaking
    ? `<g class="m-fx-wave"><path d="M85 43q6 6 0 12" fill="none" stroke="#12B886" stroke-width="2.8" stroke-linecap="round"/><path d="M90 38q10 11 0 22" fill="none" stroke="#C5F467" stroke-width="2.4" stroke-linecap="round" opacity=".8"/></g>`
    : '';

  return `<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Бобёр Байт">
    <defs>
      <linearGradient id="baytBg" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#7054F6"/>
        <stop offset="100%" stop-color="#271C68"/>
      </linearGradient>
    </defs>
    <rect width="100" height="100" rx="28" fill="url(#baytBg)"/>
    <!-- Subtle binary dots -->
    <text x="12" y="21" font-family="monospace" font-size="8" fill="#12B886" opacity=".45">01</text>
    <text x="76" y="88" font-family="monospace" font-size="8" fill="#C5F467" opacity=".45">10</text>
    <!-- Hoodie shoulders -->
    <path d="M16 100c2-18 16-25 34-25s32 7 34 25z" fill="#12B886"/>
    <path d="M31 77c4 9 11 14 19 14s15-5 19-14" fill="#0B1230" opacity=".22"/>
    <!-- Hoodie drawstrings -->
    <path d="M41 79v11M59 79v11" stroke="#C5F467" stroke-width="2.2" stroke-linecap="round"/>
    <!-- Code badge </> -->
    <rect x="38" y="84.5" width="24" height="11" rx="4" fill="#0B1230"/>
    <text x="50" y="92.8" text-anchor="middle" font-family="monospace" font-weight="700" font-size="7.5" fill="#C5F467">&lt;/&gt;</text>
    <!-- Beaver ears -->
    <circle cx="24" cy="31" r="8.5" fill="#8C583A"/>
    <circle cx="24" cy="31" r="4.5" fill="#5D3722"/>
    <circle cx="76" cy="31" r="8.5" fill="#8C583A"/>
    <circle cx="76" cy="31" r="4.5" fill="#5D3722"/>
    <!-- Headphones band -->
    <path d="M21 48c0-17 12-28 29-28s29 11 29 28" fill="none" stroke="#12B886" stroke-width="4.5" stroke-linecap="round"/>
    <!-- Head -->
    <ellipse class="m-head" cx="50" cy="51" rx="28" ry="26" fill="#A46A46"/>
    <!-- Lighter muzzle -->
    <ellipse cx="50" cy="60" rx="16.5" ry="11.5" fill="#E3B792"/>
    <!-- Hair tuft -->
    <path d="M44 26q6-7 12 0" fill="none" stroke="#7A492D" stroke-width="3.2" stroke-linecap="round"/>
    <!-- Headphone ear cups -->
    <rect x="14" y="42" width="10" height="17" rx="4.5" fill="#0B1230" stroke="#C5F467" stroke-width="2"/>
    <rect x="76" y="42" width="10" height="17" rx="4.5" fill="#0B1230" stroke="#C5F467" stroke-width="2"/>
    <!-- Eyes -->
    ${leftEye}
    ${rightEye}
    ${brows}
    <!-- Cheeks -->
    <circle cx="30" cy="56" r="4" fill="#FF8E8E" opacity="${isHappy ? '.48' : '.22'}"/>
    <circle cx="70" cy="56" r="4" fill="#FF8E8E" opacity="${isHappy ? '.48' : '.22'}"/>
    <!-- Big cute beaver nose -->
    <ellipse cx="50" cy="54.5" rx="5.6" ry="3.8" fill="#3A2216"/>
    <circle cx="48.5" cy="53.4" r="1.2" fill="#FFFFFF" opacity=".6"/>
    <!-- Mouth + teeth -->
    ${mouth}
    <!-- State FX -->
    ${badge}
  </svg>`;
}

export function mascotSVG(kind, state = 'idle', size = 64) {
  const id = normalizeMascot(kind);
  const validState = ['idle', 'speaking', 'happy', 'thinking', 'strict'].includes(state) ? state : 'idle';
  const inner = id === 'bayt' ? baytSVG(validState) : pifagorSVG(validState);
  return `<span class="mascot-avatar mascot-${id} state-${validState}" style="--m-size:${Number(size) || 64}px" data-mascot="${id}" data-state="${validState}">${inner}</span>`;
}
