# Recorta os planetas gravados por planetas.mjs e gera um AVIF transparente de cada, que serve aos dois temas.
import subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageChops,ImageDraw,ImageFilter
RAIZ=Path(__file__).resolve().parent.parent; Q=RAIZ/'.cache/quadros'; M=RAIZ/'.cache/recortes'; SAIDA=RAIZ/'planetas'; PELES=RAIZ/'fonte/peles'
# caixa: recorte da gravação. t: tamanho final. r: raio do astro. c: faixa de luz em que ele some no fundo.
C={'lua':dict(caixa=(0,283,852,1168),t=(684,710),r=(381,381),c=(26,84),s=12,crf=39),
'marte':dict(caixa=(350,176,1010,1177),t=(684,1037),r=(381,381),c=(30,92),s=15,crf=30),
'jupiter':dict(caixa=(187,234,927,1116),t=(684,815),r=(381,359),c=(58,112),s=60,crf=32),
'saturno':dict(caixa=(270,110,1110,856),t=(684,607),r=None,crf=32)}
def curva(m,lo,hi): return m.point(lambda v:round(255*(lambda t:t*t*(3-2*t))(min(1,max(0,(v-lo)/(hi-lo))))))
def corta(n,a): return Image.open(a).convert('RGB').crop(C[n]['caixa']).resize(C[n]['t'],Image.LANCZOS)
def disco(n,menos,borra):
    c=C[n]; x0,y0,x1,_=c['caixa']; k=c['t'][0]/(x1-x0)*2; x,y=(600-x0)*k,(675-y0)*k; rx,ry=c['r'][0]*k-menos*2,c['r'][1]*k-menos*2
    m=Image.new('L',(c['t'][0]*2,c['t'][1]*2),0); ImageDraw.Draw(m).ellipse((x-rx,y-ry,x+rx,y+ry),fill=255); return m.resize(c['t'],Image.LANCZOS).filter(ImageFilter.GaussianBlur(borra))
def parelha(luz,forma,raio):
    a,b=(ImageChops.multiply(luz,forma).filter(ImageFilter.GaussianBlur(raio)),forma.filter(ImageFilter.GaussianBlur(raio)))
    r=Image.new('L',luz.size); r.putdata([min(255,round(p*255/q)) if q>8 else 0 for p,q in zip(a.tobytes(),b.tobytes())]); return r
def mascaras(n):
    fs=sorted((Q/n).glob('*.png')); c=C[n]; v=[corta(n,fs[i*len(fs)//64]).convert('L') for i in range(64)]; mx=v[0]
    for x in v: mx=ImageChops.lighter(mx,x)
    while len(v)>1: v=[Image.blend(v[i],v[i+1],.5) for i in range(0,len(v),2)]
    # Suaviza a luz só por dentro do astro, para a borda não escurecer.
    if c['r']: w=ImageChops.multiply(disco(n,2.5,.9),curva(parelha(v[0],disco(n,1,1),c['s']),*c['c']))
    else:
        g=Image.new('L',c['t'],255); d=ImageDraw.Draw(g)
        for x in range(90): t=x/90; d.line((x,0,x,c['t'][1]),fill=round(255*t*t*(3-2*t)))
        # Pedaço de anel que a sombra do planeta deixa solto.
        d.rectangle((30,298,112,363),fill=0)
        w=ImageChops.multiply(ImageChops.darker(curva(mx.filter(ImageFilter.GaussianBlur(1.1)),12,56),curva(v[0].filter(ImageFilter.GaussianBlur(3)),10,58)),g)
    w.save(M/f'{n}.png')
def um(a):
    n,i,f=a; im=corta(n,f).point(lambda v:min(255,round(v*1.08))); im.putalpha(Image.open(M/f'{n}.png')); im.save(M/n/f'{i:04d}.png',compress_level=1)
def codifica(n):
    cor='setparams=color_primaries=bt709:color_trc=iec61966-2-1:colorspace=gbr:range=full'
    r=subprocess.run(['ffmpeg','-v','error','-y','-framerate','12','-i',str(M/n/'%04d.png'),'-filter_complex',f'[0:v]split[x][y];[x]format=gbrp10le,{cor}[c];[y]alphaextract,format=gray10le[a]','-map','[c]','-map','[a]','-c:v','libaom-av1','-crf',str(C[n]['crf']),'-crf:v:1','12','-b:v','0','-cpu-used','6','-row-mt','1','-tiles','2x1','-loop','0',str(SAIDA/f'{n}.avif')],capture_output=True,text=True)
    if r.returncode: raise RuntimeError(f'{n}.avif não gerado: {r.stderr[-400:]}')
if __name__=='__main__':
    SAIDA.mkdir(exist_ok=True)
    for n in C: (M/n).mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(10) as p:
        list(p.map(mascaras,C)); list(p.map(um,[(n,i,f) for n in C for i,f in enumerate(sorted((Q/n).glob('*.png')))],chunksize=6))
    PELES.mkdir(exist_ok=True)
    # Trecho da superfície que textos.py usa nos botões: esquerda, topo e largura.
    for n,(x,y,w) in {'lua':(215,400,190),'marte':(400,560,210),'jupiter':(90,288,260),'saturno':(270,205,130)}.items():
        Image.open(M/n/'0000.png').convert('RGB').crop((x,y,x+w,y+round(w*.36))).save(PELES/f'{n}.webp',quality=92)
    with ProcessPoolExecutor(4) as p: list(p.map(codifica,C))
