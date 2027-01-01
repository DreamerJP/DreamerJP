# Desenha os textos do perfil em SVG e escreve o README. Uso: python fonte/textos.py
import base64, io, math, re, shutil, urllib.request
from html import escape
from pathlib import Path
import uharfbuzz as hb
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
TEXTOS, LETRAS = RAIZ / 'textos', RAIZ / '.cache/letras'
FAMILIAS = {'reta': 'Fraunces:opsz,wght@66,400', 'ital': 'Fraunces:ital,opsz,wght@1,66,400', 'inter': 'Inter:wght@400'}

def arquivo_da_letra(nome):
    destino = LETRAS / f'{nome}.ttf'
    if not destino.exists():
        LETRAS.mkdir(parents=True, exist_ok=True)
        try:
            # Sem identificação de navegador moderno, o Google Fonts entrega TTF em vez de WOFF2.
            css = urllib.request.urlopen(urllib.request.Request(f'https://fonts.googleapis.com/css2?family={FAMILIAS[nome]}', headers={'User-Agent': 'Wget'})).read().decode()
            destino.write_bytes(urllib.request.urlopen(re.search(r'url\((.*?)\)', css)[1]).read())
        except OSError as erro:
            raise SystemExit(f'Fonte {FAMILIAS[nome]} não baixada do Google Fonts: {erro}')
    return str(destino)

def fonte(n):
    f=hb.Font(hb.Face(hb.Blob.from_file_path(arquivo_da_letra(n)))); return f,f.face.upem
F = {n: fonte(n) for n in FAMILIAS}

def traco(txt, qual, corpo, x=0, y=0, aperto=0):
    f, u = F[qual]
    b = hb.Buffer(); b.add_str(txt); b.guess_segment_properties(); hb.shape(f, b, {'kern': True})
    k, d, fn, ox = corpo / u, [], hb.DrawFuncs(), 0
    P = lambda a, c: f'{x + (a + ox) * k:.1f} {y - c * k:.1f}'
    fn.set_move_to_func(lambda a, c, _: d.append('M' + P(a, c)))
    fn.set_line_to_func(lambda a, c, _: d.append('L' + P(a, c)))
    fn.set_quadratic_to_func(lambda a, c, e, g, _: d.append(f'Q{P(a, c)} {P(e, g)}'))
    fn.set_cubic_to_func(lambda a, c, e, g, h, j, _: d.append(f'C{P(a, c)} {P(e, g)} {P(h, j)}'))
    fn.set_close_path_func(lambda _: d.append('Z'))
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        f.draw_glyph(info.codepoint, fn)
        ox += pos.x_advance + aperto * u
    return ''.join(d), ox * k

largura = lambda txt, qual, corpo, aperto=0: traco(txt, qual, corpo, 0, 0, aperto)[1]

def quebra(txt, qual, corpo, limite):
    linhas = ['']
    for p in txt.split(' '):
        junta = f'{linhas[-1]} {p}'.strip()
        if largura(junta, qual, corpo) <= limite: linhas[-1] = junta
        else: linhas.append(p)
    return linhas

G, S = 'https://github.com/DreamerJP/', 'https://dreamerjp.github.io/'
FRASE = 'Programas que faço para o trabalho, para casa e para os amigos.'
TEC = 'Python, Flask, Django, JavaScript, Kotlin, C#, .NET, PostgreSQL, MySQL e Firebase'
# Projeto: arquivo, nome, final em itálico (com espaço antes quando separado), descrição, site, código, aviso.
GRUPOS = [
    ('sistemas', 'Sistemas', 'lua', [
        ('helphub', 'Help', 'Hub', 'Gestão para provedores e assistências técnicas', '', '', 'projeto privado'),
        ('nova-partida', 'Nova', ' Partida', 'Loja online de jogos de tabuleiro', 'https://novapartida.com.br/', '', 'código privado')]),
    ('provedores', 'Ferramentas para provedores', 'marte', [
        ('suporteapp-web', 'SuporteApp', ' Web', 'Textos prontos e atalhos para o suporte técnico', S + 'SuporteApp-Web/', G + 'SuporteApp-Web', ''),
        ('suporteapp-extensao', 'SuporteApp', ' Extensão', 'Automações no OPA! Suite e no IXC, no Chrome', '', '', 'projeto privado'),
        ('olt-manager-web', 'OLT Manager', ' Web', 'Comandos de OLTs Huawei, ZTE e Fiberhome', S + 'olt-command-manager-web/', G + 'olt-command-manager-web', ''),
        ('downdetector-monitor', 'Downdetector', ' Monitor', 'Aviso quando as reclamações de um serviço disparam', '', G + 'DownDetectorAlert-Chrome', '')]),
    ('aplicativos', 'Aplicativos', 'jupiter', [
        ('dreamertv', 'Dreamer', 'TV', 'Canais, filmes e séries em TVs e no navegador', '', '', 'projeto privado'),
        ('setuphub', 'Setup', 'Hub', 'Ventoinhas, luzes, processador, vídeo e telas do PC', '', G + 'SetupHub', ''),
        ('downloader', 'Down', 'loader', 'Até 512 conexões por arquivo e vídeos HLS', '', G + 'Downloader', '')]),
    ('pessoais', 'Pessoais', 'saturno', [
        ('ginasio-de-mesa', 'Ginásio', ' de Mesa', 'Ranking das partidas de jogos de mesa do grupo', S + 'GinasioDeMesa/', G + 'GinasioDeMesa', ''),
        ('site-dreamer', 'Site', ' Dreamer', 'Coleção de animes, filmes, jogos, músicas e fotos', S, G + 'dreamerjp.github.io', '')])]
# Centro em pixels da imagem do planeta na página, raio da órbita, brilho da superfície nos botões e cor do grupo em cada tema.
PLANETAS = {
    'lua': dict(lado='right', centro=(260, 170), orbita=330, brilho=.62, escuro='#b4bac5', claro='#565d69', inicio=34),
    'marte': dict(lado='left', centro=(140, 279), orbita=340, brilho=.66, escuro='#ee8f72', claro='#b0452c', inicio=14),
    'jupiter': dict(lado='right', centro=(206, 220), orbita=308, brilho=.70, escuro='#e0a672', claro='#96541f', inicio=14),
    'saturno': dict(lado='left', centro=(146, 164), orbita=330, brilho=.58, escuro='#dcc283', claro='#80631c', inicio=14)}
CORES = {'escuro': dict(texto='#f3efe8', fraco='#9aa2ad', fundo='#0d1117'), 'claro': dict(texto='#1b1d22', fraco='#57606a', fundo='#ffffff')}
TEMAS = (('escuro', 'dark'), ('claro', 'light'))
MEDIDAS = {
    'pc': dict(largura=457, rotulo=46, linha=126, nome=(38, 35), desc=(62, 13.5, 19), botao=(75, 31, 13.5), titulo=(24, 20)),
    'cel': dict(largura=276, rotulo=44, linha=134, nome=(32, 28.4), desc=(53, 13.5, 18), botao=(83, 31, 13.5), titulo=(26, 20))}
PLANETA = 369

def pele(planeta, w, h):
    im = Image.open(RAIZ / f'fonte/peles/{planeta}.webp').convert('RGB')
    im = im.resize((round(w * 2), round(w * 2 * im.height / im.width)), Image.LANCZOS).crop((0, 0, round(w * 2), round(h * 2)))
    b = PLANETAS[planeta]['brilho']
    saida = io.BytesIO(); im.point(lambda v: round(v * b)).save(saida, 'WEBP', quality=82, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(saida.getvalue()).decode()

def contorno(x, y, w, h, lado):
    c, r = 11, 5
    if lado == 'left': return f'M{x + r} {y}H{x + w - c}Q{x + w + c * .7:.1f} {y + h / 2} {x + w - c} {y + h}H{x + r}Q{x} {y + h} {x} {y + h - r}V{y + r}Q{x} {y} {x + r} {y}Z'
    return f'M{x + w - r} {y}H{x + c}Q{x - c * .7:.1f} {y + h / 2} {x + c} {y + h}H{x + w - r}Q{x + w} {y + h} {x + w} {y + h - r}V{y + r}Q{x + w} {y} {x + w - r} {y}Z'

def botao(txt, x, y, w, h, corpo, planeta, tema, cheio, lado):
    cor = PLANETAS[planeta][tema]
    d = contorno(x, y, w, h, lado)
    tx = x + (w - largura(txt, 'inter', corpo)) / 2 + (-2 if lado == 'left' else 2)
    letra = traco(txt, 'inter', corpo, tx, y + h / 2 + corpo * .35)[0]
    if not cheio: return f'<path d="{d}" fill="none" stroke="{cor}" stroke-opacity=".6"/><path fill="{cor}" d="{letra}"/>'
    return f'<clipPath id="p"><path d="{d}"/></clipPath><image href="{pele(planeta, w, h)}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" clip-path="url(#p)"/><path d="{d}" fill="none" stroke="{cor}" stroke-opacity=".75"/><path fill="#fff" d="{letra}"/>'

def nome(ini, fim, corpo, x, y, ciclo, atraso, tema):
    junto = not fim.startswith(' ')
    a, la = traco(ini, 'reta', corpo, x, y, -.015)
    b, _ = traco(fim.strip(), 'ital', corpo, x + la + (0 if junto else corpo * .2), y, -.015)
    # A falha ocupa .45 s de cada ciclo: fatias do nome saltam de lado, com sobra de cor.
    def quadros(*passos, fim_='transform:none'):
        return '{0%{' + fim_ + '}' + ''.join(f'{100 * (1 - .45 / ciclo) + t * 45 / ciclo:.3f}%{{{e}}}' for t, e in passos) + '}'
    salto = lambda *v: quadros(*[(i / 5, f'transform:translate({p}px)') for i, p in enumerate(v)])
    cor = lambda s: quadros(*[(i / 5, f'opacity:{o};transform:translate({p * s}px)') for i, (o, p) in enumerate([(.75, -5), (.6, 4), (.75, -3), (.4, -2), (0, 0)])], fim_='opacity:0')
    estilo = f'.f{{animation:{ciclo}s step-end {atraso}s infinite}}.g{{opacity:0}}@keyframes a{salto(3, -5, 0, 2, 0)}@keyframes b{salto(-9, 6, -3, 0, 0)}@keyframes c{salto(2, 0, 7, -2, 0)}@keyframes v{cor(1)}@keyframes z{cor(-1)}'
    estilo += ''.join(f'.{k}{{animation-name:{k}}}' for k in 'abcvz') + '@media(prefers-reduced-motion:reduce){.f{animation:none}}'
    topo, alt = y - corpo * .8, corpo * 1.08
    fatias = ''.join(f'<clipPath id="k{k}"><path d="M-20 {topo + alt * p:.1f}H999V{topo + alt * r:.1f}H-20Z"/></clipPath>' for k, p, r in (('a', 0, .36), ('b', .36, .58), ('c', .58, 1)))
    return f'<style>{estilo}</style><defs><path id="n" d="{a}{b}"/>{fatias}</defs><use class="f g v" href="#n" fill="#ff5a3c"/><use class="f g z" href="#n" fill="#2fb4f0"/><g fill="{CORES[tema]["texto"]}">' + ''.join(f'<g class="f {k}"><use href="#n" clip-path="url(#k{k})"/></g>' for k in 'abc') + '</g>'

def largura_do_nome(ini, fim, corpo): return largura(ini, 'reta', corpo, -.015) + (corpo * .2 if fim.startswith(' ') else 0) + largura(fim.strip(), 'ital', corpo, -.015)

def grava(arquivo, x, y, w, h, corpo, titulo=''):
    (TEXTOS / f'{arquivo}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}"><title>{escape(titulo)}</title>{corpo}</svg>', encoding='utf-8')

def grupo(chave, rotulo, planeta, projetos, tela, tema, ciclos):
    """Desenha a coluna inteira e corta em peças. Devolve as peças: arquivo, texto alternativo e link."""
    m, p, cor = MEDIDAS[tela], PLANETAS[planeta], CORES[tema]
    L, orbita, direita = m['largura'], tela == 'pc', p['lado'] == 'right'
    inicio = p['inicio'] if orbita else 0
    cx, cy, R = (p['centro'][0] + L + 20 if direita else p['centro'][0] - PLANETA - 20), p['centro'][1], p['orbita']
    sinal = -1 if direita else 1
    arco = lambda y: cx + sinal * math.sqrt(max(0, R * R - (y - cy) ** 2))
    total = inicio + m['rotulo'] + m['linha'] * len(projetos)
    fundo = ''
    if orbita:
        ys = [y for y in (total * i / 120 for i in range(121)) if 2 < arco(y) < L - 2]
        fundo = f'<linearGradient id="o" gradientUnits="userSpaceOnUse" x1="0" y1="{ys[0]:.1f}" x2="0" y2="{ys[-1]:.1f}"><stop offset="0" stop-color="{p[tema]}" stop-opacity="0"/><stop offset=".16" stop-color="{p[tema]}" stop-opacity=".55"/><stop offset=".84" stop-color="{p[tema]}" stop-opacity=".55"/><stop offset="1" stop-color="{p[tema]}" stop-opacity="0"/></linearGradient><path fill="none" stroke="url(#o)" d="M' + 'L'.join(f'{arco(y):.1f} {y:.1f}' for y in ys) + '"/>'
    def borda(y0, y1):
        """Posição livre ao lado da órbita na faixa de altura dada."""
        if not orbita: return 0
        v = [arco(y0 + (y1 - y0) * i / 8) for i in range(9)]
        return min(v) - 20 if direita else max(v) + 20
    def encosta(w, b): return b - w if direita and orbita else b
    pecas = []
    def corta(nome_, x, y, w, h, corpo, alt, link): grava(f'{nome_}-{tela}-{tema}', x, y, w, h, fundo + corpo, alt); pecas.append((nome_, alt, link, x + w == L))
    y0 = inicio + m['rotulo']
    b = borda(inicio, y0)
    corta(f'grupo-{chave}', 0, 0, L, y0, f'<path fill="{p[tema]}" d="{traco(rotulo, "ital", m["titulo"][1], encosta(largura(rotulo, "ital", m["titulo"][1]), b), inicio + m["titulo"][0])[0]}"/>', rotulo, '')
    for n, (arq, ini, fim, desc, site, codigo, aviso) in enumerate(projetos):
        y, destino = y0 + n * m['linha'], site or codigo
        b = borda(y + 6, y + m['linha'] - 12)
        ny, nc = m['nome']; dy, dc, da = m['desc']; by, bh, bc = m['botao']
        livre = b if direita and orbita else L - b
        nw = largura_do_nome(ini, fim, nc)
        linhas = quebra(desc, 'inter', dc, livre - 2)
        if nw >= livre: raise SystemExit(f'{arq} ({tela}): nome com {nw:.0f} px, limite de {livre:.0f} px.')
        if len(linhas) > (1 if orbita else 2): raise SystemExit(f'{arq} ({tela}): descrição acima do limite de {1 if orbita else 2} linha(s).')
        corpo = nome(ini, fim, nc, encosta(nw, b), y + ny, *ciclos[arq], tema)
        corpo += f'<path fill="{cor["fraco"]}" d="' + ''.join(traco(t, 'inter', dc, encosta(largura(t, 'inter', dc), b) + (0 if direita and orbita else 1), y + dy + i * da)[0] for i, t in enumerate(linhas)) + '"/>'
        if orbita:
            sy, sx = y + ny - nc * .3, arco(y + ny - nc * .3)
            corpo += f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="9" fill="{cor["fundo"]}"/><radialGradient id="s" cx="{.25 if direita else .75}" cy=".35" r=".9"><stop offset="0" stop-color="{p[tema]}"/><stop offset="1" stop-color="{p[tema]}" stop-opacity=".12"/></radialGradient><circle cx="{sx:.1f}" cy="{sy:.1f}" r="5.5" fill="url(#s)"/>'
        corta(arq, 0, y, L, by - 3, corpo, f'{ini}{fim}: {desc}', destino)
        itens = [(t, u, k) for t, u, k in (('Abrir site', site, 'site'), ('Ver código', codigo, 'codigo')) if u]
        larg = [round(largura(t, 'inter', bc)) + 38 for t, _, _ in itens]
        folga, aw = 10, largura(aviso, 'inter', bc) if aviso else 0
        soma = sum(larg) + folga * max(0, len(itens) - 1) + (aw + folga + 2 if itens and aviso else aw)
        x = round(encosta(soma, b))
        ytopo, yalt = y + by - 3, m['linha'] - by + 3
        corte = 0
        if direita and itens: corte = x - 4 if orbita else 1; corta(f'{arq}-margem', 0, ytopo, corte, yalt, '', '', '')
        for i, ((t, u, k), w) in enumerate(zip(itens, larg)):
            ate = x + w + 5
            corta(f'{arq}-{k}', corte, ytopo, ate - corte, yalt, botao(t, x, y + by, w, bh, bc, planeta, tema, i == 0, p['lado'] if orbita else 'left'), f'{t}: {ini}{fim}', u)
            corte, x = ate, x + w + folga
        if aviso:
            tx = x + 2 if itens else encosta(aw, b) + (0 if direita and orbita else 1)
            corta(f'{arq}-aviso', corte, ytopo, L - corte, yalt, f'<path fill="{cor["fraco"]}" fill-opacity=".8" d="{traco(aviso, "inter", bc, tx, y + by + bh / 2 + bc * .35)[0]}"/>', aviso, '')
        else: corta(f'{arq}-resto', corte, ytopo, L - corte, yalt, '', '', '')
    return pecas

def bloco(arquivo, txt, w, tema, qual, corpo, alto, topo, pe, cor):
    linhas = quebra(txt, qual, corpo, w - 4)
    d = ''.join(traco(t, qual, corpo, (w - largura(t, qual, corpo)) / 2, topo + i * alto)[0] for i, t in enumerate(linhas))
    grava(arquivo, 0, 0, w, round(topo + alto * (len(linhas) - 1) + pe), f'<path fill="{CORES[tema][cor]}" d="{d}"/>', txt)

# O GitHub ignora a largura da tela nas imagens com tema quando a conta fixa o claro ou o escuro.
# O final do link escolhe o tema sem esse defeito.
def peca(n, alt, link=''):
    return ''.join(f'<a href="{link}#gh-{modo}-mode-only"><picture><source media="(max-width: 1279px)" srcset="textos/{n}-cel-{t}.svg"><img src="textos/{n}-pc-{t}.svg" align="top" alt="{escape(alt)}"></picture></a>' for t, modo in TEMAS)
def topo(t, modo):
    fontes = ''.join(f'<source media="{q}"{" type=" + chr(34) + "image/avif" + chr(34) if e == "avif" else ""} srcset="topo/{n}-{t}.{e}">' for q, n, e in (('(prefers-reduced-motion: reduce) and (max-width: 600px)', 'celular', 'webp'), ('(prefers-reduced-motion: reduce)', 'computador', 'webp'), ('(max-width: 600px)', 'celular', 'avif'), ('(min-width: 1px)', 'computador', 'avif')))
    return f'<a href="{S}#gh-{modo}-mode-only"><picture>{fontes}<img src="topo/computador-{t}.webp" width="100%" alt="DREAMer: o sol nasce na borda da Terra, com o Brasil à noite"></picture></a>'

if __name__ == '__main__':
    shutil.rmtree(TEXTOS, ignore_errors=True); TEXTOS.mkdir()
    ciclos = {arq: (19 + (n * 8) % 23, 6 + (n * 5) % 17) for n, arq in enumerate(q[0] for g in GRUPOS for q in g[3])}
    partes = ['<p align="center">' + ''.join(topo(*t) for t in TEMAS) + '</p>', f'<p align="center">{peca("frase", FRASE)}</p>']
    for t, _ in TEMAS:
        bloco(f'frase-pc-{t}', FRASE, 846, t, 'reta', 25, 34, 34, 52, 'texto'); bloco(f'frase-cel-{t}', FRASE, 276, t, 'reta', 21, 28, 26, 34, 'texto')
        bloco(f'tecnologias-pc-{t}', TEC, 846, t, 'inter', 13, 20, 30, 16, 'fraco'); bloco(f'tecnologias-cel-{t}', TEC, 276, t, 'inter', 13, 20, 26, 14, 'fraco')
    for chave, rotulo, planeta, projetos in GRUPOS:
        listas = [grupo(chave, rotulo, planeta, projetos, tela, t, ciclos) for t, _ in TEMAS for tela in MEDIDAS]
        assert len({tuple(q[0] for q in lista) for lista in listas}) == 1, 'Peças diferentes entre as telas'
        partes.append(f'<p><a href="#perfil"><img src="planetas/{planeta}.avif" width="{PLANETA}" align="{PLANETAS[planeta]["lado"]}" alt=""></a>' + ''.join(peca(*q[:3]) + ('<br>' if q[3] else '') for q in listas[0]) + '</p>\n<br clear="all">')
    partes.append(f'<p align="center">{peca("tecnologias", TEC)}</p>')
    # Quebra de linha só dentro das marcas: entre as imagens ela viraria espaço e abriria fresta.
    (RAIZ / 'README.md').write_text('<!-- Gerado por fonte/textos.py -->\n\n' + '\n\n'.join(partes).replace('<a href', '<a\n  href').replace('<source media', '<source\n    media') + '\n', encoding='utf-8', newline='\n')
