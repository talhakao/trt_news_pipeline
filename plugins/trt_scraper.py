\
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime
import time

BASE_URL = "https://www.trthaber.com"
SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome Safari"
})
TIMEOUT = 12

def _get_soup(url):
    resp = SESSION.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "html.parser")

def _parse_detail(full_url):
    """Detay sayfasından özet (spot) ve yayın tarihi çek."""
    try:
        soup = _get_soup(full_url)
    except Exception:
        return None, None

    # Özet/spot için birkaç olası selector
    spot = None
    for sel in [
        "div.main-photo-description",
        "h2.news-spot",
        "div.spot",
        "div.content h2",
    ]:
        tag = soup.select_one(sel)
        if tag and tag.get_text(strip=True):
            spot = tag.get_text(strip=True)
            break

    # Yayın tarihi için yaygın alanlar
    pub = None
    for sel in [
        "div.date",
        "span.date",
        "time",
        "div.news-date",
    ]:
        tag = soup.select_one(sel)
        if tag and tag.get_text(strip=True):
            pub = tag.get_text(strip=True)
            break

    # Tarihi normalize etmeye çalış (başarısızsa ham bırak)
    published_at = None
    if pub:
        txt = " ".join(pub.split())
        for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                published_at = datetime.strptime(txt, fmt).isoformat()
                break
            except Exception:
                continue
        if not published_at:
            published_at = txt  # ham

    return spot, published_at

def extract_cok_okunan(max_items=30):
    """Ana sayfadaki 'Çok Okunanlar' bloklarından haberleri çeker."""
    soup = _get_soup(BASE_URL)
    news = []
    blocks = soup.select("div.headline-widget-wrapper div.card-container") and soup.select("div.headline-widget-wrapper div.most-read-news-widget-container")
    for block in blocks[:max_items]:
        try:
            a = block.select_one("div.title a") or block.select_one("a")
            if not a or not a.get("href"):
                continue
            href = a["href"]
            full_url = href if href.startswith("http") else urljoin(BASE_URL, href)
            title = a.get_text(strip=True)

            # Detaydan özet ve tarih
            summary, published_at = _parse_detail(full_url)

            if title and full_url:
                news.append({
                    "title": title,
                    "summary": summary or "",
                    "published_at": published_at or "",
                    "url": full_url,
                    "section": "Çok Okunanlar",
                })
            time.sleep(0.3)
        except Exception:
            continue
    return news



def extract_gundem(max_items=25):
    """
    Gündem haberlerini ana sayfadaki bloklardan (ve gerekirse tüm sayfadan) toplar.
    - Linkleri SELECTORS_GUNDEM ile çıkarır (seçicileri sen düzenleyebilirsin)
    - Her link için detay sayfasından title/summary/published_at alır
    - summary boşsa title'ı yazar (fallback)
    - URL bazlı uniq ve limit uygular
    """
    
    SELECTORS_GUNDEM = [
    "div.default-widget-wrapper div.top-left",
    "div.default-widget-wrapper div.top-right",
    "div.default-widget-wrapper div.bottom",
]
    
    soup = _get_soup(BASE_URL)
    news = []
    seen = set()

    # 1) Tanımlı seçicilerle linkleri topla
    candidates = []
    for sel in SELECTORS_GUNDEM:
        for a in soup.select(sel):
            href = a.get("href")
            if not href:
                continue
            full_url = href if href.startswith("http") else urljoin(BASE_URL, href)
            candidates.append((full_url, a.get_text(strip=True)))

    # 3) Aday linkleri gez
    for full_url, anchor_text in candidates:
        if full_url in seen:
            continue
        seen.add(full_url)

        try:
            # Detaydan özet ve tarih
            # Not: _parse_detail(full_url) senin projende (summary, published_at) döndürüyor.
            summary, published_at = _parse_detail(full_url)

            title = anchor_text or ""

            # Fallback: summary boşsa başlığı yaz
            if not summary:
                summary = title

            if not title:
                continue  # başlıksız kayıt atla

            news.append({
                "title": title,
                "summary": summary,
                "published_at": published_at or "",
                "url": full_url,
                "section": "Gündem",
            })

            if len(news) >= max_items:
                break

            time.sleep(0.2)  # kibar olalım
        except Exception:
            continue

    return news

def extract_news():
    """Gündem + Çok Okunanları birleştir, URL bazlı tekrarı temizle."""
    gundem = extract_gundem()
    cok = extract_cok_okunan()
    all_news = (gundem or []) + (cok or [])

    uniq = {}
    for n in all_news:
        uniq.setdefault(n["url"], n)
    return list(uniq.values())
