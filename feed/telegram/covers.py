"""Post covers: one muted ground, a cut-paper shape, black brush lines. python3 covers.py writes covers/*.svg"""
import math,random
from pathlib import Path
INK,PAPER='#141413','#faf9f5'
CLAY,SAGE,SKY,OAT,HEATHER,FIG,CACTUS,OCHRE='#d97757','#8a9a6b','#7ea6cf','#dccfb9','#c3c1d8','#c97a92','#b4cdc4','#d9a441'
R=random.Random(7)
def smooth(p,closed=False,n=14):
    q=[p[-1]]+p+p[:2] if closed else [p[0]]+p+[p[-1]]; o=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3]
        for k in range(n):
            t=k/n; o.append(tuple(.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in(0,1)))
    return o if closed else o+[p[-1]]
def wob(k): 
    f=[(R.uniform(.02,.09),R.uniform(0,6.3),R.uniform(.4,1)) for _ in range(4)]
    return lambda i:k*sum(a*math.sin(w*i+h) for w,h,a in f)/2
def path(p,fill): return f'<path d="M'+'L'.join(f'{x:.1f} {y:.1f}' for x,y in p)+f'Z" fill="{fill}"/>'
def shape(p,fill=PAPER,j=3,sharp=False):
    p=p if sharp else smooth(p,True); u,v=wob(j),wob(j); m=len(p); return path([(x+u(i)*min(1,i/20,(m-i)/20),y+v(i)*min(1,i/20,(m-i)/20)) for i,(x,y) in enumerate(p)],fill)
def line(p,w=13,fill=INK,closed=False,j=2.5,taper=True,curve=True):
    if closed: p=smooth(p,True); p=p+p[:2]
    elif curve: p=smooth(p)
    p=p if closed or curve else [(a[0]+(b[0]-a[0])*k/16,a[1]+(b[1]-a[1])*k/16) for a,b in zip(p,p[1:]) for k in range(17)]
    u,v,z=wob(j),wob(j),wob(.22); n=len(p); g=(lambda i:min(1,i/20,(n-1-i)/20)) if closed else (lambda i:1); p=[(x+u(i)*g(i),y+v(i)*g(i)) for i,(x,y) in enumerate(p)]; L,M=[],[]
    for i,(x,y) in enumerate(p):
        a,b=p[max(0,i-1)],p[min(n-1,i+1)]; dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy) or 1
        e=min(1,.45+min(i,n-1-i)/9) if taper and not closed else 1; h=w/2*(1+z(i)*g(i))*e
        L.append((x-dy/l*h,y+dx/l*h)); M.append((x+dy/l*h,y-dx/l*h))
    c=''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{w/2*(.5 if taper and not closed else 1):.1f}" fill="{fill}"/>' for x,y in(p[0],p[-1]))
    return path(L+M[::-1],fill)+c
def ell(x,y,a,b,n=14,s=0,e=2*math.pi,rot=0):
    c,d=math.cos(rot),math.sin(rot); o=[]
    for i in range(n):
        t=s+(e-s)*i/(n if e-s>6.2 else n-1); X,Y=a*math.cos(t),b*math.sin(t); o.append((x+X*c-Y*d,y+X*d+Y*c))
    return o
def dot(x,y,r,f=INK): return shape(ell(x,y,r,r*.94,8),f,1.2)
def dog():
    s=shape(ell(640,400,285,280),PAPER,5)
    for k in(1,2):
        for g in(-1,1): s+=line([(640+g*40*k,60-20*k),(640+g*(300+75*k),190),(640+g*(345+95*k),400),(640+g*(300+75*k),610),(640+g*40*k,740+20*k)],10)
    s+=shape([(478,372),(520,350),(600,356),(680,350),(716,318),(738,262),(772,238),(806,250),(822,272),(866,286),(872,306),(838,322),(806,326),(790,366),(770,420),(744,446),(640,440),(560,452),(500,448),(476,420)],INK,2)
    s+=shape([(744,254),(726,246),(706,300),(722,330),(748,310)],INK,1)
    for x,b in((506,-8),(546,8),(716,-4),(750,10)): s+=line([(x,410),(x+b*2,480),(x+b,560),(x+b+18,566)],27,taper=False)
    return SAGE,s+line([(486,384),(440,350),(418,300),(428,262)],20)+dot(800,268,5,PAPER)
def prints():
    s=''
    for sg,cid in((-1,'a'),(1,'b')):
        dy=-46*sg; g=shape([(640,90),(780,130),(846,270),(850,450),(800,640),(640,720),(480,640),(430,450),(434,270),(500,130)],PAPER,4)
        for k in range(7):
            r=26+k*27; g+=line([(640-r,650-k*7),(640-r*1.02,480),(640-r*.86,390-r*.62),(640,372-r*1.12),(640+r*.86,390-r*.62),(640+r*1.02,480),(640+r,650-k*7)],11,j=4)
        x=0 if sg<0 else 640; s+=f'<clipPath id="{cid}"><rect x="{x}" y="-100" width="640" height="1000"/></clipPath><g transform="translate({sg*16} {dy})"><g clip-path="url(#{cid})">{g}</g></g>'
    return CLAY,s
def eye():
    s=shape([(330,130),(930,96),(966,640),(372,690)],INK,3,True)
    q=[(330,130),(930,96),(966,640),(372,690)]; s=line(q+q[:1],46,curve=False,taper=False)+path(q,INK)
    s+=shape([(420,392),(520,290),(650,250),(780,280),(882,372),(790,470),(660,508),(520,480)],PAPER,3)
    s+=dot(652,380,96,SKY)+dot(652,380,48)+dot(676,356,14,PAPER)
    for a,b in(((500,268),(470,216)),((570,236),(556,180)),((652,222),(654,162)),((734,232),(756,178)),((806,262),(842,214))): s+=line([a,b],12,PAPER)
    return SKY.replace('7ea6cf','a9c3de'),s+''.join(line([(470+k*8,560+k*34),(840-k*60,540+k*34)],10,PAPER) for k in(0,1,2))
def cups():
    s=line([(120,640),(640,632),(1160,642)],13)
    for i,x in enumerate((290,640,990)):
        s+=line([(x+104,470),(x+168,470),(x+166,548),(x+92,566)],18)+shape([(x-118,430),(x+118,430),(x+108,540),(x+66,622),(x-66,622),(x-108,540)],PAPER,2)
        s+=shape(ell(x,434,116,30),INK,1.5)
        for k in range(i+1):
            c=x+(k-i/2)*58; s+=line([(c,372),(c-24,320),(c+18,264),(c-14,206),(c+8,160)],12)
    return OCHRE,s
def bug():
    s=shape(ell(640,400,300,285),PAPER,6)
    for g in(-1,1):
        for a,b,c in((300,-60,-20),(400,0,20),(490,70,60)): s+=line([(640+g*110,a),(640+g*205,a+b*.5-10),(640+g*262,a+b+c)],16)
        s+=line([(640+g*26,190),(640+g*60,130),(640+g*112,112)],11)
    s+=shape(ell(640,226,72,58),INK,2)+shape(ell(640,420,142,186),INK,3)
    return FIG,s+line([(566,424),(622,492),(728,330)],34,PAPER,curve=False)
def drum():
    s=shape([(-40,560),(150,330),(300,430),(470,190),(640,400),(800,240),(960,420),(1120,300),(1330,540),(1330,860),(-40,860)],PAPER,3)
    s+=line([(-20,640),(170,440),(300,520),(440,350)],10)+line([(850,360),(970,520),(1110,410),(1300,620)],10)
    s+=shape([(520,300),(760,300),(742,400),(690,478),(690,520),(748,620),(764,712),(516,712),(532,620),(590,520),(590,478),(538,400)],INK,2)
    s+=shape(ell(640,300,122,34),PAPER,1)+line(ell(640,300,122,34),12,closed=True)
    s+=line([(596,470),(640,482),(686,470)],9,PAPER)+line([(594,524),(640,536),(688,524)],9,PAPER)
    for k in range(3): s+=line(ell(640,262,70+58*k,60+52*k,9,-math.pi*.78,-math.pi*.22),12)
    return CACTUS,s+line([(560,640),(600,600),(640,640),(680,600),(722,640)],9,PAPER,curve=False)
def clock():
    s=shape(ell(800,400,250,246),PAPER,5)+line(ell(800,400,250,246),14,closed=True)
    for k in range(12):
        a=k*math.pi/6; s+=line([(800+205*math.cos(a),400+202*math.sin(a)),(800+(225 if k%3 else 168)*math.cos(a)*(.98 if k%3 else 1.02),400+(222 if k%3 else 165)*math.sin(a))],11)
    s+=line([(800,400),(800,250)],20)+line([(800,400),(906,462)],20)+dot(800,400,18)
    t=[(60,560),(170,520),(300,560),(380,440),(300,330),(190,380),(220,500),(350,520),(430,390),(340,270),(210,290),(180,430),(290,590),(420,540),(400,400),(280,400),(270,480),(380,610),(500,640),(600,590)]
    return HEATHER,s+line(t,13,j=4)
def plate():
    s=shape(ell(640,420,430,290),PAPER,5)+line(ell(640,420,338,216),9,closed=True,j=3)
    s+=shape([(372,430),(450,362),(580,336),(720,352),(826,404),(850,424),(826,446),(720,496),(580,508),(450,490)],INK,2)+shape([(820,424),(920,350),(902,424),(926,504)],INK,2)
    s+=shape([(560,344),(610,296),(680,346)],INK,1)+dot(436,414,13,PAPER)+line([(484,374),(506,424),(486,482)],9,PAPER)
    for r in range(3):
        for c in range(5-r%2): 
            x=556+c*50+r%2*25; y=386+r*38; s+=line([(x,y),(x+16,y+13),(x,y+27)],7,PAPER)
    for x,y in((190,190),(290,130)): s+=shape([(x,y-66),(x+24,y-34),(x+62,y+6),(x+40,y+58),(x,y+68),(x-42,y+58),(x-62,y+6),(x-24,y-34)],PAPER,2)+line([(x,y-60),(x-30,y),(x-14,y+58)],8)+line([(x,y-60),(x+30,y),(x+14,y+58)],8)+line([(x,y-60),(x-8,y-100),(x+14,y-128)],10)
    return CLAY.replace('d97757','dc8f5f'),s
def lost():
    s=''
    b=lambda x,y,g:shape([(x-165,y-90),(x,y-112),(x+165,y-90),(x+186,y),(x+160,y+92),(x,y+106),(x-160,y+92),(x-186,y)],PAPER,3)+shape([(x+g*96,y+70),(x+g*150,y+178),(x+g*20,y+96)],PAPER,1)
    s+=b(250,250,-1)+b(1030,540,1)+''.join(line([(150,212+k*42),(340-k*40,208+k*42)],12) for k in range(3))
    t=[(436,262),(540,250),(650,310),(760,250),(800,370),(690,470),(560,420),(560,300),(690,240),(810,310),(780,450),(640,510),(520,440),(600,340),(730,350),(740,430),(650,440),(610,390),(680,330),(850,420),(800,560),(650,590),(520,540)]
    return SKY,s+line(t,13,j=4)+dot(520,540,15)+''.join(dot(960+k*70,540,14) for k in range(3))
def groove():
    s=shape([(400,500),(880,500),(866,680),(640,722),(414,680)],INK,2)+shape(ell(640,500,244,62),PAPER,2)+line(ell(640,500,244,62),13,closed=True)
    for x in(470,560,650,740,820): s+=line([(x,576),(x-26,682)],9,PAPER)
    X=[150,270,400,520,640,760,880,1010,1130]; Y=[640-430*math.sin(math.pi*(i+.6)/9.2) for i in range(9)]
    s=''.join(line([(x,y),(x,y-0.1)],1) for x,y in())+s+line(list(zip(X,Y)),11)+''.join(dot(x,y,r) for x,y,r in zip(X,Y,(13,16,21,28,34,28,21,16,13)))
    return OAT,s+line([(640,452),(800,330),(930,300)],16)+dot(640,454,20)
ALL={'dog-north':dog,'own-noise':prints,'eink-eyes':eye,'brew-temp':cups,'swe-solved':bug,'minor-sad':drum,'ai-19':clock,'victorian-plate':plate,'llm-lost':lost,'groove-u':groove}
if __name__=='__main__':
    for k,f in ALL.items():
        bg,s=f(); (Path(__file__).parent/f'covers/{k}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 800" width="1280" height="800"><rect width="1280" height="800" fill="{bg}"/>{s}</svg>')
