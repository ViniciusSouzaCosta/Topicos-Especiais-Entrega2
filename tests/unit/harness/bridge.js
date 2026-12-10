/**
 * Ponte entre o pytest e as classes TypeScript do backend.
 *
 * O pytest inicia este processo uma vez por sessão e envia, pela entrada
 * padrão, uma requisição JSON por linha:
 *
 *   {
 *     "target": "movie/movie.service:MovieService",   // módulo em dist/ e classe
 *     "deps":   ["prisma"],                            // mocks passados ao construtor, em ordem
 *     "mocks":  { "prisma.movie.findUnique": { "resolves": { ... } } },
 *     "method": "editMovie",
 *     "args":   [1, 10, { ... }]
 *   }
 *
 * Comportamentos de mock aceitos: {"resolves": v}, {"rejects": erro}, {"returns": v}.
 * Um caminho sem comportamento definido devolve `undefined`.
 *
 * A resposta (uma linha JSON) traz `result` ou `error` e `calls`: todas as
 * chamadas feitas aos mocks (inclusive ao stub do argon2), com os argumentos.
 */
const path = require('path');
const Module = require('module');
const readline = require('readline');

const DIST = path.resolve(process.env.BACKEND_DIST || path.join(__dirname, '../../../movies-db-server/dist'));

// ------------------------------------------------------------------ estado por requisição
let behaviours = {};
let calls = [];

function record(callPath, args) {
  calls.push({ path: callPath, args: JSON.parse(JSON.stringify(args ?? [])) });
}

function behave(callPath, args) {
  record(callPath, args);
  const b = behaviours[callPath];
  if (!b) return undefined;
  if ('rejects' in b) return Promise.reject(toError(b.rejects));
  if ('resolves' in b) return Promise.resolve(clone(b.resolves));
  if ('returns' in b) return clone(b.returns);
  return undefined;
}

function toError(spec) {
  if (spec && typeof spec === 'object' && !('message' in spec)) return spec; // ex.: { code: 'P2002' }
  const err = new Error(spec?.message ?? String(spec));
  Object.assign(err, spec);
  return err;
}

const clone = (v) => (v === undefined ? undefined : JSON.parse(JSON.stringify(v)));

/** Mock que aceita qualquer caminho: prisma.user.create(...) vira a chamada "prisma.user.create". */
function mock(root) {
  const make = (p) =>
    new Proxy(function () {}, {
      get: (_t, prop) => (typeof prop === 'string' && prop !== 'then' ? make(`${p}.${prop}`) : undefined),
      apply: (_t, _this, args) => behave(p, args),
    });
  return make(root);
}

// ------------------------------------------------------------------ stub do argon2
// O hash real é lento e não é o que está sendo testado; o stub é previsível:
// hash("x") = "hashed:x" e verify(h, x) compara com esse formato.
const argonStub = {
  hash: async (plain) => {
    record('argon.hash', [plain]);
    return `hashed:${plain}`;
  },
  verify: async (hash, plain) => {
    record('argon.verify', [hash, plain]);
    return hash === `hashed:${plain}`;
  },
};
const originalLoad = Module._load;
Module._load = function (request, ...rest) {
  if (request === 'argon2') return argonStub;
  return originalLoad.call(this, request, ...rest);
};

// ------------------------------------------------------------------ execução
function loadClass(target) {
  const [file, className] = target.split(':');
  const mod = require(path.join(DIST, file));
  if (!mod[className]) throw new Error(`Classe ${className} não encontrada em ${file}`);
  return mod[className];
}

function serializeError(err) {
  if (!(err instanceof Error)) return { name: typeof err, message: JSON.stringify(err) };
  return {
    name: err.constructor?.name ?? err.name,
    message: err.message,
    status: typeof err.getStatus === 'function' ? err.getStatus() : null,
  };
}

async function handle(req) {
  behaviours = req.mocks || {};
  calls = [];
  const Klass = loadClass(req.target);
  const deps = (req.deps || []).map(mock);
  try {
    const instance = new Klass(...deps);
    const value = await instance[req.method](...(req.args || []));
    return { ok: true, result: value === undefined ? null : clone(value), calls };
  } catch (err) {
    return { ok: false, error: serializeError(err), calls };
  }
}

const rl = readline.createInterface({ input: process.stdin });
rl.on('line', async (line) => {
  let response;
  try {
    response = await handle(JSON.parse(line));
  } catch (err) {
    response = { ok: false, error: { name: 'BridgeError', message: String(err?.stack || err) }, calls: [] };
  }
  process.stdout.write(JSON.stringify(response) + '\n');
});
rl.on('close', () => process.exit(0));
process.stdout.write(JSON.stringify({ ready: true, dist: DIST }) + '\n');
