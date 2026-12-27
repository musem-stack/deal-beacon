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

shops=["https://www.inet.se/produkt/6203339/apple-20w-usb-c-stromadapter","https://www.webhallen.com/se/product/383100","https://www.macrent.se/produkter/tillbehor/kablar-och-adaptrar/ipad-laddare-och-kablar/apple-20-w-usb-c-stromadapter-md3j4zm-a-mr15407/","https://www.ica.se/erbjudanden/ica-supermarket-sjostaden-1003754/?action=details&id=5004235537","https://www.ica.se/erbjudanden/ica-supermarket-baronen-stockholm-1004155/?action=details&id=5004235537","https://www.ica.se/erbjudanden/ica-nara-sergels-torg-1004329/"]

def compare(i,page):
    v=Visible()
    v.feed(page)
    s=' '.join(' '.join(v.parts).split())
    if i==1:
        for raw in re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',page,re.I|re.S):
            try:
                obj=json.loads(html.unescape(raw))
            except ValueError:
                continue
            nodes=obj if isinstance(obj,list) else obj.get('@graph',[obj]) if isinstance(obj,dict) else []
            for item in nodes:
                if not isinstance(item,dict) or item.get('@type')!='Product': continue
                if item.get('mpn')!='MD3J4ZM/A' and str(item.get('gtin13','')).lstrip('0')!='195950084658': continue
                offer=item.get('offers')
                if not isinstance(offer,dict) or offer.get('priceCurrency')!='SEK': continue
                if 'OutOfStock' in str(offer.get('availability')): continue
                price=float(offer.get('price',0))
                if 50<price<1000: return {'apple':price}
    if i<3:
        if 'MD3J4ZM/A' not in s: return {}
        pattern=[r'Köpinformation\s*[* ]*(?<![\d,:.])(\d+) kr',r'(?<![\d,:.])(\d+) kr\s+Lägg i varukorg',r'Köp \d+ kr (?<![\d,:.])(\d+) kr'][i]
        m=re.search(pattern,s)
        if m and 50<int(m[1])<1000: return {'apple':int(m[1])}
        return {}
    out={}
    for key,pattern in [
        ('butter',r'\bSmör Arla\. 500 g\. Jmfpris [^*]{1,105}?Ord\.pris [\d:., -]+kr\..{0,85}?(?<![\d,:.])(\d+) kr/st'),
        ('cream',r'Vispgrädde Arla\. 5 dl\. Max 1 köp/hushåll\. Jmfpris .{1,100}?Ord\.pris [\d:., -]+kr\..{0,85}?2 för (?<![\d,:.])(\d+) kr'),
        ('shrimp',r'Stora räkor i lake ICA\. 170 g\. Jmfpris .{1,90}?Ord\.pris [\d:., -]+kr\..{0,85}?2 för (?<![\d,:.])(\d+) kr')]:
        m=re.search(pattern,s)
        if m and 0<int(m[1])<400: out[key]=int(m[1])
    return out

def comparisons():
    result=[]
    for i,url in enumerate(shops):
        if i==0:  # Inet declined automated access
            result.append({})
            continue
        time.sleep(1)
        try:
            prices=compare(i,fetch(url))
            print('Source',i,prices)
            result.append(prices)
        except Exception as exc:
            print('Source',i,exc)
            result.append({})
    return result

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
    market=comparisons()
    if not out and not any(market): raise SystemExit('No prices verified')
    Path('data').mkdir(exist_ok=True)
    Path('data/deals.json').write_text(json.dumps(dict(checked_at=now.isoformat(),deals=out,market=market),indent=2)+'\n')
    print('Verified:',len(out))

if __name__ == '__main__': main()
