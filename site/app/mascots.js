// High-craft illustrated SVG mascots for «без Шпор» (zero-build ES module)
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

// Unique per-render prefix to avoid SVG <defs> ID collisions when multiple mascots are on screen
let _uid = 0;

function pifagorSVG(state) {
  const u = `pf${++_uid}`;
  const isSpeaking = state === 'speaking';
  const isHappy = state === 'happy';
  const isThinking = state === 'thinking';
  const isStrict = state === 'strict';

  const eyePair = isHappy
    ? `
      <path d="M47 78c4.5-9.5 14-9.5 18.5 0" fill="none" stroke="#18224A" stroke-width="4.2" stroke-linecap="round"/>
      <path d="M94.5 78c4.5-9.5 14-9.5 18.5 0" fill="none" stroke="#18224A" stroke-width="4.2" stroke-linecap="round"/>
    `
    : `
      <g class="m-eye">
        <ellipse cx="56.5" cy="77" rx="8.8" ry="9.6" fill="#101836"/>
        <ellipse cx="56.5" cy="78" rx="6.4" ry="7.1" fill="url(#${u}iris)"/>
        <circle cx="56.5" cy="76.5" r="3.8" fill="#0B112B"/>
        <circle cx="60" cy="72.5" r="2.6" fill="#FFFFFF"/>
        <circle cx="53.5" cy="80.5" r="1.2" fill="#FFFFFF" opacity=".85"/>
      </g>
      <g class="m-eye">
        <ellipse cx="103.5" cy="77" rx="8.8" ry="9.6" fill="#101836"/>
        <ellipse cx="103.5" cy="78" rx="6.4" ry="7.1" fill="url(#${u}iris)"/>
        <circle cx="103.5" cy="76.5" r="3.8" fill="#0B112B"/>
        <circle cx="107" cy="72.5" r="2.6" fill="#FFFFFF"/>
        <circle cx="100.5" cy="80.5" r="1.2" fill="#FFFFFF" opacity=".85"/>
      </g>
    `;

  const brows = isStrict
    ? `<path d="M42 60l23 6.5M118 60l-23 6.5" stroke="#18224A" stroke-width="4" stroke-linecap="round"/>`
    : isThinking
    ? `<path d="M43 60.5q10-6 20-2.5" fill="none" stroke="#18224A" stroke-width="3.6" stroke-linecap="round"/><path d="M96 63.5q10-1 20 1.5" fill="none" stroke="#18224A" stroke-width="3.6" stroke-linecap="round"/>`
    : isHappy
    ? `<path d="M44 59.5q11-7 21-1M95 58.5q10-6 21 1" fill="none" stroke="#18224A" stroke-width="3.4" stroke-linecap="round"/>`
    : `<path d="M46 61.5q9.5-4 19-1M95 60.5q9.5-3 19 1" fill="none" stroke="#364682" stroke-width="2.8" stroke-linecap="round" opacity=".65"/>`;

  const mouth = isSpeaking
    ? `<path class="m-mouth-talk" d="M71 97.5q9 13 18 0q-9-3.5-18 0z" fill="#3B1A2E"/><ellipse cx="80" cy="102" rx="5.2" ry="2.8" fill="#FF7EA5"/>`
    : isHappy
    ? `<path d="M67 96q13 15 26 0" fill="#3B1A2E" stroke="#18224A" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="80" cy="102.5" rx="6.5" ry="3.2" fill="#FF84AC"/>`
    : isStrict
    ? `<path d="M68 100q12-4.8 24 0" fill="none" stroke="#18224A" stroke-width="3.6" stroke-linecap="round"/>`
    : isThinking
    ? `<path d="M71 99.5q9 1.5 16-3" fill="none" stroke="#18224A" stroke-width="3.4" stroke-linecap="round"/>`
    : `<path d="M80 91v4.5M69.5 96.5q5.2 5 10.5 0q5.3 5 10.5 0" fill="none" stroke="#18224A" stroke-width="3.1" stroke-linecap="round" stroke-linejoin="round"/>`;

  const fx = isStrict
    ? `<g class="m-fx-strict"><circle cx="134" cy="30" r="14" fill="#FF5454" stroke="#FFFFFF" stroke-width="3"/><path d="M134 22v9M134 36.5v.8" stroke="#FFFFFF" stroke-width="3.6" stroke-linecap="round"/></g>`
    : isThinking
    ? `<g class="m-fx-think"><circle cx="127" cy="38" r="4" fill="#C5F467"/><circle cx="137" cy="25" r="6" fill="#C5F467"/><circle cx="119" cy="48" r="2.8" fill="#FFFFFF" opacity=".9"/></g>`
    : isHappy
    ? `<g class="m-fx-happy"><path d="M134 18l3.2 7.2L144 28l-6.8 3.2L134 38l-3.2-6.8L124 28l6.8-2.8z" fill="#C5F467"/><path d="M27 28l2.2 4.8L34 35l-4.8 2.2L27 42l-2.2-4.8L20 35l4.8-2.2z" fill="#C5F467"/></g>`
    : isSpeaking
    ? `<g class="m-fx-wave"><path d="M133 66q9 10 0 20" fill="none" stroke="#C5F467" stroke-width="3.8" stroke-linecap="round"/><path d="M141 58q14 18 0 36" fill="none" stroke="#C5F467" stroke-width="3" stroke-linecap="round" opacity=".7"/></g>`
    : '';

  return `<svg viewBox="0 0 160 160" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Кот Пифагор">
    <defs>
      <linearGradient id="${u}bg" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#3C68FF"/>
        <stop offset="55%" stop-color="#223FA8"/>
        <stop offset="100%" stop-color="#132161"/>
      </linearGradient>
      <radialGradient id="${u}glow" cx="50%" cy="42%" r="55%">
        <stop offset="0%" stop-color="#7EA4FF" stop-opacity=".42"/>
        <stop offset="100%" stop-color="#132161" stop-opacity="0"/>
      </radialGradient>
      <radialGradient id="${u}fur" cx="46%" cy="32%" r="65%">
        <stop offset="0%" stop-color="#FFFFFF"/>
        <stop offset="68%" stop-color="#EFF3FF"/>
        <stop offset="100%" stop-color="#CCD7F6"/>
      </radialGradient>
      <linearGradient id="${u}ear" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#FFA6C4"/>
        <stop offset="100%" stop-color="#6B8EFF"/>
      </linearGradient>
      <linearGradient id="${u}iris" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#5B87FF"/>
        <stop offset="100%" stop-color="#1C3AA9"/>
      </linearGradient>
      <linearGradient id="${u}coat" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#192557"/>
        <stop offset="100%" stop-color="#0B112B"/>
      </linearGradient>
      <linearGradient id="${u}glass" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#FFFFFF" stop-opacity=".45"/>
        <stop offset="50%" stop-color="#A8C4FF" stop-opacity=".14"/>
        <stop offset="100%" stop-color="#FFFFFF" stop-opacity=".22"/>
      </linearGradient>
      <linearGradient id="${u}nose" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#FFB3CA"/>
        <stop offset="100%" stop-color="#F06292"/>
      </linearGradient>
    </defs>

    <rect width="160" height="160" rx="40" fill="url(#${u}bg)"/>
    <rect width="160" height="160" rx="40" fill="url(#${u}glow)"/>

    <!-- Subtle drafting geometry accents -->
    <polygon points="18,128 38,94 58,128" fill="none" stroke="#C5F467" stroke-width="2" stroke-linejoin="round" opacity=".24"/>
    <circle cx="132" cy="112" r="14" fill="none" stroke="#C5F467" stroke-width="1.8" stroke-dasharray="4 4" opacity=".28"/>
    <path d="M18 40h18M27 31v18" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" opacity=".18"/>

    <!-- Academic sweater & collar -->
    <path d="M24 160c4-28 24-40 56-40s52 12 56 40z" fill="url(#${u}coat)"/>
    <path d="M53 122l27 28 27-28" fill="none" stroke="#C5F467" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M62 121l18 20 18-20" fill="#F4F7FF"/>
    <!-- Set square tie-pin -->
    <polygon points="73,144 87,144 73,131" fill="#C5F467"/>
    <polygon points="76,141 81,141 76,136" fill="#132161"/>

    <!-- Soft drop shadow under head -->
    <ellipse cx="80" cy="119" rx="34" ry="8" fill="#0B112B" opacity=".35"/>

    <!-- Back ears with fluffy tufts -->
    <path d="M35 66L28 24q-1-7 6-4l30 16z" fill="#DDE6FA" stroke="#B7C6ED" stroke-width="1.5" stroke-linejoin="round"/>
    <path d="M40 58L36 33l20 11z" fill="url(#${u}ear)" opacity=".88"/>
    <path d="M125 66l7-42q1-7-6-4L96 36z" fill="#DDE6FA" stroke="#B7C6ED" stroke-width="1.5" stroke-linejoin="round"/>
    <path d="M120 58l4-25-20 11z" fill="url(#${u}ear)" opacity=".88"/>

    <!-- Cat head with cheek fluff -->
    <g class="m-head">
      <path d="M80 34c27 0 46 15 47 38c3 2 5 6 2 9c-4 1-7 3-8 6c-3 18-20 30-41 30s-38-12-41-30c-1-3-4-5-8-6c-3-3-1-7 2-9c1-23 20-38 47-38z" fill="url(#${u}fur)"/>
      <!-- Forehead stripes (subtle tabby geometry) -->
      <path d="M80 35v12" stroke="#3C68FF" stroke-width="4.5" stroke-linecap="round" opacity=".82"/>
      <path d="M68 38l4 10M92 38l-4 10" stroke="#3C68FF" stroke-width="3.6" stroke-linecap="round" opacity=".55"/>
      <!-- Soft muzzle pad -->
      <ellipse cx="80" cy="96" rx="22" ry="15" fill="#FFFFFF" opacity=".9"/>
      <!-- Blush cheeks -->
      <ellipse cx="44" cy="91" rx="8.5" ry="5" fill="#FF9EB8" opacity="${isHappy ? '.62' : '.34'}"/>
      <ellipse cx="116" cy="91" rx="8.5" ry="5" fill="#FF9EB8" opacity="${isHappy ? '.62' : '.34'}"/>
      <!-- Whiskers -->
      <path d="M38 89l-15-4M37 95l-16 1M122 89l15-4M123 95l16 1" stroke="#9BB0E4" stroke-width="2.4" stroke-linecap="round"/>

      <!-- Stylish round glasses with lime temples & lens sheen -->
      <path d="M29 73l9 1.5M131 73l-9 1.5" stroke="#C5F467" stroke-width="5" stroke-linecap="round"/>
      <circle cx="56.5" cy="77" r="18" fill="url(#${u}glass)" stroke="#18224A" stroke-width="4.2"/>
      <circle cx="103.5" cy="77" r="18" fill="url(#${u}glass)" stroke="#18224A" stroke-width="4.2"/>
      <path d="M74.5 76q5.5-5 11 0" fill="none" stroke="#C5F467" stroke-width="4.5" stroke-linecap="round"/>
      <!-- Diagonal glass glare -->
      <path d="M46 66l-4 11M93 66l-4 11" stroke="#FFFFFF" stroke-width="2.5" stroke-linecap="round" opacity=".62"/>

      <!-- Eyes & brows -->
      ${eyePair}
      ${brows}

      <!-- Cute glossy nose -->
      <path d="M74 87.5q6-2.5 12 0q-2 5.5-6 6.5q-4-1-6-6.5z" fill="url(#${u}nose)"/>
      <circle cx="77.5" cy="87.8" r="1.4" fill="#FFFFFF" opacity=".8"/>

      <!-- Mouth -->
      ${mouth}
    </g>

    ${fx}
  </svg>`;
}

function baytSVG(state) {
  const u = `bt${++_uid}`;
  const isSpeaking = state === 'speaking';
  const isHappy = state === 'happy';
  const isThinking = state === 'thinking';
  const isStrict = state === 'strict';

  const eyePair = isHappy
    ? `
      <path d="M49 77c4.5-9 13.5-9 18 0" fill="none" stroke="#23140B" stroke-width="4.2" stroke-linecap="round"/>
      <path d="M93 77c4.5-9 13.5-9 18 0" fill="none" stroke="#23140B" stroke-width="4.2" stroke-linecap="round"/>
    `
    : `
      <g class="m-eye">
        <ellipse cx="58.5" cy="76.5" rx="8.6" ry="9.4" fill="#171019"/>
        <ellipse cx="58.5" cy="77.5" rx="6.2" ry="6.8" fill="url(#${u}iris)"/>
        <circle cx="58.5" cy="76" r="3.6" fill="#120B08"/>
        <circle cx="61.8" cy="72" r="2.5" fill="#FFFFFF"/>
        <circle cx="55.5" cy="80" r="1.1" fill="#FFFFFF" opacity=".85"/>
      </g>
      <g class="m-eye">
        <ellipse cx="101.5" cy="76.5" rx="8.6" ry="9.4" fill="#171019"/>
        <ellipse cx="101.5" cy="77.5" rx="6.2" ry="6.8" fill="url(#${u}iris)"/>
        <circle cx="101.5" cy="76" r="3.6" fill="#120B08"/>
        <circle cx="104.8" cy="72" r="2.5" fill="#FFFFFF"/>
        <circle cx="98.5" cy="80" r="1.1" fill="#FFFFFF" opacity=".85"/>
      </g>
    `;

  const brows = isStrict
    ? `<path d="M45 60l20 6M115 60l-20 6" stroke="#3A2012" stroke-width="4.2" stroke-linecap="round"/>`
    : isThinking
    ? `<path d="M46 60q9-5.5 18-2" fill="none" stroke="#3A2012" stroke-width="3.6" stroke-linecap="round"/><path d="M96 63.5q9.5-1 19 1.5" fill="none" stroke="#3A2012" stroke-width="3.6" stroke-linecap="round"/>`
    : isHappy
    ? `<path d="M46 59q10-6.5 19-1M95 58q9.5-6 19 1" fill="none" stroke="#3A2012" stroke-width="3.4" stroke-linecap="round"/>`
    : `<path d="M48 61.5q9-3.5 17-1M95 60.5q9-3 17 1" fill="none" stroke="#4D2B17" stroke-width="2.8" stroke-linecap="round" opacity=".68"/>`;

  const teeth = `
    <rect x="74" y="96.5" width="5.4" height="8.5" rx="1.6" fill="#FFFFFF" stroke="#2D180C" stroke-width="1.4"/>
    <rect x="80.6" y="96.5" width="5.4" height="8.5" rx="1.6" fill="#FFFFFF" stroke="#2D180C" stroke-width="1.4"/>
  `;

  const mouth = isSpeaking
    ? `<ellipse class="m-mouth-talk" cx="80" cy="101.5" rx="10" ry="7.2" fill="#2A1214"/>${teeth}`
    : isHappy
    ? `<path d="M65 95.5q15 16.5 30 0z" fill="#2A1214" stroke="#23140B" stroke-width="2.6" stroke-linejoin="round"/>${teeth}`
    : isStrict
    ? `<path d="M68 100q12-4.2 24 0" fill="none" stroke="#23140B" stroke-width="3.6" stroke-linecap="round"/><rect x="74.5" y="99" width="4.8" height="5.8" rx="1.2" fill="#FFFFFF" stroke="#2D180C" stroke-width="1.2"/><rect x="80.7" y="99" width="4.8" height="5.8" rx="1.2" fill="#FFFFFF" stroke="#2D180C" stroke-width="1.2"/>`
    : isThinking
    ? `<path d="M70 98.5h20" stroke="#23140B" stroke-width="3.4" stroke-linecap="round"/>${teeth}`
    : `<path d="M68 95.5q6 5 12 0q6 5 12 0" fill="none" stroke="#23140B" stroke-width="2.8" stroke-linecap="round"/>${teeth}`;

  const fx = isStrict
    ? `<g class="m-fx-strict"><circle cx="134" cy="30" r="14" fill="#FF5454" stroke="#FFFFFF" stroke-width="3"/><path d="M134 22v9M134 36.5v.8" stroke="#FFFFFF" stroke-width="3.6" stroke-linecap="round"/></g>`
    : isThinking
    ? `<g class="m-fx-think"><circle cx="127" cy="38" r="4" fill="#C5F467"/><circle cx="137" cy="25" r="6" fill="#12B886"/><circle cx="119" cy="48" r="2.8" fill="#FFFFFF" opacity=".9"/></g>`
    : isHappy
    ? `<g class="m-fx-happy"><path d="M134 18l3.2 7.2L144 28l-6.8 3.2L134 38l-3.2-6.8L124 28l6.8-2.8z" fill="#C5F467"/><path d="M27 28l2.2 4.8L34 35l-4.8 2.2L27 42l-2.2-4.8L20 35l4.8-2.2z" fill="#12B886"/></g>`
    : isSpeaking
    ? `<g class="m-fx-wave"><path d="M135 66q9 10 0 20" fill="none" stroke="#12B886" stroke-width="3.8" stroke-linecap="round"/><path d="M143 58q14 18 0 36" fill="none" stroke="#C5F467" stroke-width="3" stroke-linecap="round" opacity=".8"/></g>`
    : '';

  return `<svg viewBox="0 0 160 160" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Бобёр Байт">
    <defs>
      <linearGradient id="${u}bg" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#8062FF"/>
        <stop offset="55%" stop-color="#4A32A8"/>
        <stop offset="100%" stop-color="#1D134E"/>
      </linearGradient>
      <radialGradient id="${u}glow" cx="50%" cy="40%" r="55%">
        <stop offset="0%" stop-color="#2AF5B8" stop-opacity=".28"/>
        <stop offset="100%" stop-color="#1D134E" stop-opacity="0"/>
      </radialGradient>
      <radialGradient id="${u}fur" cx="46%" cy="32%" r="65%">
        <stop offset="0%" stop-color="#C88A5E"/>
        <stop offset="68%" stop-color="#A1653E"/>
        <stop offset="100%" stop-color="#764427"/>
      </radialGradient>
      <radialGradient id="${u}muzzle" cx="50%" cy="35%" r="65%">
        <stop offset="0%" stop-color="#F6D5B8"/>
        <stop offset="100%" stop-color="#DDB08B"/>
      </radialGradient>
      <linearGradient id="${u}iris" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#23D59C"/>
        <stop offset="100%" stop-color="#0B6E55"/>
      </linearGradient>
      <linearGradient id="${u}hoodie" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#1AD19B"/>
        <stop offset="100%" stop-color="#0A8565"/>
      </linearGradient>
      <linearGradient id="${u}cup" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#232E5E"/>
        <stop offset="100%" stop-color="#0B112B"/>
      </linearGradient>
    </defs>

    <rect width="160" height="160" rx="40" fill="url(#${u}bg)"/>
    <rect width="160" height="160" rx="40" fill="url(#${u}glow)"/>

    <!-- Subtle code matrix accents -->
    <text x="16" y="34" font-family="monospace" font-weight="700" font-size="11" fill="#C5F467" opacity=".32">01</text>
    <text x="126" y="138" font-family="monospace" font-weight="700" font-size="11" fill="#1AD19B" opacity=".35">10</text>
    <circle cx="24" cy="116" r="10" fill="none" stroke="#C5F467" stroke-width="1.8" opacity=".2"/>

    <!-- Tech Hoodie -->
    <path d="M22 160c4-28 24-41 58-41s54 13 58 41z" fill="url(#${u}hoodie)"/>
    <path d="M46 121c8 15 20 22 34 22s26-7 34-22" fill="#0B1230" opacity=".22"/>
    <path d="M65 123v18M95 123v18" stroke="#C5F467" stroke-width="3.2" stroke-linecap="round"/>
    <circle cx="65" cy="142" r="2.6" fill="#C5F467"/>
    <circle cx="95" cy="142" r="2.6" fill="#C5F467"/>
    <!-- Code badge </> -->
    <rect x="61" y="132" width="38" height="17" rx="6" fill="#0B112B" stroke="#C5F467" stroke-width="1.6"/>
    <text x="80" y="144" text-anchor="middle" font-family="monospace" font-weight="800" font-size="10.5" fill="#C5F467">&lt;/&gt;</text>

    <!-- Shadow under head -->
    <ellipse cx="80" cy="119" rx="34" ry="8" fill="#0B112B" opacity=".35"/>

    <!-- Round cute beaver ears -->
    <circle cx="38" cy="48" r="13" fill="#8C5331"/>
    <circle cx="38" cy="48" r="7" fill="#5A311A"/>
    <circle cx="122" cy="48" r="13" fill="#8C5331"/>
    <circle cx="122" cy="48" r="7" fill="#5A311A"/>

    <!-- Studio headphones headband -->
    <path d="M32 76c0-29 20-48 48-48s48 19 48 48" fill="none" stroke="#0B112B" stroke-width="9" stroke-linecap="round"/>
    <path d="M32 76c0-29 20-48 48-48s48 19 48 48" fill="none" stroke="#1AD19B" stroke-width="5" stroke-linecap="round"/>

    <!-- Beaver head -->
    <g class="m-head">
      <ellipse cx="80" cy="80" rx="45" ry="41" fill="url(#${u}fur)"/>
      <!-- Hair tuft -->
      <path d="M68 41q6-11 14-3q5-7 10 3" fill="none" stroke="#6E3E22" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Soft muzzle -->
      <ellipse cx="80" cy="95" rx="28" ry="18.5" fill="url(#${u}muzzle)"/>
      <!-- Cheek highlights -->
      <ellipse cx="45" cy="90" rx="7.5" ry="4.5" fill="#FF9898" opacity="${isHappy ? '.55' : '.26'}"/>
      <ellipse cx="115" cy="90" rx="7.5" ry="4.5" fill="#FF9898" opacity="${isHappy ? '.55' : '.26'}"/>

      <!-- Headphone ear cups with neon ring -->
      <rect x="21" y="64" width="16" height="29" rx="7.5" fill="url(#${u}cup)" stroke="#C5F467" stroke-width="2.8"/>
      <rect x="25" y="70" width="3" height="17" rx="1.5" fill="#1AD19B" opacity=".8"/>
      <rect x="123" y="64" width="16" height="29" rx="7.5" fill="url(#${u}cup)" stroke="#C5F467" stroke-width="2.8"/>
      <rect x="132" y="70" width="3" height="17" rx="1.5" fill="#1AD19B" opacity=".8"/>

      <!-- Eyes & brows -->
      ${eyePair}
      ${brows}

      <!-- Big glossy beaver nose -->
      <ellipse cx="80" cy="86.5" rx="9.5" ry="6.2" fill="#3B2012"/>
      <ellipse cx="77" cy="84.5" rx="3.2" ry="1.6" fill="#FFFFFF" opacity=".62"/>

      <!-- Mouth & signature cute teeth -->
      ${mouth}
    </g>

    ${fx}
  </svg>`;
}

export function mascotSVG(kind, state = 'idle', size = 64) {
  const id = normalizeMascot(kind);
  const validState = ['idle', 'speaking', 'happy', 'thinking', 'strict'].includes(state) ? state : 'idle';
  const inner = id === 'bayt' ? baytSVG(validState) : pifagorSVG(validState);
  return `<span class="mascot-avatar mascot-${id} state-${validState}" style="--m-size:${Number(size) || 64}px" data-mascot="${id}" data-state="${validState}">${inner}</span>`;
}
