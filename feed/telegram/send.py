"""Posts an issue to the Telegram channel: cover, linked title, short summary.

  python3 send.py issue-4.txt           print the posts
  python3 send.py issue-4.txt --send    post them (silently)
  python3 send.py issue-4.txt --edit 3  put covers and current text into posts already sent, ids from 3 on

  python3 send.py week-….txt --slot     post the one due now: slot YYYY-MM-DD-1 before 16:00 London time, -2 after

A post is four lines: cover name (with its slot in front, if it has one), link, title, summary. Covers are covers/<name>.jpg.

Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment. Never commit the token.
Posts already sent are remembered in .sent, so a rerun continues instead of repeating.
"""
import datetime,html,json,os,sys,time,urllib.error,urllib.request,uuid
from pathlib import Path
from zoneinfo import ZoneInfo
D=Path(__file__).parent; SENT=D/'.sent'
def posts(f,slot=None):
    for b in Path(f).read_text().strip().split('\n\n'):
        head,url,title,text=b.split('\n'); *when,cover=head.split()
        if slot in (None,*when): yield D/f'covers/{cover}.jpg',url,f'<b><a href="{html.escape(url)}">{html.escape(title)}</a></b>\n\n{html.escape(text)}'
def call(method,photo=None,**kw):
    b=uuid.uuid4().hex; body=b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k,v in kw.items())
    if photo: body+=f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="cover.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode()+photo.read_bytes()+b'\r\n'
    r=urllib.request.Request(f'https://api.telegram.org/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/{method}',body+f'--{b}--\r\n'.encode(),{'Content-Type':f'multipart/form-data; boundary={b}'})
    try: return json.load(urllib.request.urlopen(r,timeout=40))['result']
    except urllib.error.HTTPError as e: sys.exit(f'{method}: {e.code} {e.read().decode()}')  # the URL holds the token: never print it
if __name__=='__main__':
    f=sys.argv[1]; done=SENT.read_text().split() if SENT.exists() else []; edit='--edit' in sys.argv and int(sys.argv[sys.argv.index('--edit')+1])
    now=datetime.datetime.now(ZoneInfo('Europe/London')); slot=f'{now:%Y-%m-%d}-{1 if now.hour<16 else 2}' if '--slot' in sys.argv else None
    due=list(posts(f,slot)); send=slot or '--send' in sys.argv
    if not due: sys.exit(f'no post for {slot}')
    for n,(cover,url,text) in enumerate(due):
        if edit:
            m=call('editMessageMedia',cover,chat_id=os.environ['TELEGRAM_CHAT_ID'],message_id=edit+n,media=json.dumps(dict(type='photo',media='attach://photo',caption=text,parse_mode='HTML')))
            print('edited',m['message_id'],url,m['photo'][-1]['width'],len(m['caption'])); time.sleep(3)
        elif not send: print(cover.name,'\n'+text,'\n')
        elif url in done: print('already sent',url)
        else:
            m=call('sendPhoto',cover,chat_id=os.environ['TELEGRAM_CHAT_ID'],caption=text,parse_mode='HTML',disable_notification='true')
            with SENT.open('a') as s: s.write(url+'\n')
            print('sent',m['message_id'],url); time.sleep(1.2)
