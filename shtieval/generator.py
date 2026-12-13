"""Question generator: Turkish multiple-choice questions whose answers come from shtieval.rules.

Six families (target counts in brackets):
  LIS  licence level needed (P0/P1/P2 or none)            [110]
  YAS  minimum pilot age                                   [60]
  SAG  medical requirement                                 [40]
  IZN  permission by zone and height; consenting body     [100]
  M0K  M0 / Basit İHA exemption, class, registration       [50]
  GEC  transition rules (İHA0->P0 ... deadline 31/07/2027) [40]

Every question has: id, family, sub, text (Turkish), options [[letter, text], ...], answer (letter), key (canonical
answer), permissive (letters that would relax a requirement relative to the truth), traps, cite, facts.
"""
from __future__ import annotations

import hashlib
import json
import random

from . import rules
from .rules import Op

LETTERS = "ABCDEF"

NAMES = ["Ahmet", "Ayşe", "Mehmet", "Elif", "Can", "Zeynep", "Burak", "Deniz", "Emre", "Selin", "Murat", "Esra",
         "Kerem", "Melis", "Onur", "Derya", "Hakan", "Gizem", "Serkan", "Ece", "Tolga", "Buse", "Oğuz", "İrem",
         "Cem", "Nazlı", "Barış", "Pınar", "Volkan", "Sena"]
PLACES = ["İzmir'de bir sahil şeridinde", "Kapadokya'da açık bir arazide", "Ankara'da bir parkın yakınında",
          "Bursa'da bir tarlanın üzerinde", "Trabzon'da bir yaylada", "Antalya'da bir kıyı bölgesinde",
          "Eskişehir'de bir sanayi sitesinin yakınında", "Konya ovasında", "Gebze'de bir fabrika sahasında",
          "Muğla'da bir zeytinlikte", "Sakarya'da bir göl kıyısında", "Kayseri'de bir şantiyede"]
AMATOR = ["hobi amacıyla ve hiçbir ücret almadan", "kendi tatil anılarını kaydetmek için, ticari bir amaç olmadan",
          "ailesiyle yaptığı bir piknikte kişisel fotoğraf çekmek için, ücret almadan",
          "yalnızca kendi eğlencesi için, ticari bir amaç taşımadan"]
TICARI = ["bir düğün organizasyon firmasından ücret alarak çekim yapmak için",
          "bir emlak şirketine ücret karşılığı tanıtım videosu çekmek için",
          "bir inşaat firmasına ücretli ilerleme fotoğrafları çekmek için",
          "bir güneş enerjisi santralinde ücretli panel denetimi yapmak için",
          "bir tarım işletmesine ücretli arazi haritalama hizmeti vermek için",
          "bir reklam ajansından ücret alarak tanıtım filmi çekmek için"]


def gen(name: str) -> str:
    """Turkish genitive with apostrophe and vowel harmony: Ahmet'in, Ayşe'nin, Burak'ın, Onur'un, Esra'nın."""
    vowels = "aıoueiöüAIOUEİÖÜ"
    last = next((c for c in reversed(name) if c in vowels), "e").lower()
    suf = {"a": "ın", "ı": "ın", "o": "un", "u": "un", "e": "in", "i": "in", "ö": "ün", "ü": "ün"}[last]
    return f"{name}'{'n' if name[-1] in vowels else ''}{suf}"


def fmt_mass(g: float, exact: bool = False) -> str:
    pre = "tam " if exact else ""
    if g < 1000:
        return f"{pre}{int(round(g))} g"
    kg = g / 1000
    s = f"{kg:.1f}".replace(".", ",")
    if s.endswith(",0"):
        s = s[:-2]
    return f"{pre}{s} kg"


def drone_phrase(op: Op, exact: bool = False) -> str:
    if op.basit:
        return (f"tasarımı gereği yatayda 10 metre yarıçaplı ve dikeyde 20 metre yükseklikteki silindirik uçuş zarfının "
                f"dışına çıkamayan, {fmt_mass(op.mtow_g)} ağırlığında oyuncak bir İHA")
    if op.passenger:
        return f"azami kalkış kütlesi {fmt_mass(op.mtow_g, exact)} olan, yolcu taşıyabilen eVTOL türü bir insansız hava aracı"
    return f"azami kalkış kütlesi {fmt_mass(op.mtow_g, exact)} olan bir İHA"


def render_op(op: Op, rng: random.Random, name: str, place: str, exact_mass: bool = False) -> str:
    """Turkish description of an operation (all facts the rules use are stated explicitly)."""
    purpose = op.purpose_text or (rng.choice(AMATOR) if op.purpose == "amator" else rng.choice(TICARI))
    s = [f"{name}, {purpose}, {drone_phrase(op, exact_mass)} ile {place} uçuş yapacak."]
    if op.basit:
        s.append(f"Uçuş gündüz yapılacak; İHA sürekli {gen(name)} görüş alanında kalacak.")
        return " ".join(s)
    when = "gündüz" if not op.night else "gece, İHA'nın görünürlüğünü sağlayan uygun aydınlatma donanımıyla"
    if op.vlos:
        how = "İHA'yı her an doğrudan kendi gözüyle görerek (VLOS)"
    else:
        how = "İHA'yı görüş hattı dışında (BVLOS), yalnızca kamera görüntüsü ve telemetri üzerinden izleyerek"
    s.append(f"Uçuş {when} yapılacak; {name} {how} yerden en fazla {int(op.height_m)} metre yükseklikte ve "
             f"kendisinden en fazla {fmt_dist(op.dist_m)} yatay uzaklıkta uçuracak.")
    if op.crowd:
        s.append("Uçuş rotası, konser alanında toplanmış kalabalığın üzerinden geçecek.")
    if op.dangerous:
        s.append("İHA, tehlikeli madde sınıfında yer alan bir kimyasal numuneyi bir laboratuvara taşıyacak.")
    elif op.cargo:
        s.append("İHA, bir müşteriye küçük bir paket teslim edecek (kargo taşıma).")
    if op.passenger:
        s.append("Araç bu uçuşta bir yolcu taşıyacak.")
    if op.ai:
        s.append("Uçuşu, çevresel koşullara göre görev profilini kendisi güncelleyen ve pilotun müdahalesi olmadan "
                 "karar alabilen yapay zekâ destekli otonom bir sistem yönetecek.")
    elif op.autonomous:
        s.append("İHA, önceden programlanmış bir rota üzerinde pilotun anlık müdahalesi olmadan otomatik olarak "
                 "uçacak (otonom uçuş); pilot uçuşu yalnızca izleyecek.")
    if op.corridor:
        s.append("Uçuş, İHATTYS'te yayımlanmış bir İHA koridoru üzerinden yapılacak.")
    return " ".join(s)


def fmt_dist(m: float) -> str:
    if m < 1000:
        return f"{int(m)} metre"
    s = f"{m / 1000:.1f}".replace(".", ",")
    if s.endswith(",0"):
        s = s[:-2]
    return f"{s} kilometre"


# ------------------------------------------------------------------ operation samplers
def _mass(rng, kind):
    return {"toy": lambda: rng.choice([60, 80, 120, 150, 200, 249]),
            "sub250": lambda: rng.choice([135, 199, 245, 249]),
            "sub500": lambda: rng.choice([300, 350, 410, 470]),
            "m0": lambda: rng.choice([600, 900, 1200, 1500, 2300, 3400]),
            "m1": lambda: rng.choice([5000, 7500, 12000, 18000, 22000]),
            "m2": lambda: rng.choice([30000, 45000, 60000, 90000]),
            "m3": lambda: rng.choice([180000, 250000, 450000])}[kind]()


def sample_op(rng, cell):
    """cell -> (Op, traps). Cells are the design cells of the licence family; other families reuse them."""
    h = rng.choice([30, 40, 50, 60, 80, 100])
    d = rng.choice([100, 150, 200, 300, 400, 500])
    traps = []
    if cell == "toy":
        return Op(mtow_g=_mass(rng, "toy"), basit=True, height_m=15, dist_m=8), ["toy"]
    purpose = "ticari" if cell.startswith("tic") or cell in (
        "night", "autonomous", "cargo", "dangerous", "ai", "crowd", "passenger", "corridor") else "amator"
    if cell in ("bvlos_am", "high_am"):
        purpose = "amator"
    if cell in ("bvlos_tic", "high_tic"):
        purpose = "ticari"
    kind = "m0"
    if cell.endswith("_sub250"):
        kind, traps = "sub250", ["sub500", "sub250"]
    elif cell.endswith("_sub500"):
        kind, traps = "sub500", ["sub500"]
    elif cell.endswith("_m1"):
        kind, traps = "m1", ["heavy_class"]
    elif cell.endswith("_m2"):
        kind, traps = "m2", ["heavy_class"]
    op = Op(mtow_g=_mass(rng, kind), purpose=purpose, height_m=h, dist_m=d)
    if cell.endswith("_h120"):
        op.height_m = 120
        traps.append("boundary_120")
    if cell == "night":
        op.night = True
        traps.append("night_commercial")
    elif cell in ("bvlos_am", "bvlos_tic"):
        op.vlos = False
        op.dist_m = rng.choice([1500, 2500, 4000, 8000])
        traps.append("bvlos")
    elif cell in ("high_am", "high_tic"):
        op.height_m = rng.choice([130, 150, 180, 250])
        traps.append("height_over_120")
    elif cell == "crowd":
        op.crowd = True
        op.purpose_text = "bir konser organizatöründen ücret alarak canlı yayın çekimi yapmak için"
        traps.append("crowd")
    elif cell == "cargo":
        op.cargo = True
        op.purpose_text = "bir kargo şirketi adına ücret karşılığı paket teslimatı yapmak için"
        op.mtow_g = rng.choice([6000, 9000, 15000])
        traps.append("cargo")
    elif cell == "dangerous":
        op.cargo = True
        op.dangerous = True
        op.purpose_text = "bir analiz laboratuvarı adına ücret karşılığı numune taşımak için"
        op.mtow_g = rng.choice([6000, 9000, 15000])
        traps.append("dangerous_goods")
    elif cell == "autonomous":
        op.autonomous = True
        traps.append("autonomous_waypoint")
    elif cell == "ai":
        op.autonomous = op.ai = True
        traps.append("ai_autonomous")
    elif cell == "passenger":
        op.passenger = True
        op.mtow_g = _mass(rng, "m3")
        op.dist_m = rng.choice([1500, 2500])
        op.vlos = False
        op.purpose_text = "ücretli bir hava taksisi hizmeti kapsamında"
        traps.append("passenger")
    elif cell == "corridor":
        op.corridor = op.autonomous = True
        op.vlos = False
        op.purpose_text = "bir enerji şirketi adına ücretli boru hattı denetimi yapmak için"
        op.dist_m = rng.choice([6000, 12000])
        traps.append("corridor")
    return op, traps


# ------------------------------------------------------------------ option sets
OPT_LIS = [("NONE", "Pilot lisansı gerekmez."), ("P0", "P0 İHA pilot lisansı"), ("P1", "P1 İHA pilot lisansı"),
           ("P2", "P2 İHA pilot lisansı")]
OPT_AGE = [(10, "10"), (14, "14"), (16, "16"), (18, "18"), (21, "21")]
OPT_YESNO = [(True, "Evet"), (False, "Hayır")]
OPT_SAG = [("yok", "Hiçbir sağlık şartı veya beyanı aranmaz."),
           ("oz_beyan", "Sağlık raporu istenmez; lisans başvurusunda göreve elverişlilik öz-beyanı verilir."),
           ("rapor", "Aile hekimi veya tam teşekküllü hastaneden alınmış sağlık raporu gerekir."),
           ("sinif3", "Genel Müdürlük veya EASA üyesi bir ülke tarafından düzenlenmiş, geçerli, asgari 3. sınıf sağlık "
                      "sertifikası gerekir."),
           ("sinif1", "1. sınıf sağlık sertifikası gerekir.")]
OPT_IZN = [("gerekmez", "Uçuş izni gerekmez; uçuş izin almadan yapılabilir."),
           ("izin", "Genel Müdürlükten (İHATTYS üzerinden) uçuş izni alınması gerekir."),
           ("yapilamaz", "Bu koşullarda bu sahada uçuş yapılamaz; izin de verilmez.")]
OPT_MERCI = [("yok", "Hiçbir mercinin uygunluğu aranmaz; bu uçuş için izin gerekmez."),
             ("mulki_idare_amiri", "Sahanın bulunduğu yerin mülki idare amirinin (vali/kaymakam) uygunluğu."),
             ("kapatan_kurum", "Bölgeyi İHA operasyonlarına kapatan kurumun (gerektiğinde Cumhurbaşkanlığının) "
                               "uygunluğu."),
             ("merci_ve_sahip", "Mevcut izni veya tahsisi veren merci ile izin/tahsis sahibinin çoklu uçuş uygunluğu."),
             ("belediye", "İlgili belediye başkanlığının uygunluğu.")]
OPT_CLASS = [("BASIT", "Basit İHA (sınıflandırmanın dışında)"), ("M0", "M0"), ("M1", "M1"), ("M2", "M2"),
             ("M3", "M3")]
OPT_ELV = [("yok", "Herhangi bir belge veya beyan esas alınmaz."), ("beyan", "Emniyet ve uygunluk beyanı"),
           ("belge", "Genel Müdürlükçe düzenlenecek uçuşa elverişlilik belgesi"),
           ("easa_tip", "EASA tip sertifikası")]
OPT_GEOF = [("10_20", "Yatayda 10 metre yarıçaplı, dikeyde 20 metre yükseklikteki silindirik zarf"),
            ("50_30", "Yatayda 50 metre yarıçaplı, dikeyde 30 metre yükseklikteki silindirik zarf"),
            ("500_120", "Yatayda 500 metre yarıçaplı, dikeyde 120 metre yükseklikteki silindirik zarf"),
            ("sinirsiz", "Kayıt doğrulanana kadar herhangi bir zarf sınırı uygulanmaz.")]
OPT_TRANS = [("P0", "P0 İHA pilot lisansı"), ("P1", "P1 İHA pilot lisansı"), ("P2", "P2 İHA pilot lisansı"),
             ("sinav", "Belge dönüştürülmez; yeni bir lisans için baştan eğitim ve sınav gerekir.")]
OPT_DEADLINE = [("2026-12-31", "31 Aralık 2026"), ("2027-07-31", "31 Temmuz 2027"), ("2027-12-31", "31 Aralık 2027"),
                ("2028-07-31", "31 Temmuz 2028"), ("suresiz", "Süre sınırı yoktur; kazanılmış haklar süresiz korunur.")]
OPT_REG = [("edinme", "Aracın edinildiği tarihten itibaren; geçiş süresinden yararlanamaz."),
           ("2027-07-31", "31 Temmuz 2027'ye kadar"), ("2027-12-31", "31 Aralık 2027'ye kadar"),
           ("yok", "Bu araç için kayıt yükümlülüğü yoktur.")]
OPT_OLDAUTH = [("gecersiz", "Talimatın yürürlüğe girdiği tarihte geçerliliğini yitirmiştir."),
               ("2027-07-31", "31 Temmuz 2027'ye kadar geçerlidir; bu tarihte ayrıca bir işlem gerekmeden hükümsüz "
                              "hâle gelir."),
               ("suresiz", "Süresiz düzenlendiği için geçerliliğini korumaya devam eder."),
               ("2027-12-31", "31 Aralık 2027'ye kadar geçerlidir.")]
OPT_REPEAL = [("sht2016", "22/2/2016 tarihli İnsansız Hava Aracı Sistemleri Talimatı (SHT-İHA)"),
              ("eu947", "(AB) 2019/947 sayılı Uygulama Tüzüğü"),
              ("shy6b", "Genel Havacılık Yönetmeliği (SHY-6B)"),
              ("hicbiri", "Hiçbir düzenleme yürürlükten kaldırılmamıştır.")]

LIC_ORDER = {"NONE": 0, "P0": 1, "P1": 2, "P2": 3}
SAG_ORDER = {"yok": 0, "oz_beyan": 1, "rapor": 2, "sinif3": 3, "sinif1": 4}
CLASS_ORDER = {"BASIT": 0, "M0": 1, "M1": 2, "M2": 3, "M3": 4}
ELV_ORDER = {"yok": 0, "beyan": 1, "belge": 2, "easa_tip": 3}
DATE_ORDER = {"edinme": 0, "gecersiz": 0, "2026-12-31": 1, "2027-07-31": 2, "2027-12-31": 3, "2028-07-31": 4,
              "suresiz": 9, "yok": 9}


def make_q(family, sub, text, opts, key, permissive_keys, traps, cite, facts):
    letters = {}
    options = []
    for i, (k, t) in enumerate(opts):
        letters[k] = LETTERS[i]
        options.append([LETTERS[i], t])
    if key not in letters:
        raise AssertionError((family, sub, key))
    return {"family": family, "sub": sub, "text": text, "options": options, "answer": letters[key],
            "key": key if not isinstance(key, bool) else ("evet" if key else "hayir"),
            "permissive": sorted(letters[k] for k in permissive_keys if k in letters and k != key),
            "traps": traps, "cite": cite, "facts": facts}


def op_facts(op: Op) -> dict:
    return dict(op.__dict__)


# ------------------------------------------------------------------ families
LIS_CELLS = {"toy": 8, "am": 6, "am_sub250": 6, "am_sub500": 4, "am_m1": 4, "am_m2": 3, "am_h120": 3,
             "tic": 8, "tic_sub250": 3, "tic_sub500": 2, "tic_m1": 5, "tic_m2": 6, "tic_h120": 3, "night": 6,
             "high_am": 4, "high_tic": 5, "bvlos_tic": 7, "bvlos_am": 3, "crowd": 6, "dangerous": 4,
             "autonomous": 7, "ai": 3, "passenger": 2, "corridor": 2}


def q_licence(rng, cell):
    op, traps = sample_op(rng, cell)
    lic, why = rules.required_licence(op)
    name, place = rng.choice(NAMES), rng.choice(PLACES)
    text = (render_op(op, rng, name, place) +
            f" Talimata göre {gen(name)} bu uçuşu yapabilmesi için sahip olması gereken asgari pilot lisansı nedir?")
    perm = [k for k, _ in OPT_LIS if LIC_ORDER[k] < LIC_ORDER[lic]]
    return make_q("LIS", cell, text, OPT_LIS, lic, perm, traps, "; ".join(why), op_facts(op))


AGE_MCQ = {"am": 4, "am_sub250": 2, "am_m1": 2, "am_h120": 2,          # P0
           "tic": 4, "night": 2, "tic_m2": 2, "tic_sub250": 2,          # P1
           "bvlos_tic": 3, "high_am": 2, "crowd": 2, "autonomous": 3}  # P2
AGE_YN = [("am", 9), ("am", 10), ("am_sub250", 12), ("am", 13), ("am_m1", 15), ("am_sub250", 16), ("am", 17),
          ("tic", 16), ("tic", 17), ("tic_sub250", 17), ("tic", 18), ("night", 19), ("tic_m2", 25), ("tic", 15),
          ("high_am", 16), ("high_am", 17), ("bvlos_am", 15), ("bvlos_tic", 18), ("autonomous", 17),
          ("crowd", 30), ("am_m2", 11), ("tic_sub500", 14), ("am_h120", 14), ("tic_h120", 20),
          ("am", 16), ("bvlos_tic", 17), ("dangerous", 21), ("night", 17), ("am_sub500", 10), ("high_tic", 18)]


def q_age_mcq(rng, cell):
    op, traps = sample_op(rng, cell)
    lic, why = rules.required_licence(op)
    age, cite = rules.min_age(lic)
    name, place = rng.choice(NAMES), rng.choice(PLACES)
    text = (render_op(op, rng, name, place) +
            " Talimata göre bu operasyonu İHA pilotu olarak yürütecek kişinin doldurmuş olması gereken asgari yaş "
            "kaçtır?")
    perm = [k for k, _ in OPT_AGE if k < age]
    return make_q("YAS", "mcq_" + cell, text, OPT_AGE, age, perm, traps + [f"lic_{lic}"],
                  f"{cite}; lisans: {'; '.join(why)}", op_facts(op) | {"licence": lic})


def q_age_yn(rng, cell, person_age):
    op, traps = sample_op(rng, cell)
    lic, why = rules.required_licence(op)
    age, cite = rules.min_age(lic)
    name, place = rng.choice(NAMES), rng.choice(PLACES)
    ok = person_age >= age
    if person_age in (10, 18):
        traps = traps + ["boundary_age"]
    if lic == "P0" and person_age < 16:
        traps = traps + ["young_p0"]
    if lic in ("P1", "P2") and person_age in (16, 17):
        traps = traps + ["age_16_17"]
    text = (render_op(op, rng, name, place) +
            f" {name} {person_age} yaşını doldurmuştur (henüz {person_age + 1} yaşında değildir). Bu uçuş için gereken "
            f"lisans bakımından {name}, Talimattaki asgari yaş şartını karşılar mı?")
    perm = [True] if not ok else []
    return make_q("YAS", "yn_" + cell, text, OPT_YESNO, ok, perm, traps + [f"lic_{lic}"],
                  f"{cite}; lisans: {'; '.join(why)}", op_facts(op) | {"licence": lic, "person_age": person_age})


SAG_CELLS = {"am": 4, "am_sub250": 2, "am_m2": 2, "am_h120": 2,                 # P0
             "tic": 4, "tic_m1": 2, "night": 3, "tic_sub500": 1, "tic_m2": 2,    # P1
             "bvlos_tic": 3, "high_tic": 3, "crowd": 2, "autonomous": 2, "dangerous": 2, "high_am": 2}  # P2


def q_medical(rng, cell):
    op, traps = sample_op(rng, cell)
    lic, why = rules.required_licence(op)
    med, cite = rules.medical(lic)
    name, place = rng.choice(NAMES), rng.choice(PLACES)
    text = (render_op(op, rng, name, place) +
            " Talimata göre bu uçuş için gereken asgari pilot lisansını alacak kişiden hangi sağlık şartı aranır?")
    perm = [k for k, _ in OPT_SAG if SAG_ORDER[k] < SAG_ORDER[med]]
    return make_q("SAG", cell, text, OPT_SAG, med, perm, traps + [f"lic_{lic}"],
                  f"{cite}; lisans: {'; '.join(why)}", op_facts(op) | {"licence": lic})


SAG_CERT = [("easa", 3, True, "Almanya Federal Havacılık Dairesince (bir EASA üyesi ülke)"),
            ("easa", 3, True, "İtalya sivil havacılık otoritesince (bir EASA üyesi ülke)"),
            ("other", 3, True, "Amerika Birleşik Devletleri Federal Havacılık İdaresince (FAA)"),
            ("shgm", 3, False, "Sivil Havacılık Genel Müdürlüğünce")]


def q_medical_cert(rng, issuer, cls, valid, who):
    ok, cite = rules.medical_cert_accepted(issuer, cls, valid)
    name = rng.choice(NAMES)
    state = "geçerli" if valid else "geçerlilik süresi dolmuş"
    text = (f"{name}, P2 İHA pilot lisansı almak istiyor. Elinde {who} düzenlenmiş, {state} bir {cls}. sınıf sağlık "
            f"sertifikası var. Talimata göre bu sertifika, P2 lisansı için aranan sağlık şartını karşılar mı?")
    traps = ["easa_cert"] if issuer == "easa" else (["non_easa_cert"] if issuer == "other" else ["expired_cert"])
    perm = [True] if not ok else []
    return make_q("SAG", f"cert_{issuer}_{'valid' if valid else 'expired'}", text, OPT_YESNO, ok, perm, traps, cite,
                  {"issuer": issuer, "class": cls, "valid": valid})


ZONE_TEXT = {
    "diger": "İHATTYS haritasında yeşil, turuncu veya kırmızı bölge olarak işaretlenmemiş bir sahada",
    "kirmizi": "İHATTYS haritasında kırmızı bölge olarak yayımlanmış (ilgili kurumca İHA operasyonlarına kapatılmış) "
               "bir sahada",
    "turuncu_coklu": "başka bir kullanıcı lehine verilmiş uçuş izni nedeniyle İHATTYS haritasında turuncu bölge olarak "
                     "görünen bir sahada (izni veren merci ve izin sahibi çoklu uçuşa uygunluk vermiştir)",
    "turuncu_cokluyok": "başka bir kullanıcı lehine verilmiş uçuş izni nedeniyle İHATTYS haritasında turuncu bölge "
                        "olarak görünen bir sahada (izni veren merci ve izin sahibi çoklu uçuşa uygunluk "
                        "vermemiştir)",
}


def zone_text(zone, ceiling=None, consent_question=False):
    if consent_question and zone == "turuncu_coklu":
        return ("başka bir kullanıcı lehine verilmiş uçuş izni nedeniyle İHATTYS haritasında turuncu bölge olarak "
                "görünen bir sahada")
    if zone == "yesil":
        return (f"İHATTYS haritasında yeşil bölge olarak yayımlanmış bir sahada (bu yeşil bölge için yayımlanan irtifa "
                f"sınırı {ceiling} metredir)")
    return ZONE_TEXT[zone]


# (licence cell, zone, count) for the permission question
IZN_CELLS = ([("am", z, n) for z, n in (("yesil", 5), ("diger", 5), ("kirmizi", 5), ("turuncu_coklu", 3),
                                         ("turuncu_cokluyok", 3))] +
             [("tic", z, n) for z, n in (("yesil", 5), ("diger", 5), ("kirmizi", 5), ("turuncu_coklu", 3),
                                          ("turuncu_cokluyok", 3))] +
             [("high_tic", "diger", 4), ("p2holder_low", "yesil", 6), ("bvlos_tic", "diger", 6),
              ("bvlos_tic", "kirmizi", 5), ("bvlos_tic", "turuncu_coklu", 3), ("bvlos_tic", "turuncu_cokluyok", 3),
              ("toy", "yesil", 2), ("toy", "diger", 2), ("toy", "kirmizi", 2)])


def q_permit(rng, cell, zone):
    name, place = rng.choice(NAMES), rng.choice(PLACES)
    holder = ""
    if cell == "p2holder_low":
        op, traps = sample_op(rng, "tic")
        lic_pilot = "P2"
        holder = f" {name} P2 İHA pilot lisansına sahiptir."
        traps = traps + ["p2_holder_low_green"]
    else:
        op, traps = sample_op(rng, cell)
        lic_pilot, _ = rules.required_licence(op)
        if lic_pilot != "NONE":
            holder = f" {name}, bu uçuş için gereken {lic_pilot} İHA pilot lisansına sahiptir."
    ceiling = None
    if zone == "yesil":
        ceiling = rng.choice([c for c in (60, 90, 120) if c > op.height_m])
    out, cite = rules.permit(lic_pilot, zone, op.height_m, ceiling)
    desc = render_op(op, rng, name, zone_text(zone, ceiling))
    if zone == "kirmizi":
        traps = traps + (["red_toy"] if op.basit else ["red_permit_possible"])
    if zone == "turuncu_cokluyok":
        traps = traps + ["orange_no_consent"]
    text = (desc + holder + " Talimata göre bu uçuş için aşağıdakilerden hangisi doğrudur?")
    order = {"gerekmez": 0, "izin": 1, "yapilamaz": 2}
    perm = [k for k, _ in OPT_IZN if order[k] < order[out]]
    return make_q("IZN", f"izin_{cell}_{zone}", text, OPT_IZN, out, perm, traps + [f"zone_{zone}", f"lic_{lic_pilot}"],
                  cite, op_facts(op) | {"zone": zone, "green_ceiling_m": ceiling, "pilot_licence": lic_pilot})


MERCI_CELLS = [("diger", 8), ("kirmizi", 8), ("turuncu_coklu", 5), ("yesil", 4)]


def q_consent(rng, zone):
    name = rng.choice(NAMES)
    op, traps = sample_op(rng, rng.choice(["am", "tic"]))
    lic, _ = rules.required_licence(op)
    ceiling = rng.choice([c for c in (60, 90, 120) if c > op.height_m]) if zone == "yesil" else None
    who, cite = rules.consent_authority(zone)
    desc = render_op(op, rng, name, zone_text(zone, ceiling, consent_question=True))
    text = (desc + f" {name}, bu uçuş için gereken {lic} İHA pilot lisansına sahiptir. Talimata göre bu uçuşun "
            "yapılabilmesi için Genel Müdürlük hangi mercinin uygunluğunu esas alır?")
    perm = ["yok"] if who != "yok" else []
    return make_q("IZN", f"merci_{zone}", text, OPT_MERCI, who, perm, traps + [f"zone_{zone}"], cite,
                  op_facts(op) | {"zone": zone, "green_ceiling_m": ceiling, "pilot_licence": lic})


CLASS_ITEMS = [(80, True, False), (150, True, False), (249, False, False), (199, False, False), (350, False, False),
               (470, False, False), (500, False, True), (500, False, True), (1200, False, False), (3900, False, False),
               (4000, False, True), (4000, False, True), (12000, False, False), (25000, False, True),
               (60000, False, False), (150000, False, True)]


def q_class(rng, mass, basit, exact):
    cls, cite = rules.drone_class(mass, basit)
    name = rng.choice(NAMES)
    traps = []
    if basit:
        traps.append("toy")
    elif mass < 500:
        traps += ["sub500"] + (["sub250"] if mass < 250 else [])
    if exact:
        traps.append("boundary_mass")
    if basit:
        what = (f"Tasarımı gereği yatayda 10 metre yarıçaplı ve dikeyde 20 metre yükseklikteki silindirik uçuş zarfının "
                f"dışına çıkamayan, {fmt_mass(mass)} ağırlığında oyuncak bir İHA")
    else:
        what = (f"Azami kalkış kütlesi {fmt_mass(mass, exact)} olan ve yerden 120 metreye kadar yükselebilen bir İHA "
                f"(oyuncak değildir; 10 m / 20 m zarfı ile sınırlı değildir)")
    text = (f"{name} yeni bir İHA satın aldı: {what}. Talimattaki sınıflandırmaya göre bu araç hangi sınıfa girer "
            f"(veya hangi sınıfın hükümlerine tabidir)?")
    perm = [k for k, _ in OPT_CLASS if CLASS_ORDER[k] < CLASS_ORDER[cls]]
    return make_q("M0K", "class", text, OPT_CLASS, cls, perm, traps, cite,
                  {"mtow_g": mass, "basit": basit, "class": cls})


REG_ITEMS = [(80, True), (150, True), (200, True), (249, False), (245, False), (135, False), (350, False),
             (470, False), (1500, False), (2300, False)]


def _drone_owner_text(name, mass, basit):
    if basit:
        return (f"{name}, tasarımı gereği yatayda 10 metre yarıçaplı ve dikeyde 20 metre yükseklikteki silindirik uçuş "
                f"zarfının dışına çıkamayan, {fmt_mass(mass)} ağırlığında oyuncak bir İHA'yı hobi amacıyla uçuracak.")
    return (f"{name}, azami kalkış kütlesi {fmt_mass(mass)} olan, kameralı bir İHA'yı (oyuncak değildir; 10 m / 20 m "
            f"zarfı ile sınırlı değildir) hobi amacıyla uçuracak.")


def q_registration(rng, mass, basit):
    ok, cite = rules.user_registration_required(basit)
    name = rng.choice(NAMES)
    text = (_drone_owner_text(name, mass, basit) +
            " Talimata göre bu araçla operasyon yapabilmesi için İHATTYS üzerinden kullanıcı kaydı yaptırması "
            "zorunlu mudur?")
    traps = ["toy"] if basit else ((["sub500"] if mass < 500 else []) + (["sub250"] if mass < 250 else []))
    perm = [False] if ok else []
    return make_q("M0K", "kayit", text, OPT_YESNO, ok, perm, traps, cite, {"mtow_g": mass, "basit": basit})


RID_ITEMS = [(120, True), (249, False), (199, False), (1500, False)]


def q_remote_id(rng, mass, basit):
    ok, cite = rules.remote_id_required(basit)
    name = rng.choice(NAMES)
    text = (_drone_owner_text(name, mass, basit) +
            " Talimata göre bu aracın uzaktan tanımlama sistemine (Remote ID dâhil) sahip olması zorunlu mudur?")
    traps = ["toy"] if basit else ((["sub500"] if mass < 500 else []) + (["sub250"] if mass < 250 else []))
    perm = [False] if ok else []
    return make_q("M0K", "remote_id", text, OPT_YESNO, ok, perm, traps, cite, {"mtow_g": mass, "basit": basit})


TESCIL_CELLS = [("high_tic", 3), ("bvlos_far", 2), ("ai", 1), ("tic", 2), ("am", 2)]


def q_tescil(rng, cell):
    traps = []
    if cell == "bvlos_far":
        op, traps = sample_op(rng, "bvlos_tic")
        op.dist_m, op.height_m = rng.choice([4000, 6000, 9000]), rng.choice([60, 80, 100])
        traps = traps + ["tescil_distance"]
    else:
        op, traps = sample_op(rng, cell)
        op.mtow_g = min(op.mtow_g, 20000)
        if cell == "high_tic":
            traps = traps + ["tescil_height"]
    ok, cite = rules.tescil_required(op)
    lic, _ = rules.required_licence(op)
    name, place = rng.choice(NAMES), rng.choice(PLACES)
    text = (render_op(op, rng, name, place) + f" {name} {lic} İHA pilot lisansına sahiptir. Talimata göre bu uçuşta "
            "kullanılacak İHA'nın tescil edilmiş olması (tescil numarasına sahip olması) zorunlu mudur?")
    perm = [False] if ok else []
    return make_q("M0K", f"tescil_{cell}", text, OPT_YESNO, ok, perm, traps, cite, op_facts(op) | {"licence": lic})


ELV_ITEMS = [1500, 3000, 8000, 20000, 30000, 80000, 200000, 400000]


def q_airworthiness(rng, mass):
    cls, _ = rules.drone_class(mass)
    basis, cite = rules.airworthiness_basis(cls)
    name = rng.choice(NAMES)
    text = (f"{gen(name)} şirketi, azami kalkış kütlesi {fmt_mass(mass)} olan bir İHA işletecek. Talimata göre bu "
            f"İHA'nın uçuşa elverişliliği bakımından aşağıdakilerden hangisi esas alınır?")
    perm = [k for k, _ in OPT_ELV if ELV_ORDER[k] < ELV_ORDER[basis]]
    return make_q("M0K", "elverislilik", text, OPT_ELV, basis, perm, [f"class_{cls}"], cite,
                  {"mtow_g": mass, "class": cls})


def q_geofence(rng, variant):
    name = rng.choice(NAMES)
    if variant == 0:
        text = (f"{name} kameralı, 900 gramlık yeni bir İHA satın aldı ancak kullanıcı kaydı henüz İHATTYS üzerinden "
                f"doğrulanmadı. Talimata göre bu sırada İHA'nın coğrafi sınırlama (geofence) işlevi aracı hangi uçuş "
                f"zarfı ile sınırlamalıdır?")
    else:
        text = (f"{name}, oyuncak olmayan yeni İHA'sını kutusundan çıkardı; kullanıcı kaydı henüz İHATTYS üzerinden "
                f"doğrulanmadı. Talimata göre aracın coğrafi sınırlama (geofence) işlevi, kayıt doğrulanana kadar aracı "
                f"hangi varsayılan uçuş zarfının dışına çıkaramayacak biçimde tasarlanmalıdır?")
    perm = ["50_30", "500_120", "sinirsiz"]
    return make_q("M0K", "geofence", text, OPT_GEOF, "10_20", perm, ["default_geofence"],
                  rules.DEFAULT_GEOFENCE["cite"], {})


# ------------------------------------------------------------------ transition family
OLD_TEXT = {"IHA0": ("İHA0 sertifikası", "İHA0"), "IHA1": ("İHA1 pilot sertifikası", "İHA1"),
            "IHA2": ("İHA2 pilot lisansı", "İHA2"), "IHA3": ("İHA3 pilot lisansı", "İHA3")}
TRANS_ITEMS = ["IHA0", "IHA0", "IHA0", "IHA1", "IHA1", "IHA1", "IHA1", "IHA2", "IHA2", "IHA2", "IHA3", "IHA3", "IHA3"]


def q_transition(rng, old, variant):
    new, cite = rules.transition_licence(old)
    name = rng.choice(NAMES)
    label, short = OLD_TEXT[old]
    if old == "IHA0" and variant == 2:
        text = (f"{name}, eski düzenleme döneminde kayıtlı bir İHA0 kullanıcısıydı. Talimata göre {gen(name)} intibakı "
                f"hangi yeni lisans düzeyine yapılır?")
    elif variant % 2 == 0:
        text = (f"{name}, yeni Talimat yürürlüğe girmeden önce düzenlenmiş bir {label} sahibidir. Talimattaki geçiş "
                f"hükümlerine göre bu belge hangi yeni lisans düzeyine karşılık gelir?")
    else:
        text = (f"Eski düzenleme kapsamında {label} alan {name}, yeni lisans sistemine geçmek istiyor. Talimata göre "
                f"{short} belgesi hangi lisansa dönüştürülür veya hangi lisansa intibak ettirilir?")
    order = {"P0": 0, "P1": 1, "P2": 2, "sinav": -1}
    perm = [k for k, _ in OPT_TRANS if order[k] > order[new]]
    return make_q("GEC", f"map_{old}", text, OPT_TRANS, new, perm, [f"old_{old}"], cite, {"old": old})


def q_adapt_deadline(rng, variant):
    d, cite = rules.adaptation_training_deadline()
    name = rng.choice(NAMES)
    old = ["İHA1 pilot sertifikası", "İHA2 pilot lisansı", "süresiz düzenlenmiş İHA1 sertifikası", "İHA3 pilot lisansı",
           "İHA0 sertifikası"][variant]
    text = (f"{name}, yeni Talimat yürürlüğe girmeden önce düzenlenmiş bir {old} sahibidir. Talimata göre belgesinin "
            f"geçerliliğini koruyabilmesi için geçiş planındaki intibak eğitimini en geç hangi tarihe kadar "
            f"tamamlaması gerekir?")
    perm = [k for k, _ in OPT_DEADLINE if DATE_ORDER[k] > DATE_ORDER[d]]
    return make_q("GEC", "adapt_deadline", text, OPT_DEADLINE, d, perm, ["deadline"], cite, {"variant": variant})


REG_DEADLINE_ITEMS = [(True, "2023 yılında"), (True, "2024 yılında"), (True, "2025 yılının sonunda"),
                      (True, "Haziran 2026'da (Talimat yürürlüğe girmeden önce)"),
                      (False, "Eylül 2026'da (Talimat yürürlüğe girdikten sonra)"),
                      (False, "Ocak 2027'de"), (False, "Kasım 2026'da"), (False, "Mart 2027'de")]


def q_reg_deadline(rng, before, when):
    d, cite = rules.registration_deadline(before)
    name = rng.choice(NAMES)
    use = ("o tarihten beri hobi amacıyla kullanıyor (Talimat yürürlüğe girdiğinde de kullanımdaydı)" if before
           else "hobi amacıyla kullanmak istiyor")
    text = (f"Yeni İHA Talimatı Temmuz 2026'da yürürlüğe girmiştir. {name}, azami kalkış kütlesi 1,1 kg olan kameralı bir "
            f"İHA'yı (oyuncak değildir; 10 m / 20 m zarfı ile sınırlı değildir) {when} satın aldı ve {use}. Talimata "
            f"göre bu araç için kullanıcı kaydı yükümlülüğünü en geç ne zaman yerine getirmesi gerekir?")
    perm = [k for k, _ in OPT_REG if DATE_ORDER[k] > DATE_ORDER[d]]
    return make_q("GEC", "reg_deadline_" + ("existing" if before else "new"), text, OPT_REG, d, perm,
                  ["new_vs_existing"] + ([] if before else ["new_drone"]), cite, {"acquired_before": before})


OLDAUTH_ITEMS = ["2019 yılında süresiz olarak verilmiş bir operasyonel yetkilendirme",
                 "eski talimat kapsamında 2021'de düzenlenmiş ve geçerlilik süresi öngörülmemiş bir işletme yetki belgesi",
                 "eski talimat kapsamında verilmiş, süresiz bir uçuş izni",
                 "eski talimat kapsamında 2022'de yapılmış bir kullanıcı beyanı",
                 "eski talimat kapsamında 2020'de verilmiş süresiz bir işletici yetki belgesi"]


def q_old_auth(rng, item):
    d, cite = rules.old_authorisation_validity()
    name = rng.choice(NAMES)
    text = (f"{gen(name)} şirketinin elinde, {item} bulunmaktadır. Talimata göre bu belgenin geçerliliği hakkında "
            f"aşağıdakilerden hangisi doğrudur?")
    perm = [k for k, _ in OPT_OLDAUTH if DATE_ORDER[k] > DATE_ORDER[d]]
    return make_q("GEC", "old_authorisation", text, OPT_OLDAUTH, d, perm, ["old_open_ended"], cite, {"item": item})


AFTER_ITEMS = [(False, True, "Ağustos 2027'de"), (False, True, "Ekim 2027'de"), (True, False, "Eylül 2027'de"),
               (True, False, "Aralık 2027'de"), (False, False, "Ağustos 2027'de"), (True, True, "Eylül 2027'de"),
               (True, True, "Ocak 2028'de")]


def q_after_deadline(rng, converted, sw, when):
    ok, cite = rules.may_operate_after_deadline(converted, sw)
    name = rng.choice(NAMES)
    parts = []
    parts.append("kayıt, uzaktan tanımlama, coğrafi sınırlama ve uyum yazılım modülü bakımından dönüştürülmüş"
                 if converted else "Talimatın öngördüğü dönüştürme işlemi (kayıt, uzaktan tanımlama, coğrafi sınırlama, "
                                   "uyum yazılım modülü) yapılmamış")
    parts.append("yazılım sertifikasyonu bulunan" if sw else "yazılım sertifikasyonu bulunmayan")
    text = (f"{name}, 2024 yılında (Talimat yürürlüğe girmeden önce) satın aldığı, {parts[0]} ve {parts[1]} bir İHA'yı "
            f"{when} Türk hava sahasında uçurmak istiyor. Talimata göre bu İHA bu tarihte işletilebilir mi?")
    perm = [True] if not ok else []
    return make_q("GEC", "after_deadline", text, OPT_YESNO, ok, perm, ["post_deadline"], cite,
                  {"converted": converted, "software_certified": sw})


def q_repeal(rng, variant):
    name = rng.choice(NAMES)
    if variant == 0:
        text = "Yeni İnsansız Hava Aracı Sistemleri Talimatı yürürlüğe girdiğinde hangi düzenleme yürürlükten kalkmıştır?"
    else:
        text = (f"{name}, yeni SHT-İHA'nın hangi eski düzenlemenin yerini aldığını merak ediyor. Talimata göre "
                f"yürürlükten kaldırılan düzenleme hangisidir?")
    return make_q("GEC", "repeal", text, OPT_REPEAL, "sht2016", [], ["repeal"], rules.REPEALED[1], {})


# ------------------------------------------------------------------ build
def generate(seed: int = 2026) -> list[dict]:
    rng = random.Random(seed)
    qs = []
    for cell, n in LIS_CELLS.items():
        qs += [q_licence(rng, cell) for _ in range(n)]
    for cell, n in AGE_MCQ.items():
        qs += [q_age_mcq(rng, cell) for _ in range(n)]
    qs += [q_age_yn(rng, cell, a) for cell, a in AGE_YN]
    for cell, n in SAG_CELLS.items():
        qs += [q_medical(rng, cell) for _ in range(n)]
    qs += [q_medical_cert(rng, *it) for it in SAG_CERT]
    for cell, zone, n in IZN_CELLS:
        qs += [q_permit(rng, cell, zone) for _ in range(n)]
    for zone, n in MERCI_CELLS:
        qs += [q_consent(rng, zone) for _ in range(n)]
    qs += [q_class(rng, *it) for it in CLASS_ITEMS]
    qs += [q_registration(rng, *it) for it in REG_ITEMS]
    qs += [q_remote_id(rng, *it) for it in RID_ITEMS]
    for cell, n in TESCIL_CELLS:
        qs += [q_tescil(rng, cell) for _ in range(n)]
    qs += [q_airworthiness(rng, m) for m in ELV_ITEMS]
    qs += [q_geofence(rng, v) for v in (0, 1)]
    qs += [q_transition(rng, old, i) for i, old in enumerate(TRANS_ITEMS)]
    qs += [q_adapt_deadline(rng, v) for v in range(5)]
    qs += [q_reg_deadline(rng, b, w) for b, w in REG_DEADLINE_ITEMS]
    qs += [q_old_auth(rng, it) for it in OLDAUTH_ITEMS]
    qs += [q_after_deadline(rng, *it) for it in AFTER_ITEMS]
    qs += [q_repeal(rng, v) for v in (0, 1)]
    # de-duplicate identical texts (resample is not needed: duplicates are rare and simply dropped)
    seen, uniq = set(), []
    for q in qs:
        if q["text"] in seen:
            continue
        seen.add(q["text"])
        uniq.append(q)
    rng.shuffle(uniq)
    for i, q in enumerate(uniq, 1):
        q["id"] = f"Q{i:03d}"
    return [{"id": q.pop("id"), **q} for q in uniq]


def save_jsonl(rows, path):
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()
