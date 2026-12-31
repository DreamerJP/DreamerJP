// Grava uma volta de cada planeta a partir da cena do site e chama planetas.py. Uso: node fonte/planetas.mjs [pasta do site]
import { execFileSync, spawn } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { readFile, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { dirname, extname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const RAIZ = dirname(dirname(fileURLToPath(import.meta.url))), CACHE = join(RAIZ, '.cache'), CENA = join(CACHE, 'cena');
const SITE = resolve(process.argv[2] ?? join(RAIZ, '../dreamerjp.github.io')), VERSOES = ['three@0.188.0', 'esbuild@0.28.2'];
const PARADAS = { lua: 2, marte: 3, jupiter: 4, saturno: 5 }, QUADROS = 480, PARTES = 3, LARGURA = 800, ALTURA = 900, DENSIDADE = 1.5;
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.webp': 'image/webp' };
const CHROME = [process.env.CHROME, ...['ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'].map(p => process.env[p] && join(process.env[p], 'Google/Chrome/Application/chrome.exe')), '/usr/bin/google-chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(c => c && existsSync(c));
const para = texto => { console.error(texto); process.exit(1); };
if (!CHROME) para('Chrome não encontrado. Caminho informado pela variável CHROME.');
if (!existsSync(join(SITE, 'Assets/Home/Fonte'))) para(`Fonte da cena não encontrada em ${SITE}.`);

// Só o planeta da parada, centrado, sem céu e sem o que muda com o tempo além do giro: assim a volta fecha sem emenda.
const TROCAS = {
  'ceu.js': [['cena.add(ceu, sol, riscos, montaEstrelas(new Float32Array(catalogo)));', 'montaEstrelas(new Float32Array(catalogo));']],
  'planetas.js': [['    montaGelo(grupo, sol);\n', ''], ['emPe: [18, -52, 385]', 'emPe: [0, -52, 385]'], ['emPe: [22, -46, 222]', 'emPe: [0, 0, 226]'], ['p.grupo.visible = p.pronto &&', 'p.grupo.visible = p.pronto && Math.abs(p.i + PRIMEIRA - s) < .5 &&']],
  'sombreadores.js': [['tempo*fx*.10', '0.'], ['tempo*.012', '0.']],
  'imagem.js': [['dt > .0215', 'dt > 9.']],
  'principal.js': [[' + Math.sin(tempo.value * .17) * .0012', ''], ['Math.sin(tempo.value * .21) * .0022', '0']]
};
function montaCena() {
  mkdirSync(CENA, { recursive: true });
  if (!existsSync(join(CENA, 'node_modules'))) {
    writeFileSync(join(CENA, 'package.json'), '{ "private": true }');
    execFileSync('npm', ['install', ...VERSOES], { cwd: CENA, stdio: 'inherit', shell: true });
  }
  cpSync(join(SITE, 'Assets/Home/Fonte'), join(CENA, 'fonte'), { recursive: true });
  for (const [arquivo, trocas] of Object.entries(TROCAS)) {
    const caminho = join(CENA, 'fonte', arquivo);
    let texto = readFileSync(caminho, 'utf8').replaceAll('\r\n', '\n');
    for (const [antes, depois] of trocas) {
      if (!texto.includes(antes)) para(`Trecho não encontrado em ${arquivo} do site: ${antes.trim()}`);
      texto = texto.replaceAll(antes, depois);
    }
    writeFileSync(caminho, texto);
  }
  execFileSync(process.execPath, [join(CENA, 'node_modules/esbuild/bin/esbuild'), join(CENA, 'fonte/principal.js'), '--bundle', '--minify', '--format=esm', '--target=es2022', `--outfile=${join(CENA, 'cena.js')}`, '--log-level=warning'], { stdio: 'inherit' });
}

async function grava(planeta, parte, endereco) {
  const porta = 9300 + Object.keys(PARADAS).indexOf(planeta) * PARTES + parte, perfil = join(CACHE, `chrome-${porta}`), espera = ms => new Promise(r => setTimeout(r, ms));
  const chrome = spawn(CHROME, ['--headless=new', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars', `--remote-debugging-port=${porta}`, `--user-data-dir=${perfil}`, '--no-first-run', 'about:blank'], { stdio: 'ignore' }), saiu = new Promise(r => chrome.on('exit', r));
  try {
    let alvo;
    for (let i = 0; i < 100 && !alvo; i++) { await espera(200); alvo = await fetch(`http://127.0.0.1:${porta}/json`).then(r => r.json()).then(l => l.find(x => x.type === 'page')).catch(() => null); }
    if (!alvo) throw Error(`Chrome sem resposta na gravação de ${planeta}.`);
    const ws = new WebSocket(alvo.webSocketDebuggerUrl), pedidos = new Map();
    let n = 0;
    await new Promise(ok => { ws.onopen = ok; });
    ws.onmessage = m => { const d = JSON.parse(m.data); pedidos.get(d.id)?.(d); pedidos.delete(d.id); };
    const cdp = (method, params = {}) => new Promise(ok => { pedidos.set(++n, ok); ws.send(JSON.stringify({ id: n, method, params })); });
    const roda = async expression => { const { result, error } = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (error || result.exceptionDetails) throw Error(JSON.stringify(error ?? result.exceptionDetails).slice(0, 500)); return result.result.value; };
    await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride', { width: LARGURA, height: ALTURA, deviceScaleFactor: DENSIDADE, mobile: false });
    await cdp('Page.addScriptToEvaluateOnNewDocument', { source: 'let relogio = 1000, fila = []; performance.now = () => relogio; Math.random = () => .35; window.requestAnimationFrame = f => fila.push(f); window.passo = ms => { relogio += ms; const f = fila; fila = []; f.forEach(g => g(relogio)); };' });
    await cdp('Page.navigate', { url: endereco });
    let pronta = false;
    for (let i = 0; i < 150 && !pronta; i++) { await espera(200); pronta = await roda(`document.body?.classList.contains('pronta')`).catch(() => false); }
    if (!pronta) throw Error(`Cena do site não carregada na gravação de ${planeta}.`);
    await roda(`(() => { const e = document.querySelectorAll('[data-parada]')[${PARADAS[planeta]}]; scrollTo(0, e.offsetTop + (e.offsetHeight - innerHeight) / 2) })()`);
    for (let i = 0; i < 260; i++) { await roda('passo(16)'); await espera(12); }
    // O planeta gira .006 rad por segundo de cena.
    const passo = 2 * Math.PI / .006 * 1000 / QUADROS, inicio = QUADROS * parte / PARTES, fim = QUADROS * (parte + 1) / PARTES;
    await roda(`relogio = 100000 + ${inicio * passo}; 0`);
    for (let i = inicio; i < fim; i++) {
      const url = await roda(`passo(${i === inicio ? 0 : passo}); document.getElementById('cena').toDataURL('image/png')`);
      await writeFile(join(CACHE, 'quadros', planeta, `${String(i).padStart(4, '0')}.png`), Buffer.from(url.slice(22), 'base64'));
    }
  } finally {
    chrome.kill();
    await saiu;
    rmSync(perfil, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 });
  }
}

montaCena();
const servidor = createServer(async (pedido, resposta) => {
  try {
    const caminho = decodeURIComponent(new URL(pedido.url, 'http://x').pathname);
    const corpo = await readFile(caminho.endsWith('/cena.js') ? join(CENA, 'cena.js') : join(SITE, caminho === '/' ? 'index.html' : caminho));
    resposta.writeHead(200, { 'content-type': TIPOS[extname(caminho) || '.html'] ?? 'application/octet-stream' }).end(corpo);
  } catch { resposta.writeHead(404).end(); }
}).listen(0, '127.0.0.1');
await new Promise(ok => servidor.on('listening', ok));
try {
  for (const planeta of Object.keys(PARADAS)) {
    rmSync(join(CACHE, 'quadros', planeta), { recursive: true, force: true });
    mkdirSync(join(CACHE, 'quadros', planeta), { recursive: true });
  }
  const nomes = Object.keys(PARADAS);
  for (let i = 0; i < nomes.length; i += 2) await Promise.all(nomes.slice(i, i + 2).flatMap(p => Array.from({ length: PARTES }, (_, k) => grava(p, k, `http://127.0.0.1:${servidor.address().port}/`))));
  execFileSync('python', [join(RAIZ, 'fonte/planetas.py')], { stdio: 'inherit' });
  console.log('Planetas gerados em planetas/.');
} catch (erro) { para(`Planetas não gerados: ${erro.message}`); }
servidor.close();
process.exit(0);
