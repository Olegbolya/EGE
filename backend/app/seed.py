from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.content_governance import is_family_withdrawn, register_task_governance
from app.generators import generate_batch_for_topic
from app.models import (
    Achievement,
    Attempt,
    BonusLedger,
    LectureCompletion,
    ParentLink,
    SpacedReview,
    Task,
    TestSubmission,
    Topic,
    TutorMessage,
    User,
    UserAchievement,
    utcnow,
)
from app.security import hash_password

TOPICS_SEED = [
    {
        "id": "math-1",
        "subject": "math",
        "exam_type": "ege",
        "title": "Квадратные уравнения и теорема Виета",
        "description": "Дискриминант без ошибок знаков, устный подбор корней по Виету, симметричные выражения и задачи с параметром.",
        "kim_number": "6",
        "mascot": "pifagor",
        "order_index": 1,
        "is_free_trial": True,
        "estimated_minutes": 25,
    },
    {
        "id": "math-2",
        "subject": "math",
        "exam_type": "ege",
        "title": "Производная и точки экстремума",
        "description": "Правила дифференцирования, смена знака производной, поиск точек максимума/минимума и значений на отрезке.",
        "kim_number": "8, 12",
        "mascot": "pifagor",
        "order_index": 2,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "math-3",
        "subject": "math",
        "exam_type": "ege",
        "title": "Логарифмические и показательные уравнения",
        "description": "Приведение к общему основанию, определение логарифма, ОДЗ и метод замены переменной t = aˣ.",
        "kim_number": "6, 7",
        "mascot": "pifagor",
        "order_index": 3,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "math-4",
        "subject": "math",
        "exam_type": "ege",
        "title": "Планиметрия и теорема Пифагора",
        "description": "Пифагоровы тройки, ромб, равнобедренный треугольник, трапеция и радиус вписанной окружности.",
        "kim_number": "1",
        "mascot": "pifagor",
        "order_index": 4,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "math-5",
        "subject": "math",
        "exam_type": "ege",
        "title": "Теория вероятностей",
        "description": "Классическая вероятность, независимые события, противоположное событие «хотя бы один» и полная вероятность.",
        "kim_number": "4, 5",
        "mascot": "pifagor",
        "order_index": 5,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "inf-1",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Циклы Python и ловушки range()",
        "description": "Границы range(start, stop, step), остаток % и деление //, таблицы трассировки, вложенные циклы и while.",
        "kim_number": "6, 12",
        "mascot": "bayt",
        "order_index": 1,
        "is_free_trial": True,
        "estimated_minutes": 25,
    },
    {
        "id": "inf-2",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Системы счисления и перевод чисел",
        "description": "Двоичная и 16-ричная системы, подсчёт единиц, разности степеней из задания ЕГЭ №14 и проверка на Python.",
        "kim_number": "10, 14",
        "mascot": "bayt",
        "order_index": 2,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-3",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Таблицы истинности и алгебра логики",
        "description": "Импликация и эквивалентность, приоритет операций, подсчёт наборов для 3 и 4 переменных и перебор в Python.",
        "kim_number": "2",
        "mascot": "bayt",
        "order_index": 3,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "inf-4",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Кодирование информации и объём данных",
        "description": "Объём растровых изображений и звука, глубина цвета, кодирование паролей с округлением вверх и скорость передачи.",
        "kim_number": "7, 11",
        "mascot": "bayt",
        "order_index": 4,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-5",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Рекурсия и динамика в алгоритмах",
        "description": "Вычисление рекурсивных функций F(n) снизу вверх, ветвление и задачи исполнителя ЕГЭ №23 через DP.",
        "kim_number": "16, 23",
        "mascot": "bayt",
        "order_index": 5,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "oge-math-1",
        "subject": "math",
        "exam_type": "oge",
        "title": "Дроби, степени и проценты",
        "description": "Перевод обыкновенных дробей в десятичные, свойства степеней, скидки и двухшаговое изменение цены.",
        "kim_number": "6–8",
        "mascot": "pifagor",
        "order_index": 1,
        "is_free_trial": True,
        "estimated_minutes": 20,
    },
    {
        "id": "oge-math-2",
        "subject": "math",
        "exam_type": "oge",
        "title": "Линейные и квадратные уравнения, системы",
        "description": "Перенос слагаемых со сменой знака, приведённые квадратные уравнения и системы 2×2 методом подстановки.",
        "kim_number": "9",
        "mascot": "pifagor",
        "order_index": 2,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "oge-math-3",
        "subject": "math",
        "exam_type": "oge",
        "title": "Треугольники, углы и теорема Пифагора",
        "description": "Сумма углов треугольника, равнобедренные треугольники, площади, трапеция и вписанные углы окружности.",
        "kim_number": "15–17",
        "mascot": "pifagor",
        "order_index": 3,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "oge-inf-1",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Объём текста и кодировки",
        "description": "Вес символа в 8/16/32 битах, задача про вычеркнутое слово и расчёт объёма документа в килобайтах.",
        "kim_number": "1",
        "mascot": "bayt",
        "order_index": 1,
        "is_free_trial": True,
        "estimated_minutes": 20,
    },
    {
        "id": "oge-inf-2",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Логические высказывания",
        "description": "Снятие отрицания НЕ, строгие и нестрогие неравенства, чётность, кратность и подсчёт целых чисел.",
        "kim_number": "3",
        "mascot": "bayt",
        "order_index": 2,
        "is_free_trial": False,
        "estimated_minutes": 20,
    },
    {
        "id": "oge-inf-3",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Алгоритмы, циклы и двоичная запись",
        "description": "Сравнение чисел в базах 2, 8 и 16, трассировка циклов Python и подсчёт YES для пар (s, t).",
        "kim_number": "6, 10",
        "mascot": "bayt",
        "order_index": 3,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "math-6",
        "subject": "math",
        "exam_type": "ege",
        "title": "Стереометрия: объёмы и площади поверхностей",
        "description": "Куб, параллелепипед, призма, пирамида, цилиндр, конус и шар — масштабирование объёмов и площадей.",
        "kim_number": "3",
        "mascot": "pifagor",
        "order_index": 6,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "math-7",
        "subject": "math",
        "exam_type": "ege",
        "title": "Тригонометрические выражения и уравнения",
        "description": "Основное тождество, знаки по четвертям, формулы приведения, двойной угол и простейшие уравнения.",
        "kim_number": "6, 7",
        "mascot": "pifagor",
        "order_index": 7,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-6",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Графы, кратчайший путь и количество путей",
        "description": "Таблица смежности, алгоритм Дейкстры для кратчайшего маршрута и подсчёт путей в DAG.",
        "kim_number": "1, 13",
        "mascot": "bayt",
        "order_index": 6,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-7",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Теория игр: одна и две кучи камней",
        "description": "Выигрышные и проигрышные позиции, разбор ходов Петя/Ваня (КИМ 19–21) и DP-решатель.",
        "kim_number": "19–21",
        "mascot": "bayt",
        "order_index": 7,
        "is_free_trial": False,
        "estimated_minutes": 35,
    },
    {
        "id": "oge-math-4",
        "subject": "math",
        "exam_type": "oge",
        "title": "Прогрессии: арифметическая и геометрическая",
        "description": "Формулы n-го члена и суммы первых n членов, разность d, знаменатель q и текстовые задачи.",
        "kim_number": "14",
        "mascot": "pifagor",
        "order_index": 4,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "oge-math-5",
        "subject": "math",
        "exam_type": "oge",
        "title": "Вероятность и статистика ОГЭ",
        "description": "Классическая вероятность, противоположное событие, среднее арифметическое, медиана и размах.",
        "kim_number": "10",
        "mascot": "pifagor",
        "order_index": 5,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "oge-inf-4",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Графы, дороги и количество путей ОГЭ",
        "description": "Поиск кратчайшего маршрута по таблице расстояний и подсчёт числа путей по стрелкам.",
        "kim_number": "4, 9",
        "mascot": "bayt",
        "order_index": 4,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "oge-inf-5",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Простые алгоритмы исполнителей",
        "description": "Прямой прогон программ (+b, ×2), обратный ход и поиск неизвестного параметра исполнителя.",
        "kim_number": "5",
        "mascot": "bayt",
        "order_index": 5,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "math-8",
        "subject": "math",
        "exam_type": "ege",
        "title": "Векторы на плоскости",
        "description": "Координаты суммы и разности, длина вектора, скалярное произведение и условие перпендикулярности.",
        "kim_number": "2",
        "mascot": "pifagor",
        "order_index": 8,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "math-9",
        "subject": "math",
        "exam_type": "ege",
        "title": "Текстовые задачи: движение, работа, смеси",
        "description": "Встречное движение, средняя скорость (ловушка ЕГЭ), совместная работа и концентрация растворов.",
        "kim_number": "10",
        "mascot": "pifagor",
        "order_index": 9,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-8",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Комбинаторика слов и ограничений",
        "description": "Правило умножения, слова с повторами и без, запрет первой буквы и подсчёт через itertools.",
        "kim_number": "8",
        "mascot": "bayt",
        "order_index": 8,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "inf-9",
        "subject": "inf",
        "exam_type": "ege",
        "title": "ДЕЛ и побитовая конъюнкция",
        "description": "Наименьшее общее кратное, битовые маски, импликация и проверка перебором в Python.",
        "kim_number": "15",
        "mascot": "bayt",
        "order_index": 9,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "oge-math-6",
        "subject": "math",
        "exam_type": "oge",
        "title": "Неравенства и системы неравенств",
        "description": "Смена знака при делении на отрицательное число, строгие/нестрогие границы и подсчёт целых решений.",
        "kim_number": "13",
        "mascot": "pifagor",
        "order_index": 6,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "oge-math-7",
        "subject": "math",
        "exam_type": "oge",
        "title": "Графики функций: прямая и парабола",
        "description": "Определение k и b по двум точкам, абсцисса вершины параболы и точка пересечения прямых.",
        "kim_number": "11",
        "mascot": "pifagor",
        "order_index": 7,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "oge-inf-6",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Адресация в интернете: URL и IPv4",
        "description": "Сборка полного URL-адреса из фрагментов и проверка корректности октетов IPv4 (0..255).",
        "kim_number": "7",
        "mascot": "bayt",
        "order_index": 6,
        "is_free_trial": False,
        "estimated_minutes": 20,
    },
    {
        "id": "oge-inf-7",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Поисковые запросы и круги Эйлера",
        "description": "Формула включений-исключений для двух и трёх множеств, операции И (&) и ИЛИ (|).",
        "kim_number": "8",
        "mascot": "bayt",
        "order_index": 7,
        "is_free_trial": False,
        "estimated_minutes": 20,
    },
    {
        "id": "math-10",
        "subject": "math",
        "exam_type": "ege",
        "title": "Прикладные задачи с формулами",
        "description": "Подстановка физических и экономических формул, выражение неизвестной переменной и квадратный корень.",
        "kim_number": "9",
        "mascot": "pifagor",
        "order_index": 10,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "math-11",
        "subject": "math",
        "exam_type": "ege",
        "title": "Графики функций по коэффициентам",
        "description": "Восстановление прямой, гиперболы и параболы по точкам или вершине и вычисление f(x₀).",
        "kim_number": "11",
        "mascot": "pifagor",
        "order_index": 11,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-10",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Условие Фано и префиксные коды",
        "description": "Двоичное дерево, минимальный свободный код и оптимальная длина сообщения по частотам.",
        "kim_number": "4",
        "mascot": "bayt",
        "order_index": 10,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "inf-11",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Автоматы и преобразование двоичной записи",
        "description": "Дописывание битов чётности, вычисление R по N и поиск минимального N при R > K.",
        "kim_number": "5",
        "mascot": "bayt",
        "order_index": 11,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "oge-math-8",
        "subject": "math",
        "exam_type": "oge",
        "title": "Расчёты по формулам ОГЭ",
        "description": "Перевод температур, выражение основания трапеции из площади и формулы стоимости.",
        "kim_number": "12",
        "mascot": "pifagor",
        "order_index": 8,
        "is_free_trial": False,
        "estimated_minutes": 20,
    },
    {
        "id": "oge-math-9",
        "subject": "math",
        "exam_type": "oge",
        "title": "Фигуры на квадратной решётке",
        "description": "Площадь треугольника, трапеции и ромба по клеткам 1×1 без ошибок в формулах.",
        "kim_number": "18",
        "mascot": "pifagor",
        "order_index": 9,
        "is_free_trial": False,
        "estimated_minutes": 20,
    },
    {
        "id": "oge-inf-8",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Декодирование сообщений ОГЭ",
        "description": "Однозначная расшифровка радиограмм, проверка с конца и отсев тупиковых веток.",
        "kim_number": "2",
        "mascot": "bayt",
        "order_index": 8,
        "is_free_trial": False,
        "estimated_minutes": 20,
    },
    {
        "id": "oge-inf-9",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Файловые маски и каталоги",
        "description": "Разница между масками * и ? и восстановление полного пути в дереве каталогов.",
        "kim_number": "11, 12",
        "mascot": "bayt",
        "order_index": 9,
        "is_free_trial": False,
        "estimated_minutes": 20,
    },
    {
        "id": "math-12",
        "subject": "math",
        "exam_type": "ege",
        "title": "Отбор корней на отрезке (часть 2)",
        "description": "Подсчёт корней тригонометрических серий на [a; b], дуга на окружности и двойное неравенство.",
        "kim_number": "13",
        "mascot": "pifagor",
        "order_index": 12,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-12",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Последовательности и делители чисел",
        "description": "Перебор соседних пар по кратности суммы и быстрый поиск нетривиальных делителей за O(√N).",
        "kim_number": "17, 25",
        "mascot": "bayt",
        "order_index": 12,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "oge-math-10",
        "subject": "math",
        "exam_type": "oge",
        "title": "Анализ геометрических утверждений",
        "description": "Поиск верных утверждений по планиметрии и отсев ловушек методом контрпримера.",
        "kim_number": "19",
        "mascot": "pifagor",
        "order_index": 10,
        "is_free_trial": False,
        "estimated_minutes": 20,
    },
    {
        "id": "oge-inf-10",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Электронные таблицы и последовательности",
        "description": "Абсолютные и смешанные ссылки ($), функции СЧЁТЕСЛИ/СУММ и обработка числового ряда.",
        "kim_number": "14, 15",
        "mascot": "bayt",
        "order_index": 10,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "math-13",
        "subject": "math",
        "exam_type": "ege",
        "title": "Финансовая математика: вклады и кредиты",
        "description": "Сложные проценты, переплата в дифференцированном кредите и аннуитетный платёж на 2 года.",
        "kim_number": "16",
        "mascot": "pifagor",
        "order_index": 13,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "inf-13",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Обработка строк и максимальные цепочки",
        "description": "Подсчёт подстрок, самая длинная серия символов и запрещённые пары (сброс cur = 1).",
        "kim_number": "24",
        "mascot": "bayt",
        "order_index": 13,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "oge-math-11",
        "subject": "math",
        "exam_type": "oge",
        "title": "Текстовые задачи повышенной сложности ОГЭ",
        "description": "Движение по течению и против течения, совместная работа и концентрация растворов.",
        "kim_number": "21",
        "mascot": "pifagor",
        "order_index": 11,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "oge-inf-11",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Обработка последовательностей и условия (ОГЭ)",
        "description": "Минимум среди кратных, последняя цифра и связка условий И/ИЛИ без двойного подсчёта.",
        "kim_number": "13, 15",
        "mascot": "bayt",
        "order_index": 11,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
    {
        "id": "math-14",
        "subject": "math",
        "exam_type": "ege",
        "title": "Задачи с параметром: базовые приёмы",
        "description": "Единственный корень через D = 0, касание прямой и параболы и чётность для симметричных корней.",
        "kim_number": "18",
        "mascot": "pifagor",
        "order_index": 14,
        "is_free_trial": False,
        "estimated_minutes": 35,
    },
    {
        "id": "inf-14",
        "subject": "inf",
        "exam_type": "ege",
        "title": "Жадные алгоритмы и префиксные суммы",
        "description": "Максимум файлов на диске (сортировка), суммы на отрезке через pref и пары по остаткам.",
        "kim_number": "26, 27",
        "mascot": "bayt",
        "order_index": 14,
        "is_free_trial": False,
        "estimated_minutes": 35,
    },
    {
        "id": "oge-math-12",
        "subject": "math",
        "exam_type": "oge",
        "title": "Уравнения и выражения части 2 ОГЭ",
        "description": "Биквадратные уравнения, сокращение алгебраических дробей и кубические уравнения группировкой.",
        "kim_number": "20",
        "mascot": "pifagor",
        "order_index": 12,
        "is_free_trial": False,
        "estimated_minutes": 30,
    },
    {
        "id": "oge-inf-12",
        "subject": "inf",
        "exam_type": "oge",
        "title": "Исполнитель Робот и агрегаты таблиц ОГЭ",
        "description": "Подсчёт закрашенных клеток Робота и формулы диапазонов МИН, МАКС, СРЗНАЧ.",
        "kim_number": "13, 15",
        "mascot": "bayt",
        "order_index": 12,
        "is_free_trial": False,
        "estimated_minutes": 25,
    },
]

ACHIEVEMENTS_SEED = [
    {
        "code": "welcome",
        "title": "Первый шаг без шпор",
        "description": "Зарегистрироваться на платформе и принять честный формат подготовки.",
        "icon": "rocket",
        "bonus_reward": 0,
    },
    {
        "code": "first_lecture",
        "title": "Внимательный слушатель",
        "description": "Пройти первую интерактивную лекцию с маскотом.",
        "icon": "book",
        "bonus_reward": 0,
    },
    {
        "code": "first_solve",
        "title": "Первая победа",
        "description": "Решить первую задачу самостоятельно.",
        "icon": "check",
        "bonus_reward": 0,
    },
    {
        "code": "no_hints_5",
        "title": "Своей головой",
        "description": "Решить 5 задач подряд или суммарно без подсказок.",
        "icon": "brain",
        "bonus_reward": 0,
    },
    {
        "code": "test_passed",
        "title": "Контрольная взята",
        "description": "Сдать тематическую контрольную на 70% или выше.",
        "icon": "trophy",
        "bonus_reward": 0,
    },
    {
        "code": "first_mock_exam",
        "title": "Первый пробник",
        "description": "Завершить первый пробный экзамен с таймером и оценкой баллов.",
        "icon": "trophy",
        "bonus_reward": 15,
    },
]


def _unlock_achievement_if_missing(db: Session, user_id: int, code: str) -> None:
    ach = db.scalar(select(Achievement).where(Achievement.code == code))
    if not ach:
        return
    exists = db.scalar(
        select(UserAchievement).where(
            UserAchievement.user_id == user_id,
            UserAchievement.achievement_id == ach.id,
        )
    )
    if not exists:
        db.add(UserAchievement(user_id=user_id, achievement_id=ach.id))


from app.topic_seeds import TOPIC_SEED_PREFIXES


def seed_database(db: Session) -> None:
    # 1. Topics
    for idx, tdata in enumerate(TOPICS_SEED):
        existing = db.get(Topic, tdata["id"])
        if not existing:
            db.add(Topic(**tdata))
    db.flush()

    # 2. Achievements
    for adata in ACHIEVEMENTS_SEED:
        existing = db.scalar(select(Achievement).where(Achievement.code == adata["code"]))
        if not existing:
            db.add(Achievement(**adata))
    db.flush()

    # 3. Parametric tasks (12 per topic: 5 lvl1, 4 lvl2, 3 lvl3) using stable prefixes.
    # R05: Never replenish or re-clone tasks for a topic whose template/record was explicitly withdrawn.
    for tdata in TOPICS_SEED:
        tid = tdata["id"]
        if is_family_withdrawn(db, tid):
            continue
        total_records = db.scalar(
            select(func.count(Task.id)).where(
                Task.topic_id == tid,
                Task.is_active.is_(True),
                Task.publish_status != "withdrawn",
            )
        ) or 0
        if total_records < 12:
            counts_by_diff = {}
            for diff, target in ((1, 5), (2, 4), (3, 3)):
                existing_d = db.scalar(
                    select(func.count(Task.id)).where(
                        Task.topic_id == tid,
                        Task.difficulty == diff,
                        Task.is_active.is_(True),
                        Task.publish_status != "withdrawn",
                    )
                ) or 0
                if existing_d < target:
                    counts_by_diff[diff] = target - existing_d
            if counts_by_diff:
                stable_prefix = TOPIC_SEED_PREFIXES.get(tid, 500)
                batch = generate_batch_for_topic(tid, counts=counts_by_diff, seed_prefix=stable_prefix)
                for item in batch:
                    new_t = Task(**item)
                    db.add(new_t)
                    db.flush()
                    register_task_governance(db, new_t)
    db.flush()

    # 4. Demo accounts (only when ENABLE_DEMO_LOGIN=true)
    if settings.ENABLE_DEMO_LOGIN:
        demo_student = db.scalar(select(User).where(User.email == "student@demo.bezshpor.ru"))
        if not demo_student:
            demo_student = User(
                name="Артём Соколов",
                email="student@demo.bezshpor.ru",
                password_hash=hash_password("demo1234"),
                role="student",
                grade=11,
                exam_type="ege",
                subjects=["math", "inf"],
                target_score=84,
                exam_date=date.today() + timedelta(days=150),
                consent_pdn=True,
                consent_parent=True,
                referral_code="BS-ARTEM1",
                invite_code="INV-ARTEM1",
                bonus_points=35,
                streak_days=4,
                last_active_date=date.today(),
                diag={"math_level": 2, "inf_level": 1, "weak_topics": ["math-2", "inf-2"]},
            )
            db.add(demo_student)
            db.flush()

            # Initial bonus ledger
            db.add_all([
                BonusLedger(user_id=demo_student.id, amount=15, reason="register", description="Бонус за регистрацию"),
                BonusLedger(user_id=demo_student.id, amount=5, reason="lecture_complete", description="Лекция: Квадратные уравнения и теорема Виета"),
                BonusLedger(user_id=demo_student.id, amount=5, reason="lecture_complete", description="Лекция: Циклы Python и ловушки range()"),
                BonusLedger(user_id=demo_student.id, amount=10, reason="test_passed", description="Контрольная: Квадратные уравнения и теорема Виета"),
            ])

            # Initial achievements
            _unlock_achievement_if_missing(db, demo_student.id, "welcome")
            _unlock_achievement_if_missing(db, demo_student.id, "first_lecture")
            _unlock_achievement_if_missing(db, demo_student.id, "first_solve")
            _unlock_achievement_if_missing(db, demo_student.id, "test_passed")

            # Completed lectures
            db.add(LectureCompletion(user_id=demo_student.id, topic_id="math-1"))
            db.add(LectureCompletion(user_id=demo_student.id, topic_id="inf-1"))

            # Sample attempts so dashboard accuracy/progress look meaningful
            m1_tasks = list(db.scalars(select(Task).where(Task.topic_id == "math-1").order_by(Task.difficulty, Task.id).limit(4)))
            i1_tasks = list(db.scalars(select(Task).where(Task.topic_id == "inf-1").order_by(Task.difficulty, Task.id).limit(3)))
            now = utcnow()
            for idx, t in enumerate(m1_tasks):
                db.add(Attempt(
                    user_id=demo_student.id,
                    task_id=t.id,
                    topic_id=t.topic_id,
                    user_answer=t.answer,
                    correct=True,
                    used_hints=0 if idx < 3 else 1,
                    created_at=now - timedelta(days=2 - min(idx, 2)),
                ))
            for idx, t in enumerate(i1_tasks):
                is_ok = idx < 2
                db.add(Attempt(
                    user_id=demo_student.id,
                    task_id=t.id,
                    topic_id=t.topic_id,
                    user_answer=t.answer if is_ok else "0",
                    correct=is_ok,
                    used_hints=0,
                    created_at=now - timedelta(days=1),
                ))

            # Sample passed test & spaced review
            db.add(TestSubmission(
                user_id=demo_student.id,
                topic_id="math-1",
                correct_count=7,
                total=9,
                score_pct=78,
                passed=True,
                details=[],
                created_at=now - timedelta(days=2),
            ))
            db.add(SpacedReview(
                user_id=demo_student.id,
                topic_id="math-1",
                stage=1,
                interval_days=3,
                next_review_at=now + timedelta(days=1),
                last_score_pct=78,
            ))

            # Welcome tutor messages
            db.add(TutorMessage(
                user_id=demo_student.id,
                subject="math",
                role="assistant",
                mascot="pifagor",
                content="Мяу, Артём! Ты отлично сдал «Квадратные уравнения» на 78%. Сегодня предлагаю закрепить знаки производной — готов?",
                topic_id="math-2",
            ))
            db.add(TutorMessage(
                user_id=demo_student.id,
                subject="inf",
                role="assistant",
                mascot="bayt",
                content="Привет! Помни главную ловушку Python: правая граница range() не включается. Скидывай задачу или код — проверим вместе!",
                topic_id="inf-1",
            ))

        demo_parent = db.scalar(select(User).where(User.email == "parent@demo.bezshpor.ru"))
        if not demo_parent:
            demo_parent = User(
                name="Елена Соколова",
                email="parent@demo.bezshpor.ru",
                password_hash=hash_password("demo1234"),
                role="parent",
                grade=None,
                exam_type="ege",
                subjects=["math", "inf"],
                consent_pdn=True,
                consent_parent=True,
                referral_code="BS-ELENA1",
                invite_code="INV-ELENA1",
                bonus_points=0,
            )
            db.add(demo_parent)
            db.flush()

        if demo_student:
            from app.models import Subscription

            now_sub = utcnow()
            has_demo_sub = db.scalar(
                select(Subscription.id).where(
                    Subscription.user_id == demo_student.id,
                    Subscription.status == "active",
                    Subscription.expires_at > now_sub,
                )
            )
            if not has_demo_sub:
                db.add(Subscription(
                    user_id=demo_student.id,
                    tariff_code="bundle_1m",
                    subjects=["math", "inf"],
                    status="active",
                    starts_at=now_sub,
                    expires_at=now_sub + timedelta(days=365),
                    auto_renew=False,
                    messages_limit=550,
                    part2_limit=55,
                    voice_minutes_limit=45,
                    tariff_version="2026-03",
                    terms_version=settings.LEGAL_DOCS_VERSION,
                ))

        if demo_student and demo_parent:
            link_exists = db.scalar(
                select(ParentLink).where(
                    ParentLink.parent_id == demo_parent.id,
                    ParentLink.child_id == demo_student.id,
                )
            )
            if not link_exists:
                db.add(ParentLink(parent_id=demo_parent.id, child_id=demo_student.id))

        demo_admin = db.scalar(select(User).where(User.email == "admin@demo.bezshpor.ru"))
        if not demo_admin:
            demo_admin = User(
                name="Администратор без Шпор",
                email="admin@demo.bezshpor.ru",
                password_hash=hash_password("demo1234"),
                role="admin",
                grade=None,
                exam_type="ege",
                subjects=["math", "inf"],
                consent_pdn=True,
                consent_parent=True,
                referral_code="BS-ADMIN1",
                invite_code="INV-ADMIN1",
                bonus_points=0,
            )
            db.add(demo_admin)

    # Idempotent math accuracy cleanup for legacy TutorMessage rows (BS-23)
    for tm in db.scalars(
        select(TutorMessage).where(TutorMessage.content.contains("всегда положительно"))
    ):
        tm.content = tm.content.replace(
            "всегда положительно",
            "всегда неотрицательно (при b ≠ 0 положительно, при b = 0 равно 0)",
        )

    db.commit()
