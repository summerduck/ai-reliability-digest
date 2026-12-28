"""Covers from 19th-century engravings, printed black on coloured paper: python3 engravings.py issue-4

Needs pyarrow, requests, pillow, numpy. Pictures are read from the Hugging Face dataset gigant/oldbookillustrations
(Old Book Illustrations, CC BY-NC 4.0), so the resulting covers/*.jpg stay out of git.
"""
import io,sys
from pathlib import Path
import numpy as np,pyarrow.parquet as pq,requests
from PIL import Image,ImageOps
W,H=1280,800; D=Path(__file__).parent/'covers'
# cover: (file, row), paper, fit = whole figure on paper / fill = full bleed, vertical focus, crop in fractions, lightening
ISSUES={'issue-4':{
  'dog-north':((1,96),'#a9b489','fill',0.95,(0.05, 0.08, 0.95, 0.915),1), # Reinagle, Philip, The sportsman's repository, 1845
  'own-noise':((2,137),'#e08a6b','fit',0.5,(0, 0, 1, 1),1), # Sivartha, Dr. Alesha (Arthur E. Merton ?), The book of life, 1898
  'eink-eyes':((2,265),'#a9c3de','fit',0.5,(0, 0, 1, 0.95),1), # Unknown, Mother Goose's nursery rhymes, 1877
  'brew-temp':((2,188),'#dfb055','fill',0.4,(0.045, 0.02, 0.96, 0.96),0.7), # Browne, Hablot Knight (Phiz), Auriol; or, The elixir of life, n.d.
  'swe-solved':((3,226),'#d794a8','fit',0.5,(0, 0, 1, 0.82),1), # Howitt, Samuel, A companion to Mr. Bullock's London Museum and Pantherion, 1812
  'minor-sad':((0,159),'#b4cdc4','fill',0.1,(0.06, 0.03, 0.94, 0.97),1), # Alder, Émile, Le sang des dieux, 1920
  'ai-19':((6,103),'#c3c1d8','fill',0.5,(0.01, 0.02, 0.99, 0.98),1), # Newell, Peter, Alice's adventures in Wonderland, 1901
  'victorian-plate':((2,55),'#e3a273','fill',0.3,(0.05, 0.02, 0.95, 0.98),1), # Steinlen, Théophile-Alexandre, Dans la vie, 1901
  'llm-lost':((3,305),'#92b4d8','fit',0.5,(0, 0, 1, 1),1), # Burne-Jones, Edward Coley, The works of Geoffrey Chaucer, 1896
  'groove-u':((1,155),'#dccfb9','fit',0.5,(0.03, 0.27, 0.97, 0.86),1), # Gavarni, Paul, Les symphonies de l'hiver, 1858
}}
N='c0326990f575dee4 a511e1086f17189a ae73a77722dcbfc1 35d02b418784cb80 0ad17a1426c919f8 3cbbb7c7b88a3446 7726144afc1519a0 f77d0704c5619450 e768b38e3eb38e4d 7e18348b50d9c8a3 dc5f8380886ecc24 2e765ba2d2b35132 cf490ec155e3b8a4'.split()
class F(io.RawIOBase):
    def __init__(s,k):
        s.u=f'https://huggingface.co/datasets/gigant/oldbookillustrations/resolve/main/data/train-{k:05}-of-00013-{N[k]}.parquet';s.s=requests.Session();s.p=0
        r=s.s.get(s.u,headers={'Range':'bytes=0-3'},timeout=30);r.raise_for_status();s.n=int(r.headers['Content-Range'].split('/')[1]);s.real=r.url
    def readable(s):return True
    def seekable(s):return True
    def tell(s):return s.p
    def seek(s,o,w=0):s.p=o if w==0 else s.p+o if w==1 else s.n+o;return s.p
    def read(s,n=-1):
        n=s.n-s.p if n<0 else min(n,s.n-s.p)
        if n<=0:return b''
        r=s.s.get(s.u,headers={'Range':f'bytes={s.p}-{s.p+n-1}'},timeout=60);r.raise_for_status();s.p+=len(r.content);return r.content
    def readinto(s,b):d=s.read(len(b));b[:len(d)]=d;return len(d)
def picture(k,i):
    n=0
    for b in pq.ParquetFile(F(k),buffer_size=8<<20,pre_buffer=False).iter_batches(batch_size=4,columns=['1600px'],use_threads=False):
        if n+b.num_rows>i: return Image.open(io.BytesIO(b.column(0)[i-n].as_py()['bytes']))
        n+=b.num_rows
rgb=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)])
if __name__=='__main__':
    D.mkdir(exist_ok=True)
    for name,(at,paper,mode,fy,b,gamma) in ISSUES[sys.argv[1]].items():
        im=ImageOps.autocontrast(picture(*at).convert('L'),cutoff=(1,1)); w,h=im.size; im=im.crop((int(b[0]*w),int(b[1]*h),int(b[2]*w),int(b[3]*h)))
        if mode=='fit':
            im=im.crop(ImageOps.invert(im).point(lambda v:255 if v>60 else 0).getbbox()); r=min(W*.86/im.width,H*.9/im.height); im=im.resize((int(im.width*r),int(im.height*r)),3)
            g=Image.new('L',(W,H),255); g.paste(im,((W-im.width)//2,(H-im.height)//2))
        else: g=ImageOps.fit(im,(W,H),3,centering=(.5,fy))
        a=(np.clip((np.asarray(g)/255.-.04)/.88,0,1)**gamma)[...,None]
        Image.fromarray((rgb('#171512')*(1-a)+rgb(paper)*a).astype('uint8')).save(D/f'{name}.jpg',quality=92); print(name)
