'use strict';
(function(){
var D=document,W=window;
function $(s,r){return (r||D).querySelector(s)}
function $$(s,r){return Array.prototype.slice.call((r||D).querySelectorAll(s))}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
var LS={get:function(k,d){try{var v=localStorage.getItem('bsp_'+k);return v==null?d:JSON.parse(v)}catch(e){return d}},set:function(k,v){try{localStorage.setItem('bsp_'+k,JSON.stringify(v))}catch(e){}},del:function(k){try{localStorage.removeItem('bsp_'+k)}catch(e){}}};
function fmt(n){return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g,' ')}
function clamp(v,a,b){return Math.max(a,Math.min(b,v))}
function on(root,ev,sel,fn){root.addEventListener(ev,function(e){var t=e.target.closest(sel);if(t&&root.contains(t))fn(e,t)})}
var Bus={m:{},on:function(k,f){(this.m[k]=this.m[k]||[]).push(f)},emit:function(k,d){(this.m[k]||[]).forEach(function(f){f(d)})}};
function rub(n){return fmt(n)+' \u20BD'}
var IC={
spark:'<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M18.5 15l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/>',
sigma:'<path d="M18 5H7l6 7-6 7h11"/>',
code:'<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13 4l-2 16"/>',
camera:'<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.4"/>',
check:'<path d="M4 12l5 5L20 7"/>',
checkCircle:'<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.6 2.6L16.5 9"/>',
shield:'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
list:'<path d="M8 6h13M8 12h13M8 18h13M3.5 6h.01M3.5 12h.01M3.5 18h.01"/>',
calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
chart:'<path d="M4 4v16h16"/><path d="M8 16v-5M12 16V8M16 16v-8"/>',
target:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
trophy:'<path d="M8 4h8v5a4 4 0 01-8 0zM8 5H5a3 3 0 003 4M16 5h3a3 3 0 01-3 4M12 13v4M8 21h8"/>',
repeat:'<path d="M17 2l4 4-4 4M21 6H8a5 5 0 00-5 5M7 22l-4-4 4-4M3 18h13a5 5 0 005-5"/>',
book:'<path d="M12 6c-2-1.5-5-2-8-2v14c3 0 6 .5 8 2 2-1.5 5-2 8-2V4c-3 0-6 .5-8 2zM12 6v14"/>',
clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
arrowR:'<path d="M4 12h16M13 5l7 7-7 7"/>',
arrowUp:'<path d="M12 20V4M5 11l7-7 7 7"/>',
menu:'<path d="M4 7h16M4 12h16M4 17h16"/>',
x:'<path d="M6 6l12 12M18 6L6 18"/>',
send:'<path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/>',
clip:'<path d="M21 12l-8.5 8.5a5 5 0 01-7-7L14 5a3.5 3.5 0 015 5l-8.5 8.5a2 2 0 01-3-3L15 8"/>',
refresh:'<path d="M21 12a9 9 0 11-2.6-6.4M21 3v6h-6"/>',
play:'<path d="M7 5l12 7-12 7z"/>',
bug:'<path d="M9 8a3 3 0 016 0v1H9zM7 13a5 5 0 0010 0v-2H7z"/><path d="M3 13h4M17 13h4M5 8l3 2M19 8l-3 2M5 19l3-3M19 19l-3-3"/>',
bulb:'<path d="M9 18h6M10 21h4M12 3a6 6 0 00-4 10.5c.8.7 1 1.5 1 2.5h6c0-1 .2-1.8 1-2.5A6 6 0 0012 3z"/>',
eye:'<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/>',
chevD:'<path d="M6 9l6 6 6-6"/>',
user:'<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
mail:'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
lock:'<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 018 0v4"/>',
flame:'<path d="M12 21a7 7 0 007-7c0-5-4-7-7-11-3 4-7 6-7 11a7 7 0 007 7z"/><path d="M12 21a3 3 0 003-3c0-2-1.5-3-3-5-1.5 2-3 3-3 5a3 3 0 003 3z"/>',
medal:'<circle cx="12" cy="15" r="5"/><path d="M8.5 10.5L6 3h4l2 5 2-5h4l-2.5 7.5"/>',
timer:'<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M9 2h6"/>',
home:'<path d="M3 11l9-8 9 8M5 10v10h14V10M10 20v-6h4v6"/>',
grid:'<path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z"/>',
msg:'<path d="M21 11.5a8.5 8.5 0 01-8.5 8.5H4l1.8-3.2A8.5 8.5 0 1121 11.5z"/><path d="M8.5 11.5h.01M12.5 11.5h.01M16.5 11.5h.01"/>',
search:'<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
settings:'<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M19.1 4.9L17 7M7 17l-2.1 2.1"/>',
logout:'<path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9"/>',
download:'<path d="M12 3v12M6 11l6 6 6-6M4 21h16"/>',
zap:'<path d="M13 2L4 14h6l-1 8 9-12h-6z"/>',
layers:'<path d="M12 3l9 5-9 5-9-5zM3 14l9 5 9-5"/>',
edit:'<path d="M12 20h9M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z"/>',
plus:'<path d="M12 5v14M5 12h14"/>',
minus:'<path d="M5 12h14"/>',
alert:'<path d="M12 3l10 18H2z"/><path d="M12 10v4M12 17.5h.01"/>',
info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
heart:'<path d="M12 21S4 14.5 4 8.8A4.8 4.8 0 0112 6a4.8 4.8 0 018 2.8C20 14.5 12 21 12 21z"/>',
wallet:'<path d="M20 7H5a2 2 0 010-4h13v4M20 7v13H5a2 2 0 01-2-2V5"/><path d="M16 13h.01"/>',
percent:'<path d="M19 5L5 19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
star:'<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
filter:'<path d="M4 5h16l-6 7v6l-4 2v-8z"/>',
external:'<path d="M14 4h6v6M20 4l-9 9M20 14v6H4V4h6"/>',
phone:'<path d="M5 3h4l2 5-2.5 1.5a12 12 0 006 6L16 13l5 2v4a2 2 0 01-2 2A17 17 0 013 5a2 2 0 012-2z"/>',
grad:'<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c0 1.5 2.7 3 6 3s6-1.5 6-3v-5M22 9v6"/>',
tri:'<path d="M3 20L12 4l9 16z"/><path d="M12 4v16"/>',
doc:'<path d="M6 2h9l5 5v15H6z"/><path d="M14 2v6h6M9 13h6M9 17h6"/>',
users:'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.5 3-5 6.5-5s5.7 1.5 6.5 5M16 4.6a3.5 3.5 0 010 6.8M18.5 15.4c1.6.8 2.7 2.2 3 4.6"/>',
robot:'<rect x="5" y="9" width="14" height="10" rx="2"/><path d="M12 5v4M9 13h.01M15 13h.01M9 16h6"/><circle cx="12" cy="4" r="1"/>',
ruble:'<path d="M8 21V4h6a4.5 4.5 0 010 9H6M6 17h8"/>'
};
function icon(n,c){return '<svg class="ic'+(c?' '+c:'')+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(IC[n]||IC.spark)+'</svg>'}
var S={user:LS.get('user',null),route:'/',cookies:LS.get('cookies',null),examHistory:LS.get('examHistory',null),diag:LS.get('diag',null)};
if(!S.examHistory){S.examHistory=[{d:'02.12.2026',t:'ЕГЭ',score:58,correct:3,total:5,dur:'8:12'},{d:'09.12.2026',t:'ЕГЭ',score:64,correct:3,total:5,dur:'7:40'},{d:'16.12.2026',t:'ОГЭ',score:71,correct:4,total:5,dur:'6:55'}];LS.set('examHistory',S.examHistory)}
var DIRS=[
{id:'math-profile',path:'/ege/math-profile',exam:'ЕГЭ',title:'Математика профильная',short:'Математика · профиль',desc:'Алгебра, геометрия, производные, задачи с параметрами',ic:'sigma',hue:'blue',tasks:168,topics:14,fmt:'19 заданий · 3 ч 55 мин'},
{id:'inf-ege',path:'/ege/informatics',exam:'ЕГЭ',title:'Информатика',short:'Информатика ЕГЭ',desc:'Python, алгоритмы, логика, системы счисления',ic:'code',hue:'violet',tasks:168,topics:14,fmt:'27 заданий · 3 ч 55 мин'},
{id:'math-oge',path:'/oge/math',exam:'ОГЭ',title:'Математика',short:'Математика ОГЭ',desc:'Алгебра, геометрия, функции, текстовые задачи',ic:'tri',hue:'amber',tasks:144,topics:12,fmt:'25 заданий · 3 ч 55 мин'},
{id:'inf-oge',path:'/oge/informatics',exam:'ОГЭ',title:'Информатика',short:'Информатика ОГЭ',desc:'Алгоритмы, программирование, электронные таблицы, логика',ic:'grid',hue:'coral',tasks:144,topics:12,fmt:'15 заданий · 2 ч 30 мин'}
];
var PROGRAMS={
'math-profile':[
{t:'Уравнения и неравенства',items:['Линейные и квадратные','Дробно-рациональные','Показательные','Логарифмические','Неравенства и системы','Метод интервалов']},
{t:'Тригонометрия',items:['Единичная окружность','Основные тождества','Тригонометрические уравнения','Отбор корней на промежутке']},
{t:'Производная и первообразная',items:['Правила дифференцирования','Уравнение касательной','Монотонность и экстремумы','Наибольшее и наименьшее значение','Прикладной смысл производной']},
{t:'Планиметрия',items:['Треугольники и подобие','Окружность и вписанные углы','Четырёхугольники','Площади и отношения']},
{t:'Стереометрия',items:['Призмы и пирамиды','Цилиндр, конус, шар','Сечения','Углы и расстояния в пространстве']},
{t:'Экономическая задача и параметры',items:['Вклады и кредиты','Задачи на оптимизацию','Уравнения с параметром','Неравенства с параметром']},
{t:'Теория чисел',items:['Делимость и остатки','Оценка и пример','Задачи на прогрессии']}],
'math-base':[
{t:'Числа и вычисления',items:['Дроби и проценты','Степени и корни','Округление с недостатком и избытком','Единицы измерения']},
{t:'Уравнения и неравенства',items:['Линейные','Квадратные','Простейшие показательные и логарифмические']},
{t:'Функции и графики',items:['Чтение графиков','Соответствие формул и графиков','Прямая и парабола']},
{t:'Геометрия',items:['Треугольники и четырёхугольники','Окружность','Площади фигур','Объёмы тел']},
{t:'Вероятность и статистика',items:['Классическая вероятность','Диаграммы и таблицы','Среднее и медиана']},
{t:'Практические задачи',items:['Планы и тарифы','Шины и разметка','Печи и участки','Задачи на проценты']}],
'inf-ege':[
{t:'Системы счисления',items:['Перевод между системами','Арифметика в разных основаниях','Поиск количества единиц и нулей']},
{t:'Логика',items:['Таблицы истинности','Логические выражения','Поиск по маске','Отрезки и множества (задание 15)']},
{t:'Алгоритмы и исполнители',items:['Редактор строк','Исполнитель с командами','Обработка чисел (перебор)']},
{t:'Программирование на Python',items:['Циклы и условия','Строки и списки','Перебор и оптимизация','Рекурсия']},
{t:'Данные и графы',items:['Таблицы и графы','Поиск путей','Электронные таблицы','Обработка файлов']},
{t:'Теория информации',items:['Кодирование и объём данных','Условие Фано','Скорость передачи']},
{t:'Игры и стратегии',items:['Задания 19–21','Выигрышные позиции','Дерево игры']}],
'math-oge':[
{t:'Числа и вычисления',items:['Дроби и степени','Числовая прямая','Оценка значений']},
{t:'Уравнения и неравенства',items:['Линейные и квадратные','Системы','Метод интервалов']},
{t:'Функции и графики',items:['Линейная функция','Парабола и гипербола','Чтение графиков']},
{t:'Текстовые задачи',items:['Движение','Работа','Проценты и сплавы']},
{t:'Геометрия',items:['Треугольники','Окружность','Площади','Подобие']},
{t:'Практико-ориентированные задачи',items:['План участка','Шины','План квартиры','Печи и листы']},
{t:'Вероятность и статистика',items:['Вероятность события','Таблицы и диаграммы','Прогрессии']}],
'inf-oge':[
{t:'Информация и кодирование',items:['Биты, байты, кодировки','Объём текста','Передача данных']},
{t:'Файлы и каталоги',items:['Маски файлов','Поиск в каталогах','Адресация в интернете']},
{t:'Логика и таблицы',items:['Высказывания','Круги Эйлера','Таблицы истинности']},
{t:'Алгоритмы и исполнители',items:['Исполнитель Робот','Чертёжник','Анализ алгоритмов']},
{t:'Программирование на Python',items:['Циклы и условия','Обработка чисел','Массивы']},
{t:'Электронные таблицы',items:['Формулы и функции','Диаграммы','Обработка данных']},
{t:'Создание документов',items:['Текстовый документ','Презентация по образцу']}]}
;
var FEATURES=[
{ic:'robot',t:'ИИ-репетитор',d:'Объясняет материал с учётом уровня ученика: от «совсем с нуля» до олимпиадных приёмов.',cls:'b-ai'},
{ic:'camera',t:'Решение по фотографии',d:'Распознаёт задания с фото и помогает разобраться в решении.',cls:'b-photo'},
{ic:'shield',t:'Проверка решений',d:'Находит ошибки и объясняет их причины, а не просто ставит «неверно».',cls:'b-check'},
{ic:'code',t:'Проверка кода',d:'Анализирует программы на Python и помогает исправлять ошибки.',cls:'b-code'},
{ic:'calendar',t:'Персональный план',d:'Формирует индивидуальную программу подготовки под цель и свободное время.',cls:'b-plan'},
{ic:'list',t:'Банк заданий',d:'624+ параметрических задания по 52 темам и 3 уровням сложности — по спецификациям ФИПИ.',cls:'b-bank'},
{ic:'timer',t:'Пробные экзамены',d:'Тренировка в формате ЕГЭ и ОГЭ: таймер, бланки, автопроверка.',cls:'b-exam'},
{ic:'chart',t:'Аналитика прогресса',d:'Отслеживание результатов и слабых тем по каждому предмету.',cls:'b-analytics'},
{ic:'refresh',t:'Работа над ошибками',d:'Автоматическое повторение неправильно решённых заданий.',cls:'b-mistakes'},
{ic:'book',t:'База теории',d:'Формулы, правила, алгоритмы и конспекты — всегда под рукой.',cls:'b-theory'},
{ic:'trophy',t:'Достижения',d:'Поддержание мотивации и регулярности занятий: серии, бейджи, цели.',cls:'b-award'},
{ic:'repeat',t:'Умное повторение',d:'Возвращение к ранее изученным темам точно вовремя, до того как забудешь.',cls:'b-repeat'}
];
var FAQ=[
['Как работает ИИ-репетитор?','ИИ анализирует ваш вопрос, уровень и историю ошибок, а затем объясняет материал простыми словами, даёт подсказки и подбирает похожие задания. Он не просто выдаёт ответ, а ведёт к решению по шагам.'],
['Можно ли подготовиться с нуля?','Да. Диагностика определит стартовый уровень, и план начнётся с базовых тем. Для старта с нуля есть упрощённая траектория с дополнительными повторениями и короткими занятиями.'],
['Какие предметы доступны?','На старте — профильная математика и информатика для ЕГЭ и ОГЭ. Всего 4 направления подготовки в одной подписке.'],
['Есть ли базовая математика?','Сейчас в каталоге профильная математика ЕГЭ, математика ОГЭ, информатика ЕГЭ и ОГЭ. Базовую математику планируем добавить отдельно.'],
['Можно ли одновременно готовиться к математике и информатике?','Да, оба предмета входят в одну подписку. Персональный план автоматически распределяет время между предметами с учётом ваших целей.'],
['Нужно ли устанавливать Python?','Нет. Код запускается прямо в браузере: встроенный редактор с подсветкой синтаксиса, консолью и проверкой на тестах.'],
['Можно ли запускать код прямо на сайте?','Да — попробуйте демо-редактор на этой странице. Поддерживаются циклы, условия, списки, строки и стандартные функции Python.'],
['Можно ли отправлять фотографии заданий?','Да. ИИ распознаёт текст и формулы с фотографии и помогает разобраться. На бесплатном тарифе количество проверок фото ограничено.'],
['Как проверяются развёрнутые решения?','ИИ анализирует логику по шагам, находит место первой ошибки и объясняет, почему шаг неверен. Спорные случаи помечаются как требующие самопроверки.'],
['Чем платформа отличается от ChatGPT?','Мы специализированы на ЕГЭ и ОГЭ: задания по актуальному формату, проверка по критериям, персональный план, пробники с таймером и аналитика прогресса. Универсальный чат-бот этого не даёт.'],
['Может ли ИИ ошибаться?','Да, как и любой ИИ. Поэтому платформа показывает ход рассуждений, чтобы вы могли перепроверить важные шаги, и просит отмечать неточные ответы — это улучшает проверку.'],
['Соответствуют ли задания актуальному формату экзаменов?','Задания строятся по собственным шаблонам команды по темам спецификаций ФИПИ. Тренировочные варианты (10 заданий за 30 мин или 18 заданий за 90 мин) не являются полным официальным КИМ — полный вариант в разработке.'],
['Как формируется индивидуальный план?','Из цели (экзамен и желаемый балл), результатов диагностики и свободного времени. План пересобирается еженедельно по вашим фактическим результатам.'],
['Можно ли заниматься со смартфона?','Да, интерфейс адаптирован под смартфоны и планшеты: чат, тренажёры, теория и пробники работают в мобильном браузере без установки приложений.'],
['Что входит в бесплатный тариф?','Диагностика, базовый план, доступ к стартовому банку заданий, 15 сообщений ИИ-репетитору и один тренировочный вариант.'],
['Какие ограничения действуют на использование ИИ?','Без регистрации на лендинге доступно 3 демо-сообщения. После бесплатной регистрации — 15 сообщений ИИ-репетитору. В PRO — 300 / 550 сообщений и 30 / 55 проверок 2-й части в месяц.'],
['Как отменить подписку?','По умолчанию доступ оплачивается разово за выбранный период — автоматических списаний нет. Если автопродление включено на тарифе, его можно отключить в один клик в личном кабинете («Подписка → Отменить»).'],
['Как вернуть деньги?','Отменить продление, отозвать реквизиты и подать электронное обращение за возвратом можно прямо в личном кабинете — без каких-либо порогов по объёму использованных лимитов. Возврат рассматривается в соответствии со ст. 32 Закона РФ «О защите прав потребителей» и ст. 782 ГК РФ; срок зачисления — 3–10 рабочих дней в зависимости от банка.'],
['Будут ли добавляться другие предметы?','Да. После запуска математики и информатики планируем физику и русский язык. Анонсы публикуем прямо на сайте и в личном кабинете.']
];
var PRICING={
single:[{m:1,total:890,price:890}],
periods:[{m:1,total:1490,price:1490},{m:3,total:4020,price:1340},{m:12,total:14300,price:1192}],
rows:[['Стоимость','0 ₽','890 ₽/мес. (1 предм.) · 1 490 ₽/мес. (2 предм.)'],['Математика','Ограниченно','Полный доступ с Котом Пифагором'],['Информатика','Ограниченно','Полный доступ с Бобром Байтом'],['ЕГЭ и ОГЭ','Да','Да'],['ИИ-репетитор','3 демо-сообщения · 15 после рег.','300 / 550 сообщений в мес.'],['Проверки 2-й части','—','30 / 55 в мес. + Бустер 190 ₽'],['Диагностика','Да','Да'],['Интерактивные лекции','1 тема целиком','Безлимит + быстрые ответы'],['Проверка кода','Ограниченно','Песочница + разбор'],['Персональный план','Базовый','Полный, с пересборкой'],['Банк заданий','Ограниченно','Полный доступ'],['Контрольные и повторения','1 тема','Без ограничений (интервалы)'],['Подробная статистика','—','Да и отчёты родителям']]};
var EXAMQ={
ege:[
{q:'Найдите корень уравнения log\u2082(x \u2212 1) = 3.',type:'text',ans:'9',expl:'По определению логарифма x \u2212 1 = 2\u00B3 = 8, значит x = 9.',topic:'Логарифмы'},
{q:'Вычислите: 2\u2075 \u00B7 2\u00B3 \u00F7 2\u2076.',type:'choice',opts:['2','4','8','16'],ans:1,expl:'При умножении степени складываются, при делении вычитаются: 2\u2078\u207B\u2076 = 2\u00B2 = 4.',topic:'Степени'},
{q:'Найдите значение производной функции f(x) = x\u00B3 \u2212 3x в точке x = 1.',type:'choice',opts:['0','1','\u22123','3'],ans:0,expl:'f\u2032(x) = 3x\u00B2 \u2212 3. Подставляем x = 1: 3 \u2212 3 = 0.',topic:'Производная'},
{q:'В прямоугольном треугольнике катеты равны 5 и 12. Найдите гипотенузу.',type:'text',ans:'13',expl:'По теореме Пифагора c = \u221A(25 + 144) = \u221A169 = 13.',topic:'Геометрия'},
{q:'Сколько целых решений имеет неравенство |x| \u2264 3?',type:'choice',opts:['3','5','6','7'],ans:3,expl:'Подходят \u22123, \u22122, \u22121, 0, 1, 2, 3 — всего 7 целых чисел.',topic:'Неравенства'}],
oge:[
{q:'Решите уравнение 5x \u2212 10 = 0.',type:'text',ans:'2',expl:'5x = 10, откуда x = 2.',topic:'Уравнения'},
{q:'Найдите 20% от 150.',type:'choice',opts:['20','25','30','35'],ans:2,expl:'150 \u00B7 0,2 = 30.',topic:'Проценты'},
{q:'Катеты прямоугольного треугольника равны 6 и 8. Найдите гипотенузу.',type:'text',ans:'10',expl:'c = \u221A(36 + 64) = \u221A100 = 10.',topic:'Геометрия'},
{q:'Найдите значение выражения 2\u2074 + 3\u00B2.',type:'choice',opts:['23','25','27','49'],ans:1,expl:'16 + 9 = 25.',topic:'Вычисления'},
{q:'Сколько байт в 1 Кбайт?',type:'choice',opts:['1000','1024','512','2048'],ans:1,expl:'В информатике 1 Кбайт = 2\u00B9\u2070 байт = 1024 байта.',topic:'Кодирование'}]};
var DASH={stats:{math:74,inf:82,solved:428,correct:86,streak:16,program:54},
series:{labels:['Сент','Окт','Ноя','Дек'],math:[52,58,66,74],inf:[60,67,75,82]},
plan:[{t:'Производная: касательная и экстремумы',s:'Математика',min:25,done:true},{t:'Системы счисления: перевод и арифметика',s:'Информатика',min:20,done:true},{t:'5 заданий №13 (стереометрия)',s:'Математика',min:30,done:false},{t:'Python: обработка чисел, перебор',s:'Информатика',min:25,done:false},{t:'Повторение ошибок за неделю',s:'Оба предмета',min:15,done:false},{t:'Мини-пробник: 5 заданий',s:'Математика',min:20,done:false}],
topicsMath:[['Уравнения и неравенства',92],['Производная',78],['Тригонометрия',64],['Планиметрия',71],['Стереометрия',48],['Параметры',33]],
topicsInf:[['Системы счисления',95],['Python: циклы',88],['Логика',81],['Рекурсия',57],['Теория игр',41],['Обработка файлов',66]],
bank:[{t:'Квадратное уравнение с параметром',s:'Математика',d:3,n:'№18'},{t:'Логарифмическое неравенство',s:'Математика',d:2,n:'№15'},{t:'Касательная к графику функции',s:'Математика',d:1,n:'№7'},{t:'Перевод чисел в системе счисления',s:'Информатика',d:1,n:'№14'},{t:'Перебор делителей на Python',s:'Информатика',d:2,n:'№25'},{t:'Таблицы истинности',s:'Информатика',d:1,n:'№2'},{t:'Стереометрия: угол между плоскостями',s:'Математика',d:3,n:'№14'},{t:'Рекурсивный алгоритм',s:'Информатика',d:2,n:'№11'}],
mistakes:[{t:'Знак при раскрытии скобок',s:'Математика',n:'3 ошибки'},{t:'Отбор корней тригонометрического уравнения',s:'Математика',n:'2 ошибки'},{t:'range(): граница не включается',s:'Информатика',n:'4 ошибки'},{t:'Целочисленное деление // vs /',s:'Информатика',n:'1 ошибка'}],
awards:[{ic:'flame',t:'Серия 14 дней',d:'Занимался две недели подряд',on:true},{ic:'zap',t:'Спринтер',d:'50 заданий за неделю',on:true},{ic:'target',t:'Снайпер',d:'20 верных ответов подряд',on:true},{ic:'code',t:'Кодер',d:'10 программ без ошибок',on:true},{ic:'sigma',t:'Алгебраист',d:'Закрыл тему «Уравнения»',on:true},{ic:'timer',t:'Марафонец',d:'Полный пробник за раз',on:false},{ic:'medal',t:'80+ на пробнике',d:'Набери 80 баллов',on:false},{ic:'trophy',t:'Сотка',d:'100 верных за месяц',on:false}]};
var DIAGQ={
math:[
{q:'Решите уравнение 2x \u2212 6 = 0.',opts:['x = 3','x = \u22123','x = 6','x = 0'],a:0,topic:'Уравнения',expl:'Переносим −6 вправо: 2x = 6, откуда x = 3.'},
{q:'Вычислите log\u2082 8.',opts:['2','3','4','8'],a:1,topic:'Логарифмы',expl:'2\u00B3 = 8, значит log\u2082 8 = 3.'},
{q:'Чему равна производная f(x) = x\u00B2?',opts:['x','2x','x\u00B2/2','2'],a:1,topic:'Производная',expl:'По правилу степени (x\u207F)\u2032 = n\u00B7x\u207F\u207B\u00B9 получаем 2x.'},
{q:'Катеты прямоугольного треугольника 3 и 4. Гипотенуза?',opts:['5','6','7','12'],a:0,topic:'Геометрия',expl:'По теореме Пифагора: \u221A(3\u00B2 + 4\u00B2) = \u221A25 = 5.'},
{q:'Сколько составляет 15% от 200?',opts:['15','30','45','20'],a:1,topic:'Практические задачи',expl:'200 \u00B7 0,15 = 30.'},
{q:'Решите уравнение x\u00B2 = 16.',opts:['x = 4','x = \u22124 и 4','x = 8','x = 16'],a:1,topic:'Уравнения',expl:'Уравнение имеет два корня: −4 и 4.'}],
math_oge:[
{q:'Решите уравнение 2x \u2212 6 = 0.',opts:['x = 3','x = \u22123','x = 6','x = 0'],a:0,topic:'Уравнения',expl:'Переносим −6 вправо: 2x = 6, откуда x = 3.'},
{q:'Вычислите: 2\u2075 \u00F7 2\u00B2.',opts:['4','6','8','16'],a:2,topic:'Степени и корни',expl:'При делении показатели вычитаются: 2\u2075\u207B\u00B2 = 2\u00B3 = 8.'},
{q:'Катеты прямоугольного треугольника 3 и 4. Гипотенуза?',opts:['5','6','7','12'],a:0,topic:'Геометрия',expl:'По теореме Пифагора: \u221A(3\u00B2 + 4\u00B2) = \u221A25 = 5.'},
{q:'Сколько составляет 15% от 200?',opts:['15','30','45','20'],a:1,topic:'Практические задачи',expl:'200 \u00B7 0,15 = 30.'},
{q:'Решите уравнение x\u00B2 = 16.',opts:['x = 4','x = \u22124 и 4','x = 8','x = 16'],a:1,topic:'Уравнения',expl:'Уравнение имеет два корня: −4 и 4.'}],
inf:[
{q:'Чему равно 1011\u2082 в десятичной системе?',opts:['9','11','13','15'],a:1,topic:'Системы счисления',expl:'1\u00B78 + 0\u00B74 + 1\u00B72 + 1\u00B71 = 11.'},
{q:'Что выведет print(7 % 3)?',opts:['1','2','3','0'],a:0,topic:'Python',expl:'Оператор % возвращает остаток от деления: 7 = 2\u00B73 + 1, поэтому остаток равен 1.'},
{q:'Сколько байт в 2 Кбайт?',opts:['1024','2000','2048','512'],a:2,topic:'Кодирование',expl:'В информатике 1 Кбайт = 1024 байта, значит 2 Кбайт = 2048 байт.'},
{q:'Логическое И: 1 \u2227 0 =',opts:['1','0','10','Ошибка'],a:1,topic:'Логика',expl:'Логическое И истинно только когда оба операнда равны 1.'},
{q:'Сколько итераций у for i in range(3)?',opts:['3: i = 0, 1, 2','3: i = 1, 2, 3','2','Бесконечно'],a:0,topic:'Алгоритмы',expl:'range(3) генерирует числа 0, 1, 2 — всего 3 итерации.'},
{q:'Чему равно 10 // 3 в Python?',opts:['3.33','3','1','0'],a:1,topic:'Python',expl:'Оператор // выполняет целочисленное деление: 10 // 3 = 3.'}]};
function plural(n,a,b,c){var m=Math.abs(n)%100,k=m%10;if(m>10&&m<20)return c;if(k>1&&k<5)return b;if(k===1)return a;return c}
/* ---------- Python subset interpreter ---------- */
function PyError(line,msg){this.line=line;this.message=msg}
function pyRun(src){
var out=[],steps=0,MAXSTEPS=300000,MAXOUT=600;
function err(line,msg){throw new PyError(line,msg)}
function tick(line){steps++;if(steps>MAXSTEPS)err(line||0,'Слишком много шагов — похоже на бесконечный цикл')}
function toks(s,line){
 var t=[],i=0,n=s.length;
 function isIdS(c){return /[A-Za-zА-Яа-яЁё_]/.test(c)}
 function isId(c){return /[A-Za-z0-9А-Яа-яЁё_]/.test(c)}
 while(i<n){
  var c=s.charAt(i);
  if(c===' '||c==='\t'){i++;continue}
  if(c==='#')break;
  if((c==='f'||c==='F')&&(s.charAt(i+1)==='"'||s.charAt(i+1)==="'")){
   var q=s.charAt(i+1),j=i+2,parts=[],cur='';
   while(j<n&&s.charAt(j)!==q){
    if(s.charAt(j)==='{'){
     if(s.charAt(j+1)==='{'){cur+='{';j+=2;continue}
     parts.push({t:'lit',v:cur});cur='';var dep=1,ex='';j++;
     while(j<n&&dep>0){var ch=s.charAt(j);if(ch==='{')dep++;if(ch==='}'){dep--;if(dep===0)break}ex+=ch;j++}
     if(dep>0)err(line,'Незакрытая { в f-строке');
     parts.push({t:'ex',v:ex});j++;
    }else{cur+=s.charAt(j);j++}
   }
   if(j>=n)err(line,'Незакрытая строка');
   parts.push({t:'lit',v:cur});t.push({t:'fstr',v:parts});i=j+1;continue;
  }
  if(c==='"'||c==="'"){
   var j2=i+1,str='';
   while(j2<n&&s.charAt(j2)!==c){if(s.charAt(j2)==='\\'){var nx=s.charAt(j2+1);str+=nx==='n'?'\n':nx==='t'?'\t':nx;j2+=2}else{str+=s.charAt(j2);j2++}}
   if(j2>=n)err(line,'Незакрытая строка');
   t.push({t:'str',v:str});i=j2+1;continue;
  }
  if(/[0-9]/.test(c)){var j3=i;while(j3<n&&/[0-9.]/.test(s.charAt(j3)))j3++;var num=s.slice(i,j3);if((num.match(/\./g)||[]).length>1)err(line,'Некорректное число «'+num+'»');t.push({t:'num',v:parseFloat(num)});i=j3;continue}
  if(isIdS(c)){var j4=i;while(j4<n&&isId(s.charAt(j4)))j4++;t.push({t:'name',v:s.slice(i,j4)});i=j4;continue}
  if(s.substr(i,3)==='//='){t.push({t:'op',v:'//='});i+=3;continue}
  var two=s.substr(i,2);
  if(['==','!=','<=','>=','//','**','+=','-=','*=','/=','%='].indexOf(two)>=0){t.push({t:'op',v:two});i+=2;continue}
  if('+-*/%<>=(),:[].'.indexOf(c)>=0){t.push({t:'op',v:c});i++;continue}
  err(line,'Непонятный символ «'+c+'»');
 }
 return t;
}
function parseExpr(ts,line){
 var p=0;
 var BP={'or':1,'and':2,'==':4,'!=':4,'<':4,'>':4,'<=':4,'>=':4,'in':4,'notin':4,'+':5,'-':5,'*':6,'/':6,'//':6,'%':6,'**':8};
 function peek(){return ts[p]}
 function next(){return ts[p++]}
 function expect(v){var t=next();if(!t||t.v!==v)err(line,'Ожидалось «'+v+'»')}
 function ex(minBp){
  var t=next();if(!t)err(line,'Ожидалось выражение');
  var L;
  if(t.t==='num')L={k:'num',v:t.v};
  else if(t.t==='str')L={k:'str',v:t.v};
  else if(t.t==='fstr')L={k:'fstr',v:t.v.map(function(pt){return pt.t==='lit'?{k:'str',v:pt.v}:parseExpr(toks(pt.v,line),line)})};
  else if(t.t==='name'){
   if(t.v==='True')L={k:'bool',v:true};
   else if(t.v==='False')L={k:'bool',v:false};
   else if(t.v==='None')L={k:'none'};
   else if(t.v==='not')L={k:'un',op:'not',a:ex(3)};
   else L={k:'name',v:t.v};
  }
  else if(t.t==='op'&&t.v==='-')L={k:'un',op:'-',a:ex(7)};
  else if(t.t==='op'&&t.v==='+')L=ex(7);
  else if(t.t==='op'&&t.v==='('){L=ex(0);expect(')')}
  else if(t.t==='op'&&t.v==='['){
   var items=[];
   if(!(peek()&&peek().t==='op'&&peek().v===']')){
    items.push(ex(0));
    while(peek()&&peek().t==='op'&&peek().v===','){next();if(peek()&&peek().v===']')break;items.push(ex(0))}
   }
   expect(']');L={k:'list',v:items};
  }
  else err(line,'Не удалось разобрать выражение');
  while(true){
   var t2=peek();
   if(t2&&t2.t==='op'&&t2.v==='('){
    next();var args=[];
    if(!(peek()&&peek().t==='op'&&peek().v===')')){
     args.push(ex(0));
     while(peek()&&peek().t==='op'&&peek().v===','){next();if(peek()&&peek().v===')')break;args.push(ex(0))}
    }
    expect(')');L={k:'call',fn:L,args:args};
   }
   else if(t2&&t2.t==='op'&&t2.v==='['){next();var ix=ex(0);expect(']');L={k:'index',obj:L,idx:ix}}
   else if(t2&&t2.t==='op'&&t2.v==='.'){next();var nm=next();if(!nm||nm.t!=='name')err(line,'Ожидалось имя после точки');L={k:'attr',obj:L,name:nm.v}}
   else break;
  }
  while(true){
   var t3=peek();if(!t3)break;
   var op=null;
   if(t3.t==='name'&&(t3.v==='or'||t3.v==='and'||t3.v==='in'))op=t3.v;
   else if(t3.t==='name'&&t3.v==='not'&&ts[p+1]&&ts[p+1].v==='in')op='notin';
   else if(t3.t==='op'&&BP[t3.v]!==undefined)op=t3.v;
   if(op===null)break;
   var bp=BP[op];if(bp<minBp)break;
   next();if(op==='notin')next();
   var R=ex(op==='**'?bp:bp+1);
   L={k:'bin',op:op,a:L,b:R};
  }
  return L;
 }
 var e=ex(0);
 if(p<ts.length)err(line,'Лишние символы в конце выражения');
 return e;
}
function parseProgram(src){
 var lines=src.replace(/\t/g,'    ').split('\n'),idx=0;
 function nextLine(){
  while(idx<lines.length){var raw=lines[idx],t=raw.trim();if(t===''||t.charAt(0)==='#'){idx++;continue}return {text:t,indent:raw.length-raw.replace(/^ */,'').length,line:idx+1}}
  return null;
 }
 function blockAt(ind){
  var list=[];
  while(true){var l=nextLine();if(!l||l.indent<ind)break;if(l.indent>ind)err(l.line,'Неожиданный отступ');list.push(stmt(l))}
  return list;
 }
 function stmt(l){
  idx++;
  var text=l.text;
  if(/^(def|class|import|from|try|except|finally|with|lambda|global|return|yield)\b/.test(text))err(l.line,'Эта конструкция пока не поддерживается в демо-редакторе');
  if(text==='break')return {k:'break',line:l.line};
  if(text==='continue')return {k:'continue',line:l.line};
  if(text==='pass')return {k:'pass',line:l.line};
  if(/^(for|while|if|elif|else)\b/.test(text)){
   if(text.charAt(text.length-1)!==':')err(l.line,'Ожидалось двоеточие «:» в конце строки');
   var head=text.slice(0,-1).trim(),node;
   if(/^for\b/.test(head)){
    var m=head.match(/^for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+(.+)$/);
    if(!m)err(l.line,'Формат цикла: for i in range(...)');
    node={k:'for',name:m[1],iter:parseExpr(toks(m[2],l.line),l.line),line:l.line};
   }else if(/^while\b/.test(head)){
    node={k:'while',cond:parseExpr(toks(head.slice(5),l.line),l.line),line:l.line};
   }else if(head==='else'){
    node={k:'elsebody',line:l.line};
   }else{
    var kw=/^elif\b/.test(head)?'elif':'if';
    node={k:'if',cond:parseExpr(toks(head.slice(kw.length),l.line),l.line),line:l.line,orelse:null};
   }
   var child=nextLine();
   if(!child||child.indent<=l.indent)err(l.line,'После «:» нужен блок с отступом (4 пробела)');
   node.body=blockAt(child.indent);
   if(node.k==='if'){
    var n2=nextLine();
    if(n2&&n2.indent===l.indent&&/^elif\b/.test(n2.text))node.orelse=[stmt(n2)];
    else if(n2&&n2.indent===l.indent&&/^else\s*:$/.test(n2.text))node.orelse=stmt(n2).body;
   }
   return node;
  }
  var ts=toks(text,l.line),depth=0,eq=-1,aug=null;
  for(var i=0;i<ts.length;i++){
   var t=ts[i];
   if(t.t!=='op')continue;
   if(t.v==='('||t.v==='[')depth++;
   else if(t.v===')'||t.v===']')depth--;
   else if(depth===0){
    if(t.v==='='){eq=i;break}
    if(['+=','-=','*=','/=','//=','%='].indexOf(t.v)>=0){eq=i;aug=t.v;break}
   }
  }
  if(eq>=0){
   if(eq===0)err(l.line,'Слева от «'+(aug||'=')+'» должна быть переменная');
   var target=parseExpr(ts.slice(0,eq),l.line);
   if(target.k!=='name'&&target.k!=='index')err(l.line,'Присваивать можно переменной или элементу списка');
   if(eq===ts.length-1)err(l.line,'После «'+(aug||'=')+'» нужно выражение');
   return {k:aug?'aug':'assign',target:target,e:parseExpr(ts.slice(eq+1),l.line),op:aug,line:l.line};
  }
  return {k:'expr',e:parseExpr(ts,l.line),line:l.line};
 }
 var prog=blockAt(0);
 if(!prog.length)err(1,'Пустая программа — напишите хотя бы одну строку');
 return prog;
}
function typeName(v){return v===null?'None':typeof v==='number'?'число':typeof v==='string'?'строка':Array.isArray(v)?'список':typeof v==='boolean'?'логическое значение':'значение'}
function truthy(v){if(v===null||v===false||v===0||v==='')return false;if(Array.isArray(v)&&v.length===0)return false;return true}
function pyStr(v){
 if(v===null)return 'None';
 if(v===true)return 'True';
 if(v===false)return 'False';
 if(Array.isArray(v))return '['+v.map(pyRepr).join(', ')+']';
 if(typeof v==='number'){if(Number.isInteger(v))return String(v);return String(Math.round(v*1e10)/1e10)}
 return String(v);
}
function pyRepr(v){return typeof v==='string'?"'"+v+"'":pyStr(v)}
function pyEq(a,b){
 if(Array.isArray(a)&&Array.isArray(b))return a.length===b.length&&a.every(function(x,i){return pyEq(x,b[i])});
 return a===b;
}
function nums(a,b,line,op){if(typeof a!=='number'||typeof b!=='number')err(line,'Операция «'+op+'» требует числа, а не '+typeName(a)+' и '+typeName(b))}
function binop(op,a,b,line){
 switch(op){
  case '+':
   if(typeof a==='number'&&typeof b==='number')return a+b;
   if(typeof a==='string'&&typeof b==='string')return a+b;
   if(Array.isArray(a)&&Array.isArray(b))return a.concat(b);
   err(line,'Нельзя сложить '+typeName(a)+' и '+typeName(b));break;
  case '-':nums(a,b,line,'-');return a-b;
  case '*':
   if(typeof a==='number'&&typeof b==='number')return a*b;
   if(typeof a==='string'&&typeof b==='number'){if(a.length*b>10000)err(line,'Слишком длинная строка');return new Array(Math.max(0,Math.floor(b))+1).join(a)}
   if(typeof a==='number'&&typeof b==='string')return binop('*',b,a,line);
   err(line,'Нельзя умножить '+typeName(a)+' на '+typeName(b));break;
  case '/':nums(a,b,line,'/');if(b===0)err(line,'Деление на ноль');return a/b;
  case '//':nums(a,b,line,'//');if(b===0)err(line,'Целочисленное деление на ноль');return Math.floor(a/b);
  case '%':
   if(typeof a==='number'&&typeof b==='number'){if(b===0)err(line,'Остаток от деления на ноль');return ((a%b)+b)%b}
   err(line,'Операция % в демо поддерживается только для чисел');break;
  case '**':nums(a,b,line,'**');return Math.pow(a,b);
  case '==':return pyEq(a,b);
  case '!=':return !pyEq(a,b);
  case '<':case '>':case '<=':case '>=':
   if(!((typeof a==='number'&&typeof b==='number')||(typeof a==='string'&&typeof b==='string')))err(line,'Сравнивать можно числа или строки');
   return op==='<'?a<b:op==='>'?a>b:op==='<='?a<=b:a>=b;
  case 'in':
   if(Array.isArray(b))return b.some(function(x){return pyEq(x,a)});
   if(typeof b==='string')return b.indexOf(String(a))>=0;
   err(line,'Оператор in требует список или строку');break;
  case 'notin':return !binop('in',a,b,line);
 }
 err(line,'Неизвестная операция '+op);
}
var BUILTINS={print:1,range:1,len:1,sum:1,int:1,str:1,float:1,abs:1,min:1,max:1,round:1,sorted:1,bool:1,list:1};
function callBuiltin(name,args,line){
 switch(name){
  case 'print':
   out.push(args.map(pyStr).join(' '));
   if(out.length>MAXOUT)err(line,'Слишком много вывода (более '+MAXOUT+' строк)');
   return null;
  case 'range':
   if(args.length<1||args.length>3)err(line,'range() принимает от 1 до 3 аргументов');
   args.forEach(function(a){if(typeof a!=='number'||!Number.isInteger(a))err(line,'Аргументы range() должны быть целыми числами')});
   var a0=args.length===1?0:args[0],a1=args.length===1?args[0]:args[1],st=args.length===3?args[2]:1;
   if(st===0)err(line,'Шаг range() не может быть 0');
   var len=Math.max(0,Math.ceil((a1-a0)/st));
   if(len>100000)err(line,'range() слишком большой для демо (максимум 100 000 элементов)');
   var arr=[];for(var i=0;i<len;i++)arr.push(a0+i*st);
   return arr;
  case 'len':
   if(Array.isArray(args[0])||typeof args[0]==='string')return args[0].length;
   err(line,'len() работает со списком или строкой');break;
  case 'sum':
   if(!Array.isArray(args[0]))err(line,'sum() принимает список');
   return args[0].reduce(function(s,x){if(typeof x!=='number')err(line,'sum() требует список чисел');return s+x},0);
  case 'int':
   if(typeof args[0]==='number')return Math.trunc(args[0]);
   if(typeof args[0]==='string'){var base=args.length>1?args[1]:10;var v=parseInt(args[0].trim(),base);if(isNaN(v))err(line,'Не удалось преобразовать «'+args[0]+'» в int');return v}
   if(typeof args[0]==='boolean')return args[0]?1:0;
   err(line,'int() не понимает '+typeName(args[0]));break;
  case 'float':var f=parseFloat(args[0]);if(isNaN(f))err(line,'Не удалось преобразовать в float');return f;
  case 'str':return pyStr(args[0]);
  case 'abs':nums(args[0],0,line,'abs');return Math.abs(args[0]);
  case 'min':case 'max':
   var xs=args.length===1&&Array.isArray(args[0])?args[0]:args;
   if(!xs.length)err(line,name+'() требует непустой список');
   return xs.reduce(function(m,x){return (name==='min'?x<m:x>m)?x:m});
  case 'round':nums(args[0],0,line,'round');return Math.round(args[0]);
  case 'sorted':
   if(!Array.isArray(args[0]))err(line,'sorted() принимает список');
   return args[0].slice().sort(function(a,b){return a<b?-1:a>b?1:0});
  case 'bool':return truthy(args[0]);
  case 'list':
   if(Array.isArray(args[0]))return args[0].slice();
   if(typeof args[0]==='string')return args[0].split('');
   err(line,'list() принимает список или строку');break;
 }
 err(line,'Функция '+name+' не поддерживается');
}
function evalExpr(nd,env,line){
 switch(nd.k){
  case 'num':case 'str':case 'bool':return nd.v;
  case 'none':return null;
  case 'list':return nd.v.map(function(x){return evalExpr(x,env,line)});
  case 'fstr':return nd.v.map(function(x){return x.k==='str'?x.v:pyStr(evalExpr(x,env,line))}).join('');
  case 'name':
   if(Object.prototype.hasOwnProperty.call(env,nd.v))return env[nd.v];
   if(BUILTINS[nd.v])return {builtin:nd.v};
   err(line,'Имя «'+nd.v+'» не определено');break;
  case 'un':
   var v=evalExpr(nd.a,env,line);
   if(nd.op==='not')return !truthy(v);
   if(typeof v!=='number')err(line,'Унарный минус требует число');
   return -v;
  case 'bin':
   if(nd.op==='and'){var a=evalExpr(nd.a,env,line);return truthy(a)?evalExpr(nd.b,env,line):a}
   if(nd.op==='or'){var a2=evalExpr(nd.a,env,line);return truthy(a2)?a2:evalExpr(nd.b,env,line)}
   return binop(nd.op,evalExpr(nd.a,env,line),evalExpr(nd.b,env,line),line);
  case 'index':
   var obj=evalExpr(nd.obj,env,line),ix=evalExpr(nd.idx,env,line);
   if(!Array.isArray(obj)&&typeof obj!=='string')err(line,'Индекс применяется к списку или строке');
   if(typeof ix!=='number'||!Number.isInteger(ix))err(line,'Индекс должен быть целым числом');
   if(ix<0)ix=obj.length+ix;
   if(ix<0||ix>=obj.length)err(line,'Индекс вне диапазона');
   return Array.isArray(obj)?obj[ix]:obj.charAt(ix);
  case 'attr':
   var o=evalExpr(nd.obj,env,line);
   if(Array.isArray(o)&&nd.name==='append')return {method:'append',arr:o};
   err(line,'У объекта нет свойства «'+nd.name+'» (в демо доступен append у списка)');break;
  case 'call':
   var args=nd.args.map(function(x){return evalExpr(x,env,line)});
   if(nd.fn.k==='name'&&BUILTINS[nd.fn.v]&&!Object.prototype.hasOwnProperty.call(env,nd.fn.v))return callBuiltin(nd.fn.v,args,line);
   var fn=evalExpr(nd.fn,env,line);
   if(fn&&fn.method==='append'){if(args.length!==1)err(line,'append() принимает 1 аргумент');fn.arr.push(args[0]);return null}
   if(fn&&fn.builtin)return callBuiltin(fn.builtin,args,line);
   err(line,'Это не функция, её нельзя вызвать');break;
 }
 err(line,'Не удалось вычислить выражение');
}
function setTarget(tg,v,env,line){
 if(tg.k==='name'){env[tg.v]=v;return}
 var obj=evalExpr(tg.obj,env,line),ix=evalExpr(tg.idx,env,line);
 if(!Array.isArray(obj))err(line,'Присваивать по индексу можно только списку');
 if(ix<0)ix=obj.length+ix;
 if(ix<0||ix>=obj.length)err(line,'Индекс вне диапазона');
 obj[ix]=v;
}
function execBlock(list,env){list.forEach(function(s){execStmt(s,env)})}
function execStmt(s,env){
 tick(s.line);
 switch(s.k){
  case 'expr':evalExpr(s.e,env,s.line);break;
  case 'assign':setTarget(s.target,evalExpr(s.e,env,s.line),env,s.line);break;
  case 'aug':
   var old=evalExpr(s.target,env,s.line);
   setTarget(s.target,binop(s.op.slice(0,-1),old,evalExpr(s.e,env,s.line),s.line),env,s.line);break;
  case 'for':
   var it=evalExpr(s.iter,env,s.line);
   if(!Array.isArray(it))err(s.line,'Перебирать можно range() или список');
   for(var i=0;i<it.length;i++){
    tick(s.line);env[s.name]=it[i];
    try{execBlock(s.body,env)}catch(e){if(e&&e.sig==='break')break;if(e&&e.sig==='continue')continue;throw e}
   }
   break;
  case 'while':
   var guard=0;
   while(truthy(evalExpr(s.cond,env,s.line))){
    tick(s.line);if(++guard>100000)err(s.line,'Похоже на бесконечный цикл');
    try{execBlock(s.body,env)}catch(e){if(e&&e.sig==='break')break;if(e&&e.sig==='continue')continue;throw e}
   }
   break;
  case 'if':
   if(truthy(evalExpr(s.cond,env,s.line)))execBlock(s.body,env);
   else if(s.orelse)execBlock(s.orelse,env);
   break;
  case 'elsebody':execBlock(s.body,env);break;
  case 'break':throw {sig:'break'};
  case 'continue':throw {sig:'continue'};
  case 'pass':break;
 }
}
try{
 var prog=parseProgram(src),env={};
 execBlock(prog,env);
 return {ok:true,out:out,steps:steps};
}catch(e){
 if(e instanceof PyError)return {ok:false,out:out,err:{line:e.line,msg:e.message},steps:steps};
 if(e&&e.sig)return {ok:false,out:out,err:{line:0,msg:'«'+e.sig+'» вне цикла'},steps:steps};
 return {ok:false,out:out,err:{line:0,msg:'Внутренняя ошибка интерпретатора'},steps:steps};
}
}
/* ---------- python syntax highlight ---------- */
function pyHl(code){
var KW={'for':1,'in':1,'if':1,'elif':1,'else':1,'while':1,'break':1,'continue':1,'pass':1,'and':1,'or':1,'not':1,'True':1,'False':1,'None':1,'def':1,'return':1,'import':1,'from':1,'as':1,'with':1,'try':1,'except':1,'lambda':1,'global':1,'class':1};
var BI={'print':1,'range':1,'len':1,'sum':1,'int':1,'str':1,'float':1,'abs':1,'min':1,'max':1,'round':1,'sorted':1,'bool':1,'list':1,'input':1};
return code.split('\n').map(function(ln){
 var res='',i=0,n=ln.length;
 while(i<n){
  var c=ln.charAt(i);
  if(c==='#'){res+='<span class="tk-c">'+esc(ln.slice(i))+'</span>';break}
  if(c==='"'||c==="'"||((c==='f'||c==='F')&&(ln.charAt(i+1)==='"'||ln.charAt(i+1)==="'"))){
   var st=(c==='f'||c==='F')?i+2:i+1,q=ln.charAt(st-1),j=st;
   while(j<n&&ln.charAt(j)!==q){if(ln.charAt(j)==='\\')j++;j++}
   j=Math.min(j+1,n);
   res+='<span class="tk-s">'+esc(ln.slice(i,j))+'</span>';i=j;continue;
  }
  if(/[A-Za-zА-Яа-яЁё_]/.test(c)){
   var j2=i;while(j2<n&&/[A-Za-z0-9А-Яа-яЁё_]/.test(ln.charAt(j2)))j2++;
   var w=ln.slice(i,j2);
   res+=KW[w]?'<span class="tk-k">'+w+'</span>':BI[w]?'<span class="tk-b">'+w+'</span>':esc(w);
   i=j2;continue;
  }
  if(/[0-9]/.test(c)){var j3=i;while(j3<n&&/[0-9.]/.test(ln.charAt(j3)))j3++;res+='<span class="tk-n">'+ln.slice(i,j3)+'</span>';i=j3;continue}
  if('+-*/%=<>!(),:[]'.indexOf(c)>=0){res+='<span class="tk-o">'+esc(c)+'</span>';i++;continue}
  res+=esc(c);i++;
 }
 return res;
}).join('\n');
}
/* ---------- AI chat data ---------- */
var CHAT={
math:{
 greet:'Привет! Я Кот Пифагор («Пиф»), ИИ-репетитор по математике «без Шпор» 🐱 Объясняю по шагам: чертежи, знаки, ОДЗ и пифагоровы тройки. Выбери пример ниже или задай свой вопрос.',
 examples:['Объясни логарифмы простыми словами','Научи решать квадратные уравнения','Помоги разобраться с производными','Проверь моё решение','Дай задание из профильной математики'],
 rules:[[/шпор|шпаргалк|списат|дай ответ|реши за меня/,'nocheat'],[/логарифм/,'logs'],[/квадратн|дискриминант|виет/,'quad'],[/производн|экстремум|минимум|максимум/,'deriv'],[/провер/,'check'],[/задани|задач|потренир|практик/,'task'],[/геометр|треугольн|пифагор|гипотенуз/,'geo'],[/привет|здравств|hi|hello/,'hi'],[/уравнени/,'quad']],
 A:{
 nocheat:{blocks:[
  {t:'p',h:'<b>Мяу, без шпор!</b> Списать я не дам — зато за пару минут разберём так, что формула сама запомнится.'},
  {t:'tip',h:'Краткую памятку откроем только перед самим экзаменом. Скажи, на каком шаге застрял — начнём с наводящего вопроса!'}],
  simpler:[{t:'p',h:'Шпаргалки в портфель не кладём: у меня лапки только для чертежей и честных решений. Что известно из условия?'}],
  hint:'Выпиши «Дано» и «Найти» — разберём первый шаг вместе.',
  similar:{h:'Разминка без шпор: решите уравнение 2x − 6 = 0.',ans:'3',expl:'2x = 6 → x = 3.'}},
 logs:{blocks:[
  {t:'p',h:'Логарифм — это ответ на вопрос: <b>«в какую степень возвести основание, чтобы получить число?»</b>'},
  {t:'f',h:'log<sub>a</sub> b = c &nbsp;⟺&nbsp; a<sup>c</sup> = b'},
  {t:'steps',items:['log<sub>2</sub> 8 = 3, потому что 2<sup>3</sup> = 8','log<sub>10</sub> 100 = 2, потому что 10<sup>2</sup> = 100','log<sub>3</sub> 1 = 0, потому что 3<sup>0</sup> = 1']},
  {t:'p',h:'Три свойства, которые решают половину экзаменационных заданий:'},
  {t:'steps',items:['log(xy) = log x + log y','log(x / y) = log x − log y','log x<sup>n</sup> = n · log x']},
  {t:'tip',h:'Всегда начинай с ОДЗ: аргумент логарифма строго больше нуля, основание > 0 и ≠ 1.'}],
  simpler:[{t:'p',h:'Представь: «2 в какой степени даст 8?». Ответ — 3. Вот это и есть log<sub>2</sub> 8. Логарифм просто спрашивает про степень, ничего страшнее 🙂'}],
  hint:'Спроси себя: «основание в какой степени даёт это число?». Если число — точная степень основания, ответ находится устно.',
  similar:{h:'Вычислите log<sub>3</sub> 81.',ans:'4',expl:'3⁴ = 81, значит log₃ 81 = 4.'}},
 quad:{blocks:[
  {t:'p',h:'Любое квадратное уравнение <b>ax² + bx + c = 0</b> решается через дискриминант — это универсальный алгоритм.'},
  {t:'f',h:'D = b<sup>2</sup> − 4ac,&nbsp;&nbsp; x = <span class="fr"><span>−b ± √D</span><span>2a</span></span>'},
  {t:'steps',items:['D &gt; 0 — два корня, D = 0 — один, D &lt; 0 — корней нет','Пример: x² − 5x + 6 = 0 → D = 25 − 24 = 1','x = (5 ± 1) / 2 → x₁ = 3, x₂ = 2']},
  {t:'tip',h:'Проверка по теореме Виета: x₁ + x₂ = 5 и x₁ · x₂ = 6 — сходится!'}],
  simpler:[{t:'p',h:'Дискриминант — это «детектор корней»: посчитал D = b² − 4ac, посмотрел на знак — и сразу знаешь, сколько корней. Потом просто подставляешь в формулу.'}],
  hint:'Выпиши a, b, c со знаками. Для x² − 5x + 6: a = 1, b = −5, c = 6. Теперь D = (−5)² − 4·1·6.',
  similar:{h:'Решите уравнение x² − 9x + 20 = 0. Введи корни через точку с запятой, например: 2; 3',ans:'4;5',expl:'D = 81 − 80 = 1, x = (9 ± 1)/2 → 5 и 4.'}},
 deriv:{blocks:[
  {t:'p',h:'Производная — это <b>скорость изменения функции</b>: насколько круто она растёт или падает в точке.'},
  {t:'steps',items:['(x<sup>n</sup>)′ = n·x<sup>n−1</sup>: (x²)′ = 2x, (x³)′ = 3x²','(sin x)′ = cos x, (cos x)′ = −sin x','Константа исчезает: (x² + 5)′ = 2x']},
  {t:'p',h:'Где производная равна нулю — возможные экстремумы. Пример: f(x) = x² − 6x + 5.'},
  {t:'f',h:'f′(x) = 2x − 6 = 0 &nbsp;→&nbsp; x = 3 — точка минимума'},
  {t:'tip',h:'Знак производной: «+» — функция растёт, «−» — убывает. Смена «−» на «+» — минимум.'}],
  simpler:[{t:'p',h:'Крутизна горки в каждой точке — вот и производная. На дне ямки крутизна нулевая: f′ = 0. Формула (xⁿ)′ = n·xⁿ⁻¹ просто «спускает» степень вниз.'}],
  hint:'Возьми производную по правилу (xⁿ)′ = n·xⁿ⁻¹ и приравняй к нулю. Проверь смену знака с «−» на «+».',
  similar:{h:'Найдите точку минимума функции f(x) = x² − 8x + 1. Ответ — число.',ans:'4',expl:'f′ = 2x − 8 = 0 → x = 4, знак меняется с − на +.'}},
 check:{blocks:[
  {t:'p',h:'Давай проверим! Пришли решение текстом или фото 📷. Вот как выглядит моя проверка:'},
  {t:'steps',items:['Ученик решает x² − 5x + 6 = 0','D = 25 − 24 = 1 — <b>верно</b> ✓','Записано x = (−5 ± 1)/2 — <b>ошибка знака</b> ✗: в формуле −b, а b = −5, значит −b = +5','Правильно: x = (5 ± 1)/2 → 3 и 2']},
  {t:'tip',h:'Я показываю место первой ошибки и объясняю причину — так она не повторится на экзамене.'}],
  simpler:[{t:'p',h:'Пришли свои шаги — я проверю каждый и скажу, где именно свернул не туда. Можно просто фото тетради.'}],
  hint:'Пришли своё решение по шагам — даже если сомневаешься. Разберём каждую строчку.',
  similar:{h:'Реши x² − 7x + 12 = 0 и пришли корни через «;» — проверю по шагам.',ans:'3;4',expl:'D = 49 − 48 = 1 → x = (7 ± 1)/2 → 4 и 3.'}},
 task:{blocks:[
  {t:'task',h:'Задание в формате профильного ЕГЭ: найдите точку минимума функции f(x) = x² − 10x + 7.',ans:'5',expl:'f′(x) = 2x − 10 = 0 → x = 5. Знак производной меняется с «−» на «+» — это минимум.'},
  {t:'p',h:'Напиши ответ числом — я проверю. Застрял? Жми «Дать подсказку».'}],
  simpler:[{t:'p',h:'Шаг 1: найди f′(x). Шаг 2: реши f′(x) = 0. Шаг 3: убедись, что знак меняется с минуса на плюс. Это и есть точка минимума.'}],
  hint:'f′(x) = 2x − 10. Приравняй к нулю и реши — получится одна точка.',
  similar:{h:'Похожее задание: найдите точку минимума f(x) = x² − 12x + 2. Ответ — число.',ans:'6',expl:'f′ = 2x − 12 = 0 → x = 6.'}},
 geo:{blocks:[
  {t:'p',h:'Теорема Пифагора — база всей геометрии: <b>в прямоугольном треугольнике</b> квадрат гипотенузы равен сумме квадратов катетов.'},
  {t:'f',h:'c<sup>2</sup> = a<sup>2</sup> + b<sup>2</sup>'},
  {t:'steps',items:['Катеты 6 и 8: c² = 36 + 64 = 100','c = √100 = 10','Запомни «пифагоровы тройки»: (3,4,5), (5,12,13), (8,15,17)']},
  {t:'tip',h:'Тройки и их кратные (6,8,10) экономят минуты на экзамене.'}],
  simpler:[{t:'p',h:'Сложи квадраты двух коротких сторон и извлеки корень — получишь самую длинную сторону. 6² + 8² = 100 → 10.'}],
  hint:'c = √(a² + b²). Возведи оба катета в квадрат, сложи, извлеки корень.',
  similar:{h:'Катеты равны 9 и 12. Найдите гипотенузу.',ans:'15',expl:'81 + 144 = 225 → c = 15. Это тройка (3,4,5), умноженная на 3.'}},
 hi:{blocks:[{t:'p',h:'Привет! 👋 Готов разбирать математику: уравнения, логарифмы, производные, геометрию. С чего начнём? Можно выбрать пример ниже.'}],
  simpler:[{t:'p',h:'Выбери тему кнопкой-примером ниже — и поехали!'}],hint:'Начни с того, что встречается в каждом варианте: квадратные уравнения.',
  similar:{h:'Разминка: решите x² − 9x + 20 = 0.',ans:'4;5',expl:'D = 1 → корни 4 и 5.'}}
 },
 fallback:{blocks:[
  {t:'p',h:'Хороший вопрос! В демо-режиме я лучше всего отвечаю на темы из примеров ниже 👇 В полной версии разберу любой вопрос по школьной математике — с формулами, графиком и проверкой твоего решения.'},
  {t:'tip',h:'Попробуй переформулировать вопрос или выбери готовый пример — например, про логарифмы или производные.'}],
  simpler:[{t:'p',h:'Уточни тему — и я объясню максимально просто, на пальцах.'}],hint:'Выбери пример ниже — по каждой теме у меня есть подробный разбор.',
  similar:{h:'Пока разминка: решите x² − 9x + 20 = 0. Ответь двумя корнями через «;».',ans:'4;5',expl:'D = 81 − 80 = 1 → 4 и 5.'}},
 photo:{blocks:[
  {t:'p',h:'Распознал задание с фото 📷 Вот что вижу:'},
  {t:'f',h:'x<sup>2</sup> − 7x + 12 = 0'},
  {t:'steps',items:['D = 49 − 48 = 1','x = (7 ± 1)/2 → x₁ = 4, x₂ = 3','Проверка по Виета: 4 + 3 = 7, 4 · 3 = 12 ✓']},
  {t:'tip',h:'В полной версии распознаю рукописные решения и проверяю их по шагам, а не только ответ.'}]}
},
inf:{
 greet:'Привет! Я Бобёр Байт, ИИ-репетитор по информатике «без Шпор» 🦫 Строю код «крепче плотины»: Python, range(), системы счисления, логика и алгоритмы. Выбери пример или спроси своё.',
 examples:['Объясни циклы в Python','Найди ошибку в моём коде','Объясни системы счисления','Научи строить таблицы истинности','Дай задание на алгоритмы'],
 rules:[[/шпор|шпаргалк|списат|дай ответ|реши за меня/,'nocheat'],[/цикл|for|while|range/,'cycles'],[/ошибк|код|баг|отлад/,'codeerr'],[/систем|счислен|двоичн|перевод/,'numsys'],[/истинност|логик|таблиц/,'truth'],[/задани|задач|алгоритм|потренир|практик/,'algo'],[/привет|здравств|hi|hello/,'hi'],[/python|питон|программ/,'cycles']],
 A:{
 nocheat:{blocks:[
  {t:'p',h:'<b>Стоп-кран!</b> Плотина из шпор на экзамене протекает — не выдаю готовые ответы для списывания.'},
  {t:'tip',h:'Краткая памятка откроется только перед самим ЕГЭ/ОГЭ. Лучше покажи свой код или идею — разберёмся по шагам и с тестами!'}],
  simpler:[{t:'p',h:'Готовый ответ без попытки — как программа без тестов. Какие входные данные у задачи?'}],
  hint:'Начни с описания входных и выходных данных задачи.',
  similar:{h:'Разминка: что выведет print(10 // 4)?',ans:'2',expl:'// — целочисленное деление: 10 // 4 = 2.'}},
 cycles:{blocks:[
  {t:'p',h:'Цикл <b>for</b> повторяет действие для каждого значения. range(a, b) даёт числа от a до b − 1: <b>правая граница не включается</b>.'},
  {t:'code',code:'for i in range(1, 6):\n    print(i)'},
  {t:'p',h:'Вывод: 1, 2, 3, 4, 5 — каждое с новой строки. А range(5) — это 0…4, range(1, 10, 2) — 1, 3, 5, 7, 9.'},
  {t:'tip',h:'Главная ловушка экзамена: range(1, 100) не включает 100. Нужно range(1, 101).'}],
  simpler:[{t:'p',h:'range — это «список чисел по заказу»: range(1, 6) = 1, 2, 3, 4, 5. Цикл for просто берёт числа по очереди и делает с ними то, что написано с отступом.'}],
  hint:'Запомни: range(a, b) — от a включительно до b НЕ включительно. Третий аргумент — шаг.',
  similar:{h:'Сколько чисел выведет цикл for i in range(2, 20, 3)? Ответ — число.',ans:'6',expl:'Это 2, 5, 8, 11, 14, 17 — шесть чисел.'}},
 codeerr:{blocks:[
  {t:'p',h:'Пришли код — разберу построчно. Вот классическая ошибка, которую я ловлю:'},
  {t:'code',code:'n = 10\nif n = 10:\n    print("ok")'},
  {t:'steps',items:['Строка 2: «=» — это присваивание, а сравнение — «==»','Исправление: <b>if n == 10:</b>','Python выдаст SyntaxError — я объясню его человеческим языком']},
  {t:'tip',h:'В демо-редакторе ниже можно запустить код и увидеть ошибку с номером строки — попробуй!'}],
  simpler:[{t:'p',h:'Одно «=» кладёт значение в переменную, два «==» спрашивают «равны ли?». В условии if всегда нужно два.'}],
  hint:'Пришли код целиком — я укажу строку с ошибкой и объясню, как исправить.',
  similar:{h:'Что выведет print(10 // 4)? Ответ — число.',ans:'2',expl:'// — целочисленное деление: 10 // 4 = 2, остаток отбрасывается.'}},
 numsys:{blocks:[
  {t:'p',h:'Система счисления — это «алфавит цифр». В двоичной только 0 и 1, и каждая позиция — степень двойки.'},
  {t:'f',h:'1011<sub>2</sub> = 1·2<sup>3</sup> + 0·2<sup>2</sup> + 1·2<sup>1</sup> + 1·2<sup>0</sup> = 8 + 2 + 1 = 11'},
  {t:'steps',items:['Выучи степени двойки: 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024','Обратный перевод: делим на 2, остатки собираем снизу вверх','25₁₀ = 11001₂ — это задание в редакторе ниже!']},
  {t:'tip',h:'В задании №14 ЕГЭ часто нужно посчитать единицы в записи числа — перебор на Python решает это за 5 строк.'}],
  simpler:[{t:'p',h:'Каждая цифра двоичного числа — это «включена» ли степень двойки: 1011 = 8 + 0 + 2 + 1 = 11. Как гирьки на весах ⚖️'}],
  hint:'Разложи число по степеням основания: справа налево 2⁰, 2¹, 2², 2³… Умножь цифру на её степень и сложи.',
  similar:{h:'Переведите 1101₂ в десятичную систему. Ответ — число.',ans:'13',expl:'8 + 4 + 0 + 1 = 13.'}},
 truth:{blocks:[
  {t:'p',h:'Таблица истинности перебирает все варианты значений. <b>И (∧)</b> — «оба верны», <b>ИЛИ (∨)</b> — «хотя бы один», <b>НЕ (¬)</b> — переворот.'},
  {t:'table',head:['A','B','A ∧ B','A ∨ B'],rows:[[0,0,0,0],[0,1,0,1],[1,0,0,1],[1,1,1,1]]},
  {t:'steps',items:['Строк в таблице: 2ⁿ, где n — число переменных','Для двух переменных — 4 строки, для трёх — 8','В задании №2 ЕГЭ строки даны вразнобой — ищи столбцы-«отпечатки»']},
  {t:'tip',h:'Лайфхак: сначала найди переменную, которая чаще всего даёт 1 — обычно она стоит под ИЛИ.'}],
  simpler:[{t:'p',h:'И — строгий охранник: пускает, только когда оба «за». ИЛИ — добрый: хватит одного. НЕ — вредный: всё переворачивает 🙂'}],
  hint:'Построй таблицу по строкам: 00, 01, 10, 11. Для каждой посчитай значение выражения.',
  similar:{h:'Сколько строк у таблицы истинности для выражения с 3 переменными?',ans:'8',expl:'2³ = 8 строк.'}},
 algo:{blocks:[
  {t:'task',h:'Задание на алгоритмы: сколько чисел от 1 до 100 делятся на 7 без остатка?',ans:'14',expl:'⌊100 / 7⌋ = 14: это 7, 14, 21, …, 98.'},
  {t:'p',h:'Напиши ответ числом — проверю. Можно решить устно или кодом в редакторе ниже.'}],
  simpler:[{t:'p',h:'Каждое седьмое число делится на 7. Сколько «седёрок» помещается в 100? Столько и ответов.'}],
  hint:'Раздели 100 на 7 и отбрось дробную часть — это и есть количество кратных.',
  similar:{h:'Похожее: сколько чисел от 1 до 200 делятся на 9?',ans:'22',expl:'⌊200 / 9⌋ = 22.'}},
 hi:{blocks:[{t:'p',h:'Привет! 👋 Разберём Python, логику или системы счисления? Выбери пример ниже — или спроси своими словами.'}],
  simpler:[{t:'p',h:'Жми на пример ниже — начнём с азов.'}],hint:'Начни с циклов Python — они встречаются в половине заданий.',
  similar:{h:'Разминка: что выведет print(2 ** 5)?',ans:'32',expl:'** — возведение в степень: 2⁵ = 32.'}}
 },
 fallback:{blocks:[
  {t:'p',h:'Интересный вопрос! В демо я лучше всего отвечаю на темы из примеров ниже 👇 В полной версии разберу любое задание по информатике — с кодом, тестами и объяснением алгоритма.'},
  {t:'tip',h:'Попробуй спросить про циклы, системы счисления или таблицы истинности — или выбери готовый пример.'}],
  simpler:[{t:'p',h:'Уточни тему — объясню на пальцах и с примером кода.'}],hint:'Выбери пример ниже — по каждой теме есть подробный разбор.',
  similar:{h:'Разминка: сколько чисел от 1 до 50 делятся на 6?',ans:'8',expl:'⌊50 / 6⌋ = 8.'}},
 photo:{blocks:[
  {t:'p',h:'Распознал задание с фото 📷 Вижу задачу на системы счисления:'},
  {t:'f',h:'Переведите 25<sub>10</sub> в двоичную систему'},
  {t:'steps',items:['25 ÷ 2 = 12, остаток 1','12 ÷ 2 = 6, остаток 0; 6 ÷ 2 = 3, остаток 0','3 ÷ 2 = 1, остаток 1; 1 ÷ 2 = 0, остаток 1','Собираем остатки снизу вверх: 11001₂']},
  {t:'tip',h:'Этот же алгоритм реализован в демо-редакторе ниже — запусти и посмотри!'}]}
}};
/* ---------- chat component ---------- */
function blockHTML(b){
switch(b.t){
 case 'p':return '<p>'+b.h+'</p>';
 case 'steps':return '<ol class="m-steps">'+b.items.map(function(s){return '<li>'+s+'</li>'}).join('')+'</ol>';
 case 'code':return '<pre class="m-code">'+pyHl(b.code)+'</pre>';
 case 'f':return '<div class="m-f">'+b.h+'</div>';
 case 'tip':return '<div class="m-tip">'+icon('bulb')+'<span>'+b.h+'</span></div>';
 case 'table':return '<table class="m-table"><thead><tr>'+b.head.map(function(h){return '<th>'+h+'</th>'}).join('')+'</tr></thead><tbody>'+b.rows.map(function(r){return '<tr>'+r.map(function(c){return '<td>'+c+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table>';
 case 'task':return '<div class="m-task">'+icon('target')+'<div><b>Задание для тебя</b><p>'+b.h+'</p><span>Напиши ответ в чат — я проверю</span></div></div>';
}
return '';
}
function createChat(root){
var st={subject:'math',left:3,busy:false,pending:null,last:null,timers:[],dead:false};
function T(fn,ms){var id=setTimeout(function(){if(!st.dead)fn()},ms);st.timers.push(id);return id}
root.classList.add('chat');
root.innerHTML=
'<div class="chat-head"><div class="chat-ava">'+icon('robot')+'<i></i></div>'+
'<div class="chat-id"><b data-mascot-name>Кот Пифагор</b><span>онлайн · «без Шпор» · математика и информатика</span></div>'+
'<div class="chat-tabs"><button type="button" class="on" data-sub="math">'+icon('sigma')+'<span>Пифагор</span></button><button type="button" data-sub="inf">'+icon('code')+'<span>Байт</span></button></div></div>'+
'<div class="chat-msgs" aria-live="polite"></div>'+
'<div class="chat-examples"><span>Примеры:</span><div class="chips"></div></div>'+
'<div class="chat-quick"><button type="button" data-act="simpler">'+icon('bulb')+'Объяснить проще</button><button type="button" data-act="hint">'+icon('zap')+'Дать подсказку</button><button type="button" data-act="similar">'+icon('repeat')+'Похожее задание</button><button type="button" class="chat-clear" data-act="clear" title="Очистить диалог">'+icon('refresh')+'</button></div>'+
'<div class="chat-quota"></div>'+
'<div class="chat-inputrow"><button type="button" class="chat-clip" title="Прикрепить фотографию задания">'+icon('clip')+'</button><textarea rows="1" placeholder="Напиши вопрос или прикрепи фотографию задания..." aria-label="Сообщение ИИ-репетитору"></textarea><button type="button" class="chat-send" title="Отправить сообщение">'+icon('send')+'</button><input type="file" accept="image/*" hidden></div>'+
'<div class="chat-limit" hidden><div class="cl-in">'+icon('lock')+'<div><b>3 бесплатных сообщения использованы</b><p>Зарегистрируйся бесплатно — получишь 5 сообщений ИИ каждый день, диагностику и личный план.</p></div><button type="button" class="btn btn-lime" data-cont>Продолжить бесплатно '+icon('arrowR')+'</button></div></div>';
var msgs=$('.chat-msgs',root),ta=$('textarea',root),quota=$('.chat-quota',root),limit=$('.chat-limit',root),exWrap=$('.chat-examples .chips',root),fileIn=$('input[type=file]',root);
function scrollBottom(){msgs.scrollTop=msgs.scrollHeight}
function addMsg(role,html){
 var d=D.createElement('div');d.className='msg '+role;d.innerHTML='<div class="bub">'+html+'</div>';
 msgs.appendChild(d);scrollBottom();return d;
}
function addDivider(txt){var d=D.createElement('div');d.className='chat-div';d.innerHTML='<span>'+txt+'</span>';msgs.appendChild(d);scrollBottom()}
function greet(){addMsg('ai','<p>'+CHAT[st.subject].greet+'</p>')}
function renderExamples(){
 exWrap.innerHTML=CHAT[st.subject].examples.map(function(e){return '<button type="button" class="ex-chip">'+esc(e)+'</button>'}).join('');
}
function locked(){return !S.user&&st.left<=0}
function renderQuota(){
 if(S.user){quota.innerHTML='<span class="q-ok">'+icon('zap')+'Без лимита · демо-доступ</span>';root.classList.remove('locked');limit.hidden=true;return}
 var dots='';for(var i=0;i<3;i++)dots+='<i class="'+(i<st.left?'on':'')+'"></i>';
 quota.innerHTML='<span class="q-dots">'+dots+'</span><span>Осталось <b>'+st.left+'</b> из 3 бесплатных '+plural(st.left,'сообщения','сообщений','сообщений')+'</span>';
 var lk=locked();root.classList.toggle('locked',lk);limit.hidden=!lk;
}
function typing(label){
 var d=D.createElement('div');d.className='msg ai typing';
 d.innerHTML='<div class="bub"><span class="tdots"><i></i><i></i><i></i></span>'+(label?'<span class="tlabel">'+label+'</span>':'')+'</div>';
 msgs.appendChild(d);scrollBottom();return d;
}
function stream(ans,done){
 var d=addMsg('ai','');var bub=$('.bub',d);var blocks=ans.blocks||ans;var i=0;
 function step(){
  if(i>=blocks.length){st.busy=false;st.last=ans;scrollBottom();if(done)done();return}
  var w=D.createElement('div');w.className='m-block';w.innerHTML=blockHTML(blocks[i]);bub.appendChild(w);i++;scrollBottom();T(step,190);
 }
 step();
}
function spend(){if(!S.user&&st.left>0)st.left--;renderQuota()}
function routeAnswer(text){
 var low=text.toLowerCase();
 if(st.pending){
  var numsM=text.replace(/,/g,'.').match(/-?\d+(?:\.\d+)?/g);
  if(numsM){
   var exp=st.pending.ans.split(';').map(Number).sort(function(a,b){return a-b});
   var got=numsM.map(Number).sort(function(a,b){return a-b});
   var ok=exp.length===got.length&&exp.every(function(v,i){return Math.abs(v-got[i])<1e-9});
   var p=st.pending;st.pending=null;
   if(ok)return {blocks:[{t:'p',h:'✅ <b>Верно!</b> '+p.expl},{t:'tip',h:'Отличная работа. Хочешь ещё одно задание такого же типа? Жми «Похожее задание».'}],hint:p.expl,simpler:[{t:'p',h:p.expl}]};
   return {blocks:[{t:'p',h:'Пока не сходится 🤔 Твой ответ: <b>'+esc(got.join('; '))+'</b>. '+p.expl},{t:'tip',h:'Разбор ошибки — это тоже тренировка. Попробуй похожее задание!'}],hint:p.expl};
  }
 }
 var rules=CHAT[st.subject].rules;
 for(var i=0;i<rules.length;i++){if(rules[i][0].test(low)){var a=CHAT[st.subject].A[rules[i][1]];if(a.blocks&&a.blocks[0]&&a.blocks[0].t==='task')st.pending={ans:a.blocks[0].ans,expl:a.blocks[0].expl};return a}}
 return CHAT[st.subject].fallback;
}
function send(text){
 text=(text||'').trim();
 if(!text||st.busy||locked())return;
 addMsg('user','<p>'+esc(text)+'</p>');
 ta.value='';ta.style.height='auto';
 spend();st.busy=true;
 var t=typing();
 T(function(){t.remove();stream(routeAnswer(text))},750+Math.random()*550);
}
function quick(act){
 if(act==='clear'){msgs.innerHTML='';st.pending=null;st.last=null;greet();toast('info','Диалог очищен');return}
 if(st.busy||locked())return;
 var labels={simpler:'Объяснить проще',hint:'Дать подсказку',similar:'Дать похожее задание'};
 addMsg('user','<p>'+labels[act]+'</p>');spend();st.busy=true;
 var t=typing();
 T(function(){
  t.remove();
  var last=st.last,ans;
  if(act==='simpler')ans={blocks:(last&&last.simpler)||[{t:'p',h:'Сначала выбери тему — например, «Объясни логарифмы» — и я смогу объяснить ещё проще 🙂'}]};
  else if(act==='hint')ans={blocks:[{t:'tip',h:(last&&last.hint)||'Начни с готового примера ниже — по каждой теме у меня есть разбор и подсказки.'}]};
  else{
   var sm=(last&&last.similar)||CHAT[st.subject].A[st.subject==='math'?'task':'algo'].blocks[0];
   var task=sm.t==='task'?sm:{t:'task',h:sm.h,ans:sm.ans,expl:sm.expl};
   st.pending={ans:task.ans,expl:task.expl};
   ans={blocks:[task,{t:'p',h:'Ответь числом прямо в чат — проверю сразу ⚡'}]};
  }
  stream(ans);
 },650+Math.random()*400);
}
on(root,'click','.ex-chip',function(e,b){send(b.textContent)});
on(root,'click','.chat-tabs button',function(e,b){
 var sub=b.getAttribute('data-sub');if(sub===st.subject)return;
 st.subject=sub;st.pending=null;
 $$('.chat-tabs button',root).forEach(function(x){x.classList.remove('on')});
 b.classList.add('on');
 var nm=$('[data-mascot-name]',root);if(nm)nm.textContent=sub==='math'?'Кот Пифагор':'Бобёр Байт';
 msgs.innerHTML='';
 renderExamples();addDivider(sub==='math'?'Режим: Кот Пифагор · Математика':'Режим: Бобёр Байт · Информатика');
 addMsg('ai','<p>'+CHAT[sub].greet+'</p>');
});
on(root,'click','.chat-quick button',function(e,b){quick(b.getAttribute('data-act'))});
on(root,'click','.chat-send',function(){send(ta.value)});
on(root,'click','[data-cont]',function(){openAuth('register')});
on(root,'click','.chat-clip',function(){if(!locked()&&!st.busy)fileIn.click()});
fileIn.addEventListener('change',function(){
 var f=fileIn.files&&fileIn.files[0];if(!f)return;
 if(st.busy||locked()){fileIn.value='';return}
 var rd=new FileReader();
 rd.onload=function(){
  addMsg('user','<div class="m-photo"><img src="'+rd.result+'" alt="Фото задания"><span>'+esc(f.name)+'</span></div>');
  spend();st.busy=true;
  var t=typing('Распознаю задание…');
  T(function(){t.remove();stream({blocks:CHAT[st.subject].photo.blocks})},1400);
 };
 rd.readAsDataURL(f);fileIn.value='';
});
ta.addEventListener('keydown',function(e){if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send(ta.value)}});
ta.addEventListener('input',function(){ta.style.height='auto';ta.style.height=Math.min(ta.scrollHeight,96)+'px'});
Bus.on('auth',function(){if(st.dead)return;renderQuota();if(S.user)addMsg('ai','<p>Лимит снят 🚀 Продолжаем без ограничений — спрашивай что угодно!</p>')});
renderExamples();greet();renderQuota();
return {destroy:function(){st.dead=true;st.timers.forEach(clearTimeout)}};
}
/* ---------- math practice ---------- */
var MTASKS=[
{tag:'Квадратные уравнения',title:'Решите уравнение',f:'x<sup>2</sup> − 5x + 6 = 0',multi:true,ans:[2,3],ph:'Ответ: например, 2; 3',
 hint:'D = b² − 4ac = 25 − 24 = 1. Корни: x = (5 ± √1) / 2.',
 wrong:'Проверь знаки коэффициентов: b = −5, значит −b = +5. И не забудь оба корня.',
 steps:[{h:'Коэффициенты: a = 1, b = −5, c = 6.'},{h:'Дискриминант:',f:'D = b<sup>2</sup> − 4ac = 25 − 24 = 1'},{h:'D &gt; 0 — два корня:',f:'x = <span class="fr"><span>5 ± √1</span><span>2</span></span>'},{h:'Получаем ответ:',f:'x<sub>1</sub> = 3,&nbsp; x<sub>2</sub> = 2'}],
 ok:'Верно! Корни 2 и 3. Виета: 2 + 3 = 5 и 2 · 3 = 6 ✓',
 g:{kind:'fn',fns:['x*x-5*x+6'],x0:-1,x1:6,y0:-2,y1:8,marks:[[2,0,'x₁=2'],[3,0,'x₂=3']],label:'f(x) = x² − 5x + 6'}},
{tag:'Линейные уравнения',title:'Решите уравнение',f:'3(x − 2) = x + 4',multi:false,ans:[5],ph:'Ответ: x = …',
 hint:'Раскрой скобки: 3x − 6 = x + 4. Иксы — влево, числа — вправо.',
 wrong:'После раскрытия скобок: 3x − 6 = x + 4. Вычти x из обеих частей: 2x − 6 = 4.',
 steps:[{h:'Раскрываем скобки:',f:'3x − 6 = x + 4'},{h:'Переносим: иксы влево, числа вправо:',f:'3x − x = 4 + 6'},{h:'Упрощаем:',f:'2x = 10'},{h:'Делим обе части на 2:',f:'x = 5'}],
 ok:'Верно! x = 5. Проверка: 3·(5−2) = 9 и 5+4 = 9 ✓',
 g:{kind:'fn',fns:['3*(x-2)','x+4'],x0:-1,x1:8,y0:-6,y1:14,marks:[[5,9,'x=5']],label:'y = 3(x−2) и y = x+4 · пересечение при x = 5'}},
{tag:'Логарифмы',title:'Решите уравнение',f:'log<sub>2</sub>(x − 1) = 3',multi:false,ans:[9],ph:'Ответ: x = …',
 hint:'По определению логарифма: x − 1 = 2³. Не забудь ОДЗ: x − 1 > 0.',
 wrong:'log₂(x−1) = 3 означает x − 1 = 2³ = 8. Прибавь 1 к обеим частям.',
 steps:[{h:'ОДЗ: x − 1 &gt; 0, то есть x &gt; 1.'},{h:'По определению логарифма:',f:'x − 1 = 2<sup>3</sup> = 8'},{h:'Прибавляем 1:',f:'x = 9'},{h:'9 &gt; 1 — ОДЗ выполняется ✓'}],
 ok:'Верно! x = 9, ведь log₂(9−1) = log₂8 = 3 ✓',
 g:{kind:'fn',fns:['Math.log(x-1)/Math.LN2'],x0:1.02,x1:12,y0:-2,y1:5,marks:[[9,3,'x=9']],hline:3,label:'y = log₂(x − 1) · уровень y = 3'}},
{tag:'Геометрия · Пифагор',title:'Катеты прямоугольного треугольника равны 6 и 8. Найдите гипотенузу.',f:'a = 6,&nbsp; b = 8,&nbsp; c = ?',multi:false,ans:[10],ph:'Ответ: c = …',
 hint:'c² = a² + b² = 36 + 64 = 100. Извлеки квадратный корень.',
 wrong:'Возведи оба катета в квадрат: 36 и 64. Сложи и извлеки корень из суммы.',
 steps:[{h:'Теорема Пифагора:',f:'c<sup>2</sup> = a<sup>2</sup> + b<sup>2</sup>'},{h:'Подставляем:',f:'c<sup>2</sup> = 36 + 64 = 100'},{h:'Извлекаем корень:',f:'c = √100 = 10'},{h:'Это тройка (3, 4, 5), умноженная на 2.'}],
 ok:'Верно! c = 10 — классическая тройка 6-8-10 ✓',
 g:{kind:'geo',label:'Прямоугольный треугольник · чертёж'}},
{tag:'Производная',title:'Найдите точку минимума функции',f:'f(x) = x<sup>2</sup> − 6x + 5',multi:false,ans:[3],ph:'Ответ: x = …',
 hint:'f′(x) = 2x − 6. Приравняй к нулю и проверь смену знака с «−» на «+».',
 wrong:'Нужна точка минимума — значение x, а не f(x). Реши 2x − 6 = 0.',
 steps:[{h:'Берём производную:',f:'f′(x) = 2x − 6'},{h:'Приравниваем к нулю:',f:'2x − 6 = 0 → x = 3'},{h:'Слева от 3 производная отрицательна, справа положительна — знак меняется с «−» на «+».'},{h:'Значит x = 3 — точка минимума:',f:'f(3) = 9 − 18 + 5 = −4'}],
 ok:'Верно! Минимум в точке x = 3, значение функции там −4 ✓',
 g:{kind:'fn',fns:['x*x-6*x+5'],x0:-1,x1:7,y0:-6,y1:10,marks:[[3,-4,'min (3; −4)']],label:'f(x) = x² − 6x + 5 · вершина параболы'}}
];
function graphSVG(g){
var w=460,h=300,pad=36;
function X(x){return pad+(x-g.x0)/(g.x1-g.x0)*(w-2*pad)}
function Y(y){return h-pad-(y-g.y0)/(g.y1-g.y0)*(h-2*pad)}
var s='<svg viewBox="0 0 '+w+' '+h+'" class="g-svg" role="img" aria-label="График функции">';
var sx=Math.max(1,Math.ceil((g.x1-g.x0)/10)),sy=Math.max(1,Math.ceil((g.y1-g.y0)/8));
for(var gx=Math.ceil(g.x0);gx<=g.x1;gx+=sx){s+='<line x1="'+X(gx)+'" y1="'+pad+'" x2="'+X(gx)+'" y2="'+(h-pad)+'" class="g-grid"/>';s+='<text x="'+X(gx)+'" y="'+(h-pad+16)+'" class="g-tick">'+gx+'</text>'}
for(var gy=Math.ceil(g.y0);gy<=g.y1;gy+=sy){s+='<line x1="'+pad+'" y1="'+Y(gy)+'" x2="'+(w-pad)+'" y2="'+Y(gy)+'" class="g-grid"/>';s+='<text x="'+(pad-8)+'" y="'+(Y(gy)+4)+'" class="g-tick" text-anchor="end">'+gy+'</text>'}
if(g.x0<=0&&g.x1>=0)s+='<line x1="'+X(0)+'" y1="'+pad+'" x2="'+X(0)+'" y2="'+(h-pad)+'" class="g-axis"/>';
if(g.y0<=0&&g.y1>=0)s+='<line x1="'+pad+'" y1="'+Y(0)+'" x2="'+(w-pad)+'" y2="'+Y(0)+'" class="g-axis"/>';
if(g.hline!==undefined)s+='<line x1="'+pad+'" y1="'+Y(g.hline)+'" x2="'+(w-pad)+'" y2="'+Y(g.hline)+'" class="g-hline"/>';
var colors=['#C5F467','#7EA2FF'];
g.fns.forEach(function(fs,fi){
 var fn=new Function('x','return '+fs);
 var dpath='',pen=false;
 for(var i=0;i<=240;i++){
  var x=g.x0+(g.x1-g.x0)*i/240,y;
  try{y=fn(x)}catch(e){y=NaN}
  if(!isFinite(y)||y<g.y0-3||y>g.y1+3){pen=false;continue}
  var px=X(x),py=Y(clamp(y,g.y0-1,g.y1+1));
  dpath+=(pen?'L':'M')+px.toFixed(1)+' '+py.toFixed(1);pen=true;
 }
 s+='<path d="'+dpath+'" class="g-curve" stroke="'+colors[fi]+'"/>';
});
(g.marks||[]).forEach(function(m){
 s+='<circle cx="'+X(m[0])+'" cy="'+Y(m[1])+'" r="5" class="g-mark"/><circle cx="'+X(m[0])+'" cy="'+Y(m[1])+'" r="10" class="g-pulse"/>';
 s+='<text x="'+(X(m[0])+10)+'" y="'+(Y(m[1])-10)+'" class="g-mlab">'+m[2]+'</text>';
});
s+='<circle cx="0" cy="0" r="4.5" class="g-cursor" style="display:none"/>';
s+='</svg>';
return s;
}
function geoSVG(){
return '<svg viewBox="0 0 460 300" class="g-svg" role="img" aria-label="Чертёж прямоугольного треугольника">'+
'<path d="M70 250 L310 250 L70 70 Z" class="geo-tri"/>'+
'<path d="M70 232 L88 232 L88 250" class="geo-ra"/>'+
'<text x="185" y="272" class="geo-lab">b = 8</text>'+
'<text x="42" y="165" class="geo-lab">a = 6</text>'+
'<text x="215" y="150" class="geo-lab geo-c" id="geoC">c = ?</text>'+
'<circle cx="70" cy="250" r="3.5" class="geo-pt"/><circle cx="310" cy="250" r="3.5" class="geo-pt"/><circle cx="70" cy="70" r="3.5" class="geo-pt"/>'+
'<text x="60" y="266" class="geo-v">A</text><text x="318" y="266" class="geo-v">B</text><text x="58" y="62" class="geo-v">C</text></svg>';
}
function attachGraphHover(wrap,g){
if(g.kind!=='fn')return;
var svg=$('.g-svg',wrap),cur=$('.g-cursor',wrap),tip=D.createElement('div');
tip.className='g-tip';tip.hidden=true;wrap.appendChild(tip);
var fn=new Function('x','return '+g.fns[0]);
var w=460,h=300,pad=36;
svg.addEventListener('pointermove',function(e){
 var r=svg.getBoundingClientRect();
 var vx=(e.clientX-r.left)/r.width*w;
 var x=g.x0+(vx-pad)/(w-2*pad)*(g.x1-g.x0);
 if(x<g.x0||x>g.x1){cur.style.display='none';tip.hidden=true;return}
 var y;try{y=fn(x)}catch(er){y=NaN}
 if(!isFinite(y)||y<g.y0||y>g.y1){cur.style.display='none';tip.hidden=true;return}
 var px=pad+(x-g.x0)/(g.x1-g.x0)*(w-2*pad),py=h-pad-(y-g.y0)/(g.y1-g.y0)*(h-2*pad);
 cur.setAttribute('cx',px);cur.setAttribute('cy',py);cur.style.display='';
 tip.hidden=false;
 tip.textContent='x = '+x.toFixed(1).replace('.',',')+' · y = '+y.toFixed(2).replace('.',',');
 var wr=wrap.getBoundingClientRect();
 tip.style.left=clamp(e.clientX-wr.left,70,wr.width-70)+'px';
 tip.style.top=Math.max(6,e.clientY-wr.top-38)+'px';
});
svg.addEventListener('pointerleave',function(){cur.style.display='none';tip.hidden=true});
}
function createMathDemo(root){
var st={idx:0,solved:{},attempts:0,timers:[],dead:false,stepping:false,gen:0};
function T(fn,ms){var id=setTimeout(function(){if(!st.dead)fn()},ms);st.timers.push(id);return id}
root.innerHTML=
'<div class="math-grid"><div class="m-left pdark">'+
'<div class="m-top"><span class="chip chip-lime" data-tag></span><span class="m-dots" data-dots></span></div>'+
'<h3 data-title></h3><div class="m-formula" data-f></div>'+
'<div class="m-answer"><input type="text" data-inp autocomplete="off"><button type="button" class="btn btn-lime" data-check>'+icon('check')+'Проверить ответ</button></div>'+
'<div class="m-feedback" data-fb hidden></div>'+
'<div class="m-actions"><button type="button" class="abtn" data-hint>'+icon('bulb')+'Получить подсказку</button><button type="button" class="abtn" data-show>'+icon('eye')+'Показать решение</button><button type="button" class="abtn" data-steps>'+icon('list')+'Объяснить по шагам</button><button type="button" class="abtn" data-next>'+icon('arrowR')+'Следующее задание</button></div>'+
'<div class="m-hint" data-hintbox hidden></div><ol class="m-sol" data-sol></ol></div>'+
'<div class="m-right"><div class="g-card pdark"><div class="g-head">'+icon('chart')+'<span data-glabel></span><em>наведи на график</em></div><div class="g-wrap" data-graph></div></div>'+
'<div class="m-ai pdark"><div class="ai-ava">'+icon('robot')+'</div><div class="ai-txt" data-ai></div></div></div></div>';
var inp=$('[data-inp]',root),fb=$('[data-fb]',root),hintBox=$('[data-hintbox]',root),sol=$('[data-sol]',root),gwrap=$('[data-graph]',root),ai=$('[data-ai]',root);
function task(){return MTASKS[st.idx]}
function aiSay(h){ai.innerHTML=h}
function renderDots(){
 $('[data-dots]',root).innerHTML=MTASKS.map(function(t,i){return '<i class="'+(i===st.idx?'cur':'')+(st.solved[i]?' done':'')+'"></i>'}).join('')+'<span>'+(st.idx+1)+' / '+MTASKS.length+'</span>';
}
function renderTask(){
 var t=task();st.attempts=0;st.stepping=false;st.gen++;
 $('[data-tag]',root).textContent=t.tag;
 $('[data-title]',root).textContent=t.title;
 $('[data-f]',root).innerHTML=t.f;
 inp.value='';inp.placeholder=t.ph;inp.classList.remove('err','ok');inp.disabled=false;
 fb.hidden=true;hintBox.hidden=true;sol.innerHTML='';
 $('[data-glabel]',root).textContent=t.g.label;
 gwrap.innerHTML=t.g.kind==='geo'?geoSVG():graphSVG(t.g);
 attachGraphHover(gwrap,t.g);
 renderDots();
 aiSay('Реши задание и нажми <b>«Проверить ответ»</b>. Застрянешь — дам подсказку или разберу по шагам.');
}
function confetti(box){
 for(var i=0;i<14;i++){
  var s=D.createElement('i');s.className='cf';
  s.style.setProperty('--tx',(Math.random()*160-80)+'px');
  s.style.setProperty('--ty',(-30-Math.random()*70)+'px');
  s.style.setProperty('--clr',['#C5F467','#315CFF','#7054F6','#FFB45C','#12B886'][i%5]);
  s.style.left=(20+Math.random()*60)+'%';
  box.appendChild(s);
 }
}
function check(){
 var t=task(),raw=inp.value.trim();
 if(!raw){inp.classList.add('err');fb.hidden=false;fb.className='m-feedback err';fb.innerHTML=icon('alert')+'<span>Сначала введи ответ — например, '+esc(t.ph.replace('Ответ: ',''))+'</span>';return}
 var numsArr;
 if(t.multi)numsArr=raw.split(/[;,\s]+/).filter(Boolean).map(function(x){return parseFloat(x.replace(',','.'))});
 else numsArr=[parseFloat(raw.replace(',','.').replace(/^x\s*=\s*/i,'').replace(/^c\s*=\s*/i,''))];
 var got=numsArr.filter(function(n){return isFinite(n)}).sort(function(a,b){return a-b});
 var exp=t.ans.slice().sort(function(a,b){return a-b});
 var ok=got.length===exp.length&&exp.every(function(v,i){return Math.abs(v-got[i])<1e-6});
 fb.hidden=false;
 if(ok){
  fb.className='m-feedback ok';fb.innerHTML=icon('checkCircle')+'<span>'+t.ok+'</span>';confetti(fb);
  inp.classList.remove('err');inp.classList.add('ok');
  st.solved[st.idx]=true;renderDots();
  aiSay('Отлично! 🎉 '+t.ok+' Закрепи успех кнопкой <b>«Следующее задание»</b>.');
  if(t.g.kind==='geo'){var c=$('#geoC',gwrap);if(c){c.textContent='c = 10';c.classList.add('solved')}}
 }else{
  st.attempts++;
  fb.className='m-feedback err';fb.innerHTML=icon('alert')+'<span>Пока неверно. '+t.wrong+'</span>';
  inp.classList.remove('ok');inp.classList.add('err');
  inp.classList.remove('shake');void inp.offsetWidth;inp.classList.add('shake');
  aiSay(st.attempts>=2?'Вижу две попытки — вот подсказка: <b>'+t.hint+'</b>':'Не переживай, ошибки — часть подготовки. '+t.wrong);
  if(st.attempts>=2){hintBox.hidden=false;hintBox.innerHTML=icon('bulb')+'<span>'+t.hint+'</span>'}
 }
}
function showHint(){hintBox.hidden=false;hintBox.innerHTML=icon('bulb')+'<span>'+task().hint+'</span>';aiSay('Подсказка открыта. Попробуй решить с ней — и проверь ответ!')}
function stepItem(s,i){return '<li class="sol-step" style="--d:'+(i*0.06)+'s"><span class="sn">'+(i+1)+'</span><div><p>'+s.h+'</p>'+(s.f?'<div class="sf">'+s.f+'</div>':'')+'</div></li>'}
function showAll(){
 sol.innerHTML=task().steps.map(stepItem).join('');
 requestAnimationFrame(function(){$$('.sol-step',sol).forEach(function(li){li.classList.add('in')})});
 aiSay('Полное решение ниже. Разбери каждый шаг — и попробуй следующее задание самостоятельно.');
}
function stepByStep(){
 if(st.stepping)return;st.stepping=true;
 var gen=st.gen;
 sol.innerHTML='';aiSay('Разбираю по шагам — следи за ходом мысли 👇');
 task().steps.forEach(function(s,i){
  T(function(){
   if(gen!==st.gen)return;
   var tmp=D.createElement('div');tmp.innerHTML=stepItem(s,i);var li=tmp.firstChild;sol.appendChild(li);
   requestAnimationFrame(function(){li.classList.add('in')});
   if(i===task().steps.length-1){st.stepping=false;aiSay('Готово! Теперь ты видел весь ход решения. Проверь себя на следующем задании.')}
  },600*(i+1));
 });
}
on(root,'click','[data-check]',check);
inp.addEventListener('keydown',function(e){if(e.key==='Enter')check()});
on(root,'click','[data-hint]',showHint);
on(root,'click','[data-show]',showAll);
on(root,'click','[data-steps]',stepByStep);
on(root,'click','[data-next]',function(){st.idx=(st.idx+1)%MTASKS.length;renderTask()});
renderTask();
return {destroy:function(){st.dead=true;st.timers.forEach(clearTimeout)}};
}
/* ---------- code practice ---------- */
var CTASKS=[
{tag:'Циклы и условия',title:'Нечётные числа',desc:'Программа выводит чётные числа от 1 до 10. Измени условие так, чтобы выводились <b>нечётные</b>, и запусти код.',
 code:'for i in range(1, 11):\n    if i % 2 == 0:\n        print(i)',
 expect:['1','3','5','7','9'],
 hint:'У нечётных чисел остаток от деления на 2 равен 1. Замени == 0 на != 0.',
 bug:{line:0,msg:'Синтаксических ошибок нет — программа работает. Но условие <b>i % 2 == 0</b> отбирает чётные. Для нечётных используй <b>i % 2 != 0</b>.'},
 explain:['<b>for i in range(1, 11)</b> — цикл по числам 1…10 (11 не включается)','<b>if i % 2 == 0</b> — проверяем, что остаток от деления на 2 равен нулю','<b>print(i)</b> — выводим число, если условие истинно']},
{tag:'Ловушка range()',title:'Сумма от 1 до 100',desc:'Программа должна вывести сумму чисел от 1 до 100 — это <b>5050</b>. Сейчас она выводит 4950. Найди и исправь ошибку.',
 code:'s = 0\nfor i in range(1, 100):\n    s = s + i\nprint(s)',
 expect:['5050'],
 hint:'range(1, 100) заканчивается на 99 — правая граница не включается. Как включить сотню?',
 bug:{line:2,msg:'<b>range(1, 100)</b> перебирает числа 1…99 — сотня теряется, поэтому сумма 4950 вместо 5050. Нужно <b>range(1, 101)</b>.'},
 explain:['<b>s = 0</b> — аккумулятор суммы','<b>for i in range(1, 100)</b> — цикл 1…99 (здесь и прячется ошибка)','<b>s = s + i</b> — прибавляем текущее число','<b>print(s)</b> — выводим итог после цикла']},
{tag:'Системы счисления',title:'Перевод в двоичную систему',desc:'Определи, что выведет программа для <b>n = 25</b>, затем запусти и проверь решение. После зачёта попробуй n = 13.',
 code:'n = 25\nres = ""\nwhile n > 0:\n    res = str(n % 2) + res\n    n = n // 2\nprint(res)',
 expect:['11001'],
 hint:'Остатки от деления на 2 приписываются СЛЕВА — так собирается двоичная запись. Проследи первые два шага на бумаге.',
 bug:{line:0,msg:'Ошибок нет: алгоритм последовательного деления на 2 корректен. Для n = 25 результат <b>11001</b> — это и есть 25₁₀ в двоичной системе.'},
 explain:['<b>n = 25</b> — исходное число, <b>res = ""</b> — пустая строка результата','<b>while n > 0</b> — делим, пока число не стало нулём','<b>res = str(n % 2) + res</b> — остаток приписываем слева','<b>n = n // 2</b> — целочисленное деление на 2','<b>print(res)</b> — 11001 для n = 25']},
{tag:'Логика в коде',title:'Делимость на 3 и 5',desc:'Программа считает числа от 1 до 1000, которые делятся <b>и на 3, и на 5</b>. Сейчас результат 467 — исправь условие, чтобы получилось <b>66</b>.',
 code:'k = 0\nfor i in range(1, 1001):\n    if i % 3 == 0 or i % 5 == 0:\n        k = k + 1\nprint(k)',
 expect:['66'],
 hint:'«И» в Python — это and, «ИЛИ» — or. Число делится на 15, когда выполняются оба условия сразу.',
 bug:{line:3,msg:'<b>or</b> заменяет «и» на «или»: считаются числа, кратные 3 <i>или</i> 5 — их 467. Замени <b>or</b> на <b>and</b>, останутся кратные 15 — их 66.'},
 explain:['<b>k = 0</b> — счётчик','<b>for i in range(1, 1001)</b> — перебор 1…1000','<b>if … or …</b> — сейчас условие слишком мягкое','<b>k = k + 1</b> — считаем подходящие числа','<b>print(k)</b> — итог']}
];
function createCodeDemo(root){
var st={idx:0,solved:{},dead:false,timers:[]};
function T(fn,ms){var id=setTimeout(function(){if(!st.dead)fn()},ms);st.timers.push(id);return id}
root.innerHTML=
'<div class="code-grid"><div class="c-left pdark">'+
'<div class="c-top"><span class="chip chip-violet" data-tag></span><span class="m-dots" data-dots></span></div>'+
'<h3 data-title></h3><p class="c-desc" data-desc></p>'+
'<div class="editor"><div class="ed-gutter" data-gutter></div><div class="ed-body"><div class="ed-errbar" data-errbar hidden></div><pre class="ed-hl" aria-hidden="true"><code data-hl></code></pre><textarea class="ed-ta" data-ta spellcheck="false" autocomplete="off" aria-label="Редактор кода Python"></textarea></div></div>'+
'<div class="c-actions"><button type="button" class="btn btn-lime btn-sm" data-run>'+icon('play')+'Запустить код</button><button type="button" class="abtn" data-check>'+icon('check')+'Проверить решение</button><button type="button" class="abtn" data-bug>'+icon('bug')+'Найти ошибку</button><button type="button" class="abtn" data-explain>'+icon('book')+'Объяснить код</button><button type="button" class="abtn" data-hint>'+icon('bulb')+'Подсказка</button><button type="button" class="abtn" data-reset>'+icon('refresh')+'Сбросить код</button><button type="button" class="abtn" data-next>'+icon('arrowR')+'Следующее задание</button></div></div>'+
'<div class="c-right"><div class="console pdark"><div class="con-head"><span>'+icon('code')+'Консоль вывода</span><span class="con-status" data-status>Готово к запуску</span></div><div class="con-body" data-con></div><div class="con-tests" data-tests hidden></div></div>'+
'<div class="c-ai pdark"><div class="ai-ava">'+icon('robot')+'</div><div class="ai-txt" data-ai></div></div></div></div>';
var ta=$('[data-ta]',root),hl=$('[data-hl]',root),pre=$('.ed-hl',root),gutter=$('[data-gutter]',root),errbar=$('[data-errbar]',root),con=$('[data-con]',root),tests=$('[data-tests]',root),status=$('[data-status]',root),ai=$('[data-ai]',root);
function task(){return CTASKS[st.idx]}
function aiSay(h){ai.innerHTML=h}
function refresh(){
 hl.innerHTML=pyHl(ta.value)+'\n';
 var n=ta.value.split('\n').length,g='';
 for(var i=1;i<=n;i++)g+='<span>'+i+'</span>';
 gutter.innerHTML=g;
 syncScroll();
}
function syncScroll(){pre.scrollTop=ta.scrollTop;pre.scrollLeft=ta.scrollLeft;gutter.scrollTop=ta.scrollTop;positionErr()}
var errLine=0;
function positionErr(){
 if(!errLine){errbar.hidden=true;return}
 errbar.hidden=false;
 errbar.style.top=(12+(errLine-1)*21-ta.scrollTop)+'px';
}
function setErr(line){errLine=line||0;positionErr()}
function renderDots(){
 $('[data-dots]',root).innerHTML=CTASKS.map(function(t,i){return '<i class="'+(i===st.idx?'cur':'')+(st.solved[i]?' done':'')+'"></i>'}).join('')+'<span>'+(st.idx+1)+' / '+CTASKS.length+'</span>';
}
function loadTask(){
 var t=task();
 $('[data-tag]',root).textContent=t.tag;
 $('[data-title]',root).textContent=t.title;
 $('[data-desc]',root).innerHTML=t.desc;
 ta.value=t.code;ta.disabled=false;
 refresh();setErr(0);
 con.innerHTML='<div class="con-line dim">Нажми «Запустить код» — вывод появится здесь</div>';
 tests.hidden=true;tests.innerHTML='';
 status.textContent='Готово к запуску';status.className='con-status';
 renderDots();
 aiSay('Прочитай задачу, измени код и запусти. Я проверю вывод на тестовых данных и объясню каждую строку.');
}
function conLine(txt,cls){var d=D.createElement('div');d.className='con-line'+(cls?' '+cls:'');d.textContent=txt;con.appendChild(d);con.scrollTop=con.scrollHeight}
function run(){
 var res=pyRun(ta.value);
 con.innerHTML='';
 res.out.forEach(function(l){conLine(l)});
 if(res.ok){
  if(!res.out.length)conLine('(программа ничего не вывела)','dim');
  status.textContent='Выполнено · '+res.steps+' '+plural(res.steps,'шаг','шага','шагов');status.className='con-status ok';
  setErr(0);
 }else{
  conLine('Ошибка'+(res.err.line?' (строка '+res.err.line+')':'')+': '+res.err.msg,'err');
  status.textContent='Ошибка';status.className='con-status err';
  setErr(res.err.line);
 }
 return res;
}
function check(){
 var t=task(),res=run();
 tests.hidden=false;
 var got=res.out.map(function(s){return s.trim()});
 var match=res.ok&&got.length===t.expect.length&&t.expect.every(function(v,i){return got[i]===v});
 var fmtOk=res.ok&&got.length===t.expect.length;
 tests.innerHTML='<div class="test '+(match?'pass':'fail')+'">'+icon(match?'checkCircle':'x')+'<span>Тест 1 · Вывод совпадает с ожидаемым</span><em>'+(match?'пройден':'не пройден')+'</em></div>'+
 '<div class="test '+(fmtOk?'pass':'fail')+'">'+icon(fmtOk?'checkCircle':'x')+'<span>Тест 2 · Количество строк вывода</span><em>'+(fmtOk?'пройден':'не пройден')+'</em></div>';
 if(match){
  st.solved[st.idx]=true;renderDots();
  status.textContent='Зачёт ✓';status.className='con-status ok';
  aiSay('🎉 <b>Зачёт!</b> Вывод в точности совпал с ожидаемым: '+t.expect.join(', ')+'. Жми «Следующее задание» — там новая ловушка.');
 }else if(!res.ok){
  aiSay('Сначала исправь ошибку в коде — я подсветил строку. '+res.err.msg);
 }else{
  aiSay('Пока не то. Ожидалось: <b>'+t.expect.join(', ')+'</b>, получено: <b>'+(got.join(', ')||'пусто')+'</b>. Подсказка: '+t.hint);
 }
}
ta.addEventListener('input',function(){refresh();setErr(0)});
ta.addEventListener('scroll',syncScroll);
ta.addEventListener('keydown',function(e){
 if(e.key==='Tab'){
  e.preventDefault();
  var s=ta.selectionStart,en=ta.selectionEnd;
  ta.value=ta.value.slice(0,s)+'    '+ta.value.slice(en);
  ta.selectionStart=ta.selectionEnd=s+4;refresh();
 }else if(e.key==='Enter'&&!e.ctrlKey&&!e.metaKey){
  e.preventDefault();
  var s2=ta.selectionStart,before=ta.value.slice(0,s2),lines=before.split('\n'),last=lines[lines.length-1];
  var ind=(last.match(/^ */)||[''])[0];
  if(/:\s*$/.test(last))ind+='    ';
  var ins='\n'+ind;
  ta.value=before+ins+ta.value.slice(ta.selectionEnd);
  ta.selectionStart=ta.selectionEnd=s2+ins.length;refresh();
 }else if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();run()}
});
on(root,'click','[data-run]',function(){var r=run();if(r.ok)aiSay('Программа выполнена без ошибок за '+r.steps+' '+plural(r.steps,'шаг','шага','шагов')+'. Теперь нажми «Проверить решение» — сверю вывод с эталоном.');else aiSay('Лови ошибку: <b>'+esc(r.err.msg)+'</b>'+(r.err.line?' в строке '+r.err.line:'')+'. Исправь и запусти снова — я рядом.')});
on(root,'click','[data-check]',check);
on(root,'click','[data-bug]',function(){
 var b=task().bug;
 if(b.line)setErr(b.line);
 aiSay(icon('bug')+' <b>Анализ кода:</b> '+b.msg);
});
on(root,'click','[data-explain]',function(){
 aiSay('<b>Разбор алгоритма:</b><ol class="ai-list">'+task().explain.map(function(s){return '<li>'+s+'</li>'}).join('')+'</ol>');
});
on(root,'click','[data-hint]',function(){aiSay(icon('bulb')+' <b>Подсказка:</b> '+task().hint)});
on(root,'click','[data-reset]',function(){ta.value=task().code;refresh();setErr(0);con.innerHTML='<div class="con-line dim">Код сброшен к исходному. Запусти заново!</div>';tests.hidden=true;status.textContent='Готово к запуску';status.className='con-status';aiSay('Код возвращён к исходному виду. Начни с запуска — что выведет программа?')});
on(root,'click','[data-next]',function(){st.idx=(st.idx+1)%CTASKS.length;loadTask()});
loadTask();
return {destroy:function(){st.dead=true;st.timers.forEach(clearTimeout)}};
}
/* ---------- toasts ---------- */
function toast(type,msg,ms){
var box=$('#toasts');if(!box)return;
var t=D.createElement('div');t.className='toast '+type;
var icn={success:'checkCircle',error:'alert',info:'info',warning:'alert'}[type]||'info';
t.innerHTML=icon(icn)+'<div class="t-msg">'+msg+'</div><button type="button" class="t-x" aria-label="Закрыть">'+icon('x')+'</button><i class="t-bar"></i>';
box.appendChild(t);
requestAnimationFrame(function(){t.classList.add('in')});
var life=ms||4200;
$('.t-bar',t).style.animationDuration=life+'ms';
var id=setTimeout(kill,life);
function kill(){clearTimeout(id);t.classList.remove('in');t.classList.add('out');setTimeout(function(){t.remove()},300)}
$('.t-x',t).addEventListener('click',kill);
while(box.children.length>4)box.firstChild.remove();
}
/* ---------- modals ---------- */
var modalStack=[];
function openModal(o){
var ov=D.createElement('div');ov.className='modal-ov'+(o.cls?' '+o.cls:'');
ov.innerHTML='<div class="modal-card '+(o.size||'md')+'" role="dialog" aria-modal="true">'+(o.hideClose?'':'<button type="button" class="modal-x" aria-label="Закрыть">'+icon('x')+'</button>')+'<div class="modal-body"></div></div>';
var body=$('.modal-body',ov);body.innerHTML=o.html||'';
$('#modal-root').appendChild(ov);
D.body.classList.add('no-scroll');
requestAnimationFrame(function(){requestAnimationFrame(function(){ov.classList.add('open')})});
var closed=false;
function close(){
 if(closed)return;closed=true;
 ov.classList.remove('open');
 setTimeout(function(){ov.remove();modalStack=modalStack.filter(function(m){return m.close!==close});if(!modalStack.length&&!mmenuOpen)D.body.classList.remove('no-scroll')},280);
 if(o.onClose)o.onClose();
}
modalStack.push({close:close});
ov.addEventListener('pointerdown',function(e){if(e.target===ov&&o.dismiss!==false)close()});
var x=$('.modal-x',ov);if(x)x.addEventListener('click',close);
if(o.onMount)o.onMount(body,close);
return close;
}
D.addEventListener('keydown',function(e){
if(e.key==='Escape'){if(modalStack.length)modalStack[modalStack.length-1].close();else if(mmenuOpen)closeMobile()}
});
/* ---------- analytics helper ---------- */
function trackEvent(event,meta){
 try{
  fetch('/api/events',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({event:event,path:location.pathname+location.hash,meta:meta||{}})}).catch(function(){});
 }catch(e){}
}
/* ---------- auth ---------- */
function vEmail(v){return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)}
function authHTML(mode,opts){
opts=opts||{};
var tabs=mode==='recover'?'':'<div class="auth-tabs"><button type="button" data-mode="login" class="'+(mode==='login'?'on':'')+'">Вход</button><button type="button" data-mode="register" class="'+(mode==='register'?'on':'')+'">Регистрация</button></div>';
var head='<div class="auth-head"><div class="auth-logo">'+icon('zap')+'</div><h3>'+(mode==='login'?'С возвращением!':mode==='register'?'Создай бесплатный аккаунт':'Восстановление пароля')+'</h3><p>'+(mode==='login'?'Продолжи подготовку с того места, где остановился.':mode==='register'?'Диагностика, персональный план и 5 сообщений ИИ каждый день — бесплатно.':'Укажи почту — пришлём ссылку для сброса пароля.')+'</p></div>';
var form='';
if(mode==='register'){
 var exam=opts.exam||'ЕГЭ';
 form='<div class="field"><label>Имя</label><input type="text" data-f="name" placeholder="Как тебя зовут?" value="'+esc(opts.name||'')+'"></div>'+
 '<div class="field"><label>Почта</label><input type="email" data-f="email" placeholder="you@example.ru"></div>'+
 '<div class="field"><label>Пароль</label><input type="password" data-f="pass" placeholder="Минимум 6 символов"></div>'+
 '<div class="field-row"><div class="field"><label>Экзамен</label><select data-f="exam"><option'+(exam==='ЕГЭ'?' selected':'')+'>ЕГЭ</option><option'+(exam==='ОГЭ'?' selected':'')+'>ОГЭ</option></select></div>'+
 '<div class="field"><label>Предметы</label><div class="check-row"><label class="ck"><input type="checkbox" data-subj="math" checked><i></i>Математика</label><label class="ck"><input type="checkbox" data-subj="inf" checked><i></i>Информатика</label></div></div></div>'+
 (opts.plan==='pro'?'<div class="plan-note">'+icon('zap')+'<span>Выбран тариф <b>PRO</b> — после регистрации откроется оформление подписки (демо).</span></div>':'')+
 '<label class="ck agree"><input type="checkbox" data-f="agree"><i></i><span>Принимаю <a href="#/legal" data-nav="/legal">условия сервиса</a> и политику конфиденциальности</span></label>'+
 '<button type="button" class="btn btn-primary btn-lg btn-block" data-submit>'+icon('arrowR')+'Создать аккаунт бесплатно</button>';
}else if(mode==='login'){
 form='<div class="field"><label>Почта</label><input type="email" data-f="email" placeholder="you@example.ru"></div>'+
 '<div class="field"><label>Пароль</label><input type="password" data-f="pass" placeholder="Твой пароль"></div>'+
 '<div class="auth-links"><button type="button" class="link" data-mode="recover">Забыли пароль?</button></div>'+
 '<button type="button" class="btn btn-primary btn-lg btn-block" data-submit>'+icon('arrowR')+'Войти</button>';
}else{
 form='<div class="field"><label>Почта</label><input type="email" data-f="email" placeholder="you@example.ru"></div>'+
 '<button type="button" class="btn btn-primary btn-lg btn-block" data-submit>'+icon('mail')+'Отправить ссылку</button>'+
 '<div class="auth-links"><button type="button" class="link" data-mode="login">← Вернуться ко входу</button></div>';
}
return '<div class="auth">'+tabs+head+'<div class="auth-form">'+form+'</div><a href="/app/" class="btn btn-soft btn-block" style="margin-top:12px">'+icon('zap')+'Быстрый вход (демо) → /app/</a><p class="demo-note">'+icon('info')+'Регистрация и вход работают через серверный API (/api/auth). Данные защищены по 152-ФЗ.</p></div>';
}
function wireAuth(root,done,mode,opts){
var cur=mode;
function rerender(m){cur=m;root.innerHTML=authHTML(m,opts)}
if(root._aw)return;
root._aw=true;
on(root,'click','[data-mode]',function(e,b){rerender(b.getAttribute('data-mode'))});
on(root,'click','[data-submit]',function(e,btn){
 var get=function(f){var el=$('[data-f="'+f+'"]',root);return el?el.value.trim():''};
 $$('.field',root).forEach(function(f){f.classList.remove('err')});
 var bad=[];
 if(cur==='register'&&get('name').length<2)bad.push('name');
 if(!vEmail(get('email')))bad.push('email');
 if(cur!=='recover'&&get('pass').length<6)bad.push('pass');
 if(cur==='register'&&!$('[data-f="agree"]',root).checked)bad.push('agree');
 if(bad.length){
  bad.forEach(function(f){var el=$('[data-f="'+f+'"]',root);var fl=el.closest('.field')||el.closest('.ck');if(fl)fl.classList.add('err')});
  toast('error',cur==='register'?'Проверь поля: имя, почту, пароль (от 6 символов) и согласие с условиями.':cur==='login'?'Введи корректную почту и пароль от 6 символов.':'Введи корректную почту.');
  return;
 }
 btn.classList.add('loading');btn.disabled=true;
 if(cur==='recover'){
  var recEmail=get('email');
  fetch('/api/leads',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind:'support',email:recEmail,topic:'password_reset',message:'Запрос восстановления пароля с главной страницы'})})
  .then(function(r){return r.json().catch(function(){return {}}).then(function(d){return {ok:r.ok,data:d}})})
  .then(function(res){
   btn.classList.remove('loading');btn.disabled=false;
   if(!res.ok){
    var rmsg=(res.data&&(res.data.detail||res.data.error))||'Не удалось отправить заявку. Попробуй позже.';
    toast('error',typeof rmsg==='string'?rmsg:'Ошибка отправки заявки');
    return;
   }
   var tn=(res.data&&res.data.ticket_number)||'—';
   root.innerHTML='<div class="auth-done">'+icon('mail')+'<h3>Заявка #'+esc(tn)+' принята</h3><p>Ответим на <b>'+esc(recEmail)+'</b> в рабочие часы 9:00–21:00 мск и поможем восстановить доступ.</p><button type="button" class="btn btn-ghost" data-mode="login">Вернуться ко входу</button></div>';
  })
  .catch(function(){
   btn.classList.remove('loading');btn.disabled=false;
   toast('error','Сервер временно недоступен. Попробуй повторить запрос позже.');
  });
  return;
 }
 var ep=cur==='register'?'/api/auth/register':'/api/auth/login';
 var payload;
 if(cur==='register'){
  var examSel=$('[data-f="exam"]',root);
  var subjs=[];
  var cM=$('[data-subj="math"]',root),cI=$('[data-subj="inf"]',root);
  if(cM&&cM.checked)subjs.push('math');
  if(cI&&cI.checked)subjs.push('inf');
  if(!subjs.length)subjs.push('math');
  payload={name:get('name'),email:get('email'),password:get('pass'),role:'student',exam_type:(examSel&&examSel.value==='ОГЭ'?'oge':'ege'),subjects:subjs,consent_pdn:true,diag:S.diag||undefined};
 }else{
  payload={email:get('email'),password:get('pass')};
 }
 fetch(ep,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
 .then(function(r){return r.json().catch(function(){return {}}).then(function(d){return {ok:r.ok,status:r.status,data:d}})})
 .then(function(res){
  btn.classList.remove('loading');btn.disabled=false;
  if(!res.ok){
   var msg=(res.data&&(res.data.detail||res.data.error||res.data.message))||'Не удалось выполнить вход. Проверь данные.';
   toast('error',typeof msg==='string'?msg:'Ошибка авторизации');
   return;
  }
  var tok=(res.data&&(res.data.token||res.data.access_token))||'';
  if(tok){try{localStorage.setItem('bezshpor_token',tok)}catch(err){}}
  var u=(res.data&&res.data.user)||{name:cur==='register'?get('name'):get('email').split('@')[0],email:get('email'),plan:opts&&opts.plan==='pro'?'pro':'free'};
  S.user=u;LS.set('user',S.user);Bus.emit('auth',S.user);
  trackEvent(cur==='register'?'register_success':'login_success',{plan:opts&&opts.plan});
  toast('success',cur==='register'?'Аккаунт создан! Переходим в кабинет…':'С возвращением! Переходим в кабинет…');
  if(done)done();
  setTimeout(function(){location.href='/app/'},250);
 })
 .catch(function(){
  btn.classList.remove('loading');btn.disabled=false;
  toast('error','Сервер /api временно недоступен. Попробуй позже или перейди в /app/.');
 });
});
}
function openAuth(mode,opts){
 trackEvent('open_auth',{mode:mode,plan:opts&&opts.plan});
 openModal({size:'sm',cls:'auth-modal',html:authHTML(mode,opts),onMount:function(body,close){
  wireAuth(body,close,mode,opts);
  var first=$('input',body);if(first)setTimeout(function(){first.focus()},320);
 }});
}
/* ---------- support & site assistant ---------- */
function supportHTML(){
return '<div class="support"><div class="auth-head"><div class="auth-logo teal">'+icon('msg')+'</div><h3>Поддержка и Помощник</h3><p>Задай вопрос ИИ-помощнику по сайту или оставь обращение команде.</p></div>'+
'<div class="sup-tabs"><button type="button" class="on" data-suptab="asst">Помощник по сайту</button><button type="button" data-suptab="form">Написать в поддержку</button></div>'+
'<div data-supview="asst" class="asst-box">'+
'<div class="asst-msgs" id="siteAsstMsgs"><div class="asst-bub bot">Привет! Подскажу про тарифы 890 ₽ / 1 490 ₽, пакет «Бустер 190 ₽», лекции с Котом Пифагором и Бобром Байтом, оплату по СБП и возврат.</div></div>'+
'<div class="asst-chips"><button type="button" data-asstq="Сколько стоят тарифы?">Тарифы</button><button type="button" data-asstq="Что такое Бустер 190 ₽?">Бустер</button><button type="button" data-asstq="Как отменить подписку?">Отмена</button></div>'+
'<div class="asst-row"><input type="text" data-asstin placeholder="Спроси о «без Шпор»…"><button type="button" class="btn btn-primary btn-sm" data-asstsend>'+icon('send')+'</button></div>'+
'</div>'+
'<div data-supview="form" hidden>'+
'<div class="sup-contacts"><a href="mailto:support@bezshpor.ru">'+icon('mail')+'support@bezshpor.ru</a><span class="small muted">Ответы и отчёты — прямо внутри сайта</span></div>'+
'<div class="field"><label>Тема</label><select data-f="topic"><option>Вопрос по подготовке</option><option>Оплата и подписка</option><option>Техническая проблема</option><option>Сотрудничество</option><option>Другое</option></select></div>'+
'<div class="field"><label>Твоя почта</label><input type="email" data-f="email" placeholder="you@example.ru"></div>'+
'<div class="field"><label>Сообщение</label><textarea data-f="msg" rows="4" placeholder="Опиши вопрос — чем подробнее, тем быстрее поможем"></textarea></div>'+
'<button type="button" class="btn btn-primary btn-block" data-send>'+icon('send')+'Отправить сообщение</button>'+
'</div></div>';
}
function wireSupport(root){
 on(root,'click','[data-suptab]',function(e,b){
  var tb=b.getAttribute('data-suptab');
  $$('[data-suptab]',root).forEach(function(x){x.classList.toggle('on',x===b)});
  $$('[data-supview]',root).forEach(function(v){v.hidden=v.getAttribute('data-supview')!==tb});
 });
 function askSiteAsst(q){
  q=(q||'').trim();if(!q)return;
  var box=$('#siteAsstMsgs',root);if(!box)return;
  var u=D.createElement('div');u.className='asst-bub user';u.textContent=q;box.appendChild(u);
  var inp=$('[data-asstin]',root);if(inp)inp.value='';
  var wait=D.createElement('div');wait.className='asst-bub bot';wait.textContent='Печатаю ответ…';box.appendChild(wait);box.scrollTop=box.scrollHeight;
  fetch('/api/site-assistant',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q})})
  .then(function(r){return r.json().catch(function(){return {}}).then(function(d){return {ok:r.ok,data:d}})})
  .then(function(res){
   wait.textContent=(res.ok&&res.data&&(res.data.reply||res.data.answer||res.data.message))||'Сервер помощника временно недоступен. Переключись на вкладку «Написать в поддержку».';
   box.scrollTop=box.scrollHeight;
  })
  .catch(function(){
   wait.textContent='Не удалось подключиться к помощнику. Оставь вопрос во вкладке «Написать в поддержку».';
   box.scrollTop=box.scrollHeight;
  });
 }
 on(root,'click','[data-asstq]',function(e,b){askSiteAsst(b.getAttribute('data-asstq'))});
 on(root,'click','[data-asstsend]',function(){var inp=$('[data-asstin]',root);if(inp)askSiteAsst(inp.value)});
 on(root,'keydown','[data-asstin]',function(e){if(e.key==='Enter'){e.preventDefault();askSiteAsst(e.target.value)}});
 on(root,'click','[data-send]',function(e,btn){
  var email=$('[data-f="email"]',root).value.trim(),msg=$('[data-f="msg"]',root).value.trim(),topic=$('[data-f="topic"]',root).value;
  var ok=true;
  if(!vEmail(email)){$('[data-f="email"]',root).closest('.field').classList.add('err');ok=false}
  if(msg.length<10){$('[data-f="msg"]',root).closest('.field').classList.add('err');ok=false}
  if(!ok){toast('error','Укажи корректную почту и сообщение от 10 символов.');return}
  btn.classList.add('loading');btn.disabled=true;
  fetch('/api/leads',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind:'support',email:email,topic:topic,message:msg})})
  .then(function(r){return r.json().catch(function(){return {}}).then(function(d){return {ok:r.ok,data:d}})})
  .then(function(res){
   btn.classList.remove('loading');btn.disabled=false;
   if(!res.ok){toast('error','Не удалось отправить обращение. Попробуй позже.');return}
   var num=(res.data&&res.data.id)||(1000+Math.floor(Math.random()*9000));
   root.innerHTML='<div class="auth-done">'+icon('checkCircle')+'<h3>Сообщение отправлено!</h3><p>Ответим на <b>'+esc(email)+'</b> в течение рабочего дня. Номер обращения: <b>#'+esc(num)+'</b>.</p></div>';
   toast('success','Обращение отправлено в поддержку');
  })
  .catch(function(){
   btn.classList.remove('loading');btn.disabled=false;
   toast('error','Нет связи с сервером /api/leads. Проверь соединение или напиши на support@bezshpor.ru.');
  });
 });
}
function openSupport(){openModal({size:'sm',html:supportHTML(),onMount:function(body){wireSupport(body)}})}
/* ---------- cookies ---------- */
function hideCookie(){var c=$('#cookie');if(c)c.classList.remove('show')}
function saveCookies(a,m){S.cookies={n:1,a:a?1:0,m:m?1:0};LS.set('cookies',S.cookies);hideCookie();toast('success','Настройки cookies сохранены')}
function openCookieSettings(){
var cur=S.cookies||{n:1,a:1,m:0};
openModal({size:'sm',html:'<div class="auth-head"><div class="auth-logo violet">'+icon('settings')+'</div><h3>Настройки cookies</h3><p>Мы используем cookies, чтобы платформа работала стабильно и становилась лучше.</p></div>'+
'<div class="ck-list">'+
'<div class="ck-row"><div><b>Необходимые</b><p>Работа сайта, вход, сохранение прогресса. Всегда включены.</p></div><label class="switch"><input type="checkbox" checked disabled><i></i></label></div>'+
'<div class="ck-row"><div><b>Аналитика</b><p>Анонимная статистика: какие разделы полезны, где возникают ошибки.</p></div><label class="switch"><input type="checkbox" data-ck="a"'+(cur.a?' checked':'')+'><i></i></label></div>'+
'<div class="ck-row"><div><b>Маркетинг</b><p>Персональные предложения и напоминания о занятиях.</p></div><label class="switch"><input type="checkbox" data-ck="m"'+(cur.m?' checked':'')+'><i></i></label></div></div>'+
'<button type="button" class="btn btn-primary btn-block" data-save>'+icon('check')+'Сохранить настройки</button>',
onMount:function(body,close){
 on(body,'click','[data-save]',function(){saveCookies($('[data-ck="a"]',body).checked,$('[data-ck="m"]',body).checked);close()});
}});
}
function initCookieBanner(){
if(S.cookies)return;
setTimeout(function(){
 var c=$('#cookie');
 c.innerHTML='<div class="ck-ic">'+icon('shield')+'</div><div class="ck-txt"><b>Мы бережно относимся к данным</b><p>Используем cookies для работы сервиса и анонимной аналитики. <button type="button" class="link" data-set>Настроить</button></p></div><div class="ck-btns"><button type="button" class="btn btn-ghost btn-sm" data-min>Только необходимые</button><button type="button" class="btn btn-primary btn-sm" data-all>Принять все</button></div>';
 c.classList.add('show');
 on(c,'click','[data-all]',function(){saveCookies(true,true)});
 on(c,'click','[data-min]',function(){saveCookies(false,false)});
 on(c,'click','[data-set]',openCookieSettings);
},1400);
}
/* ---------- parent report ---------- */
function openReport(){
openModal({size:'lg',html:
'<div class="report"><div class="rep-head"><div><span class="chip chip-blue">Еженедельный отчёт</span><h3>Алексей · 11 класс · ЕГЭ</h3><p>7–13 декабря 2026 · обновляется каждый понедельник прямо в кабинете родителя на сайте</p></div><div class="rep-score">'+icon('flame')+'<b>6/7</b><span>дней занятий</span></div></div>'+
'<div class="rep-week">'+['Пн','Вт','Ср','Чт','Пт','Сб','Вс'].map(function(d,i){return '<div class="rw'+(i===3?' off':'')+'"><i></i><span>'+d+'</span></div>'}).join('')+'</div>'+
'<div class="rep-grid">'+
'<div class="rep-card"><span>Математика · профиль</span><b>74<i>/100</i></b><div class="rep-bar"><i style="width:74%"></i></div><em class="up">'+icon('arrowUp')+'+6 за неделю</em></div>'+
'<div class="rep-card"><span>Информатика</span><b>82<i>/100</i></b><div class="rep-bar vio"><i style="width:82%"></i></div><em class="up">'+icon('arrowUp')+'+7 за неделю</em></div>'+
'<div class="rep-card"><span>Решено заданий</span><b>86</b><em>из них 74 верно · 86%</em></div>'+
'<div class="rep-card"><span>Время за обучением</span><b>4 ч 20 м</b><em>в среднем 37 мин в день</em></div>'+
'<div class="rep-card"><span>Пробный ЕГЭ</span><b>71<i>/100</i></b><em>прошлый пробник: 64 · +7</em></div>'+
'<div class="rep-card"><span>Пройдено программы</span><b>54%</b><div class="rep-bar lime"><i style="width:54%"></i></div><em>по плану к марту</em></div></div>'+
'<div class="rep-rec"><h4>'+icon('bulb')+'Рекомендации ИИ</h4><ul><li>Слабая тема недели — <b>стереометрия</b>: добавить 2 коротких занятия по 20 минут.</li><li>Отличная динамика в Python: можно переходить к заданиям №26–27.</li><li>Серия занятий 16 дней — предложите небольшую награду за постоянство 🙂</li></ul></div>'+
'<div class="rep-send"><input type="email" placeholder="Почта родителя" data-repmail><button type="button" class="btn btn-primary" data-repsend>'+icon('mail')+'Отправить отчёт</button></div></div>',
onMount:function(body){
 on(body,'click','[data-repsend]',function(e,btn){
  var v=$('[data-repmail]',body).value.trim();
  if(!vEmail(v)){toast('error','Введи корректную почту родителя');return}
  btn.classList.add('loading');btn.disabled=true;
  fetch('/api/leads',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind:'parent_report',email:v,topic:'Запрос примера отчёта родителя',message:'Отправить еженедельный отчёт родителя на почту'})})
  .then(function(r){
   btn.classList.remove('loading');btn.disabled=false;
   if(!r.ok){toast('error','Не удалось отправить заявку. Попробуй позже.');return}
   toast('success','Заявка сохранена — отчёт придёт на '+esc(v));
  })
  .catch(function(){
   btn.classList.remove('loading');btn.disabled=false;
   toast('error','Нет связи с сервером /api/leads.');
  });
 });
}});
}
/* ---------- header / mobile ---------- */
var mmenuOpen=false;
function ddHTML(){
return '<div class="dd" id="dd"><div class="dd-col"><span>ЕГЭ</span>'+
DIRS.filter(function(d){return d.exam==='ЕГЭ'}).map(function(d){return '<a href="#'+d.path+'" data-nav="'+d.path+'"><i class="dd-ic hue-'+d.hue+'">'+icon(d.ic)+'</i><div><b>'+d.title+'</b><small>'+d.tasks+' заданий · '+d.topics+' '+plural(d.topics,'тема','темы','тем')+'</small></div></a>'}).join('')+
'</div><div class="dd-col"><span>ОГЭ</span>'+
DIRS.filter(function(d){return d.exam==='ОГЭ'}).map(function(d){return '<a href="#'+d.path+'" data-nav="'+d.path+'"><i class="dd-ic hue-'+d.hue+'">'+icon(d.ic)+'</i><div><b>'+d.title+'</b><small>'+d.tasks+' заданий · '+d.topics+' '+plural(d.topics,'тема','темы','тем')+'</small></div></a>'}).join('')+
'<a href="#/ege" data-nav="/ege" class="dd-all">Все направления ЕГЭ '+icon('arrowR')+'</a><a href="#/oge" data-nav="/oge" class="dd-all">Все направления ОГЭ '+icon('arrowR')+'</a></div></div>';
}
function headerActions(){
if(S.user){
 var ini=S.user.name.split(' ').map(function(w){return w.charAt(0)}).join('').slice(0,2).toUpperCase();
 return '<div class="user-wrap"><button type="button" class="user-chip" data-user><span class="u-ava">'+esc(ini)+'</span><span class="u-name">'+esc(S.user.name)+'</span>'+icon('chevD')+'</button><div class="user-dd" hidden><a href="#/dashboard" data-nav="/dashboard">'+icon('home')+'Личный кабинет</a><button type="button" data-logout>'+icon('logout')+'Выйти</button></div></div>';
}
return '<a href="/app/" class="btn btn-soft btn-sm">Кабинет</a><button type="button" class="btn btn-ghost btn-sm" data-auth="login">Войти</button><button type="button" class="btn btn-primary btn-sm" data-auth="register">Начать бесплатно</button>';
}
function renderHeader(){
var h=$('#hdr');
h.innerHTML='<div class="container hdr-in">'+
'<a href="#/" class="logo" data-nav="/" aria-label="без Шпор — на главную"><span class="logo-mark">'+icon('zap')+'</span><span class="logo-txt">без <s>Шпор</s></span></a>'+
'<nav class="hdr-nav" aria-label="Основная навигация"><div class="dd-wrap"><button type="button" class="nav-link" data-dd>Предметы '+icon('chevD')+'</button>'+ddHTML()+'</div>'+
'<a href="#features" class="nav-link" data-sec="features">Возможности</a><a href="#how" class="nav-link" data-sec="how">Как это работает</a><a href="#pricing" class="nav-link" data-sec="pricing">Тарифы</a><a href="#faq" class="nav-link" data-sec="faq">Вопросы</a></nav>'+
'<div class="hdr-actions">'+headerActions()+'</div>'+
'<button type="button" class="burger" data-burger aria-label="Меню">'+icon('menu')+'</button></div>';
}
function closeDD(){var w=$('.dd-wrap');if(w)w.classList.remove('open');var u=$('.user-dd');if(u)u.hidden=true}
function openMobile(){
mmenuOpen=true;
var m=$('#mmenu');
m.innerHTML='<div class="mm-head"><span class="logo"><span class="logo-mark">'+icon('zap')+'</span><span class="logo-txt">без <s>Шпор</s></span></span><button type="button" class="mm-x" data-mclose aria-label="Закрыть">'+icon('x')+'</button></div>'+
'<div class="mm-links"><a href="#features" data-sec="features">Возможности</a><a href="#how" data-sec="how">Как это работает</a><a href="#pricing" data-sec="pricing">Тарифы</a><a href="#faq" data-sec="faq">Вопросы и ответы</a><a href="#/parents" data-nav="/parents">Для родителей</a><a href="#/support" data-nav="/support">Поддержка</a></div>'+
'<div class="mm-sub"><span>Направления</span>'+DIRS.map(function(d){return '<a href="#'+d.path+'" data-nav="'+d.path+'"><i class="dd-ic hue-'+d.hue+'">'+icon(d.ic)+'</i>'+d.exam+' · '+d.title+'</a>'}).join('')+'</div>'+
'<div class="mm-actions"><a href="/app/" class="btn btn-soft btn-block">'+icon('home')+'Кабинет (/app/)</a>'+(S.user?'<button type="button" class="btn btn-primary btn-block" data-nav="/dashboard">'+icon('home')+'Личный кабинет</button><button type="button" class="btn btn-ghost btn-block" data-logout>'+icon('logout')+'Выйти</button>':'<button type="button" class="btn btn-ghost btn-block" data-auth="login">Войти</button><button type="button" class="btn btn-primary btn-block" data-auth="register">Начать бесплатно '+icon('arrowR')+'</button>')+'</div>';
m.classList.add('open');D.body.classList.add('no-scroll');
}
function closeMobile(){if(!mmenuOpen)return;mmenuOpen=false;$('#mmenu').classList.remove('open');if(!modalStack.length)D.body.classList.remove('no-scroll')}
function logout(){S.user=null;LS.del('user');Bus.emit('auth',null);renderHeader();toast('info','Вы вышли из аккаунта');if(S.route==='/dashboard')navigate('/')}
function initHeader(){
renderHeader();
W.addEventListener('scroll',function(){
 $('#hdr').classList.toggle('scrolled',W.scrollY>10);
 var bt=$('#fabTop');if(bt)bt.classList.toggle('show',W.scrollY>600);
},{passive:true});
D.addEventListener('click',function(e){
 var t=e.target;
 if(t.closest('[data-dd]')){var w=$('.dd-wrap');w.classList.toggle('open');return}
 if(t.closest('[data-user]')){var u=$('.user-dd');u.hidden=!u.hidden;return}
 if(!t.closest('.dd-wrap')){var w2=$('.dd-wrap');if(w2)w2.classList.remove('open')}
 if(!t.closest('.user-wrap')){var u2=$('.user-dd');if(u2)u2.hidden=true}
 if(t.closest('[data-burger]')){openMobile();return}
 if(t.closest('[data-mclose]')){closeMobile();return}
 var au=t.closest('[data-auth]');if(au){openAuth(au.getAttribute('data-auth'),{plan:au.getAttribute('data-plan')||undefined,exam:au.getAttribute('data-exam-pre')||undefined});closeMobile();return}
 if(t.closest('[data-report]')){openReport();return}
 var ex=t.closest('[data-exam]');if(ex){var ev=ex.getAttribute('data-exam');if(ev==='ege'||ev==='oge'){startExam(ev);return}}
 if(t.closest('[data-example]')){openExampleResults();return}
 if(t.closest('[data-support]')){openSupport();return}
 if(t.closest('[data-logout]')){logout();closeMobile();return}
 var nav=t.closest('[data-nav]');
 if(nav){e.preventDefault();closeMobile();closeDD();navigate(nav.getAttribute('data-nav'));return}
 var sec=t.closest('[data-sec]');
 if(sec){e.preventDefault();closeMobile();closeDD();var sid=sec.getAttribute('data-sec');if(sid==='pricing')trackEvent('view_pricing');if(sid==='ai-demo')trackEvent('open_demo');goSection(sid)}
});
Bus.on('auth',function(){renderHeader()});
}
/* ---------- footer & fabs ---------- */
function renderFooter(){
var cols=[
['Платформа',[['Возможности','sec:features'],['Тарифы','sec:pricing'],['ИИ-помощник','nav:/ai'],['Диагностика','nav:/diagnostics'],['Пробники','sec:exams'],['Войти','auth:login']]],
['Подготовка',[['ЕГЭ · Математика профиль','nav:/ege/math-profile'],['ЕГЭ · Математика база','nav:/ege/math-base'],['ЕГЭ · Информатика','nav:/ege/informatics'],['ОГЭ · Математика','nav:/oge/math'],['ОГЭ · Информатика','nav:/oge/informatics'],['Банк заданий','sec:dashboard']]],
['Компания',[['О проекте','nav:/legal'],['Контакты','nav:/support'],['Поддержка','nav:/support'],['ВКонтакте','act:vk'],['Для родителей','nav:/parents']]],
['Документы',[['Публичная оферта','nav:/legal?doc=offer'],['Политика конфиденциальности','nav:/legal?doc=privacy'],['Пользовательское соглашение','nav:/legal?doc=terms'],['Условия подписки','nav:/legal?doc=subscription'],['Условия возврата','nav:/legal?doc=refund'],['Согласия','nav:/legal?doc=consent']]]
];
$('#ftr').innerHTML='<div class="container">'+
'<div class="f-grid"><div class="f-brand"><span class="logo"><span class="logo-mark">'+icon('zap')+'</span><span class="logo-txt">без <s>Шпор</s></span></span><p>Интерактивная платформа для самостоятельной подготовки к ЕГЭ и ОГЭ по математике и информатике. Понятные объяснения, проверка решений и кода, план самостоятельной подготовки — 24/7.</p><div class="f-soc"><button type="button" data-act="vk" aria-label="ВКонтакте"><b>VK</b></button><a href="mailto:hello@bezshpor.ru" aria-label="Почта">'+icon('mail')+'</a></div></div>'+
cols.map(function(c){return '<div class="f-col"><span>'+c[0]+'</span>'+c[1].map(function(l){
 var p=l[1].split(':');
 if(p[0]==='nav')return '<a href="#'+p[1]+'" data-nav="'+p[1]+'">'+l[0]+'</a>';
 if(p[0]==='sec')return '<a href="#'+p[1]+'" data-sec="'+p[1]+'">'+l[0]+'</a>';
 if(p[0]==='auth')return '<button type="button" data-auth="login">'+l[0]+'</button>';
 return '<button type="button" data-act="'+p[1]+'">'+l[0]+'</button>';
}).join('')+'</div>'}).join('')+'</div>'+
'<div class="f-ai">'+icon('info')+'<p>Сервис использует искусственный интеллект: ответы и проверки могут содержать неточности — перепроверяйте важные решения. «без Шпор» — программно-информационный сервис для самостоятельной подготовки, не проводит государственную итоговую аттестацию и не выдаёт документы об образовании. Задания готовятся по открытым спецификациям тем ФИПИ. 12+</p></div>'+
'<div class="f-legal"><span>© 2026 «без Шпор» · статус: физлицо — плательщик НПД (тестовый стенд, реквизиты заполняются владельцем перед открытием оплат)</span><span><a href="mailto:hello@bezshpor.ru">hello@bezshpor.ru</a> · <a href="mailto:support@bezshpor.ru">support@bezshpor.ru</a> · <button type="button" class="link" data-ckopen>Настройки cookies</button></span></div></div>';
on($('#ftr'),'click','[data-act]',function(){toast('info','Сообщество ВКонтакте появится к запуску платформы 🙂')});
on($('#ftr'),'click','[data-ckopen]',openCookieSettings);
}
function initFabs(){
$('#fabs').innerHTML='<button type="button" class="fab fab-support" id="fabSup" aria-label="Поддержка">'+icon('msg')+'<i></i><span class="fab-tip">Поддержка</span></button><button type="button" class="fab fab-top" id="fabTop" aria-label="Наверх">'+icon('arrowUp')+'</button>';
$('#fabSup').addEventListener('click',openSupport);
$('#fabTop').addEventListener('click',function(){W.scrollTo({top:0,behavior:'smooth'})});
}
/* ---------- reveal & counters ---------- */
var revealIO=null;
function initReveal(){
revealIO=new IntersectionObserver(function(es){
 es.forEach(function(en){
  if(!en.isIntersecting)return;
  var el=en.target;el.classList.add('in');revealIO.unobserve(el);
  $$('.count',el).forEach(runCounter);
  if(el.classList.contains('count'))runCounter(el);
 });
},{threshold:0.12,rootMargin:'0px 0px -40px 0px'});
}
function refreshReveals(scope){
$$('.rv',scope||D).forEach(function(el){if(!el.classList.contains('in'))revealIO.observe(el)});
$$('.count',scope||D).forEach(function(el){if(!el.getAttribute('data-done'))revealIO.observe(el)});
}
function runCounter(el){
if(el.getAttribute('data-done'))return;el.setAttribute('data-done','1');
var to=parseFloat(el.getAttribute('data-to')),suf=el.getAttribute('data-suf')||'',t0=null;
function step(ts){
 if(!t0)t0=ts;
 var p=Math.min(1,(ts-t0)/1100),e=1-Math.pow(1-p,3);
 el.textContent=fmt(to*e)+suf;
 if(p<1)requestAnimationFrame(step);
}
requestAnimationFrame(step);
}
/* ---------- hero ---------- */
var heroTimer=null,heroRAF=null,heroPhase=0;
function heroHTML(){
return '<section id="hero"><div class="hero-bg" aria-hidden="true"><i class="blob b1"></i><i class="blob b2"></i><i class="blob b3"></i><span class="fchip fc1">∑</span><span class="fchip fc2">π</span><span class="fchip fc3">√x</span><span class="fchip fc4">&lt;/&gt;</span><span class="fchip fc5">log₂</span></div>'+
'<div class="container hero-grid"><div class="hero-copy">'+
'<span class="eyebrow rv">'+icon('spark')+'Интерактивная платформа для самостоятельной подготовки к ЕГЭ и ОГЭ</span>'+
'<h1 class="rv" style="--d:.06s">Готовься к ЕГЭ и ОГЭ <span class="grad-txt">в своём темпе</span></h1>'+
'<p class="hero-sub rv" style="--d:.12s">Разбирай сложные темы, решай задания и получай понятные объяснения от ИИ-помощника. Мы подскажем, с чего начать и на что обратить внимание.</p>'+
'<div class="hero-cta rv" style="--d:.18s"><button type="button" class="btn btn-primary btn-lg" data-auth="register">Начать бесплатно '+icon('arrowR')+'</button><button type="button" class="btn btn-ghost btn-lg" data-sec="ai-demo">'+icon('play')+'Попробовать ИИ-помощника</button></div>'+
'<ul class="hero-benefits rv" style="--d:.24s"><li>'+icon('checkCircle')+'Твой маршрут — твои правила</li><li>'+icon('clock')+'Доступ 24/7</li><li>'+icon('layers')+'Два предмета в одном доступе</li><li>'+icon('target')+'Добровольная диагностика знаний</li></ul>'+
'<div class="hero-trust rv" style="--d:.3s"><div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><span class="chip chip-teal">52 темы · 4 трека ЕГЭ и ОГЭ</span><span class="chip chip-blue">Пошаговая проверка ответов</span><a class="chip" href="https://fipi.ru/ege/otkrytyy-bank-zadaniy-ege" target="_blank" rel="noopener noreferrer" title="Ты перейдёшь на официальный сайт ФИПИ">Банк ФИПИ ↗</a></div></div>'+
'</div>'+
'<div class="hero-visual rv" style="--d:.15s" id="heroVisual">'+
'<div class="hv-main pdark" data-depth="14"><div class="hv-head"><span class="win-dots"><i></i><i></i><i></i></span><span>Личный кабинет · Алексей</span><span class="hv-live">LIVE</span></div>'+
'<div class="hv-chat" id="hvChat"></div>'+
'<div class="hv-progress"><div class="hv-pr-head"><span>Прогноз балла · математика</span><b id="hvScore">74</b></div><svg viewBox="0 0 300 74" class="hv-chart"><defs><linearGradient id="hvg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#315CFF" stop-opacity=".5"/><stop offset="1" stop-color="#315CFF" stop-opacity="0"/></linearGradient></defs><path d="M6 62 L44 56 L82 58 L120 48 L158 42 L196 34 L234 28 L272 18 L294 14 L294 70 L6 70 Z" fill="url(#hvg)"/><path class="hv-line" d="M6 62 L44 56 L82 58 L120 48 L158 42 L196 34 L234 28 L272 18 L294 14"/><circle cx="294" cy="14" r="4" class="hv-dot"/></svg><div class="hv-pr-foot"><span>сентябрь</span><span>декабрь</span><span class="lime">цель: 90+</span></div></div></div>'+
'<div class="hv-code pdark" data-depth="26"><div class="hv-code-head">'+icon('code')+'<span>main.py</span><em class="ok">'+icon('check')+'проверено</em></div><pre>'+pyHl('for i in range(1, 11):\n    if i % 2 == 0:\n        print(i)')+'</pre><div class="hv-out" id="hvOut"><span>&gt; 2 4 6 8 10</span><em>вывод верный ✓</em></div></div>'+
'<div class="hv-exam pdark" data-depth="20"><svg viewBox="0 0 84 84" class="hv-gauge"><circle cx="42" cy="42" r="34" class="gg-bg"/><circle cx="42" cy="42" r="34" class="gg-fg" id="hvGauge"/></svg><div class="hv-exam-txt"><b id="hvExamN">86</b><span>баллов · пробный ЕГЭ</span><em class="up">'+icon('arrowUp')+'+12 за месяц</em></div></div>'+
'<div class="hv-streak" data-depth="30">'+icon('flame')+'<b>16 дней</b><span>серия занятий</span></div>'+
'</div></div>'+
'<div class="container hero-stats rv" style="--d:.36s"><div><b class="count" data-to="624" id="heroTasksStat">0</b><span>заданий в стартовом банке</span></div><div><b class="count" data-to="52" id="heroTopicsStat">0</b><span>темы по 4 направлениям</span></div><div><b>24/7</b><span>ИИ-помощник на связи</span></div><div><b class="count" data-to="2">0</b><span>предмета в одном доступе</span></div></div>'+
'<div class="container rv" style="margin-top:20px"><div class="card" style="padding:18px 22px;display:flex;gap:14px;flex-wrap:wrap;align-items:center;justify-content:space-between"><div><b style="font-size:1.05rem">Твой маршрут — твои правила</b><p style="margin:6px 0 0;color:var(--mut,#5b6472);max-width:720px;font-size:.94rem">Пройди добровольную диагностику и получи персональные рекомендации или самостоятельно выбери темы, которые хочешь подтянуть. Меняй порядок занятий, пропускай темы и возвращайся к сложным вопросам в любое время.</p></div><button type="button" class="btn btn-soft" data-auth="register">Выбрать темы '+icon('arrowR')+'</button></div></div></section>';
}
var HV_MSGS=[
[['Как решить x² − 5x + 6 = 0?','D = 25 − 24 = 1 → x = (5 ± 1)/2. Корни: <b>3 и 2</b> ✓'],['user','ai']],
[['Проверь мой код, сумма не сходится','Нашёл: <b>range(1, 100)</b> теряет сотню. Замени на range(1, 101) → 5050 ✓'],['user','ai']],
[['Что подтянуть к пробнику?','Слабое место — <b>стереометрия (48%)</b>. Добавил 3 занятия по 20 минут в план 📈'],['user','ai']]
];
function setHeroPhase(p){
var chat=$('#hvChat');if(!chat)return;
var m=HV_MSGS[p%HV_MSGS.length];
chat.innerHTML='<div class="hv-msg u">'+m[0][0]+'</div><div class="hv-msg a"><i class="hv-ava">'+icon('robot')+'</i><div>'+m[0][1]+'</div></div>';
var out=$('#hvOut');if(out){out.classList.remove('play');void out.offsetWidth;out.classList.add('play')}
var sc=$('#hvScore');if(sc)sc.textContent=[74,78,82][p%3];
}
function startHero(){
if(heroTimer)return;
heroPhase=0;setHeroPhase(0);
heroTimer=setInterval(function(){if(D.hidden||S.route!=='/')return;heroPhase++;setHeroPhase(heroPhase)},5200);
var g=$('#hvGauge');if(g){g.style.strokeDasharray='214';g.style.strokeDashoffset='214';requestAnimationFrame(function(){g.style.transition='stroke-dashoffset 1.6s cubic-bezier(.2,.7,.2,1)';g.style.strokeDashoffset=String(214*(1-0.86))})}
var n=$('#hvExamN');if(n){var t0=null;function cnt(ts){if(!t0)t0=ts;var p=Math.min(1,(ts-t0)/1500);n.textContent=Math.round(86*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(cnt)}requestAnimationFrame(cnt)}
if(W.matchMedia&&W.matchMedia('(pointer:fine)').matches){
 var vis=$('#heroVisual'),tx=0,ty=0,cx=0,cy=0;
 var layers=$$('[data-depth]',vis);
 vis.addEventListener('pointermove',function(e){
  var r=vis.getBoundingClientRect();
  tx=(e.clientX-r.left)/r.width-0.5;ty=(e.clientY-r.top)/r.height-0.5;
 });
 vis.addEventListener('pointerleave',function(){tx=0;ty=0});
 function loop(){
  if(S.route!=='/'){heroRAF=null;return}
  cx+=(tx-cx)*0.07;cy+=(ty-cy)*0.07;
  layers.forEach(function(l){var d=parseFloat(l.getAttribute('data-depth'));l.style.transform='translate3d('+(cx*d)+'px,'+(cy*d)+'px,0)'});
  heroRAF=requestAnimationFrame(loop);
 }
 heroRAF=requestAnimationFrame(loop);
}
}
function stopHero(){if(heroTimer){clearInterval(heroTimer);heroTimer=null}if(heroRAF){cancelAnimationFrame(heroRAF);heroRAF=null}}
function marqueeHTML(){
var items=['Производные','Логарифмы','Python','Системы счисления','Параметры','Тригонометрия','Таблицы истинности','Стереометрия','Теория вероятностей','Рекурсия','Планиметрия','Графы'];
var row=items.map(function(t){return '<span>'+t+'</span><i>✦</i>'}).join('');
return '<div class="marquee" aria-hidden="true"><div class="mq-track">'+row+row+'</div></div>';
}
/* ---------- directions ---------- */
function dirCard(d,i){
return '<article class="dir-card rv" style="--d:'+(i*0.07)+'s"><div class="dir-top"><i class="dir-ic hue-'+d.hue+'">'+icon(d.ic)+'</i><span class="chip chip-'+(d.exam==='ЕГЭ'?'blue':'amber')+'">'+d.exam+'</span></div>'+
'<h3>'+d.title+'</h3><p>'+d.desc+'</p>'+
'<div class="dir-stats"><span>'+icon('list')+'<b>'+fmt(d.tasks)+'</b> заданий</span><span>'+icon('book')+'<b>'+d.topics+'</b> '+plural(d.topics,'тема','темы','тем')+'</span></div>'+
'<div class="dir-foot"><button type="button" class="btn btn-primary btn-sm" data-auth="register" data-exam-pre="'+d.exam+'">Начать подготовку</button><a href="#'+d.path+'" data-nav="'+d.path+'" class="dir-link">Посмотреть программу '+icon('arrowR')+'</a></div></article>';
}
function initDirections(sec){
var grid=$('.dir-grid',sec),cur='ЕГЭ';
function render(exam){
 cur=exam;
 $$('.exam-toggle button',sec).forEach(function(b){b.classList.toggle('on',b.getAttribute('data-exam')===exam)});
 var list=DIRS.filter(function(d){return d.exam===exam});
 grid.innerHTML=list.map(dirCard).join('');
 grid.classList.toggle('two',list.length===2);
 refreshReveals(grid);
 $('.dir-count',sec).textContent=list.length+' '+plural(list.length,'направление','направления','направлений')+' · всего на старте 4';
}
on(sec,'click','.exam-toggle button',function(e,b){render(b.getAttribute('data-exam'))});
render('ЕГЭ');
}
function directionsHTML(){
return '<section id="directions" class="sec"><div class="container">'+
'<div class="sec-head rv"><span class="eyebrow">'+icon('grad')+'Направления подготовки</span><h2>К чему ты готовишься?</h2><p class="sec-sub">Платформа запускается со специализацией на математике и информатике — зато по ним выжмем максимум.</p></div>'+
'<div class="dir-bar rv"><div class="exam-toggle" role="tablist"><button type="button" class="on" data-exam="ЕГЭ">ЕГЭ · 11 класс</button><button type="button" data-exam="ОГЭ">ОГЭ · 9 класс</button></div><span class="dir-count"></span></div>'+
'<div class="dir-grid"></div></div></section>';
}
/* ---------- ai demo section ---------- */
function aiDemoHTML(){
return '<section id="ai-demo" class="sec sec-tint"><div class="container ai-grid">'+
'<div class="ai-copy"><span class="eyebrow rv">'+icon('robot')+'Демо · без регистрации</span><h2 class="rv" style="--d:.05s">Попробуй своего будущего репетитора</h2><p class="sec-sub rv" style="--d:.1s">Переключайся между <b>Котом Пифагором</b> по математике и <b>Бобром Байтом</b> по информатике: спроси про логарифмы, попроси проверить решение или дай задачу на Python. Первые 3 сообщения — бесплатно, без аккаунта.</p>'+
'<ul class="ai-points rv" style="--d:.15s"><li><i class="hue-blue">'+icon('bulb')+'</i><div><b>Объясняет по шагам</b><span>и умеет «объяснить проще», если с первого раза непонятно</span></div></li><li><i class="hue-violet">'+icon('camera')+'</i><div><b>Понимает фото заданий</b><span>прикрепи снимок из тетради или сборника</span></div></li><li><i class="hue-teal">'+icon('repeat')+'</i><div><b>Тренирует до автоматизма</b><span>подсказки и похожие задания с проверкой ответа</span></div></li></ul>'+
'<div class="ai-note rv" style="--d:.2s">'+icon('info')+'Демо-сценарий отвечает по ключевым темам. Полный ИИ-репетитор открывается после регистрации. <a href="https://fipi.ru/ege/otkrytyy-bank-zadaniy-ege" target="_blank" rel="noopener noreferrer" style="text-decoration:underline;margin-left:6px">Открыть банк ФИПИ в новой вкладке ↗</a></div></div>'+
'<div class="chat-root rv" style="--d:.12s"></div></div></section>';
}
/* ---------- features bento ---------- */
function featuresHTML(){
var extra={
 'b-ai':'<div class="bx-chat"><span class="u">Почему D &lt; 0 — нет корней?</span><span class="a">Парабола не пересекает ось x — покажу на графике 📈</span></div>',
 'b-code':'<pre class="bx-code">'+pyHl('if n % 2 == 0:\n    print("чётное")')+'</pre>',
 'b-analytics':'<svg viewBox="0 0 200 46" class="bx-spark"><path d="M4 40 L34 34 L64 36 L94 26 L124 20 L154 14 L196 6" class="sp-line"/><path d="M4 40 L34 34 L64 36 L94 26 L124 20 L154 14 L196 6 L196 44 L4 44 Z" class="sp-fill"/></svg>',
 'b-bank':'<div class="bx-chips"><span>№13 · стерео</span><span>№14 · числа</span><span>№18 · параметр</span></div>',
 'b-exam':'<div class="bx-timer">'+icon('timer')+'30 / 90 мин<span>тренировка формата КИМ</span></div>',
 'b-photo':'<div class="bx-scan"><i></i></div>'
};
return '<section id="features" class="sec"><div class="container">'+
'<div class="sec-head rv"><span class="eyebrow">'+icon('grid')+'Возможности платформы</span><h2>Всё необходимое для успешной подготовки</h2><p class="sec-sub">12 инструментов в одном кабинете — от первого объяснения до финального пробника.</p></div>'+
'<div class="bento">'+FEATURES.map(function(f,i){return '<article class="b-card '+f.cls+' rv" style="--d:'+(i%4*0.06)+'s"><i class="b-ic">'+icon(f.ic)+'</i><h3>'+f.t+'</h3><p>'+f.d+'</p>'+(extra[f.cls]||'')+'</article>'}).join('')+'</div></div></section>';
}
/* ---------- practice ---------- */
function practiceHTML(){
return '<section id="practice" class="sec sec-dark"><div class="container">'+
'<div class="sec-head rv"><span class="eyebrow">'+icon('zap')+'Главная фишка · тренажёры</span><h2>Не верь на слово — попробуй сам</h2><p class="sec-sub">Реши уравнение с графиком и запусти настоящий Python прямо здесь. Так выглядит каждый день подготовки в «без Шпор».</p></div>'+
'<div class="prac-tabs rv" role="tablist"><button type="button" class="on" data-prac="math">'+icon('sigma')+'Математика, которую ты поймёшь</button><button type="button" data-prac="code">'+icon('code')+'Информатика: код и экзаменационные задачи</button></div>'+
'<div class="prac-panel" data-panel="math"><div class="math-root"></div><div class="prac-cta"><a href="#/ege/math-profile" data-nav="/ege/math-profile" class="btn btn-lime btn-lg">Начать изучать математику '+icon('arrowR')+'</a><span>5 интерактивных заданий в демо · 168+ в стартовом банке</span></div></div>'+
'<div class="prac-panel" data-panel="code" hidden><div class="code-root"></div><div class="prac-cta"><a href="#/ege/informatics" data-nav="/ege/informatics" class="btn btn-lime btn-lg">Начать изучать информатику '+icon('arrowR')+'</a><span>Код исполняется по-настоящему: циклы, условия, строки, списки</span></div></div>'+
'</div></section>';
}
function initPractice(sec){
var m=createMathDemo($('.math-root',sec)),c=createCodeDemo($('.code-root',sec));
on(sec,'click','.prac-tabs button',function(e,b){
 var p=b.getAttribute('data-prac');
 $$('.prac-tabs button',sec).forEach(function(x){x.classList.toggle('on',x===b)});
 $$('.prac-panel',sec).forEach(function(pn){pn.hidden=pn.getAttribute('data-panel')!==p});
});
return {destroy:function(){m.destroy();c.destroy()}};
}
/* ---------- how + diagnostics ---------- */
function howHTML(){
var steps=[
['01','grad','Выбери экзамен и предмет','Укажи класс, направление подготовки и желаемый результат.'],
['02','target','Пройди диагностику','Определи свой текущий уровень знаний и слабые темы.'],
['03','calendar','Получи персональную программу','ИИ составит план занятий с учётом целей и свободного времени.'],
['04','chart','Занимайся и отслеживай прогресс','Решай задания, проходи пробники и работай над ошибками.']];
return '<section id="how" class="sec sec-tint"><div class="container">'+
'<div class="sec-head rv"><span class="eyebrow">'+icon('layers')+'Как это работает</span><h2>Четыре шага к твоей цели</h2></div>'+
'<div class="how-grid">'+steps.map(function(s,i){return '<div class="how-card rv" style="--d:'+(i*0.08)+'s"><span class="how-n">'+s[0]+'</span><i class="how-ic">'+icon(s[1])+'</i><h3>'+s[2]+'</h3><p>'+s[3]+'</p></div>'}).join('')+'</div>'+
'<div class="how-cta rv"><button type="button" class="btn btn-primary btn-lg" data-sec="diagnostics">Пройти диагностику бесплатно '+icon('arrowR')+'</button></div>'+
'<div id="diagnostics" class="diag-block"><div class="sec-head rv"><span class="eyebrow">'+icon('target')+'Бесплатная диагностика знаний</span><h2>Узнай, насколько ты готов к экзамену</h2><p class="sec-sub">5 вопросов о цели + короткий тест. В конце — уровень, слабые темы и предварительный план.</p></div><div class="diag-root rv"></div></div>'+
'</div></section>';
}
function createDiagnostics(root){
var st={phase:'form',step:0,sel:{cls:null,exam:null,subj:null,level:null,goal:null,time:null},quiz:null,timers:[],dead:false};
function T(fn,ms){var id=setTimeout(function(){if(!st.dead)fn()},ms);st.timers.push(id);return id}
function steps(){
var s=[
 {key:'cls',t:'Шаг 1 · Класс',opts:[['8 класс','8 класс'],['9 класс','9 класс'],['10 класс','10 класс'],['11 класс','11 класс'],['Выпускник','Выпускник']]},
 {key:'exam',t:'Шаг 2 · Экзамен',opts:[['ЕГЭ','ЕГЭ'],['ОГЭ','ОГЭ']]},
 {key:'subj',t:'Шаг 3 · Предмет',opts:[['math','Математика'],['inf','Информатика'],['both','Оба предмета']]}
];
if(st.sel.exam==='ЕГЭ'&&(st.sel.subj==='math'||st.sel.subj==='both'))s.push({key:'level',t:'Шаг 3.5 · Уровень математики',opts:[['base','Базовый'],['profile','Профильный']]});
var scores=st.sel.exam==='ЕГЭ'&&(st.sel.subj==='inf'||st.sel.level==='profile');
s.push({key:'goal',t:'Шаг 4 · Желаемый результат',opts:scores?[['60+','60+ баллов'],['70+','70+ баллов'],['80+','80+ баллов'],['90+','90+ баллов'],['100','100 баллов']]:[['3','Оценка 3'],['4','Оценка 4'],['5','Оценка 5']]});
s.push({key:'time',t:'Шаг 5 · Время на подготовку',opts:[['15','15 минут в день'],['30','30 минут в день'],['60','1 час в день'],['120','2 часа и более']]});
return s;
}
function railHTML(){
var ss=steps();
return '<div class="diag-rail"><span class="dr-title">Твой профиль</span>'+ss.map(function(s,i){
 var v=st.sel[s.key],lab='—';
 if(v){var o=s.opts.filter(function(o){return o[0]===v})[0];if(o)lab=o[1]}
 var cls=st.phase!=='form'?'done':i<st.step?'done':i===st.step?'cur':'';
 return '<div class="dr-item '+cls+'"><i>'+(st.phase!=='form'||i<st.step?icon('check'):(i+1))+'</i><div><span>'+s.t.split('·')[1]+'</span><b>'+lab+'</b></div></div>';
}).join('')+(st.phase==='quiz'?'<div class="dr-item cur"><i>'+icon('edit')+'</i><div><span>Тест</span><b>Вопрос '+(st.quiz.idx+1)+' из '+st.quiz.list.length+'</b></div></div>':'')+(st.phase==='result'?'<div class="dr-item done"><i>'+icon('checkCircle')+'</i><div><span>Тест</span><b>Пройден ✓</b></div></div>':'')+'</div>';
}
function render(){
var html='';
if(st.phase==='form'){
 var ss=steps(),s=ss[st.step];
 html='<div class="diag-main"><div class="diag-step"><h4>'+s.t+'</h4><div class="diag-opts'+(s.opts.length>4?' five':'')+'">'+s.opts.map(function(o){return '<button type="button" class="dopt'+(st.sel[s.key]===o[0]?' on':'')+'" data-v="'+o[0]+'">'+o[1]+'</button>'}).join('')+'</div>'+
 '<div class="diag-nav"><button type="button" class="btn btn-ghost" data-back'+(st.step===0?' disabled':'')+'>Назад</button>'+(st.step<ss.length-1?'<button type="button" class="btn btn-primary" data-fwd'+(st.sel[s.key]?'':' disabled')+'>Далее '+icon('arrowR')+'</button>':'<button type="button" class="btn btn-lime" data-start'+(st.sel[s.key]?'':' disabled')+'>Начать диагностику '+icon('arrowR')+'</button>')+'</div></div></div>';
}else if(st.phase==='quiz'){
 var q=st.quiz.list[st.quiz.idx];
 html='<div class="diag-main"><div class="diag-quiz"><div class="dq-top"><span class="chip chip-violet">'+q.topic+'</span><span>Вопрос '+(st.quiz.idx+1)+' / '+st.quiz.list.length+'</span></div><div class="dq-bar"><i style="width:'+((st.quiz.idx)/st.quiz.list.length*100)+'%"></i></div><h4>'+q.q+'</h4><div class="diag-opts">'+q.opts.map(function(o,i){return '<button type="button" class="dopt" data-qi="'+i+'">'+o+'</button>'}).join('')+'</div><p class="dq-hint">'+icon('info')+'Отвечай честно — так план получится точнее. Это не экзамен 🙂</p></div></div>';
}else if(st.phase==='calc'){
 html='<div class="diag-main"><div class="diag-calc"><div class="spinner"></div><h4>ИИ анализирует ответы…</h4><p>Сопоставляем с целями, строим профиль знаний и план подготовки.</p></div></div>';
}else{
 html=resultHTML();
}
root.innerHTML=railHTML()+html;
}
function buildQuiz(){
var isOge=st.sel.exam==='ОГЭ';
var m=isOge?DIAGQ.math_oge:DIAGQ.math,i=DIAGQ.inf,list;
if(st.sel.subj==='math')list=[m[0],m[1],m[2],m[3],m[4]];
else if(st.sel.subj==='inf')list=[i[0],i[1],i[2],i[3],i[4]];
else list=[m[0],m[1],isOge?m[2]:m[3],i[0],i[1]];
st.quiz={list:list,idx:0,answers:[]};
st.phase='quiz';render();
}
function resultHTML(){
var q=st.quiz,correct=0,strong=[],weak=[],missCounts={};
q.list.forEach(function(qq,i){
 if(q.answers[i]===qq.a){correct++;if(strong.indexOf(qq.topic)<0)strong.push(qq.topic)}
 else{missCounts[qq.topic]=(missCounts[qq.topic]||0)+1;if(weak.indexOf(qq.topic)<0)weak.push(qq.topic)}
});
var score=Math.round(correct/q.list.length*100);
var lvl=score<40?'Начальный':score<60?'Базовый':score<80?'Уверенный':'Продвинутый';
var lvlC=score<40?'coral':score<60?'amber':score<80?'blue':'teal';
var timeMap={'15':'5 коротких занятий в неделю по 15 минут — темп «без выгорания»','30':'оптимально: 30 минут в день, 6 дней в неделю','60':'ускоренный трек: 2 блока по 30 минут ежедневно','120':'интенсив: 2 часа в день с обязательным выходным'};
var load=timeMap[st.sel.time]||timeMap['30'];
var goalLab=st.sel.goal==='100'?'100 баллов':st.sel.goal&&st.sel.goal.length<=2?'оценка '+st.sel.goal:st.sel.goal+' баллов';
var breakdownHTML='<div class="dr-plan" style="margin-top:12px"><h5>'+icon('list')+'Разбор ответов</h5>'+q.list.map(function(qq,i){
 var ok=q.answers[i]===qq.a,ua=qq.opts[q.answers[i]]||'—',ca=qq.opts[qq.a];
 return '<div class="dr-week" style="flex-direction:column;align-items:flex-start;gap:2px"><b>'+(ok?'✅':'❌')+' '+esc(qq.q)+'</b><span style="font-size:.82rem">Твой ответ: <b>'+esc(ua)+'</b>'+(ok?'':' · Верный: <b>'+esc(ca)+'</b>')+(qq.expl?' — '+esc(qq.expl):'')+'</span></div>';
}).join('')+'</div>';
var weakHTML=weak.length?weak.map(function(t){
 var single=(missCounts[t]||0)<=1;
 return '<span class="tag warn">'+esc(t)+(single?' · 1 ошибка — повод перепроверить':'')+'</span>';
}).join(''):'<span class="tag ok">Явных провалов нет — усложняем программу</span>';
var weeks=[
 ['Неделя 1–2','Фундамент: '+(weak[0]?weak[0]+' (начнём с 1 проверочной задачи)':'базовые темы')+' + ежедневная разминка'],
 ['Неделя 3–4','Рост: '+(weak[1]||'усложнение заданий')+' и первое интервальное повторение'],
 ['Неделя 5','Короткий тренировочный вариант + работа над ошибками'],
 ['Неделя 6+','Закрепление тем, повторный пробник, корректировка плана']];
var circ=2*Math.PI*44;
S.diag={score:score,lvl:lvl,date:'20.12.2026'};LS.set('diag',S.diag);
return '<div class="diag-main"><div class="diag-result">'+
'<div class="dr-head"><div class="dr-gauge"><svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="44" class="dg-bg"/><circle cx="50" cy="50" r="44" class="dg-fg '+lvlC+'" style="stroke-dasharray:'+circ.toFixed(1)+';stroke-dashoffset:'+(circ*(1-score/100)).toFixed(1)+'"/></svg><div><b>'+score+'%</b><span>верных</span></div></div>'+
'<div class="dr-meta"><span class="chip chip-'+lvlC+'">Уровень: '+lvl+'</span><h4>'+(score>=80?'Отличная база! Шлифуем до максимума.':score>=60?'Хорошая база — есть что подтянуть.':'Стартуем с фундамента — это нормально!')+'</h4><p>Цель: <b>'+goalLab+'</b> · '+esc(st.sel.exam||'')+' · нагрузка: '+load+'</p></div></div>'+
'<div class="dr-cols"><div class="dr-col ok"><h5>'+icon('checkCircle')+'Сильные стороны</h5>'+(strong.length?strong.map(function(t){return '<span class="tag ok">'+esc(t)+'</span>'}).join(''):'<span class="tag">Пока формируются — начнём с азов</span>')+'</div>'+
'<div class="dr-col warn"><h5>'+icon('alert')+'Зоны для проверки</h5>'+weakHTML+'</div></div>'+
breakdownHTML+
'<div class="dr-plan"><h5>'+icon('calendar')+'Предварительный план подготовки</h5>'+weeks.map(function(w){return '<div class="dr-week"><b>'+w[0]+'</b><span>'+w[1]+'</span></div>'}).join('')+'</div>'+
'<div class="dr-actions"><button type="button" class="btn btn-primary btn-lg" data-save-diag-to-app>Сохранить план в кабинете '+icon('arrowR')+'</button><button type="button" class="btn btn-ghost" data-restart>'+icon('refresh')+'Пройти заново</button></div></div></div>';
}
on(root,'click','.dopt[data-v]',function(e,b){
 var ss=steps(),s=ss[st.step];
 st.sel[s.key]=b.getAttribute('data-v');
 if(s.key==='exam'||s.key==='subj'){st.sel.level=null;st.sel.goal=null}
 render();
});
on(root,'click','[data-fwd]',function(){st.step++;render()});
on(root,'click','[data-back]',function(){if(st.step>0){st.step--;render()}});
on(root,'click','[data-start]',function(){buildQuiz()});
on(root,'click','.dopt[data-qi]',function(e,b){
 if(b.classList.contains('picked'))return;
 b.classList.add('picked');
 st.quiz.answers[st.quiz.idx]=parseInt(b.getAttribute('data-qi'),10);
 T(function(){
  if(st.quiz.idx<st.quiz.list.length-1){st.quiz.idx++;render()}
  else{st.phase='calc';render();T(function(){st.phase='result';render();toast('success','Диагностика завершена — план готов!')},1500)}
 },300);
});
on(root,'click','[data-save-diag-to-app]',function(){
 try{
  var gradeNum=parseInt(st.sel.cls,10)||11;
  var examCode=st.sel.exam==='ОГЭ'?'oge':'ege';
  var subjList=st.sel.subj==='math'?['math']:st.sel.subj==='inf'?['inf']:['math','inf'];
  var targetNum=parseInt(String(st.sel.goal||'').replace(/[^0-9]/g,''),10)||(examCode==='oge'?4:80);
  var scorePct=undefined,weakTopics=[];
  if(st.quiz&&Array.isArray(st.quiz.list)&&st.quiz.list.length){
   var cCnt=0;
   st.quiz.list.forEach(function(qq,qi){
    if(st.quiz.answers[qi]===qq.a){cCnt++}
    else if(qq.topic&&weakTopics.indexOf(qq.topic)<0){weakTopics.push(qq.topic)}
   });
   scorePct=Math.round(cCnt/st.quiz.list.length*100);
  }
  var draft={exam_type:examCode,grade:gradeNum,subjects:subjList,target:targetNum,minutes:parseInt(st.sel.time,10)||30,score_pct:scorePct,weak_topics:weakTopics,ts:Date.now()};
  localStorage.setItem('bsp_diag_draft',JSON.stringify(draft));
 }catch(e){}
 location.href='/app/?mode=register&from=diag';
});
on(root,'click','[data-restart]',function(){st.phase='form';st.step=0;st.sel={cls:null,exam:null,subj:null,level:null,time:null,goal:null};st.quiz=null;render()});
render();
return {destroy:function(){st.dead=true;st.timers.forEach(clearTimeout)}};
}
/* ---------- dashboard ---------- */
var uidc=0;function uid(){return 'u'+(++uidc)}
function lineChartSVG(series,labels){
var w=520,h=180,pad=30;
var all=series.reduce(function(a,s){return a.concat(s.data)},[]);
var mn=Math.min.apply(null,all)-6,mx=Math.max.apply(null,all)+6;
var n=series[0].data.length;
function X(i){return pad+i*(w-2*pad)/(n-1)}
function Y(v){return h-pad-(v-mn)/(mx-mn)*(h-2*pad)}
var gid=uid(),s='<svg viewBox="0 0 '+w+' '+h+'" class="lc">';
s+='<defs><linearGradient id="'+gid+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+series[0].color+'" stop-opacity=".28"/><stop offset="1" stop-color="'+series[0].color+'" stop-opacity="0"/></linearGradient></defs>';
for(var g=0;g<4;g++){var gy=pad+g*(h-2*pad)/3;s+='<line x1="'+pad+'" y1="'+gy+'" x2="'+(w-pad)+'" y2="'+gy+'" class="lc-grid"/>'}
var pts0=series[0].data.map(function(v,i){return X(i)+' '+Y(v)});
s+='<path d="M'+pts0.join(' L')+' L'+X(n-1)+' '+(h-pad)+' L'+X(0)+' '+(h-pad)+' Z" fill="url(#'+gid+')"/>';
series.forEach(function(sr){
 var pts=sr.data.map(function(v,i){return X(i)+' '+Y(v)});
 s+='<path d="M'+pts.join(' L')+'" class="lc-line" stroke="'+sr.color+'"/>';
 sr.data.forEach(function(v,i){s+='<circle cx="'+X(i)+'" cy="'+Y(v)+'" r="3.4" fill="'+sr.color+'"/>'});
 var li=sr.data.length-1;
 s+='<text x="'+(X(li)-4)+'" y="'+(Y(sr.data[li])-10)+'" class="lc-lab" fill="'+sr.color+'" text-anchor="end">'+sr.data[li]+'</text>';
});
labels.forEach(function(l,i){s+='<text x="'+X(i)+'" y="'+(h-8)+'" class="lc-tick" text-anchor="middle">'+l+'</text>'});
s+='</svg>';
return s;
}
function barsHTML(rows,color){
return '<div class="bars">'+rows.map(function(r){return '<div class="bar-row"><span>'+r[0]+'</span><div class="bar"><i style="width:'+r[1]+'%;background:'+(r[1]<50?'var(--coral)':r[1]<70?'var(--amber)':color)+'"></i></div><b>'+r[1]+'%</b></div>'}).join('')+'</div>';
}
var DASH_SECS=[['home','home','Главная'],['plan','calendar','Мой план'],['math','sigma','Математика'],['inf','code','Информатика'],['ai','robot','ИИ-репетитор'],['bank','list','Банк заданий'],['exams','timer','Пробные экзамены'],['mistakes','refresh','Работа над ошибками'],['stats','chart','Статистика'],['awards','trophy','Достижения']];
function createDashboard(root){
var st={sec:'home',plan:DASH.plan.map(function(p){return p.done}),mist:{},bf:{s:'all',d:'all'}};
function statCard(l,v,sub,icn,hue){return '<div class="stat-card"><i class="hue-'+hue+'">'+icon(icn)+'</i><div><b>'+v+'</b><span>'+l+'</span>'+(sub?'<em>'+sub+'</em>':'')+'</div></div>'}
function planList(full){
var done=st.plan.filter(Boolean).length;
var items=DASH.plan.map(function(p,i){
 if(!full&&i>=3)return '';
 return '<label class="plan-item'+(st.plan[i]?' done':'')+'"><input type="checkbox" data-plan="'+i+'"'+(st.plan[i]?' checked':'')+'><i></i><div><b>'+p.t+'</b><span>'+p.s+' · '+p.min+' мин</span></div>'+(st.plan[i]?'<em>'+icon('check')+'</em>':'')+'</label>';
}).join('');
return '<div class="plan-head"><span>Сегодня · '+done+' из '+DASH.plan.length+' выполнено</span><div class="plan-bar"><i style="width:'+(done/DASH.plan.length*100)+'%"></i></div></div>'+items;
}
function bankRows(){
return DASH.bank.filter(function(t){return (st.bf.s==='all'||t.s===st.bf.s)&&(st.bf.d==='all'||String(t.d)===st.bf.d)}).map(function(t){
 return '<div class="bank-row"><span class="chip '+(t.s==='Математика'?'chip-blue':'chip-violet')+'">'+t.n+'</span><div><b>'+t.t+'</b><span>'+t.s+' · '+'★'.repeat(t.d)+'☆'.repeat(3-t.d)+'</span></div><button type="button" class="btn btn-soft btn-sm" data-solve>Решить</button></div>';
}).join('')||'<p class="empty">Ничего не найдено — смягчи фильтры.</p>';
}
function examRows(){
return S.examHistory.slice(-4).reverse().map(function(h){return '<div class="exam-row"><span>'+h.d+'</span><span class="chip '+(h.t==='ЕГЭ'?'chip-blue':'chip-amber')+'">'+h.t+'</span><b>'+h.score+'/100</b><em>'+h.dur+'</em></div>'}).join('');
}
var panels={
 home:function(){
  return '<div class="dash-hello"><div><h4>Привет, '+esc(S.user?S.user.name:'Алексей')+' 👋</h4><p>Сегодня по плану 4 занятия. До пробного ЕГЭ осталось 12 дней.</p></div><span class="streak">'+icon('flame')+'Серия: 16 дней</span></div>'+
  '<div class="stat-grid">'+statCard('Математика · профиль','74<i>/100</i>','+6 за неделю','sigma','blue')+statCard('Информатика','82<i>/100</i>','+7 за неделю','code','violet')+statCard('Решено заданий','428','86% верных','list','teal')+statCard('Программа пройдена','54%','по плану к марту','target','amber')+'</div>'+
  '<div class="dash-2col"><div class="dash-card"><div class="dc-head"><b>Прогноз баллов</b><span class="legend"><i class="lg-b"></i>математика <i class="lg-v"></i>информатика</span></div>'+lineChartSVG([{data:DASH.series.math,color:'#315CFF'},{data:DASH.series.inf,color:'#7054F6'}],DASH.series.labels)+'</div>'+
  '<div class="dash-card"><div class="dc-head"><b>Сегодня по плану</b><button type="button" class="link" data-go="plan">Весь план</button></div>'+planList(false)+'</div></div>';
 },
 plan:function(){return '<div class="dash-card"><div class="dc-head"><b>План на сегодня · четверг</b><span class="chip chip-lime">пересобирается каждое воскресенье</span></div>'+planList(true)+'</div><div class="dash-card"><div class="dc-head"><b>Неделя</b></div><div class="week-strip">'+['Пн','Вт','Ср','Чт','Пт','Сб','Вс'].map(function(d,i){return '<div class="ws'+(i<3?' done':i===3?' cur':'')+'"><i>'+(i<3?icon('check'):i===3?icon('play'):'')+'</i><span>'+d+'</span></div>'}).join('')+'</div></div>'},
 math:function(){return '<div class="dash-card"><div class="dc-head"><b>Математика · профиль · 74/100</b><button type="button" class="btn btn-soft btn-sm" data-sec="practice">Открыть тренажёр</button></div>'+barsHTML(DASH.topicsMath,'var(--blue)')+'<p class="dash-note">'+icon('bulb')+'ИИ советует: стереометрия и параметры — ближайшие точки роста. +8 баллов за 3 недели.</p></div>'},
 inf:function(){return '<div class="dash-card"><div class="dc-head"><b>Информатика · 82/100</b><button type="button" class="btn btn-soft btn-sm" data-sec="practice">Открыть редактор</button></div>'+barsHTML(DASH.topicsInf,'var(--violet)')+'<p class="dash-note">'+icon('bulb')+'Теория игр (задания 19–21) — последняя непройденная зона. Разберём за 4 занятия.</p></div>'},
 ai:function(){return '<div class="dash-card"><div class="dc-head"><b>ИИ-репетитор</b><span class="chip chip-teal">онлайн 24/7</span></div><div class="mini-chat"><div class="mc-u">Не понимаю, зачем в range второе число больше на 1</div><div class="mc-a">Правая граница не включается — так удобно считать «до N включительно»: range(1, N+1). Покажу на примере суммы 1…100 👇</div><div class="mc-u">А, то есть range(1, 101) включает 100!</div><div class="mc-a">Именно ✅ Проверь себя: что выведет range(2, 20, 3)?</div></div><button type="button" class="btn btn-primary" data-nav="/ai">Открыть полный чат '+icon('arrowR')+'</button></div>'},
 bank:function(){return '<div class="dash-card"><div class="dc-head"><b>Банк заданий · 624+</b><div class="bank-filters"><select data-bf="s"><option value="all">Все предметы</option><option>Математика</option><option>Информатика</option></select><select data-bf="d"><option value="all">Любая сложность</option><option value="1">★ лёгкие</option><option value="2">★★ средние</option><option value="3">★★★ сложные</option></select></div></div><div class="bank-list">'+bankRows()+'</div></div>'},
 exams:function(){return '<div class="dash-card"><div class="dc-head"><b>Пробные экзамены</b></div><div class="exam-btns"><button type="button" class="btn btn-primary" data-exam="ege">'+icon('timer')+'Пройти пробный ЕГЭ</button><button type="button" class="btn btn-soft" data-exam="oge">'+icon('timer')+'Пройти пробный ОГЭ</button></div><div class="exam-hist">'+examRows()+'</div></div>'},
 mistakes:function(){return '<div class="dash-card"><div class="dc-head"><b>Работа над ошибками · 4 темы</b><span class="chip chip-amber">умное повторение</span></div>'+DASH.mistakes.map(function(m,i){return '<div class="mist-row'+(st.mist[i]?' done':'')+'"><i>'+icon('refresh')+'</i><div><b>'+m.t+'</b><span>'+m.s+' · '+m.n+'</span></div>'+(st.mist[i]?'<em class="ok">'+icon('check')+'повторено</em>':'<button type="button" class="btn btn-soft btn-sm" data-mist="'+i+'">Повторить</button>')+'</div>'}).join('')+'</div>'},
 stats:function(){return '<div class="dash-card"><div class="dc-head"><b>Динамика за 4 месяца</b><span class="legend"><i class="lg-b"></i>математика <i class="lg-v"></i>информатика</span></div>'+lineChartSVG([{data:DASH.series.math,color:'#315CFF'},{data:DASH.series.inf,color:'#7054F6'}],DASH.series.labels)+'</div><div class="stat-grid">'+statCard('Правильных ответов','86%','+9% за месяц','checkCircle','teal')+statCard('Серия занятий','16 дней','рекорд: 16','flame','coral')+statCard('Среднее время','37 мин','в день','clock','blue')+statCard('Пробников пройдено','3','лучший: 71','timer','violet')+'</div>'},
 awards:function(){return '<div class="dash-card"><div class="dc-head"><b>Достижения · 5 из 8</b></div><div class="award-grid">'+DASH.awards.map(function(a){return '<div class="award'+(a.on?'':' locked')+'" title="'+a.d+'"><i>'+icon(a.ic)+'</i><b>'+a.t+'</b><span>'+a.d+'</span>'+(a.on?'':'<em>'+icon('lock')+'</em>')+'</div>'}).join('')+'</div></div>'}
};
function render(){
root.innerHTML='<aside class="dash-side">'+DASH_SECS.map(function(s){return '<button type="button" class="ds-btn'+(st.sec===s[0]?' on':'')+'" data-dsec="'+s[0]+'">'+icon(s[1])+'<span>'+s[2]+'</span></button>'}).join('')+'</aside>'+
'<div class="dash-main"><div class="dash-top"><b>'+DASH_SECS.filter(function(s){return s[0]===st.sec})[0][2]+'</b><div><span class="chip chip-lime">'+icon('flame')+'16 дней</span><span class="dash-ava">'+esc((S.user?S.user.name:'АК').split(' ').map(function(w){return w.charAt(0)}).join('').slice(0,2).toUpperCase())+'</span></div></div><div class="dash-content">'+panels[st.sec]()+'</div></div>';
}
on(root,'click','[data-dsec]',function(e,b){st.sec=b.getAttribute('data-dsec');render()});
on(root,'click','[data-go]',function(e,b){st.sec=b.getAttribute('data-go');render()});
on(root,'change','[data-plan]',function(e,inp){
 var i=parseInt(inp.getAttribute('data-plan'),10);
 st.plan[i]=inp.checked;
 var done=st.plan.filter(Boolean).length;
 if(done===DASH.plan.length)toast('success','План на сегодня выполнен полностью! 🏆');
 render();
});
on(root,'change','[data-bf]',function(e,sel){st.bf[sel.getAttribute('data-bf')]=sel.value;$('.bank-list',root).innerHTML=bankRows()});
on(root,'click','[data-mist]',function(e,b){st.mist[parseInt(b.getAttribute('data-mist'),10)]=true;toast('success','Тема отправлена в умное повторение');render()});
on(root,'click','[data-solve]',function(){goSection('practice');toast('info','Тренажёр открыт — выбери вкладку предмета')});
render();
return {go:function(s){st.sec=s;render()},destroy:function(){}};
}
function dashSectionHTML(){
return '<section id="dashboard" class="sec"><div class="container">'+
'<div class="sec-head rv"><span class="eyebrow">'+icon('home')+'Личный кабинет</span><h2>Вся подготовка в одном месте</h2><p class="sec-sub">Интерактивный макет кабинета: переключай разделы — всё как в настоящей платформе.</p></div>'+
'<div class="dash-root rv"></div><div class="dash-cta rv"><button type="button" class="btn btn-primary btn-lg" data-auth="register">Создать личный кабинет '+icon('arrowR')+'</button></div>'+
'<div id="exams" class="exams-block"><div class="ex-grid"><div class="ex-copy rv"><span class="eyebrow">'+icon('timer')+'Пробные экзамены</span><h3>Проверь себя в условиях настоящего экзамена</h3>'+
'<ul class="ex-points"><li>'+icon('timer')+'Экзаменационный таймер</li><li>'+icon('grid')+'Навигация между заданиями</li><li>'+icon('check')+'Автосохранение ответов</li><li>'+icon('shield')+'Проверка результатов</li><li>'+icon('book')+'Подробный разбор ошибок</li><li>'+icon('clock')+'История попыток</li><li>'+icon('chart')+'Динамика результатов</li><li>'+icon('bulb')+'Рекомендации по подготовке</li></ul>'+
'<div class="ex-btns"><button type="button" class="btn btn-primary" data-exam="ege">Пройти пробный ЕГЭ</button><button type="button" class="btn btn-soft" data-exam="oge">Пройти пробный ОГЭ</button><button type="button" class="btn btn-ghost" data-example>'+icon('eye')+'Пример результатов</button></div></div>'+
'<div class="ex-hist card rv" style="--d:.1s" id="exHist"></div></div></div>'+
'</div></section>';
}
function renderExamHist(){
var box=$('#exHist');if(!box)return;
var hs=S.examHistory,best=Math.max.apply(null,hs.map(function(h){return h.score}));
var scores=hs.map(function(h){return h.score});
var w=260,h=64,pad=8;
var mn=Math.min.apply(null,scores)-8,mx=Math.max.apply(null,scores)+8;
var pts=scores.map(function(v,i){return (pad+i*(w-2*pad)/Math.max(1,scores.length-1)).toFixed(1)+' '+(h-pad-(v-mn)/(mx-mn)*(h-2*pad)).toFixed(1)});
box.innerHTML='<div class="dc-head"><b>История попыток</b><span class="chip chip-teal">лучший: '+best+'/100</span></div>'+
'<svg viewBox="0 0 '+w+' '+h+'" class="ex-spark"><path d="M'+pts.join(' L')+'" class="lc-line" stroke="#315CFF"/>'+pts.map(function(p){var xy=p.split(' ');return '<circle cx="'+xy[0]+'" cy="'+xy[1]+'" r="3.2" fill="#315CFF"/>'}).join('')+'</svg>'+
hs.slice(-4).reverse().map(function(x){return '<div class="exam-row"><span>'+x.d+'</span><span class="chip '+(x.t==='ЕГЭ'?'chip-blue':'chip-amber')+'">'+x.t+'</span><b>'+x.score+'/100</b><em>'+x.dur+'</em></div>'}).join('')+
'<p class="ex-note">'+icon('chart')+'Динамика: +'+(scores[scores.length-1]-scores[0])+' баллов с первой попытки. Так работает регулярность.</p>';
}
/* ---------- exam runner ---------- */
function startExam(type){
var qs=EXAMQ[type],label=type==='ege'?'ЕГЭ · математика + информатика':'ОГЭ · математика + информатика';
var draft=LS.get('draft_'+type,null);
var st={idx:draft?draft.idx:0,answers:draft?draft.answers:new Array(qs.length).fill(null),remaining:draft?draft.remaining:600,finished:false,timer:null};
if(draft)toast('info','Продолжаем сохранённую попытку — ответы и таймер восстановлены');
function saveDraft(){if(!st.finished)LS.set('draft_'+type,{idx:st.idx,answers:st.answers,remaining:st.remaining})}
function fmtT(s){var m=Math.floor(s/60),ss=s%60;return m+':'+(ss<10?'0':'')+ss}
function qHTML(){
 var q=qs[st.idx];
 var inp=q.type==='choice'
  ?'<div class="eq-opts">'+q.opts.map(function(o,i){return '<button type="button" class="dopt'+(st.answers[st.idx]===i?' on':'')+'" data-opt="'+i+'">'+o+'</button>'}).join('')+'</div>'
  :'<input type="text" class="eq-input" data-tinp placeholder="Введи ответ числом" value="'+(st.answers[st.idx]!=null?esc(st.answers[st.idx]):'')+'">';
 return '<div class="eq-top"><span class="chip chip-violet">'+q.topic+'</span><span>Задание '+(st.idx+1)+' из '+qs.length+'</span></div><h4>'+q.q+'</h4>'+inp;
}
function bodyHTML(){
 return '<div class="exam-run"><div class="er-head"><div><b>Пробный '+label+'</b><span>демо-вариант · '+qs.length+' заданий · ответы сохраняются автоматически</span></div><div class="er-timer" data-timer>'+icon('timer')+'<b>'+fmtT(st.remaining)+'</b></div></div>'+
 '<div class="er-dots">'+qs.map(function(q,i){return '<button type="button" class="erd'+(i===st.idx?' cur':'')+(st.answers[i]!=null?' ans':'')+'" data-q="'+i+'">'+(i+1)+'</button>'}).join('')+'</div>'+
 '<div class="er-q" data-qarea>'+qHTML()+'</div>'+
 '<div class="er-save" data-save>'+icon('check')+'Сохранено</div>'+
 '<div class="er-nav"><button type="button" class="btn btn-ghost" data-prev'+(st.idx===0?' disabled':'')+'>← Назад</button><button type="button" class="btn btn-soft" data-nextq'+(st.idx===qs.length-1?' disabled':'')+'>Далее →</button><button type="button" class="btn btn-lime" data-finish>'+icon('check')+'Завершить</button></div></div>';
}
function refreshQ(body){
 $('[data-qarea]',body).innerHTML=qHTML();
 $$('.erd',body).forEach(function(d,i){d.classList.toggle('cur',i===st.idx);d.classList.toggle('ans',st.answers[i]!=null)});
 $('[data-prev]',body).disabled=st.idx===0;
 $('[data-nextq]',body).disabled=st.idx===qs.length-1;
}
function pulseSave(body){var s=$('[data-save]',body);if(!s)return;s.classList.remove('pulse');void s.offsetWidth;s.classList.add('pulse')}
function answer(v,body){st.answers[st.idx]=v;saveDraft();pulseSave(body);refreshQ(body)}
function finish(body,close,auto){
 if(st.finished)return;st.finished=true;
 clearInterval(st.timer);
 var correct=0,weak=[];
 qs.forEach(function(q,i){
  var a=st.answers[i];
  var ok=q.type==='choice'?a===q.a:(a!=null&&Math.abs(parseFloat(String(a).replace(',','.'))-parseFloat(q.ans))<1e-9);
  if(ok)correct++;else if(weak.indexOf(q.topic)<0)weak.push(q.topic);
 });
 var score=Math.round(correct/qs.length*100);
 var dur=fmtT(600-st.remaining);
 S.examHistory.push({d:'19.12.2026',t:type==='ege'?'ЕГЭ':'ОГЭ',score:score,correct:correct,total:qs.length,dur:dur});
 LS.set('examHistory',S.examHistory);LS.del('draft_'+type);
 Bus.emit('exam');
 var circ=2*Math.PI*44;
 var review=qs.map(function(q,i){
  var a=st.answers[i];
  var ok=q.type==='choice'?a===q.a:(a!=null&&Math.abs(parseFloat(String(a).replace(',','.'))-parseFloat(q.ans))<1e-9);
  var your=a==null?'—':(q.type==='choice'?q.opts[a]:a);
  var right=q.type==='choice'?q.opts[q.a]:q.ans;
  return '<div class="rev-row '+(ok?'ok':'bad')+'"><i>'+icon(ok?'checkCircle':'x')+'</i><div><b>'+(i+1)+'. '+q.q+'</b><span>Твой ответ: <b>'+esc(String(your))+'</b> · верный: <b>'+esc(String(right))+'</b></span><p>'+q.expl+'</p></div></div>';
 }).join('');
 $('.modal-body',body.closest('.modal-card')).innerHTML=
 '<div class="exam-result"><div class="res-head"><div class="dr-gauge"><svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="44" class="dg-bg"/><circle cx="50" cy="50" r="44" class="dg-fg '+(score>=80?'teal':score>=60?'blue':'amber')+'" style="stroke-dasharray:'+circ.toFixed(1)+';stroke-dashoffset:'+(circ*(1-score/100)).toFixed(1)+'"/></svg><div><b>'+score+'</b><span>из 100</span></div></div>'+
 '<div><span class="chip '+(score>=80?'chip-teal':score>=60?'chip-blue':'chip-amber')+'">'+(auto?'Время вышло · проверено автоматически':'Пробник завершён')+'</span><h3>'+correct+' из '+qs.length+' верно · '+dur+'</h3><p>'+(weak.length?'Слабые темы: <b>'+weak.join(', ')+'</b> — ИИ добавил их в работу над ошибками.':'Без ошибок — блестяще! Усложняем программу 🚀')+'</p></div></div>'+
 '<div class="rev-list">'+review+'</div>'+
 '<div class="res-rec">'+icon('bulb')+'<span>'+(weak.length?'Рекомендация: 3 коротких занятия по темам «'+weak.slice(0,2).join('», «')+'» и повторный пробник через неделю.':'Рекомендация: переходи к заданиям повышенной сложности и держи темп.')+'</span></div>'+
 '<div class="res-actions"><button type="button" class="btn btn-primary" data-again>'+icon('refresh')+'Пройти ещё раз</button><button type="button" class="btn btn-soft" data-tomist>'+icon('refresh')+'К работе над ошибками</button><button type="button" class="btn btn-ghost" data-exit>Закрыть</button></div></div>';
 var mb=body.closest('.modal-card');
 on(mb,'click','[data-again]',function(){close();setTimeout(function(){startExam(type)},320)});
 on(mb,'click','[data-tomist]',function(){close();goSection('dashboard');if(homeDash)homeDash.go('mistakes')});
 on(mb,'click','[data-exit]',function(){close()});
 toast(score>=60?'success':'info','Пробник проверен: '+score+'/100. Результат в истории попыток.');
}
openModal({size:'xl',cls:'exam-modal',html:bodyHTML(),onClose:function(){
 clearInterval(st.timer);
 if(!st.finished){saveDraft();toast('info','Прогресс пробника сохранён — продолжишь с этого же места')}
},onMount:function(body,close){
 st.timer=setInterval(function(){
  st.remaining--;
  var t=$('[data-timer] b',body);
  if(t){t.textContent=fmtT(Math.max(0,st.remaining));$('[data-timer]',body).classList.toggle('warn',st.remaining<60)}
  if(st.remaining%10===0)saveDraft();
  if(st.remaining<=0){finish(body,close,true)}
 },1000);
 on(body,'click','[data-q]',function(e,b){st.idx=parseInt(b.getAttribute('data-q'),10);saveDraft();refreshQ(body)});
 on(body,'click','[data-prev]',function(){if(st.idx>0){st.idx--;saveDraft();refreshQ(body)}});
 on(body,'click','[data-nextq]',function(){if(st.idx<qs.length-1){st.idx++;saveDraft();refreshQ(body)}});
 on(body,'click','[data-opt]',function(e,b){answer(parseInt(b.getAttribute('data-opt'),10),body)});
 on(body,'input','[data-tinp]',function(e,inp){st.answers[st.idx]=inp.value.trim()||null;saveDraft();pulseSave(body);$$('.erd',body).forEach(function(d,i){d.classList.toggle('ans',st.answers[i]!=null)})});
 on(body,'click','[data-finish]',function(){finish(body,close,false)});
}});
}
function openExampleResults(){
openModal({size:'lg',html:'<div class="exam-result"><div class="res-head"><div class="dr-gauge"><svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="44" class="dg-bg"/><circle cx="50" cy="50" r="44" class="dg-fg blue" style="stroke-dasharray:276.5;stroke-dashoffset:60.8"/></svg><div><b>78</b><span>из 100</span></div></div><div><span class="chip chip-blue">Пример разбора · пробный ЕГЭ</span><h3>Алексей · 16 декабря · 3 ч 12 мин</h3><p>Часть 1: 11/12 · Часть 2: 9/18 первичных. Слабые темы: <b>стереометрия, параметры</b>.</p></div></div>'+
'<div class="rev-list">'+
'<div class="rev-row ok"><i>'+icon('checkCircle')+'</i><div><b>№13 · Тригонометрическое уравнение</b><span>Ответ верный, оформление полное — 2/2 балла</span><p>Отбор корней выполнен через окружность — зачтено экспертом ИИ.</p></div></div>'+
'<div class="rev-row bad"><i>'+icon('x')+'</i><div><b>№14 · Стереометрия</b><span>Получено 1/3 балла</span><p>Ошибка: угол между плоскостями найден через неверное сечение. ИИ показал построение перпендикуляра и пересчитал по шагам.</p></div></div>'+
'<div class="rev-row bad"><i>'+icon('x')+'</i><div><b>№18 · Параметр</b><span>Получено 0/4 балла</span><p>Потерян случай a = 0 при делении. Разбор: разбор случаев + графическая интерпретация в плоскости (x; a).</p></div></div></div>'+
'<div class="res-rec">'+icon('bulb')+'<span>Рекомендации: 4 занятия по стереометрии (сечения), 3 — по параметрам, повторный пробник 27 декабря. Прогноз: +9 баллов.</span></div>'+
'<div class="res-actions"><button type="button" class="btn btn-primary" data-exam="ege">Пройти свой пробник '+icon('arrowR')+'</button></div></div>'});
}
/* ---------- cost calculator ---------- */
function calcHTML(){
var rows=[['Математика','Отдельная оплата','Включена'],['Информатика','Отдельная оплата','Включена'],['Расписание','По договорённости','В любое время'],['Проверка заданий','Зависит от преподавателя','Автоматическая'],['Проверка кода','Зависит от преподавателя','Включена'],['Пробники','По договорённости','Включены'],['Доступность','По расписанию','24/7'],['Живой преподаватель','Да','Нет']];
return '<section id="calc" class="sec sec-tint"><div class="container">'+
'<div class="sec-head rv"><span class="eyebrow">'+icon('wallet')+'Сравнение стоимости</span><h2>Два предмета в одной подписке</h2><p class="sec-sub">Посчитай, сколько стоит подготовка с репетиторами — и сколько экономит «без Шпор».</p></div>'+
'<div class="calc-grid"><div class="calc-card card rv"><h3>'+icon('settings')+'Параметры подготовки</h3>'+
'<div class="calc-field"><label for="calc-price">Стоимость занятия с репетитором <output data-out="price">1 500 ₽</output></label><input id="calc-price" type="range" min="500" max="5000" step="100" value="1500" data-calc="price"></div>'+
'<div class="calc-field"><label>Количество предметов</label><div class="stepper"><button type="button" aria-label="Уменьшить количество предметов" data-step="subjects,-1">'+icon('minus')+'</button><b data-val="subjects">2</b><button type="button" aria-label="Увеличить количество предметов" data-step="subjects,1">'+icon('plus')+'</button></div></div>'+
'<div class="calc-field"><label>Занятий в неделю (на предмет)</label><div class="stepper"><button type="button" aria-label="Уменьшить занятий в неделю" data-step="perWeek,-1">'+icon('minus')+'</button><b data-val="perWeek">2</b><button type="button" aria-label="Увеличить занятий в неделю" data-step="perWeek,1">'+icon('plus')+'</button></div></div>'+
'<div class="calc-field"><label for="calc-months">Продолжительность подготовки <output data-out="months">3 мес.</output></label><input id="calc-months" type="range" min="1" max="12" step="1" value="3" data-calc="months"></div>'+
'<button type="button" class="btn btn-primary btn-block" data-recalc>'+icon('percent')+'Рассчитать экономию</button>'+
'<p class="calc-note">Считаем 4,3 недели в месяце. Итог платформы считается по единому каталогу тарифов: 890 ₽/мес. (1 предм.) или 1 490 / 4 020 / 14 300 ₽ (2 предм., 1/3/12 мес.).</p></div>'+
'<div class="calc-res rv" style="--d:.1s"><div class="cr-row tutor"><span>Репетиторы</span><b data-res="tutor">0 ₽</b><em>за весь период</em></div><div class="cr-row us"><span>«без Шпор» PRO</span><b data-res="pro">0 ₽</b><em data-res="proper">1 340 ₽/мес.</em></div>'+
'<div class="cr-save"><span>Твоя экономия</span><b data-res="save">0 ₽</b><em data-res="pct">−0%</em><i class="cr-glow"></i></div>'+
'<p class="cr-honest">'+icon('info')+'Честно: у нас нет живого преподавателя. Зато ИИ доступен в 3 часа ночи перед пробником — и не берёт оплату за отменённое занятие.</p></div></div>'+
'<div class="cmp-table card rv"><table><thead><tr><th>Возможность</th><th>Репетитор</th><th class="us">без Шпор</th></tr></thead><tbody>'+
rows.map(function(r){return '<tr><td>'+r[0]+'</td><td>'+r[1]+'</td><td class="us">'+(['Включена','Включены','Автоматическая','В любое время','24/7'].indexOf(r[2])>=0?icon('checkCircle')+' '+r[2]:r[2]==='Нет'?icon('minus')+' '+r[2]:r[2])+'</td></tr>'}).join('')+
'</tbody></table></div></div></section>';
}
function initCalc(sec){
var st={price:1500,subjects:2,perWeek:2,months:3};
function platformTotal(m,subj){
 if(subj===1)return 890*m;
 if(m===12)return 14300;
 if(m===3)return 4020;
 var full12=Math.floor(m/12),rem=m%12;
 var full3=Math.floor(rem/3),rem1=rem%3;
 return full12*14300+full3*4020+rem1*1490;
}
function calc(){
 var tutor=st.price*st.subjects*st.perWeek*4.33*st.months;
 var pro=platformTotal(st.months,st.subjects),per=Math.round(pro/st.months);
 return {tutor:tutor,pro:pro,per:per,save:Math.max(0,tutor-pro),pct:Math.round(Math.max(0,tutor-pro)/tutor*100)};
}
function paint(anim){
 var r=calc();
 $('[data-out="price"]',sec).textContent=rub(st.price);
 $('[data-out="months"]',sec).textContent=st.months+' мес.';
 $('[data-val="subjects"]',sec).textContent=st.subjects;
 $('[data-val="perWeek"]',sec).textContent=st.perWeek;
 var map={tutor:r.tutor,pro:r.pro,save:r.save};
 Object.keys(map).forEach(function(k){
  var el=$('[data-res="'+k+'"]',sec);
  if(!anim){el.textContent=rub(map[k]);el.setAttribute('data-cur',map[k]);return}
  var from=parseFloat(el.getAttribute('data-cur')||'0'),to=map[k],t0=null;
  function step(ts){if(!t0)t0=ts;var p=Math.min(1,(ts-t0)/700),e=1-Math.pow(1-p,3);el.textContent=rub(from+(to-from)*e);if(p<1)requestAnimationFrame(step);else el.setAttribute('data-cur',to)}
  requestAnimationFrame(step);
 });
 $('[data-res="proper"]',sec).textContent=fmt(r.per)+' ₽/мес.';
 $('[data-res="pct"]',sec).textContent='−'+r.pct+'%';
}
on(sec,'input','[data-calc]',function(e,inp){st[inp.getAttribute('data-calc')]=parseInt(inp.value,10);paint(false)});
on(sec,'click','[data-step]',function(e,b){
 var p=b.getAttribute('data-step').split(','),k=p[0],d=parseInt(p[1],10);
 st[k]=clamp(st[k]+d,1,k==='subjects'?2:5);
 paint(false);
});
on(sec,'click','[data-recalc]',function(e,b){
 paint(true);
 var sv=$('.cr-save',sec);sv.classList.remove('pulse');void sv.offsetWidth;sv.classList.add('pulse');
 toast('success','Расчёт готов: экономия '+rub(calc().save)+' за '+st.months+' мес.');
});
paint(false);
}
/* ---------- pricing ---------- */
function createPricing(root){
var st={p:0};
function render(){
var per=PRICING.periods[st.p],perOne=PRICING.single[0],save=Math.round((1-per.total/(1490*per.m))*100);
root.innerHTML='<div class="per-toggle" role="tablist">'+PRICING.periods.map(function(p,i){
 var sv=Math.round((1-p.total/(1490*p.m))*100);
 return '<button type="button" class="'+(i===st.p?'on':'')+'" data-per="'+i+'">'+p.m+' '+plural(p.m,'месяц','месяца','месяцев')+(sv?'<em>−'+sv+'%</em>':'')+'</button>';
}).join('')+'</div>'+
'<div class="price-grid">'+
'<div class="price-card"><div class="pc-head"><span class="chip">Бесплатно</span><h3>Старт</h3><div class="pc-price"><b>0 ₽</b><span>навсегда</span></div></div>'+
'<ul class="pc-list"><li>'+icon('check')+'Диагностика и персональный план</li><li>'+icon('check')+'1 тема целиком: лекция + контрольная</li><li>'+icon('check')+'15 сообщ. после рег. (+5 в день)</li><li>'+icon('check')+'Отчёт для родителя</li><li class="off">'+icon('minus')+'Проверки 2-й части</li><li class="off">'+icon('minus')+'Интервальные повторения</li></ul>'+
'<a href="/app/?mode=register" class="btn btn-ghost btn-block">Начать бесплатно</a></div>'+
'<div class="price-card"><div class="pc-head"><span class="chip chip-blue">1 предмет · 1 мес</span><h3>Математика или Информатика</h3><div class="pc-price"><b>'+fmt(perOne.price)+' ₽</b><span>/мес.</span></div><div class="pc-total">Помесячный тариф · 890 ₽ за 30 дней</div></div>'+
'<ul class="pc-list"><li>'+icon('checkCircle')+'1 предмет: ЕГЭ или ОГЭ целиком</li><li>'+icon('checkCircle')+'Кот Пифагор или Бобёр Байт</li><li>'+icon('checkCircle')+'300 сообщений маскоту/мес.</li><li>'+icon('checkCircle')+'30 проверок ч.2 · 25 мин голоса</li><li>'+icon('checkCircle')+'Контрольные 4+3+2 и повторения</li></ul>'+
'<a href="/app/?mode=register" class="btn btn-primary btn-block">Выбрать 1 предмет</a></div>'+
'<div class="price-card pro"><span class="pc-pop">'+icon('zap')+'Выбор учеников</span><div class="pc-head"><span class="chip chip-lime">PRO · 2 предмета · '+per.m+' '+plural(per.m,'мес.','мес.','мес.')+'</span><h3>Полная подготовка</h3><div class="pc-price"><b>'+fmt(per.price)+' ₽</b><span>/мес.</span></div><div class="pc-total">Итого '+rub(per.total)+' за '+per.m+' '+plural(per.m,'месяц','месяца','месяцев')+(save?' · выгода '+save+'%':'')+'</div></div>'+
'<ul class="pc-list"><li>'+icon('checkCircle')+'Математика + информатика полностью</li><li>'+icon('checkCircle')+'Кот Пифагор и Бобёр Байт</li><li>'+icon('checkCircle')+'550 сообщений маскотам/мес.</li><li>'+icon('checkCircle')+'55 проверок ч.2 · 45 мин голоса</li><li>'+icon('checkCircle')+'Персональный план с пересборкой</li><li>'+icon('checkCircle')+'Статистика и отчёты родителям</li></ul>'+
'<a href="/app/?mode=register" class="btn btn-lime btn-block">Подключить PRO '+icon('arrowR')+'</a><span class="pc-cancel">'+(S.autoRenewEnabled?'Отмена в один клик':'Разовая оплата · без автосписаний')+' · СБП +15 бонусов</span></div></div>'+
'<div class="booster-note"><span>⚡ Нужны ещё проверки 2-й части или живой голос? Разовый микро-пакет <b>«Бустер» — 190 ₽</b> (+30 проверок ч.2 и +30 мин голоса).</span><a href="/app/" class="btn btn-primary btn-sm">Открыть кабинет</a></div>'+
'<div class="price-table"><table><thead><tr><th>Возможности</th><th>Бесплатно</th><th class="us">Платные тарифы</th></tr></thead><tbody>'+
PRICING.rows.map(function(r){
 var f=r[1]==='Да'?icon('checkCircle'):r[1]==='—'?'<span class="dash">—</span>':r[1];
 var p=r[2]==='Да'?icon('checkCircle'):r[2];
 return '<tr><td>'+r[0]+'</td><td>'+f+'</td><td class="us">'+p+'</td></tr>';
}).join('')+'</tbody></table></div>'+
'<p class="price-note">'+icon('info')+'Списание бонусов — до 15% от чека. Оплата по СБП даёт +15 бонусных баллов. '+(S.autoRenewEnabled?'Автопродление отключается в один клик в кабинете.':'Разовая оплата выбранного периода. Автоматических списаний нет.')+'</p>';
}
on(root,'click','[data-per]',function(e,b){st.p=parseInt(b.getAttribute('data-per'),10);render()});
render();
return {destroy:function(){}};
}
function pricingSectionHTML(){
return '<section id="pricing" class="sec"><div class="container">'+
'<div class="sec-head rv"><span class="eyebrow">'+icon('wallet')+'Тарифы</span><h2>Одна подписка для всей подготовки</h2><p class="sec-sub">Начни бесплатно. PRO подключай, когда почувствуешь темп.</p></div>'+
'<div class="pricing-root rv"></div>'+
'<div id="parents" class="parents-band rv"><div class="pb-copy"><span class="eyebrow">'+icon('users')+'Для родителей</span><h3>Будьте уверены в подготовке своего ребёнка</h3>'+
'<ul class="pb-list"><li>'+icon('checkCircle')+'Контроль регулярности занятий</li><li>'+icon('checkCircle')+'Динамика результатов по каждому предмету</li><li>'+icon('checkCircle')+'Еженедельные отчёты прямо в кабинете родителя</li><li>'+icon('checkCircle')+'Количество решённых заданий</li><li>'+icon('checkCircle')+'Время, проведённое за обучением</li><li>'+icon('checkCircle')+'Результаты пробных экзаменов</li><li>'+icon('checkCircle')+'Рекомендации по улучшению результата</li></ul>'+
'<div class="pb-btns"><button type="button" class="btn btn-soft" data-report>'+icon('eye')+'Посмотреть пример отчёта</button><button type="button" class="btn btn-primary" data-auth="register">Начать подготовку ребёнка</button></div></div>'+
'<div class="pb-card"><div class="pbc-head">'+icon('mail')+'<b>Отчёт за неделю</b><span>понедельник, 9:00</span></div>'+
'<div class="pbc-row"><span>Математика</span><div class="pbc-bar"><i style="width:74%"></i></div><b>74</b><em class="up">+6</em></div>'+
'<div class="pbc-row"><span>Информатика</span><div class="pbc-bar vio"><i style="width:82%"></i></div><b>82</b><em class="up">+7</em></div>'+
'<div class="pbc-row"><span>Занятий</span><div class="pbc-week">'+[1,1,1,0,1,1,1].map(function(v){return '<i class="'+(v?'on':'')+'"></i>'}).join('')+'</div><b>6/7</b></div>'+
'<div class="pbc-note">'+icon('bulb')+'«Добавьте 2 занятия по стереометрии — прогноз +8 баллов к февралю»</div></div></div>'+
'</div></section>';
}
/* ---------- faq & cta ---------- */
function faqHTML(){
return '<section id="faq" class="sec sec-tint"><div class="container faq-wrap">'+
'<div class="sec-head rv"><span class="eyebrow">'+icon('msg')+'Вопросы и ответы</span><h2>Спрашивали — отвечаем</h2></div>'+
'<div class="faq-search rv">'+icon('search')+'<input type="text" placeholder="Найти вопрос: оплата, Python, возврат…" data-fsearch><span data-fcount>19 вопросов</span></div>'+
'<div class="faq-list">'+FAQ.map(function(f,i){return '<div class="faq-item rv" style="--d:'+(i%5*0.04)+'s"><button type="button" class="faq-q" aria-expanded="false"><span>'+f[0]+'</span>'+icon('chevD')+'</button><div class="faq-a"><p>'+f[1]+'</p></div></div>'}).join('')+'</div>'+
'<div class="faq-empty" hidden>Ничего не нашлось. Спроси напрямую — поддержка отвечает быстро.</div>'+
'<div class="faq-cta rv"><button type="button" class="btn btn-primary" data-support>'+icon('msg')+'Написать в поддержку</button></div></div></section>';
}
function initFAQ(sec){
on(sec,'click','.faq-q',function(e,b){
 var item=b.closest('.faq-item'),open=item.classList.contains('open');
 $$('.faq-item.open',sec).forEach(function(it){it.classList.remove('open');$('.faq-a',it).style.maxHeight='0';$('.faq-q',it).setAttribute('aria-expanded','false')});
 if(!open){item.classList.add('open');var a=$('.faq-a',item);a.style.maxHeight=a.scrollHeight+'px';b.setAttribute('aria-expanded','true')}
});
var inp=$('[data-fsearch]',sec);
inp.addEventListener('input',function(){
 var v=inp.value.trim().toLowerCase(),n=0;
 $$('.faq-item',sec).forEach(function(it){
  var hit=!v||it.textContent.toLowerCase().indexOf(v)>=0;
  it.style.display=hit?'':'none';if(hit)n++;
 });
 $('[data-fcount]',sec).textContent=n+' '+plural(n,'вопрос','вопроса','вопросов');
 $('.faq-empty',sec).hidden=n>0;
});
}
function ctaHTML(){
return '<section id="cta" class="sec"><div class="container"><div class="cta-panel rv"><i class="cta-f1">∑</i><i class="cta-f2">&lt;/&gt;</i><i class="cta-f3">√x</i>'+
'<h2>Начни подготовку уже сегодня</h2><p>Узнай свой уровень знаний и получи персональный план подготовки к ЕГЭ или ОГЭ по математике и информатике.</p>'+
'<button type="button" class="btn btn-lime btn-xl" data-auth="register">Начать бесплатно '+icon('arrowR')+'</button>'+
'<span class="cta-sub">Бесплатная диагностика · Персональный план · ИИ-репетитор 24/7</span></div></div></section>';
}
/* ---------- pages ---------- */
var LEGAL=[
['offer','Публичная оферта','Сервис «без Шпор» представляет собой программно-информационный сервис, предназначенный для самостоятельной подготовки пользователей к экзаменам ЕГЭ и ОГЭ. Исполнитель — физическое лицо, применяющее налог на профессиональный доход (НПД, ФЗ № 422-ФЗ); без регистрации ИП/ООО и без привлечения наёмных преподавателей (актуальные ФИО, ИНН, email, адрес и дата редакции публикуются из конфигурации исполнителя после заполнения владельцем). Исполнитель предоставляет пользователю доступ к информационным материалам, интерактивным заданиям, инструментам автоматической проверки ответов, статистике использования сервиса, функциям искусственного интеллекта и персонализированным рекомендациям. Формируемый сервисом персональный маршрут подготовки носит исключительно рекомендательный характер. Пользователь вправе самостоятельно изменять последовательность изучения материалов, пропускать отдельные темы, отказываться от рекомендаций и выбирать иные доступные материалы. Пользователь самостоятельно определяет продолжительность, периодичность, содержание и объём своей подготовки. Результаты диагностических, тренировочных и проверочных заданий предоставляются для самостоятельной оценки знаний и формирования рекомендаций. Недостижение рекомендуемых показателей выполнения заданий не ограничивает доступ пользователя к другим материалам, предусмотренным приобретённым тарифом. Сервис не проводит государственную итоговую аттестацию, не присваивает квалификации и не выдаёт документы об образовании или квалификации. Расчётные показатели готовности к экзамену имеют информационный характер. Исполнитель не гарантирует получение определённого количества экзаменационных баллов. Рекомендации и объяснения, сформированные с применением искусственного интеллекта, могут содержать неточности и предназначены для использования в качестве вспомогательного инструмента самостоятельной подготовки. Настоящая оферта не исключает обязательную ответственность исполнителя и не ограничивает установленные законом права потребителей (Закон РФ № 2300-1, ГК РФ).'],
['privacy','Политика конфиденциальности','Мы собираем минимум данных: имя, почту, возрастную категорию, учебную статистику и технические cookies. Данные хранятся на серверах в РФ. Для обращений с персональными данными, документами или фото используется российский контур (Yandex Cloud с отключённым логированием запросов x-data-logging-enabled: false) или локальный разбор; в иностранный LLM-API передаётся только обезличенный математический запрос без ФИО, фото, контактов и ID аккаунта. Удалить аккаунт и данные можно по запросу на privacy@bezshpor.ru в течение 30 дней.'],
['terms','Пользовательское соглашение','«без Шпор» — программно-информационный сервис для самостоятельной подготовки, не являющийся образовательной организацией, не проводящий государственную итоговую аттестацию и не выдающий документы об образовании. Персональный маршрут носит рекомендательный характер; пользователь вправе свободно выбирать темы и пропускать материалы в пределах приобретённого доступа. Ответы ИИ-помощника носят вспомогательный характер и могут содержать неточности: пользователь самостоятельно перепроверяет значимые решения. Запрещены автоматизированные запросы вне интерфейса, передача аккаунта третьим лицам и копирование/публикация материалов банка заданий.'],
['subscription','Условия доступа и оплаты (НПД)','По умолчанию на первом коммерческом этапе действует разовая оплата выбранного периода доступа (30, 90 или 365 дней либо дополнительный пакет) без автоматического продления. Стоимость доступа фиксируется на момент заказа (tariff_version и terms_version). Если в будущем будет включено автопродление, его можно отключить в личном кабинете в один клик; доступ сохраняется до конца оплаченного периода. Электронная квитанция платёжного провайдера не является чеком НПД: чек формируется отдельно через «Мой налог» или уполномоченного партнёра ФНС с достоверным наименованием услуги («Предоставление доступа к сервису „без Шпор“ на N календарных дней»).'],
['refund','Условия возврата','Отказаться от договора и подать электронное обращение за возвратом (полным или частичным) можно в личном кабинете в любой момент — без ограничения по проценту использованных лимитов. Возврат рассчитывается и производится в соответствии со ст. 32 Закона РФ «О защите прав потребителей» и ст. 782 ГК РФ; при технических проблемах по нашей вине возвращается полная сумма. Отключение автопродления и отзыв платёжных реквизитов доступны отдельно в 1 клик.'],
['consent','Согласия','При регистрации отдельно фиксируются: (1) акцепт договора/оферты (обязательно), (2) согласие на обработку персональных данных по 152-ФЗ (обязательно), (3) для учеников до 14 лет — согласие родителя / законного представителя, выступающего заказчиком и плательщиком, и (4) необязательное согласие на рекламные и маркетинговые сообщения, отказ от которого не ограничивает доступ к сервису.']];
var SAMPLES={
'math-profile':{t:'Пример разбора ИИ · профиль',q:'Найдите точку минимума функции f(x) = x² − 8x + 3.',steps:['f′(x) = 2x − 8','2x − 8 = 0 → x = 4','Знак f′ меняется с «−» на «+» → это минимум','Ответ: x = 4 · f(4) = −13']},
'math-base':{t:'Пример разбора ИИ · база',q:'Товар стоил 800 ₽ и подешевел на 15%. Сколько стоит теперь?',steps:['15% от 800 = 800 · 0,15 = 120 ₽','800 − 120 = 680 ₽','Быстрее: 800 · 0,85 = 680 ₽','Ответ: 680 ₽']},
'inf-ege':{t:'Пример разбора ИИ · Python',q:'Сколько чисел от 1 до 1000 делятся на 15?',steps:['k = 0','for i in range(1, 1001):','    if i % 3 == 0 and i % 5 == 0: k += 1','print(k)  # 66']},
'math-oge':{t:'Пример разбора ИИ · ОГЭ',q:'Решите уравнение 2x + 6 = 0.',steps:['2x = −6','x = −6 / 2','Ответ: x = −3','Проверка: 2·(−3) + 6 = 0 ✓']},
'inf-oge':{t:'Пример разбора ИИ · ОГЭ',q:'Сколько байт в 3 Кбайт?',steps:['1 Кбайт = 2¹⁰ байт = 1024 байта','3 Кбайт = 3 · 1024','Ответ: 3072 байта','Ловушка: не 3000 — информатика любит степени двойки']}};
function pageHeroHTML(eyebrowIc,eyebrow,title,sub,chips){
return '<div class="page-hero"><div class="container"><span class="eyebrow rv">'+icon(eyebrowIc)+eyebrow+'</span><h1 class="rv" style="--d:.05s">'+title+'</h1><p class="rv" style="--d:.1s">'+sub+'</p>'+(chips?'<div class="ph-chips rv" style="--d:.15s">'+chips+'</div>':'')+'</div></div>';
}
function crumbHTML(items){
return '<div class="container crumbs rv">'+items.map(function(it,i){return i<items.length-1?'<a href="#'+it[1]+'" data-nav="'+it[1]+'">'+it[0]+'</a><span>/</span>':'<b>'+it[0]+'</b>'}).join('')+'</div>';
}
function ctaBandHTML(title,sub){
return '<div class="container"><div class="cta-panel rv"><h2>'+title+'</h2><p>'+sub+'</p><button type="button" class="btn btn-lime btn-xl" data-auth="register">Начать бесплатно '+icon('arrowR')+'</button><span class="cta-sub">Бесплатная диагностика · Персональный план · ИИ-репетитор 24/7</span></div></div>';
}
function subjectPageHTML(d){
var prog=PROGRAMS[d.id],sm=SAMPLES[d.id];
return crumbHTML([['Главная','/'],[d.exam,d.exam==='ЕГЭ'?'/ege':'/oge'],[d.title,d.path]])+
'<section class="sec subj-hero"><div class="container subj-grid"><div class="subj-copy">'+
'<span class="eyebrow rv"><i class="dd-ic hue-'+d.hue+'">'+icon(d.ic)+'</i>'+d.exam+' · направление подготовки</span>'+
'<h1 class="rv" style="--d:.05s">'+d.title+'</h1><p class="rv" style="--d:.1s">'+d.desc+'. Персональная программа, ИИ-репетитор по предмету и пробники в формате экзамена.</p>'+
'<div class="ph-chips rv" style="--d:.15s"><span class="chip chip-blue">'+icon('list')+fmt(d.tasks)+' заданий</span><span class="chip chip-violet">'+icon('book')+d.topics+' '+plural(d.topics,'тема','темы','тем')+'</span><span class="chip chip-teal">'+icon('timer')+d.fmt+'</span></div>'+
'<div class="subj-cta rv" style="--d:.2s"><button type="button" class="btn btn-primary btn-lg" data-auth="register" data-exam-pre="'+d.exam+'">Начать подготовку '+icon('arrowR')+'</button><button type="button" class="btn btn-ghost btn-lg" data-sec="practice">'+icon('play')+'Попробовать демо</button></div></div>'+
'<div class="sample-card pdark rv" style="--d:.12s"><div class="sc-head">'+icon('robot')+'<span>'+sm.t+'</span><em>разобрано по шагам</em></div><h3>'+sm.q+'</h3><ol class="sc-steps">'+sm.steps.map(function(s,i){return '<li style="--d:'+(0.3+i*0.12)+'s"><span>'+(i+1)+'</span><code>'+esc(s)+'</code></li>'}).join('')+'</ol><div class="sc-foot">'+icon('checkCircle')+'Так ИИ разбирает каждое задание в кабинете</div></div></div></section>'+
'<section class="sec sec-tint"><div class="container"><div class="sec-head rv"><span class="eyebrow">'+icon('book')+'Программа направления</span><h2>'+prog.length+' блоков · '+d.topics+' тем</h2><p class="sec-sub">Программа построена по спецификациям ФИПИ. Открывай блоки — внутри полный список тем.</p></div>'+
'<div class="prog-list">'+prog.map(function(p,i){return '<div class="prog-item rv" style="--d:'+(i%4*0.05)+'s"><button type="button" class="prog-q" aria-expanded="false"><span class="pn">'+String(i+1).padStart(2,'0')+'</span><b>'+p.t+'</b><em>'+p.items.length+' '+plural(p.items.length,'тема','темы','тем')+'</em>'+icon('chevD')+'</button><div class="prog-a"><div class="prog-tags">'+p.items.map(function(t){return '<span>'+t+'</span>'}).join('')+'</div></div></div>'}).join('')+'</div></div></section>'+
'<section class="sec"><div class="container"><div class="sec-head rv"><span class="eyebrow">'+icon('robot')+'ИИ по предмету</span><h2>Что умеет репетитор</h2></div><div class="subj-ai-grid">'+
[['bulb','Объясняет по шагам','От «что такое логарифм» до задач с параметром — с учётом твоего уровня.'],['camera','Читает фото заданий','Сфоткай из сборника — ИИ распознает и разберёт.'],['shield','Проверяет решения','Находит первую ошибку и объясняет причину, а не просто «неверно».'],['repeat','Тренирует слабые места','Возвращает темы вовремя и подбирает похожие задания.']].map(function(b,i){return '<div class="sa-card rv" style="--d:'+(i*0.06)+'s"><i>'+icon(b[0])+'</i><h3>'+b[1]+'</h3><p>'+b[2]+'</p></div>'}).join('')+'</div>'+
'<div class="other-dirs rv"><span>Другие направления:</span>'+DIRS.filter(function(x){return x.id!==d.id}).map(function(x){return '<a href="#'+x.path+'" data-nav="'+x.path+'" class="chip">'+x.exam+' · '+x.short+'</a>'}).join('')+'</div></div></section>'+
'<section class="sec">'+ctaBandHTML('Готов начать по '+d.short+'?','Диагностика покажет стартовый уровень, а ИИ соберёт план под твой срок и цель.')+'</section>';
}
function examPageHTML(exam){
var list=DIRS.filter(function(d){return d.exam===exam});
var isE=exam==='ЕГЭ';
return crumbHTML([['Главная','/'],[exam,isE?'/ege':'/oge']])+
pageHeroHTML('grad','Подготовка · '+exam,isE?'Подготовка к ЕГЭ на максимум баллов':'Подготовка к ОГЭ без стресса',isE?'Профильная математика и информатика. ИИ-репетитор, тренировочные варианты и персональный план.':'Математика и информатика для 9 класса. Понятные объяснения, тренажёры и тренировочные варианты ОГЭ.','<span class="chip chip-blue">'+list.length+' направления</span><span class="chip chip-violet">'+fmt(list.reduce(function(a,d){return a+d.tasks},0))+' заданий</span><span class="chip chip-teal">ИИ 24/7</span>')+
'<section class="sec"><div class="container"><div class="dir-grid'+(list.length===2?' two':'')+'">'+list.map(dirCard).join('')+'</div>'+
'<div class="fmt-table card rv"><table><thead><tr><th>Направление</th><th>Формат экзамена</th><th>Заданий в банке</th></tr></thead><tbody>'+list.map(function(d){return '<tr><td><a href="#'+d.path+'" data-nav="'+d.path+'">'+d.title+' '+icon('arrowR')+'</a></td><td>'+d.fmt+'</td><td>'+fmt(d.tasks)+'</td></tr>'}).join('')+'</tbody></table><p class="calc-note">'+icon('info')+'Форматы — по демоверсиям ФИПИ 2026. При изменении структуры экзамена обновляем банк и пробники.</p></div></div></section>'+
'<section class="sec">'+ctaBandHTML('Начни готовиться к '+exam+' сегодня','Бесплатная диагностика · персональный план · два предмета в одной подписке.')+'</section>';
}
function render404(page){
page.innerHTML='<section class="sec nf"><div class="container nf-in"><div class="nf-code" aria-hidden="true"><span>4</span><span class="zero">0</span><span>4</span></div>'+
'<h1>Похоже, шпаргалка потерялась</h1><p>Такой страницы нет — но подготовка никуда не делась. Вернись на главную или сразу к делу.</p>'+
'<div class="nf-btns"><a href="#/" data-nav="/" class="btn btn-primary btn-lg">'+icon('home')+'На главную</a><button type="button" class="btn btn-soft btn-lg" data-sec="diagnostics">'+icon('target')+'К диагностике</button><button type="button" class="btn btn-ghost btn-lg" data-support>'+icon('msg')+'Поддержка</button></div>'+
'<div class="nf-f" aria-hidden="true"><i>∑</i><i>π</i><i>&lt;/&gt;</i><i>√x</i></div></div></section>';
}
function pricingBandHTML(){
return '<div class="parents-band rv"><div class="pb-copy"><span class="eyebrow">'+icon('users')+'Для родителей</span><h3>Вся картина подготовки — в кабинете родителя на сайте</h3><ul class="pb-list"><li>'+icon('checkCircle')+'Контроль регулярности занятий</li><li>'+icon('checkCircle')+'Динамика результатов по каждому предмету</li><li>'+icon('checkCircle')+'Еженедельные отчёты прямо в кабинете родителя</li><li>'+icon('checkCircle')+'Количество решённых заданий и время обучения</li><li>'+icon('checkCircle')+'Результаты пробных экзаменов</li><li>'+icon('checkCircle')+'Рекомендации по улучшению результата</li></ul><div class="pb-btns"><button type="button" class="btn btn-soft" data-report>'+icon('eye')+'Посмотреть пример отчёта</button><button type="button" class="btn btn-primary" data-auth="register">Начать подготовку ребёнка</button></div></div>'+
'<div class="pb-card"><div class="pbc-head">'+icon('mail')+'<b>Отчёт за неделю</b><span>понедельник, 9:00</span></div><div class="pbc-row"><span>Математика</span><div class="pbc-bar"><i style="width:74%"></i></div><b>74</b><em class="up">+6</em></div><div class="pbc-row"><span>Информатика</span><div class="pbc-bar vio"><i style="width:82%"></i></div><b>82</b><em class="up">+7</em></div><div class="pbc-row"><span>Занятий</span><div class="pbc-week">'+[1,1,1,0,1,1,1].map(function(v){return '<i class="'+(v?'on':'')+'"></i>'}).join('')+'</div><b>6/7</b></div><div class="pbc-note">'+icon('bulb')+'«Добавьте 2 занятия по стереометрии — прогноз +8 баллов к февралю»</div></div></div>';
}
var ROUTES={
'/ege':{html:function(){return examPageHTML('ЕГЭ')}},
'/oge':{html:function(){return examPageHTML('ОГЭ')}},
'/ai':{html:function(){return pageHeroHTML('robot','ИИ-репетитор · демо-сценарий','Спроси — и поймёшь','Демо-чат без регистрации: 3 сообщения бесплатно. Объяснения по шагам, подсказки, похожие задания и проверка ответов.','<span class="chip chip-teal">Демо-сценарий</span><span class="chip chip-blue">математика</span><span class="chip chip-violet">информатика</span>')+'<section class="sec"><div class="container ai-page-grid"><div class="chat-root rv"></div><div class="ai-side">'+[['zap','Как устроен демо-чат','Отвечает по ключевым темам экзамена. Полный репетитор помнит твой прогресс и ошибки.'],['camera','Фото заданий','Прикрепи снимок — покажу, как ИИ распознаёт и разбирает условие.'],['lock','Лимиты','3 сообщения без регистрации, 15 после регистрации на бесплатном тарифе, расширенный доступ в PRO.']].map(function(c,i){return '<div class="sa-card rv" style="--d:'+(i*0.07)+'s"><i>'+icon(c[0])+'</i><h3>'+c[1]+'</h3><p>'+c[2]+'</p></div>'}).join('')+'<button type="button" class="btn btn-primary btn-block rv" data-auth="register">Открыть полный доступ '+icon('arrowR')+'</button></div></div></section>'},
 init:function(page){var c=createChat($('.chat-root',page));pageCleanups.push(function(){c.destroy()})}},
'/diagnostics':{html:function(){return pageHeroHTML('target','Бесплатная диагностика','Узнай, насколько ты готов к экзамену','5 вопросов о цели + короткий тест по предмету. В конце — уровень, сильные стороны, слабые темы и предварительный план.','<span class="chip chip-teal">бесплатно</span><span class="chip chip-blue">~3 минуты</span>')+'<section class="sec"><div class="container"><div class="diag-root rv"></div></div></section>'},
 init:function(page){var d=createDiagnostics($('.diag-root',page));pageCleanups.push(function(){d.destroy()})}},
'/pricing':{html:function(){return pageHeroHTML('wallet','Тарифы','Одна подписка для всей подготовки','Математика и информатика, ЕГЭ и ОГЭ — в одном тарифе. Начни бесплатно, PRO подключай по готовности.','')+'<section class="sec"><div class="container"><div class="pricing-root rv"></div><div class="faq-cta rv"><button type="button" class="btn btn-soft" data-sec="calc">'+icon('percent')+'Сравнить с репетиторами</button><button type="button" class="btn btn-ghost" data-support>'+icon('msg')+'Вопрос по оплате</button></div></div></section>'},
 init:function(page){createPricing($('.pricing-root',page))}},
'/parents':{html:function(){return pageHeroHTML('users','Для родителей','Будьте уверены в подготовке ребёнка','Прозрачная статистика, еженедельные отчёты и рекомендации ИИ — всё прямо в кабинете родителя на сайте.','<span class="chip chip-teal">отчёт каждый понедельник на сайте</span><span class="chip chip-blue">без доступа к переписке</span>')+'<section class="sec"><div class="container">'+pricingBandHTML()+'<div class="subj-ai-grid" style="margin-top:34px">'+[['calendar','Регулярность','Видно, сколько дней подряд занимается ребёнок и где выпадают недели.'],['chart','Динамика','Прогноз баллов по каждому предмету и история пробников.'],['users','Отчёты на сайте','Каждый понедельник обновляется сводка и рекомендации прямо в кабинете родителя.'],['shield','Безопасность','Никакой рекламы и внешних ссылок. Переписка с ИИ остаётся приватной.']].map(function(c,i){return '<div class="sa-card rv" style="--d:'+(i*0.06)+'s"><i>'+icon(c[0])+'</i><h3>'+c[1]+'</h3><p>'+c[2]+'</p></div>'}).join('')+'</div></div></section>'},
 init:function(){}},
'/login':{html:function(){return '<section class="sec auth-page"><div class="container auth-pg-grid"><div class="auth-side"><span class="eyebrow">'+icon('zap')+'без Шпор</span><h1>Продолжай в своём темпе</h1><ul class="hero-benefits"><li>'+icon('checkCircle')+'План и прогресс сохранены</li><li>'+icon('checkCircle')+'ИИ помнит твои слабые темы</li><li>'+icon('checkCircle')+'Пробники — с того же места</li></ul></div><div class="auth-card card rv" id="pgAuth"></div></div></section>'},
 init:function(page){var box=$('#pgAuth',page);box.innerHTML=authHTML('login',{});wireAuth(box,function(){navigate('/dashboard')},'login',{})}},
'/register':{html:function(){return '<section class="sec auth-page"><div class="container auth-pg-grid"><div class="auth-side"><span class="eyebrow">'+icon('zap')+'без Шпор</span><h1>Бесплатный старт подготовки</h1><ul class="hero-benefits"><li>'+icon('checkCircle')+'Диагностика и персональный план</li><li>'+icon('checkCircle')+'15 сообщений ИИ-репетитору</li><li>'+icon('checkCircle')+'Пробный экзамен в подарок</li><li>'+icon('checkCircle')+'Без карты — просто почта</li></ul></div><div class="auth-card card rv" id="pgAuth"></div></div></section>'},
 init:function(page){var box=$('#pgAuth',page);box.innerHTML=authHTML('register',{});wireAuth(box,function(){navigate('/dashboard')},'register',{})}},
'/dashboard':{html:function(){return '<section class="sec"><div class="container">'+(S.user?'<div class="dash-banner ok rv">'+icon('checkCircle')+'<span>Кабинет пользователя <b>'+esc(S.user.name)+'</b> · демо-данные для примера</span></div>':'<div class="dash-banner rv">'+icon('info')+'<span>Это демо-кабинет с данными примера. <button type="button" class="link" data-auth="register">Создай аккаунт</button>, чтобы сохранять свой прогресс.</span></div>')+'<div class="dash-root rv"></div></div></section>'},
 init:function(page){createDashboard($('.dash-root',page))}},
'/support':{html:function(){return pageHeroHTML('msg','Поддержка','Мы на связи','Отвечаем ежедневно с 9:00 до 21:00 мск, среднее время ответа — 2 часа.','<span class="chip chip-teal">'+icon('clock')+'~2 часа</span>')+'<section class="sec"><div class="container sup-grid"><div class="auth-card card rv" id="pgSup"></div><div class="sup-side">'+[['mail','Почта','support@bezshpor.ru — вопросы по оплате, доступу и технике.'],['users','Кабинет на сайте','Все уведомления, отчёты родителя и обращения работают прямо внутри сайта.'],['book','База ответов','19 подробных ответов в разделе «Вопросы» на главной.']].map(function(c,i){return '<div class="sa-card rv" style="--d:'+(i*0.06)+'s"><i>'+icon(c[0])+'</i><h3>'+c[1]+'</h3><p>'+c[2]+'</p></div>'}).join('')+'<button type="button" class="btn btn-soft btn-block rv" data-sec="faq">'+icon('search')+'Открыть вопросы и ответы</button></div></div></section>'},
 init:function(page){var box=$('#pgSup',page);box.innerHTML=supportHTML();wireSupport(box)}},
'/legal':{html:function(){return pageHeroHTML('doc','Документы','Правовая информация','Редакция draft-2026-03.1 · статус исполнителя: физлицо — плательщик НПД (422-ФЗ).','')+'<section class="sec"><div class="container legal-wrap"><div class="legal-tabs rv">'+LEGAL.map(function(l,i){return '<button type="button" class="'+(i===0?'on':'')+'" data-doc="'+i+'">'+l[1]+'</button>'}).join('')+'</div><div class="legal-body card rv" data-legalbody></div><div class="card rv" data-legalop style="margin-top:14px;padding:14px 18px;font-size:.9rem"><b>Реквизиты исполнителя (НПД):</b> загрузка конфигурации…</div><p class="calc-note rv">'+icon('mail')+'Вопросы по документам: <a href="mailto:legal@bezshpor.ru">legal@bezshpor.ru</a></p></div></section>'},
 init:function(page,query){
  function show(i,updateHash){
   var idx=Math.max(0,Math.min(LEGAL.length-1,i));
   var l=LEGAL[idx];
   $$('[data-doc]',page).forEach(function(b,j){b.classList.toggle('on',j===idx)});
   $('[data-legalbody]',page).innerHTML='<h3>'+l[1]+'</h3><span class="chip">Версия draft-2026-03.1 · тестовый стенд</span><p>'+l[2]+'</p><p>Актуальные утверждённые редакции и реальные реквизиты публикуются здесь до открытия приёма платежей. Вопросы: <a href="mailto:legal@bezshpor.ru">legal@bezshpor.ru</a>.</p>';
   if(updateHash){location.hash='#/legal?doc='+l[0]}
  }
  on(page,'click','[data-doc]',function(e,b){show(parseInt(b.getAttribute('data-doc'),10),true)});
  var slug=query&&query.doc?query.doc:'offer';
  var startIdx=0;
  LEGAL.forEach(function(l,j){if(l[0]===slug)startIdx=j});
  show(startIdx,false);
  var opBox=$('[data-legalop]',page);
  if(opBox&&typeof fetch==='function'){
   fetch('/api/legal/operator').then(function(r){return r.ok?r.json():null}).then(function(d){
    if(!d){opBox.innerHTML='<b>Реквизиты исполнителя (НПД):</b> конфигурация временно недоступна (реквизиты не выдумываются).';return}
    var miss='не заполнено владельцем';
    opBox.innerHTML='<b>Сведения об исполнителе (НПД, 422-ФЗ)</b><div style="margin-top:6px;line-height:1.55">'+
     '<div><b>ФИО:</b> '+(d.executor_fio?esc(d.executor_fio):'<em>'+miss+'</em>')+'</div>'+
     '<div><b>ИНН:</b> '+(d.executor_inn?esc(d.executor_inn):'<em>'+miss+'</em>')+'</div>'+
     '<div><b>Статус:</b> '+esc(d.executor_status||'Физическое лицо — плательщик НПД')+'</div>'+
     '<div><b>Email для обращений:</b> '+(d.contact_email?esc(d.contact_email):'<em>'+miss+'</em>')+'</div>'+
     '<div><b>Адрес для обращений:</b> '+(d.postal_address?esc(d.postal_address):'<em>'+miss+'</em>')+'</div>'+
     '<div><b>Дата редакции:</b> '+(d.docs_date?esc(d.docs_date):'<em>'+miss+'</em>')+' · <b>Версия:</b> <code>'+esc(d.docs_version||'draft-2026-03.1')+'</code></div>'+
     '<div><b>Автопродление:</b> '+(d.auto_renew_enabled?'Включено (отключается в ЛК)':'Отключено (разовая оплата периода)')+'</div>'+
    '</div>';
   }).catch(function(){opBox.innerHTML='<b>Реквизиты исполнителя (НПД):</b> не заполнено владельцем.'});
  }
 }}
};
DIRS.forEach(function(d){
ROUTES[d.path]={html:function(){return subjectPageHTML(d)},init:function(page){
 on(page,'click','.prog-q',function(e,b){
  var it=b.closest('.prog-item'),open=it.classList.contains('open');
  it.classList.toggle('open',!open);
  var a=$('.prog-a',it);a.style.maxHeight=open?'0':a.scrollHeight+'px';
  b.setAttribute('aria-expanded',String(!open));
 });
}};
});
/* ---------- router ---------- */
var pageCleanups=[],pendingAnchor=null,initialLoad=true,homeDash=null;
function cleanupPage(){pageCleanups.forEach(function(f){try{f()}catch(e){}});pageCleanups=[]}
function parseHash(){
 var h=location.hash||'#/';
 if(h.indexOf('#/')===0){
  var raw=h.slice(1)||'/';
  var qi=raw.indexOf('?');
  if(qi>=0){
   var q={};
   raw.slice(qi+1).split('&').forEach(function(pair){
    var kv=pair.split('=');
    if(kv[0])q[decodeURIComponent(kv[0])]=decodeURIComponent(kv[1]||'');
   });
   return {path:raw.slice(0,qi)||'/',query:q};
  }
  return {path:raw,query:{}};
 }
 if(h.length>1)return {path:'/',anchor:h.slice(1),query:{}};
 return {path:'/',query:{}};
}
function navigate(p){var target='#'+p;if(location.hash===target)applyRoute();else location.hash=target}
function goSection(id){
if(S.route!=='/'){pendingAnchor=id;if(location.hash==='#/'||location.hash===''||location.hash==='#')applyRoute();else location.hash='#/'}
else{var el=D.getElementById(id);if(el)el.scrollIntoView({behavior:'smooth',block:'start'})}
}
function nprogress(){var b=$('#nprogress');b.classList.remove('go');void b.offsetWidth;b.classList.add('go')}
function applyRoute(){
cleanupPage();closeMobile();closeDD();nprogress();
var r=parseHash(),home=$('#home'),old=$('#page');
var page=old.cloneNode(false);old.parentNode.replaceChild(page,old);
if(r.path==='/'){
 S.route='/';page.hidden=true;home.hidden=false;
 startHero();
 var id=r.anchor||pendingAnchor;pendingAnchor=null;
 if(id)setTimeout(function(){var el=D.getElementById(id);if(el)el.scrollIntoView({behavior:'smooth',block:'start'})},80);
 else if(!initialLoad)W.scrollTo(0,0);
}else{
 S.route=r.path;stopHero();home.hidden=true;page.hidden=false;
 var def=ROUTES[r.path];
 if(def){page.innerHTML=def.html();if(def.init)def.init(page,r.query||{})}
 else render404(page);
 W.scrollTo(0,0);
}
refreshReveals();
initialLoad=false;
}
/* ---------- home assembly ---------- */
function renderHome(){
var h=$('#home');
h.innerHTML=heroHTML()+marqueeHTML()+directionsHTML()+aiDemoHTML()+featuresHTML()+practiceHTML()+howHTML()+dashSectionHTML()+calcHTML()+pricingSectionHTML()+faqHTML()+ctaHTML();
initDirections($('#directions'));
createChat($('#ai-demo .chat-root'));
initPractice($('#practice'));
createDiagnostics($('#diagnostics .diag-root'));
homeDash=createDashboard($('#dashboard .dash-root'));
renderExamHist();
initCalc($('#calc'));
createPricing($('#pricing .pricing-root'));
initFAQ($('#faq'));
var io=new IntersectionObserver(function(es){
 es.forEach(function(en){
  if(!en.isIntersecting)return;
  var id=en.target.id;
  $$('.hdr-nav [data-sec]').forEach(function(a){a.classList.toggle('active',a.getAttribute('data-sec')===id)});
 });
},{rootMargin:'-40% 0px -55% 0px'});
['features','how','pricing','faq'].forEach(function(id){var el=D.getElementById(id);if(el)io.observe(el)});
}
/* ---------- init ---------- */
function init(){
initReveal();
renderHome();
initHeader();
renderFooter();
initFabs();
initCookieBanner();
applyRoute();
W.addEventListener('hashchange',applyRoute);
Bus.on('exam',renderExamHist);
fetch('/api/meta/version').then(function(r){return r.ok?r.json():null}).then(function(m){
 if(!m||!m.catalog)return;
 var ts=D.getElementById('heroTasksStat'),tp=D.getElementById('heroTopicsStat');
 if(ts&&m.catalog.active_tasks_total){ts.setAttribute('data-to',String(m.catalog.active_tasks_total));ts.textContent=fmt(m.catalog.active_tasks_total);}
 if(tp&&m.catalog.topics_total){tp.setAttribute('data-to',String(m.catalog.topics_total));tp.textContent=fmt(m.catalog.topics_total);}
}).catch(function(){});
fetch('/api/legal/operator').then(function(r){return r.ok?r.json():null}).then(function(op){
 if(!op)return;
 var nextVal=Boolean(op.auto_renew_enabled);
 if(Boolean(S.autoRenewEnabled)!==nextVal){
  S.autoRenewEnabled=nextVal;
  var pr=$('#pricing .pricing-root');
  if(pr)createPricing(pr);
 }
}).catch(function(){});
}
init();
})();
