"""Downloads the papers used by this issue into sources/ as plain text."""
import urllib.request
from pathlib import Path
PMC='https://pmc-oa-opendata.s3.amazonaws.com/{0}.1/{0}.1.txt'; HF='https://huggingface.co/papers/{}.md'
WHAT=dict(dogs=PMC.format('PMC3882779'),noise=PMC.format('PMC3299696'),eink=PMC.format('PMC3873942'),temp=PMC.format('PMC7536440'),groove=PMC.format('PMC3989225'),png=PMC.format('PMC9242494'),vict=PMC.format('PMC2672390'),
          metr=HF.format('2507.09089'),swe=HF.format('2503.15223'),llm=HF.format('2505.06120'))
D=Path(__file__).parent/'sources'; D.mkdir(exist_ok=True)
for k,u in WHAT.items():
    f=D/f'{k}.txt'
    if not f.exists():
        f.write_bytes(urllib.request.urlopen(u,timeout=60).read()); print(k,f.stat().st_size)
