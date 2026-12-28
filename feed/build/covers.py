"""Cover drawings, one per article."""
import random,math
def motifs(P,drip):
    r=random.Random(3);M={}
    d=''.join(f'<circle cx="{150+88*math.sin(a):.0f}" cy="{100-88*math.cos(a):.0f}" r="4.5"/>' for a in [(b+r.gauss(0,.33))%(2*math.pi) for b in [0,math.pi]*17])
    M['dog-north']=f'<circle cx="150" cy="100" r="88" fill="none" stroke="currentColor" stroke-width="1.5"/>{d}<path d="M150 34l13 66h-26z"/><path d="M150 166l13-66h-26z" fill="none" stroke="currentColor" stroke-width="2"/>'
    M['own-noise']=''.join(f'<circle cx="{33+x*26}" cy="{22+y*26}" r="9" '+('fill="none" stroke="currentColor" stroke-width="2"' if (x*7+y*3)%10==4 else '')+'/>' for y in range(7) for x in range(10))
    M['eink-eyes']='<rect x="62" y="8" width="176" height="184" rx="12" fill="none" stroke="currentColor" stroke-width="3"/>'+''.join(f'<path d="M82 {34+i*17}h{[136,128,136,120,136,132,136,70][i]}" stroke="currentColor" stroke-width="{7 if i<7 else 7}" stroke-opacity="{.25+.1*i:.2f}"/>' for i in range(8))
    M['brew-temp']=None
    M['swe-solved']=''.join(f'<path d="M{28+x*36} {34+y*40}l8 9 15-18" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round"/>' if (x+y*7) not in(9,18,33) else f'<path d="M{30+x*36} {26+y*40}l17 17m0-17l-17 17" stroke="#ffcf33" stroke-width="4.5" stroke-linecap="round"/>' for y in range(5) for x in range(7))
    on={0,4}; k=''.join(f'<rect x="{38+i*32}" y="20" width="30" height="160" rx="4" fill="{"currentColor" if i in on else "none"}" stroke="currentColor" stroke-width="2"/>' for i in range(7))
    M['minor-sad']=k+''.join(f'<rect x="{58+i*32}" y="20" width="21" height="96" rx="3" fill="{"#e0326b" if i==1 else "currentColor"}" stroke="#ffb3cb" stroke-width="2"/>' for i in (0,1,3,4,5))
    M['ai-19']='<path d="M190 8v184" stroke="currentColor" stroke-width="2"/>'+''.join(f'<path d="M190 {y}H{x}" stroke="{c}" stroke-width="7"/><circle cx="{x}" cy="{y}" r="11" fill="{c}"/>' for y,x,c in((30,34,'currentColor'),(65,38,'currentColor'),(100,94,'currentColor'),(135,110,'currentColor'),(170,266,'#5a35d6')))
    M['victorian-plate']='<circle cx="150" cy="100" r="86" fill="none" stroke="currentColor" stroke-width="3"/><circle cx="150" cy="100" r="60" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M104 100q34-30 74 0l18-15v30l-18-15q-40 30-74 0z"/><circle cx="119" cy="96" r="3" fill="#f58a3c"/><path d="M34 18v44m-10-44v30q10 14 20 0v-30M34 60v122M266 18q-16 40 0 74zv164" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/>'
    pts=[(20,100),(60,100),(100,100),(140,100)]; sp=' '.join(f'{205+ (62-t*3.1)*math.cos(t*.62+3.1):.0f},{100+(62-t*3.1)*math.sin(t*.62+3.1):.0f}' for t in range(19))
    M['llm-lost']=f'<path d="M12 100H285" stroke="currentColor" stroke-width="2" stroke-dasharray="3 8"/><polyline points="12,100 60,100 100,100 {sp}" fill="none" stroke="currentColor" stroke-width="6" stroke-linejoin="round"/><circle cx="12" cy="100" r="9"/>'
    g=''
    for ri,(a,b) in enumerate((P['lo'],P['mid'],P['hi'])):
        for s in range(16):
            for q,row in enumerate((b,a)):
                g+=f'<rect x="{14+s*17}" y="{14+ri*62+q*22}" width="14" height="18" rx="3" fill-opacity="{1 if s in row else .13}"/>'
    M['groove-u']=g
    o={k:f'<svg class="mo" viewBox="0 0 300 200" fill="currentColor" aria-hidden="true">{v}</svg>' if v else '' for k,v in M.items()}
    import re
    o['brew-temp']=re.sub(r'<g data-l=.*?</g>','',drip).replace(' id="drip"',' class="mo" aria-hidden="true"').replace('viewBox="0 0 385 400"','viewBox="60 10 210 375"').replace(' role="img"','')
    return o
