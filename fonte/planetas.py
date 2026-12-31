# Recorta os planetas gravados por planetas.mjs e gera os AVIF dos dois temas.
import subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image,ImageChops,ImageDraw,ImageFilter
RAIZ=Path(__file__).resolve().parent.parent; Q=RAIZ/'.cache/quadros'; M=RAIZ/'.cache/recortes'; SAIDA=RAIZ/'planetas'
ESC=(13,17,23)
# caixa: recorte da gravação. t: tamanho final. r: raio do astro. e, c: faixa de luz em que ele some no fundo escuro e no claro.
C={'lua':dict(caixa=(0,283,852,1168),t=(684,710),r=(381,381),e=(12,40),c=(26,84),s=12,crf=39),
'marte':dict(caixa=(350,278,1010,1075),t=(684,826),r=(381,381),e=(24,54),c=(30,92),s=15,crf=30),
'jupiter':dict(caixa=(187,274,927,1076),t=(684,741),r=(381,359),e=(12,40),c=(58,112),s=60,crf=32),
'saturno':dict(caixa=(270,144,1110,822),t=(684,552),r=None,e=(10,30),crf=32)}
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
    luz=v[0].filter(ImageFilter.GaussianBlur(9)) if c['r'] else v[0].filter(ImageFilter.GaussianBlur(1.5))
    if c['r']: e=ImageChops.multiply(disco(n,-6,4),curva(luz,*c['e'])); w=ImageChops.multiply(disco(n,2.5,.9),curva(parelha(v[0],disco(n,1,1),c['s']),*c['c']))
    else:
        g=Image.new('L',c['t'],255); d=ImageDraw.Draw(g)
        for x in range(90): t=x/90; d.line((x,0,x,c['t'][1]),fill=round(255*t*t*(3-2*t)))
        # Pedaço de anel que a sombra do planeta deixa solto.
        d.rectangle((30,270,112,335),fill=0)
        e=ImageChops.multiply(curva(mx.filter(ImageFilter.GaussianBlur(1)),*c['e']),g); w=ImageChops.multiply(ImageChops.darker(curva(mx.filter(ImageFilter.GaussianBlur(1.1)),12,56),curva(v[0].filter(ImageFilter.GaussianBlur(3)),10,58)),g)
    e.save(M/f'{n}-e.png'); w.save(M/f'{n}-c.png')
def um(a):
    n,i,f=a; im=corta(n,f); T=C[n]['t']
    ImageChops.screen(Image.composite(im,Image.new('RGB',T),Image.open(M/f'{n}-e.png')),Image.new('RGB',T,ESC)).save(M/f'{n}-escuro/{i:04d}.png',compress_level=1)
    Image.composite(im.point(lambda v:min(255,round(v*1.15))),Image.new('RGB',T,(255,255,255)),Image.open(M/f'{n}-c.png')).save(M/f'{n}-claro/{i:04d}.png',compress_level=1)
def codifica(a):
    n,t=a; r=subprocess.run(['ffmpeg','-v','error','-y','-framerate','12','-i',str(M/f'{n}-{t}/%04d.png'),'-vf','format=gbrp10le,setparams=color_primaries=bt709:color_trc=iec61966-2-1:colorspace=gbr:range=full','-c:v','libaom-av1','-crf',str(C[n]['crf']),'-b:v','0','-cpu-used','6','-row-mt','1','-tiles','2x1','-loop','0',str(SAIDA/f'{n}-{t}.avif')],capture_output=True,text=True)
    if r.returncode: raise RuntimeError(f'{n}-{t}.avif não gerado: {r.stderr[-400:]}')
if __name__=='__main__':
    SAIDA.mkdir(exist_ok=True); pares=[(n,t) for n in C for t in('escuro','claro')]
    for n,t in pares: (M/f'{n}-{t}').mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(10) as p:
        list(p.map(mascaras,C)); list(p.map(um,[(n,i,f) for n in C for i,f in enumerate(sorted((Q/n).glob('*.png')))],chunksize=6))
    with ProcessPoolExecutor(4) as p: list(p.map(codifica,pares))
