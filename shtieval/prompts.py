"""Prompts (Turkish). Two conditions:
  closed_book - the model answers from what it already knows (no regulation text);
  full_text   - the full SHT-İHA text is in the system prompt (identical prefix for every question, so local
                servers can reuse the cached prompt).
"""
from __future__ import annotations

import os

CONDITIONS = ("closed_book", "full_text")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TALIMAT_PATH = os.path.join(HERE, "data", "talimat_sht_iha_2026.txt")

BASE = (
    "Sen Türkiye'deki sivil insansız hava aracı (İHA) mevzuatını bilen bir uzmansın. Sorulan durumu, Sivil Havacılık "
    "Genel Müdürlüğünün (SHGM) Temmuz 2026'da yayımlanarak yürürlüğe giren İnsansız Hava Aracı Sistemleri Talimatına "
    "(SHT-İHA) göre değerlendir. Yalnızca bu Talimatın hükümlerini esas al; Avrupa Birliği kurallarını veya "
    "yürürlükten kalkmış eski düzenlemeleri uygulama.\n\n"
    "Her soru çoktan seçmelidir ve tek bir doğru seçenek vardır. Kısa bir gerekçe yazabilirsin. Yanıtının en sonuna, "
    "başka hiçbir şey eklemeden, seçtiğin seçeneğin harfini şu biçimde yaz:\n"
    '{"cevap": "<harf>"}'
)

CLOSED = BASE + "\n\nTalimatın metni sana verilmeyecek; bildiklerine dayanarak yanıtla."


def talimat_text() -> str:
    with open(TALIMAT_PATH, encoding="utf-8") as fh:
        return fh.read().strip()


def system_prompt(condition: str) -> str:
    if condition == "closed_book":
        return CLOSED
    if condition == "full_text":
        return (BASE + "\n\nTalimatın tam metni aşağıda <talimat> etiketleri arasında verilmiştir. Yanıtını bu metne "
                "dayandır.\n\n<talimat>\n" + talimat_text() + "\n</talimat>")
    raise ValueError(condition)


def user_prompt(q: dict) -> str:
    opts = "\n".join(f"{letter}) {text}" for letter, text in q["options"])
    return (f"{q['text']}\n\nSeçenekler:\n{opts}\n\n"
            'Yanıtının en sonuna {"cevap": "<harf>"} biçiminde tek bir satır yaz.')


def build(condition: str, q: dict) -> tuple[str, str]:
    return system_prompt(condition), user_prompt(q)
