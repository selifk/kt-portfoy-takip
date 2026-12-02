import json
import re
from datetime import datetime, timezone, timedelta
import urllib.request
from bs4 import BeautifulSoup

URL = "https://www.kuveytturkportfoy.com.tr/fon-getirileri/"
JSON_DOSYASI = "fon-verileri.json"

def sayi_temizle(metin):
    if not metin:
        return None
    temiz = metin.replace("%", "").replace("₺", "").replace(" ", "").strip()
    temiz = temiz.replace(".", "").replace(",", ".")
    try:
        return float(temiz)
    except ValueError:
        return None

def verileri_cek():
    req = urllib.request.Request(
        URL,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    )
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", errors="ignore")
    soup = BeautifulSoup(html, "html.parser")

    guncel_harita = {}
    for satir in soup.find_all("tr"):
        hucreler = [td.get_text(" ", strip=True) for td in satir.find_all("td")]
        if len(hucreler) >= 8:
            kod_eslesme = re.match(r"^([A-Z0-9]{3})\b", hucreler[0])
            if kod_eslesme:
                kod = kod_eslesme.group(1)
                fiyat = sayi_temizle(hucreler[3])
                g1a = sayi_temizle(hucreler[4])
                g3a = sayi_temizle(hucreler[5])
                g1y = sayi_temizle(hucreler[8]) if len(hucreler) > 8 else None
                if fiyat is not None:
                    guncel_harita[kod] = {
                        "price": fiyat,
                        "r1m": g1a,
                        "r3m": g3a,
                        "r1y": g1y
                    }
    return guncel_harita

def main():
    with open(JSON_DOSYASI, "r", encoding="utf-8") as f:
        veri = json.load(f)

    cekilen = verileri_cek()
    tr_saati = datetime.now(timezone(timedelta(hours=3)))
    donem = "Sabah" if tr_saati.hour < 14 else "Akşam"

    for fon in veri.get("funds", []):
        kod = fon.get("code")
        if kod in cekilen:
            yeni = cekilen[kod]
            fon["prevPrice"] = fon.get("price", yeni["price"])
            fon["price"] = yeni["price"]
            if yeni["r1m"] is not None:
                fon["returns"]["1M"] = yeni["r1m"]
            if yeni["r3m"] is not None:
                fon["returns"]["3M"] = yeni["r3m"]
            if yeni["r1y"] is not None:
                fon["returns"]["1Y"] = yeni["r1y"]

            gecmis = fon.setdefault("history", [])
            gecmis.append(yeni["price"])
            if len(gecmis) > 30:
                fon["history"] = gecmis[-30:]

    veri["lastUpdated"] = f"{tr_saati.strftime('%d.%m.%Y')} ({donem})"

    with open(JSON_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
