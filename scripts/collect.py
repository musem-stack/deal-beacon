import json,re,urllib.request,datetime,html
from pathlib import Path
URLS=[("Clas Ohlson","https://www.clasohlson.com/se/p/44-5359","Airfryer XL 5.8 L ceramic")]
def fetch(url):
 req=urllib.request.Request(url,headers={"User-Agent":"DealBeaconPriceMonitor/1.0 (+public product prices)","Accept":"text/html"})
 with urllib.request.urlopen(req,timeout=20) as r:
  if r.status!=200: raise ValueError("HTTP "+str(r.status))
  return r.read(2500000).decode("utf-8","replace")
def offers(obj):
 if isinstance(obj,list):
  for x in obj: yield from offers(x)
 elif isinstance(obj,dict):
  if obj.get("@type") in ("Product",["Product"]):
   for offer in ([obj.get("offers")] if isinstance(obj.get("offers"),dict) else obj.get("offers") or []):
    if isinstance(offer,dict): yield offer
  for v in obj.values():
   if isinstance(v,(dict,list)):yield from offers(v)
def price_from_page(page):
 for raw in re.findall(r'<script[^>]*type=["\']application/ld\\+json["\'][^>]*>(.*?)</script>',page,re.I|re.S):
  try:
   for offer in offers(json.loads(html.unescape(raw))):
    v=offer.get("price") or (offer.get("priceSpecification") or {}).get("price")
    if v is not None and (not offer.get("priceCurrency") or offer["priceCurrency"]=="SEK"):
     p=float(str(v).replace(",","."))
     if 1<=p<=1000000:return p
  except (ValueError,TypeError,AttributeError):pass
 return None
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
out=[]
for store,url,name in URLS:
 try:
  price=price_from_page(fetch(url))
  if price is None:raise ValueError("No verifiable SEK price in structured product offers")
  out.append({"store":store,"name":name,"price":price,"url":url,"verified_at":now,"source":"retailer structured product offer"})
 except Exception as e:print(store+": "+str(e))
Path("data").mkdir(exist_ok=True)
Path("data/deals.json").write_text(json.dumps({"checked_at":now,"deals":out},ensure_ascii=False,indent=2)+"\\n")
print("Verified:",len(out))
