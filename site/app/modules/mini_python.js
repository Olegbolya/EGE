// Safe Built-in Mini-Python Interpreter (NO eval / NO new Function)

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


export function runMiniPython(source) {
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

