"""Builds feed/index.html from articles/*.txt.

  python3 fetch.py          download the papers into sources/ (not in git)
  python3 build.py          check every quotation and title against them, write ../index.html
  python3 build.py --cuts   print what each "…" removed; read it before release

An article is a header, a line "---", then one block per line:
  Russian ||| English   a pair; the English must stand verbatim in the paper
  ||| English           the same in an English article
  ## a ||| b            a heading, also checked
  #n a ||| b            step n of the brewer
  @ text                editor's comment
  {name}                figs/<article>-<name>.html
  <p>… or [[quote]]     own prose and a checked quotation, for papers without an open licence
"""
import base64,html,json,re,sys
from pathlib import Path
from covers import motifs
D=Path(__file__).parent; CUTS='--cuts' in sys.argv
ISSUE='Четвёртый выпуск'; DECK=4
ORDER='dog-north own-noise eink-eyes brew-temp swe-solved minor-sad ai-19 victorian-plate llm-lost groove-u'.split()
BEATS={'lo':([0,8],[4,12]),'mid':([0,3,6,10],[4,12,15]),'hi':([3,6,11,14],[1,7,9,13])}
ABOUT='Выпуск из десяти статей по научным работам, на русском и английском. Листаются обложки, статья открывается по нажатию и читается страницами или прокруткой. Темы: собаки и магнитное поле, e-ink и усталость глаз, SWE-bench, мажор и минор, еда викторианцев, LLM в длинных диалогах, почему эксперты по отпечаткам меняют собственные решения, эксперимент METR об AI и скорости разработчиков, влияние температуры воды на вкус кофе, синкопа и грув. Тексты сокращены словами самих авторов, в них встроены графики, ритмы и числа, которые можно тянуть.'

def norm(s):
    s=re.sub(r'<[^>]+>|\*','',s); s=re.sub(r' ?\[[\d\[\], ;–-]+\]','',s)
    # superscript reference numbers: only after a letter or a bracket, so decimals stay checked
    s=re.sub(r'(?:(?<=[a-zC)”])|(?<=[a-z)”C][.,]))\d+(?:[,–]\d+)*(?=[\s.,;]|$)','',s)
    return re.sub(r'\s+',' ',s.replace('’',"'").replace('‘',"'")).replace(' ,',',').strip()

class Source:
    def __init__(s,k):
        f=D/f'sources/{k}.txt'
        if not f.exists(): sys.exit(f'{f} is missing: run fetch.py first')
        s.raw=f.read_text(); s.text=norm(s.raw)
        s.heads={norm(re.sub(r'^\d+\.\s*','',l)) for l in s.raw.split('\n') if len(l)<120}
    def check(s,where,quote):
        parts=quote.split(' … ')
        for p in parts:
            if norm(p) not in s.text: sys.exit(f'{where}: not in the paper: {p[:200]}')
        if CUTS:
            for a,b in zip(parts,parts[1:]):
                i=s.text.find(norm(a))+len(norm(a)); j=s.text.find(norm(b))
                cut=s.text[i:j] if i<=j else f'(goes BACK in the paper) before it: …{s.text[max(0,j-250):j]}'
                print(f'\n[{where}] …{norm(a)[-60:]}\n   CUT: {cut[:500]}{" …("+str(len(cut))+" chars)" if len(cut)>500 else ""}')
            i=s.text.find(norm(parts[-1]))+len(norm(parts[-1])); print(f'   NEXT: {s.text[i:i+220]}')

def read(i):
    head,body=(D/f'articles/{i}.txt').read_text().split('\n---\n',1)
    return dict(l.split(': ',1) for l in head.split('\n')),body

drip=(D/'drip.svg').read_text(); defs=re.search(r'<defs>.*?</defs>',drip)[0]; ART=motifs(BEATS,drip)

def compose(i,m,body):
    src=Source(m['source']); en=m['lang']=='en'; free=m['licence']!='none'; out=[]
    if norm(m['title']) not in src.text: sys.exit(f'{i}: the title differs from the paper')
    def pair(tag,ru,e):
        if tag=='p':
            v=re.sub(r'<[^>]+>','',e)
            if v[0].islower(): e='… '+e
            if v[-1] not in '.?!…': e+=' …'
        return f'<{tag}>{e}</{tag}>' if en else f'<{tag} class="ru">{ru}</{tag}><{tag} class="en" lang="en">{e}</{tag}>'
    for l in body.strip().split('\n'):
        if f:=re.fullmatch(r'\{([\w-]+)\}',l): out.append((D/f'figs/{i}-{f[1]}.html').read_text().strip())
        elif l.startswith('@'): out.append(f'<aside><b>{"Note" if en else "Комментарий"}</b> {l[1:].strip()}</aside>')
        elif q:=re.fullmatch(r'\[\[(.*)\]\]',l):
            src.check(i,q[1]); t=re.sub(r'\*(.*?)\*',r'<i>\1</i>',html.escape(q[1],False))
            out.append(f'<details class="orig"><summary>{"Original wording" if en else "В оригинале"}</summary><blockquote lang="en">{t}</blockquote></details>')
        elif '|||' in l:
            ru,e=(x.strip() for x in l.split('|||'))
            if ru.startswith('##'):
                if norm(e) not in src.heads: sys.exit(f'{i}: no such heading in the paper: {e}')
                out.append(pair('h3',ru[2:].strip(),e))
            else:
                src.check(i,e)
                out.append(f'<div class="step" data-step="{ru[1]}">{pair("p",ru[2:].strip(),e)}</div>' if ru.startswith('#') else pair('p',ru,e))
        else: out.append(l.replace('DRIP',drip))
    b='\n'.join(out)
    if free and '[[' in body: sys.exit(f'{i}: write pairs, not retelling')
    if not free and en:
        for q in re.findall('“([^”]+)”',re.sub(r'<aside>.*?</aside>','',b)):
            if norm(q).rstrip('.,').lower() not in src.text.lower(): sys.exit(f'{i}: not in the paper: {q}')
    return b

def how(m):
    en=m['lang']=='en'
    if m['licence']=='none': return 'A retelling with quotations' if en else 'Пересказ с цитатами'
    name,url=m['licence'].rsplit(' ',1); a=f'<a href="{url}" target="_blank" rel="noopener">{name}</a>'
    return f'The authors’ own words, abridged, cuts marked with …. Text: {a}' if en else f'Перевод авторского текста с сокращениями, пропуски отмечены многоточием. Текст: {a}'

def fonts():
    o=''
    for fam,css,w in(('Geologica','Geologica','500 700'),('Golos','Golos Text','400 600')):
        for sub,rng in(('cyrillic','U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116'),('latin','U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD')):
            d=base64.b64encode((D/f'fonts/{fam}-{sub}.woff2').read_bytes()).decode()
            o+=f'@font-face{{font-family:"{css}";font-weight:{w};src:url(data:font/woff2;base64,{d}) format("woff2");unicode-range:{rng}}}\n'
    return o

covers=arts=''; total=0
for i in ORDER:
    m,body=read(i); en=m['lang']=='en'; b=compose(i,m,body)
    seen=re.sub(r'<(\w+) class="en".*?</\1>|<details.*?</details>|<svg.*?</svg>','',b,flags=re.S)
    words=len(re.sub(r'<[^>]+>',' ',seen).split()); mins=max(1,round(words/180)); total+=mins
    if not CUTS: print(f'{i:16}{words:5} words {mins} min')
    f,t,c=m['colours'].split(' ',2); sty=f'--f:{f};--t:{t};--c:{c}'; top=f'{m["topic"]}, {mins}\u00a0{"min" if en else "мин"}'
    long=' long' if len(m['title'])>60 else ''; title=re.sub(r'\w+(?:-\w+)+',r'<span class="nb">\g<0></span>',m['title'])
    tg='' if en or m['licence']=='none' else '<div class="sg tl" role="group" aria-label="Язык статьи"><button data-lang="ru">Перевод</button><button data-lang="en">Оригинал</button></div>'
    covers+=f'<button class="cover" data-open="{i}" lang="{m["lang"]}" style="{sty}"><span class="mw">{ART[i]}</span><small>{top}</small><span class="ct{long}" lang="en">{title}</span><span class="cs">{m["standfirst"]}</span><span class="pr" lang="ru"></span></button>\n'
    arts+=f'''<article id="{i}" lang="{m['lang']}" style="{sty}" data-words="{words}" tabindex="-1" aria-label="{html.escape(m['title'])}" hidden><div class="hero"><div class="in">{ART[i]}<small>{top}</small><h2 class="t{long}" lang="en">{title}</h2><p class="st">{m['standfirst']}</p><p class="by">{m['byline']}. {how(m)}</p>{tg}</div></div>
<div class="in body">{b}
<div class="row foot" lang="ru"><p>Стоило времени?</p><button data-v="worth" aria-pressed="false">Да</button><button data-v="not" aria-pressed="false">Нет</button><span class="brk"></span><button data-next>Следующая обложка</button><button data-enough>На сегодня хватит</button></div></div></article>
'''
if CUTS: sys.exit()
page=f'''<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>Десять карточек</title>
<meta name="claude:search" content="{html.escape(ABOUT)}">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
{fonts()}{(D/'style.css').read_text()}</style></head><body>
<svg width="0" height="0" style="position:absolute;width:0;height:0" aria-hidden="true">{defs}</svg><main id="home"><header><h1>{ISSUE}</h1><div class="sg" role="group" aria-label="Как показать обложки"><button data-cov="one">По одной</button><button data-cov="all">Все</button></div></header>
<div id="deck" tabindex="0" aria-label="Обложки статей">
{covers}<section class="cover fin" id="end"><h2>На этом всё</h2>
<p class="lab" id="ml">Как ты сейчас?</p><div class="row" role="group" aria-labelledby="ml"><button data-m="fresh">Бодро</button><button data-m="same">Как было</button><button data-m="tired">Без сил</button></div>
<label for="thought">Если что-то хочется запомнить, запиши здесь</label><textarea id="thought"></textarea>
<p class="n">Заметка хранится в этом браузере и в базе этой страницы.</p>
<p id="note" role="status"></p><p>Раньше: <a href="deck-3.html">третий</a>, <a href="deck-2.html">второй</a>, <a href="deck-1.html">первый</a> выпуск</p></section></div>
<div class="nv"><button data-c="-1" aria-label="Предыдущая обложка">←</button><span id="cn"></span><button data-c="1" aria-label="Следующая обложка">→</button></div></main>
<main id="reader" hidden><div class="bar"><button data-close>← Обложки</button><div class="sg" role="group" aria-label="Как читать"><button data-view="pages">Страницы</button><button data-view="scroll">Прокрутка</button></div></div>
<div id="stage">{arts}</div>
<div class="nv" id="pg"><button data-pg="-1" aria-label="Предыдущая страница">←</button><span id="pn" aria-live="polite"></span><button data-pg="1" aria-label="Следующая страница">→</button></div></main>
'''.replace(defs,'',0)
head,rest=page.split('<main id="home">',1)
page=head+'<main id="home">'+rest.replace(defs,'')
(D.parent/'index.html').write_text(page+(D/'app.html').read_text().replace('__PAT__',json.dumps(BEATS)).replace('__DECK__',str(DECK)))
print('total',total,'min,',(D.parent/'index.html').stat().st_size//1024,'KB')
