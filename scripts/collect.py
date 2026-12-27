import json,re,urllib.request,datetime,html
from pathlib import Path
import time
from zoneinfo import ZoneInfo
from html.parser import HTMLParser
catalog = [["44-5359","Airfryer XL 5.8 L ceramic","Home"],["36-9355-1","Northlight illuminated mirror 45 × 60 cm","Home"],["39-3135","Kodak Pixpro X55 camera","Electronics"],["44-9427","Philips Sonicare 4100 toothbrush","Electronics"],["44-9857","Oral-B iO 2 toothbrush","Electronics"]]
base = 'https://www.clasohlson.com/se/p/'
def fetch(url):
 req=urllib.request.Request(url,headers={"User-Agent":"DealBeaconPriceMonitor/1.0 (+public product prices)","Accept":"text/html"})
 with urllib.request.urlopen(req,timeout=20) as r:
  if r.status!=200: raise ValueError("HTTP "+str(r.status))
  return r.read(2500000).decode("utf-8","replace")

class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = False
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.skip = True
    def handle_endtag(self, tag):
        if tag in ('script','style'): self.skip = False
    def handle_data(self, data):
        if not self.skip: self.parts.append(data)

def parse(page, sku):
    parser = Visible()
    parser.feed(page)
    s = ' '.join(' '.join(parser.parts).split())
    article = re.search(r'Artikelnr\s*:\s*([\d-]+)',s)
    if not article or article[1] != sku: raise ValueError('SKU mismatch or missing')
    area = s[max(0,article.start()-500):article.end()+350]
    if re.search('klubbpris|medlemspris',area,re.I): raise ValueError('restricted price')
    price = r'(\d[\d ]*,\d\d)\s*kronor'
    pair = re.search('Tidigare pris '+price+r'\s*,?\s*Nuvarande pris '+price,area,re.I)
    if not pair: raise ValueError('No paired prices')
    old, current = [float(p.replace(' ','').replace(',','.')) for p in pair.groups()]
    if not 0 < current < old: raise ValueError('No discount')
    end = re.search(r'Erbjudandet (?:slutar|gäller till)[^€]{0,50}?(\d{4}-\d\d-\d\d)',area)
    if not end: raise ValueError('No offer end')
    return old,current,end[1]

def main():
    now = datetime.datetime.now(ZoneInfo('Europe/Stockholm'))
    out = []
    for sku,name,cat in catalog:
        try:
            time.sleep(1)
            old,current,end = parse(fetch(base+sku),sku)
            if datetime.date.fromisoformat(end) < now.date(): continue
            out.append(dict(id=sku,name=name,cat=cat,store='Clas Ohlson',url=base+sku,
                            price=current,old=old,expires=end,verified_at=now.isoformat()))
        except Exception as exc:
            print(sku,exc)
    if not out: raise SystemExit('No verified pairs. Previous file retained.')
    Path('data').mkdir(exist_ok=True)
    Path('data/deals.json').write_text(json.dumps(dict(checked_at=now.isoformat(),deals=out),indent=2)+'\n')
    print('Verified:',len(out))

if __name__ == '__main__': main()
