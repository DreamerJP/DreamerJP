# Desenha os textos do perfil em SVG e escreve o README. Uso: python fonte/textos.py
import re, urllib.request
from html import escape
from pathlib import Path
import uharfbuzz as hb

RAIZ = Path(__file__).resolve().parent.parent
TEXTOS, LETRAS = RAIZ / 'textos', RAIZ / '.cache/letras'
FAMILIAS = {'reta': 'Fraunces:opsz,wght@96,400', 'ital': 'Fraunces:ital,opsz,wght@1,96,400', 'inter': 'Inter:wght@400'}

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
F={n:fonte(n) for n in FAMILIAS}
def traco(txt,qual,corpo,x,y,aperto=0):
    f,u=F[qual]; b=hb.Buffer(); b.add_str(txt); b.guess_segment_properties(); hb.shape(f,b,{'kern':True}); k=corpo/u; d=[]
    fn=hb.DrawFuncs(); P=lambda a,c:f'{x+a*k:.1f} {y-c*k:.1f}'
    ox=0
    for i,p in zip(b.glyph_infos,b.glyph_positions):
        o=ox+p.x_offset
        fn.set_move_to_func(lambda a,c,_:d.append('M'+P(a+o,c))); fn.set_line_to_func(lambda a,c,_:d.append('L'+P(a+o,c)))
        fn.set_quadratic_to_func(lambda a,c,e,g,_:d.append('Q'+P(a+o,c)+' '+P(e+o,g))); fn.set_cubic_to_func(lambda a,c,e,g,h,j,_:d.append('C'+P(a+o,c)+' '+P(e+o,g)+' '+P(h+o,j)))
        fn.set_close_path_func(lambda _:d.append('Z')); f.draw_glyph(i.codepoint,fn); ox+=p.x_advance+aperto*u
    return ''.join(d),ox*k
CORES={'escuro':('#f3efe8','#9198a1','#ff5a3c','#3cc8ff'),'claro':('#1b1d22','#59636e','#ff5a3c','#1f9be0')}
def nome(arq,ini,fim,frase,w,h,tema,ciclo,atraso,corpo,texto,esq,vao=.2):
    cor,fraca,c1,c2=CORES[tema]; base=h*.50
    a,la=traco(ini,'reta',corpo,esq,base,-.015); b,lb=traco(fim,'ital',corpo,esq+la+corpo*vao,base,-.015)
    linhas=frase if isinstance(frase,list) else [frase]; fr=''.join(traco(t,'inter',texto,esq+1,base+texto*1.75+i*texto*1.4)[0] for i,t in enumerate(linhas))
    # A falha ocupa .45 s de cada ciclo: fatias do nome saltam de lado, com sobra de cor.
    q=lambda *v:''.join(f'{100*(1-.45/ciclo)+t*45/ciclo:.3f}%{{{e}}}' for t,e in v)
    m=lambda x:f'transform:translate({x}px)'
    faixa=[(0,.36),(.36,.58),(.58,1)]; topo=base-corpo*.8; alt=corpo*1.08
    s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><title>{escape(ini+(" " if vao else "")+fim)}</title><style>'
    s+=f'.f,.g{{animation:{ciclo}s step-end {atraso}s infinite}}.g{{opacity:0}}'
    s+='@keyframes a{0%{'+m(0)+'}'+q((0,m(3)),(.2,m(-5)),(.4,m(0)),(.6,m(2)),(.8,m(0)))+'}'
    s+='@keyframes b{0%{'+m(0)+'}'+q((0,m(-9)),(.2,m(6)),(.4,m(-3)),(.6,m(0)),(.8,m(0)))+'}'
    s+='@keyframes c{0%{'+m(0)+'}'+q((0,m(2)),(.2,m(0)),(.4,m(7)),(.6,m(-2)),(.8,m(0)))+'}'
    s+='@keyframes v{0%{opacity:0}'+q((0,'opacity:.75;'+m(-5)),(.2,'opacity:.6;'+m(4)),(.4,'opacity:.75;'+m(-3)),(.6,'opacity:.4;'+m(-2)),(.8,'opacity:0'))+'}'
    s+='@keyframes z{0%{opacity:0}'+q((0,'opacity:.75;'+m(5)),(.2,'opacity:.6;'+m(-4)),(.4,'opacity:.75;'+m(3)),(.6,'opacity:.4;'+m(2)),(.8,'opacity:0'))+'}'
    s+='.a{animation-name:a}.b{animation-name:b}.c{animation-name:c}.v{animation-name:v}.z{animation-name:z}@media(prefers-reduced-motion:reduce){.f,.g{animation:none}}</style><defs>'
    s+=f'<path id="n" d="{a}{b}"/>'+''.join(f'<clipPath id="k{i}"><path d="M-20 {topo+alt*p:.1f}H{w+20}V{topo+alt*r:.1f}H-20Z"/></clipPath>' for i,(p,r) in enumerate(faixa))+'</defs>'
    s+=f'<use class="g v" href="#n" fill="{c1}"/><use class="g z" href="#n" fill="{c2}"/><g fill="{cor}">'+''.join(f'<g class="f {k}"><use href="#n" clip-path="url(#k{i})"/></g>' for i,k in enumerate('abc'))+f'</g><path fill="{fraca}" d="{fr}"/></svg>'
    open(arq,'w',encoding='utf-8').write(s); return esq+la+corpo*vao+lb
def solto(arq,txt,w,h,tema,corpo,base,dir_=0,qual='inter',cor=1,esq=None,risco=True):
    _,l=traco(txt,qual,corpo,0,0); x=w-dir_-l if esq is None else esq; d,_=traco(txt,qual,corpo,x,base); c=CORES[tema][cor]
    r=f'<path d="M{x:.1f} {base+4}h{l:.1f}" stroke="{c}" stroke-opacity=".55"/>' if risco else ''
    open(arq,'w',encoding='utf-8').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><title>{txt}</title><path fill="{c}" d="{d}"/>{r}</svg>')

def quebra(t,qual,corpo,lim):
    r=['']
    for p in t.split(' '):
        if traco((r[-1]+' '+p).strip(),qual,corpo,0,0)[1]<=lim: r[-1]=(r[-1]+' '+p).strip()
        else: r.append(p)
    return r
def bloco(arq,txt,w,tema,qual,corpo,alto,topo,pe,cor):
    ls=quebra(txt,qual,corpo,w-4); h=round(topo+alto*(len(ls)-1)+pe); d=''
    for i,l in enumerate(ls): d+=traco(l,qual,corpo,(w-traco(l,qual,corpo,0,0)[1])/2,topo+i*alto)[0]
    open(arq,'w',encoding='utf-8').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><title>{escape(txt)}</title><path fill="{CORES[tema][cor]}" d="{d}"/></svg>')
FRASE='Programas que faço para o trabalho, para casa e para os amigos.'
TEC='Python, Flask, Django, JavaScript, Kotlin, C#, .NET, PostgreSQL, MySQL e Firebase'
G='https://github.com/DreamerJP/'; S='https://dreamerjp.github.io/'
# grupo, planeta, lado, altura do rótulo, [arquivo, nome, final em itálico, junto, frase, ciclo, atraso, link, abrir]
GRUPOS=[('sistemas','Sistemas','lua','right',94,[
 ('helphub','Help','Hub',1,'Gestão para provedores de internet e assistências técnicas. Privado',29,9,'',''),
 ('nova-partida','Nova','Partida',0,'Loja online de jogos de tabuleiro. Código privado',41,17,'https://novapartida.com.br/','')]),
('provedores','Ferramentas para provedores','marte','left',62,[
 ('suporteapp-web','SuporteApp','Web',0,'Textos prontos e atalhos para o suporte técnico',19,6,G+'SuporteApp-Web',S+'SuporteApp-Web/'),
 ('suporteapp-extensao','SuporteApp','Extensão',0,'Automações no OPA! Suite e no IXC, dentro do Chrome. Privado',31,14,'',''),
 ('olt-manager-web','OLT Manager','Web',0,'Comandos de OLTs Huawei, ZTE e Fiberhome',23,10,G+'olt-command-manager-web',S+'olt-command-manager-web/'),
 ('downdetector-monitor','Downdetector','Monitor',0,'Aviso quando as reclamações de um serviço disparam',37,21,G+'DownDetectorAlert-Chrome','')]),
('aplicativos','Aplicativos','jupiter','right',78,[
 ('dreamertv','Dreamer','TV',1,'Canais, filmes e séries em TVs e no navegador. Privado',27,12,'',''),
 ('setuphub','Setup','Hub',1,'Ventoinhas, luzes, processador, placa de vídeo e telas do PC',33,5,G+'SetupHub',''),
 ('downloader','Down','loader',1,'Downloads com até 512 conexões por arquivo e vídeos HLS',21,16,G+'Downloader','')]),
('pessoais','Pessoais','saturno','left',84,[
 ('ginasio-de-mesa','Ginásio','de Mesa',0,'Ranking das partidas de jogos de mesa do grupo',25,8,G+'GinasioDeMesa',S+'GinasioDeMesa/'),
 ('site-dreamer','Site','Dreamer',0,'Coleção de animes, filmes, jogos, músicas e fotos',35,19,G+'dreamerjp.github.io',S)])]
TEMAS=(('escuro','dark'),('claro','light'))
def imagem(n,t,alt): return f'<picture><source media="(max-width: 1279px)" srcset="textos/{n}-cel-{t}.svg"><img src="textos/{n}-pc-{t}.svg" align="top" alt="{escape(alt)}"></picture>'
# O GitHub ignora a largura da tela nas imagens com tema quando a conta fixa o claro ou o escuro.
# O final do link escolhe o tema sem esse defeito.
def peca(n,alt,link=''): return ''.join(f'<a href="{link}#gh-{m}-mode-only">{imagem(n,t,alt)}</a>' for t,m in TEMAS)
def topo(t,m): return f'''<a href="{S}#gh-{m}-mode-only"><picture><source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="topo/celular-{t}.webp"><source media="(prefers-reduced-motion: reduce)" srcset="topo/computador-{t}.webp"><source media="(max-width: 600px)" type="image/avif" srcset="topo/celular-{t}.avif"><source type="image/avif" srcset="topo/computador-{t}.avif"><img src="topo/computador-{t}.webp" width="100%" alt="DREAMer: o sol nasce na borda da Terra, com o Brasil à noite"></picture></a>'''
def pagina():
    ps=['<p align="center">'+''.join(topo(*x) for x in TEMAS)+'</p>',f'<p align="center">{peca("frase",FRASE)}</p>']
    for g,rot,pl,lado,_,itens in GRUPOS:
        h=f'<p><a href="{S}"><picture><source media="(prefers-color-scheme: light)" srcset="planetas/{pl}-claro.avif"><img src="planetas/{pl}-escuro.avif" width="369" align="{lado}" alt=""></picture></a>'+peca('grupo-'+g,rot)
        for a,i,f,j,fr,_,_,l,ab in itens: h+=peca(a,i+('' if j else ' ')+f+': '+fr,l)+(peca('abrir','abrir',ab) if ab else '')
        ps.append(h+'</p>\n<br clear="all">')
    ps.append(f'<p align="center">{peca("tecnologias",TEC)}</p>')
    # Quebra de linha só dentro das marcas: entre as imagens ela viraria espaço e abriria fresta.
    return '<!-- Gerado por fonte/textos.py -->\n\n'+'\n\n'.join(ps).replace('<a href','<a\n  href').replace('<source media','<source\n    media')+'\n'
if __name__=='__main__':
    TEXTOS.mkdir(exist_ok=True)
    todos=[p for g in GRUPOS for p in g[5]]
    larg=lambda i,f,j,k:traco(i,'reta',k,0,0,-.015)[1]+(0 if j else k*.2)+traco(f,'ital',k,0,0,-.015)[1]+3
    CEL=min((226 if p[8] else 274)/larg(p[1],p[2],p[3],1000)*1000 for p in todos)
    for t in CORES:
        bloco(f'{TEXTOS}/frase-pc-{t}.svg',FRASE,846,t,'reta',25,34,34,46,0); bloco(f'{TEXTOS}/frase-cel-{t}.svg',FRASE,276,t,'reta',21,28,26,34,0)
        bloco(f'{TEXTOS}/tecnologias-pc-{t}.svg',TEC,846,t,'inter',13,20,30,16,1); bloco(f'{TEXTOS}/tecnologias-cel-{t}.svg',TEC,276,t,'inter',13,20,26,14,1)
        solto(f'{TEXTOS}/abrir-pc-{t}.svg','abrir',57,102,t,14,51,2); solto(f'{TEXTOS}/abrir-cel-{t}.svg','abrir',48,96,t,14,40,1)
        for g,rot,pl,lado,alt,ps in GRUPOS:
            e=28 if lado=='left' else 0
            solto(f'{TEXTOS}/grupo-{g}-pc-{t}.svg',rot,457,alt,t,14,alt-18,esq=e+1,risco=False); solto(f'{TEXTOS}/grupo-{g}-cel-{t}.svg',rot,276,44,t,14,28,esq=0,risco=False)
            for a,i,f,j,fr,c,at,l,ab in ps:
                w=400 if ab else 457; q=quebra(fr,'inter',13.5,w-e-4); q2=quebra(fr,'inter',14,226 if ab else 272); v=0 if j else .2
                x=nome(f'{TEXTOS}/{a}-pc-{t}.svg',i,f,q,w,102,t,c,at,37,13.5,e,v); y=nome(f'{TEXTOS}/{a}-cel-{t}.svg',i,f,q2,228 if ab else 276,96+20*max(0,len(q2)-2),t,c,at,CEL,14,0,v)
                assert x<w-2 and y<(228 if ab else 276),(a,x,y)
    (RAIZ/'README.md').write_text(pagina(),encoding='utf-8',newline='\n')
