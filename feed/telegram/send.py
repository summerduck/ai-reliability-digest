"""Posts an issue to the Telegram channel: linked title, then a short summary.

  python3 send.py issue-4.txt           print the posts
  python3 send.py issue-4.txt --send    post them (silently)

Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment. Never commit the token.
Posts already sent are remembered in .sent, so a rerun continues instead of repeating.
"""
import html,json,os,sys,time,urllib.error,urllib.parse,urllib.request
from pathlib import Path
D=Path(__file__).parent; SENT=D/'.sent'
def posts(f):
    for b in Path(f).read_text().strip().split('\n\n'):
        url,title,text=b.split('\n'); yield url,f'<b><a href="{html.escape(url)}">{html.escape(title)}</a></b>\n\n{html.escape(text)}'
def call(method,**kw):
    r=urllib.request.Request(f'https://api.telegram.org/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/{method}',urllib.parse.urlencode(kw).encode())
    try: return json.load(urllib.request.urlopen(r,timeout=20))['result']
    except urllib.error.HTTPError as e: sys.exit(f'{method}: {e.code} {e.read().decode()}')  # the URL holds the token: never print it
if __name__=='__main__':
    f=next(a for a in sys.argv[1:] if not a.startswith('-')); done=SENT.read_text().split() if SENT.exists() else []
    for url,text in posts(f):
        if '--send' not in sys.argv: print(text,'\n'); continue
        if url in done: continue
        m=call('sendMessage',chat_id=os.environ['TELEGRAM_CHAT_ID'],text=text,parse_mode='HTML',disable_notification='true',link_preview_options=json.dumps({'is_disabled':True}))
        with SENT.open('a') as s: s.write(url+'\n')
        print('sent',m['message_id'],url); time.sleep(1.2)
