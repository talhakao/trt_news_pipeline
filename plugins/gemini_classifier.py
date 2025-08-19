\
import os
import google.generativeai as genai

CATEGORIES = [
    "Siyaset", "Ekonomi", "Spor", "Teknoloji", "Kültür",
    "Sağlık", "Dünya", "Savunma", "Eğitim", "Diğer"
]

SYSTEM_PROMPT = (
    "Aşağıdaki haber başlık+özet metnini en uygun TEK bir kategori ile etiketle.\n"
    f"Kategoriler: {', '.join(CATEGORIES)}\n"
    "Sadece kategori adını döndür. Açıklama, gerekçe veya başka metin ekleme."
)

def _build_prompt(title, summary):
    text = (summary or "").strip()
    content = f"Başlık: {title}\nÖzet: {text}"
    return f"{SYSTEM_PROMPT}\n\nHaber:\n{content}"

def init_gemini():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY env değişkeni yok.")
    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-1.5-flash")

def classify_batch(news_list):
    """
    Input: [{'title','summary','published_at','url','section'}...]
    Output: aynı kayıtların 'category' alanı eklenmiş hali
    """
    model = init_gemini()
    out = []
    for item in news_list:
        title = item.get("title", "")
        summary = item.get("summary", "")
        try:
            prompt = _build_prompt(title, summary)
            resp = model.generate_content(prompt)
            cat_raw = (getattr(resp, "text", "") or "").strip()
            category = cat_raw if cat_raw in CATEGORIES else "Diğer"
        except Exception:
            category = "Diğer"

        enriched = dict(item)
        enriched["category"] = category
        out.append(enriched)
    return out
