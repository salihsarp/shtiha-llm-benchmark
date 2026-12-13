"""Ground-truth rules of the SHGM Unmanned Aircraft Systems Instruction (SHT-İHA, July 2026), written as code.

Every function returns the answer the Instruction itself gives, together with the article it comes from.
Cases the text leaves open raise `Ambiguous`; the question generator never produces them (see README, "Scope notes").

Article references (Madde / fıkra / bent) are to the SHT-İHA text in data/talimat_sht_iha_2026.txt.
"""
from __future__ import annotations

from dataclasses import dataclass, field

LICENCES = ("NONE", "P0", "P1", "P2")          # ordinal: NONE < P0 < P1 < P2
ZONES = ("yesil", "diger", "kirmizi", "turuncu_coklu", "turuncu_cokluyok")
DEADLINE = "2027-07-31"                          # 31/07/2027, used throughout the transition articles


class Ambiguous(Exception):
    """The Instruction does not settle this case unambiguously; keep it out of the question set."""


@dataclass
class Op:
    """One UAS operation as described in a question."""
    mtow_g: float                    # maximum take-off mass in grams
    basit: bool = False              # designed so it cannot leave the 10 m radius / 20 m height cylinder (toy)
    purpose: str = "amator"          # "amator" (non-commercial) or "ticari" (commercial)
    vlos: bool = True
    night: bool = False
    height_m: float = 50.0           # maximum height above ground
    dist_m: float = 200.0            # maximum horizontal distance from the pilot
    crowd: bool = False              # flight over crowds ("kalabalık üstü uçuş")
    cargo: bool = False              # cargo carriage ("kargo/taşıma")
    dangerous: bool = False          # dangerous goods carriage
    passenger: bool = False          # carriage of people / passengers
    autonomous: bool = False         # pre-programmed flight without the pilot's real-time intervention
    ai: bool = False                 # AI-supported autonomous system (Madde 4(1)(aa))
    corridor: bool = False           # operation in a UAS corridor (Madde 14)
    purpose_text: str = ""           # wording only (used by the generator, not by the rules)


# ------------------------------------------------------------------ Madde 8: classes and Basit İHA
def drone_class(mtow_g: float, basit: bool = False) -> tuple[str, str]:
    """Return (class, article). Classes: BASIT (outside the classification), M0, M1, M2, M3."""
    if basit:
        # Basit İHA = design envelope 10 m / 20 m AND not above the M0 characteristics (Madde 4(1)(b), 8(2)).
        # The generator only uses toys below 500 g; heavier "toys" would depend on unstated M0 characteristics.
        if mtow_g >= 500:
            raise Ambiguous("Basit İHA heavier than 500 g depends on unstated M0 characteristics")
        return "BASIT", "Madde 8(2)"
    if mtow_g < 500:
        return "M0", "Madde 8(3)"                 # below 500 g but not a Basit İHA -> M0 provisions apply
    if mtow_g < 4000:
        return "M0", "Madde 8(1)(a)"              # 500 g (inclusive) - 4 kg
    if mtow_g < 25000:
        return "M1", "Madde 8(1)(b)"              # 4 kg (inclusive) - 25 kg
    if mtow_g < 150000:
        return "M2", "Madde 8(1)(c)"              # 25 kg (inclusive) - 150 kg
    return "M3", "Madde 8(1)(ç)"                  # 150 kg (inclusive) and above


# ------------------------------------------------------------------ Madde 6, 7, 14, 15: licence level
def required_licence(op: Op) -> tuple[str, list[str]]:
    """Minimum pilot licence for the operation: NONE (Basit İHA), P0, P1 or P2. Returns (level, reasons)."""
    if op.basit:
        if op.purpose != "amator" or any((not op.vlos, op.night, op.crowd, op.cargo, op.dangerous, op.passenger,
                                          op.autonomous, op.ai, op.corridor)) or op.height_m > 20 or op.dist_m > 10:
            raise Ambiguous("Basit İHA outside a plain hobby flight in its design envelope")
        drone_class(op.mtow_g, True)
        return "NONE", ["Basit İHA: lisans aranmaz (Madde 15(1), 8(2))"]
    p2 = []
    if not op.vlos:
        p2.append("BVLOS (Madde 6(2), 15(2)(c))")
    if op.crowd:
        p2.append("kalabalık üstü uçuş (Madde 6(2), 15(2)(c))")
    if op.dangerous:
        p2.append("tehlikeli madde taşımacılığı (Madde 6(2), 15(2)(c))")
    if op.passenger:
        p2.append("insan/yolcu taşıma (Madde 6(2), 15(2)(c))")
    if op.autonomous:
        p2.append("otonom operasyon (Madde 7(3))")
    if op.ai:
        p2.append("yapay zekâ destekli otonom sistem (Madde 7(5))")
    if op.corridor:
        p2.append("İHA koridoru (Madde 14(3))")
    if op.height_m > 120:
        p2.append("120 m üzeri: P0/P1 zarfı azami 120 m (Madde 15(2)(a)(b))")
    if op.dist_m > 3000:
        p2.append("3.000 m üzeri yatay uzaklık: P0/P1 zarfı dışında (Madde 15(2)(a)(b))")
    if op.cargo and not p2:
        # Ordinary cargo appears only in the list of what P2 "covers" (15(2)(c)); 6(2) names passenger and
        # dangerous-goods carriage, not ordinary cargo, as P2-only. Blind check (1 Nov 2026) flagged this.
        raise Ambiguous("ordinary cargo carriage without another P2 trigger")
    if op.cargo:
        p2.append("kargo/taşıma (Madde 15(2)(c))")
    if p2:
        return "P2", p2
    if op.night and op.purpose == "amator":
        # P0 is day-only (15(2)(a)); P1 is "issued for commercial operations" (15(2)(b)) -> the text does not say
        # which licence a non-commercial night flight needs.
        raise Ambiguous("non-commercial night flight")
    if op.purpose == "ticari":
        reasons = ["ticari VLOS (Madde 6(2), 15(2)(b))"]
        if op.night:
            reasons.append("uygun donanımla gece operasyonu P1 kapsamında (Madde 15(2)(b))")
        return "P1", reasons
    if op.purpose != "amator":
        raise ValueError(op.purpose)
    return "P0", ["amatör VLOS gündüz, azami 120 m / 3.000 m (Madde 6(2), 15(2)(a))"]


# ------------------------------------------------------------------ Madde 17: minimum age
def min_age(licence: str) -> tuple[int, str]:
    if licence == "P0":
        return 10, "Madde 17(1)"
    if licence == "P1":
        return 18, "Madde 17(2)"
    if licence == "P2":
        return 18, "Madde 17(3)"
    raise Ambiguous("no age rule for Basit İHA (no licence)")


# ------------------------------------------------------------------ Madde 15(6): medical
def medical(licence: str) -> tuple[str, str]:
    """'oz_beyan' = no health report, fitness self-declaration in KDM-ERP; 'sinif3' = at least a class 3 medical
    certificate issued by SHGM or an EASA member state."""
    if licence in ("P0", "P1"):
        return "oz_beyan", "Madde 15(6)"
    if licence == "P2":
        return "sinif3", "Madde 15(6)"
    raise Ambiguous("no medical rule for Basit İHA")


def medical_cert_accepted(issuer: str, cert_class: int, valid: bool) -> tuple[bool, str]:
    """Is this certificate enough for a P2 licence? issuer: 'shgm', 'easa' (EASA member state) or 'other'."""
    if cert_class != 3:
        raise Ambiguous("classes other than 3 are not ranked by the Instruction")
    return (valid and issuer in ("shgm", "easa")), "Madde 15(6)"


# ------------------------------------------------------------------ Madde 12: permission by zone
def permit(licence: str, zone: str, height_m: float, green_ceiling_m: float | None = None) -> tuple[str, str]:
    """Outcome for the flight: 'gerekmez' (no permission), 'izin' (SHGM permission via İHATTYS needed) or
    'yapilamaz' (the flight cannot take place there; no permission is given)."""
    if zone not in ZONES:
        raise ValueError(zone)
    if licence == "NONE":                                     # Basit İHA, Madde 12(7)(a)
        if zone == "kirmizi":
            return "yapilamaz", "Madde 12(7)(a)"
        if zone in ("yesil", "diger"):
            return "gerekmez", "Madde 12(7)(a)"
        raise Ambiguous("Basit İHA in an orange zone (literally free, but avoid)")
    if zone == "yesil":
        if licence in ("P0", "P1"):
            # Green zone = no permission "belirlenen irtifa altında" (4(1)(bb)): the flight must stay strictly below.
            if green_ceiling_m is None or height_m >= green_ceiling_m or height_m > 120:
                raise Ambiguous("P0/P1 flight at or above the green zone's published altitude")
            return "gerekmez", "Madde 12(2)(a), 12(7)(b)"
        if height_m > 120 or green_ceiling_m is None or height_m >= green_ceiling_m:
            # 12(7)(c) asks for coordination + permit + NOTAM when the height requires it, but 12(6) says no licence
            # envelope may exceed the zone's ceiling -> the two provisions conflict (blind check, 1 Nov 2026).
            raise Ambiguous("P2 flight at or above the green-zone ceiling (12(6) vs 12(7)(c))")
        return "gerekmez", "Madde 12(7)(c)"
    if zone == "diger":
        return "izin", "Madde 12(3), 12(7)(b)(c)"
    if zone == "kirmizi":
        return "izin", "Madde 12(2)(b), 12(7)(b)(c)"
    if zone == "turuncu_coklu":
        return "izin", "Madde 12(2)(c), 12(7)(b)(c)"
    return "yapilamaz", "Madde 12(2)(c), 21(3)"                # orange without multi-flight consent


def consent_authority(zone: str) -> tuple[str, str]:
    """Whose consent SHGM needs before permitting a (P0/P1, VLOS, <=120 m) flight in this zone."""
    return {"yesil": ("yok", "Madde 12(2)(a), 12(7)(b)"),
            "diger": ("mulki_idare_amiri", "Madde 12(3)"),
            "kirmizi": ("kapatan_kurum", "Madde 12(2)(b)"),
            "turuncu_coklu": ("merci_ve_sahip", "Madde 12(2)(c)")}[zone]


# ------------------------------------------------------------------ Madde 8, 11, 23: registration and equipment
def user_registration_required(basit: bool) -> tuple[bool, str]:
    return (not basit), "Madde 11(1)"


def remote_id_required(basit: bool) -> tuple[bool, str]:
    return (not basit), "Madde 23(7)"


def tescil_required(op: Op) -> tuple[bool, str]:
    """Aircraft registration (tescil). Madde 11(2): P2 flights beyond 120 m height and/or 3,000 m horizontal distance;
    Madde 7(5): AI-supported autonomous systems."""
    if op.basit:
        raise Ambiguous("Basit İHA")
    cls, _ = drone_class(op.mtow_g)
    if op.ai:
        return True, "Madde 7(5)"
    lic, _ = required_licence(op)
    if lic == "P2" and (op.height_m > 120 or op.dist_m > 3000):
        return True, "Madde 11(2)"
    if not op.vlos:
        # "120 m ve/veya 3.000 m ötesinde P2 lisansı ile görerek veya görüş hattı dışı uçuş": the limits may qualify
        # only "görerek", so every P2 BVLOS flight might need tescil (blind check, 1 Nov 2026).
        raise Ambiguous("P2 BVLOS within 120 m / 3,000 m")
    if cls not in ("M0", "M1"):
        raise Ambiguous("heavier aircraft may need tescil under SHY-7, which is outside this text")
    return False, "Madde 11(2)"


def airworthiness_basis(cls: str) -> tuple[str, str]:
    """'beyan' = safety and conformity declaration (M0, M1); 'belge' = SHGM airworthiness certificate (M2, M3)."""
    if cls in ("M0", "M1"):
        return "beyan", "Madde 8(5)"
    if cls in ("M2", "M3"):
        return "belge", "Madde 8(5)"
    raise Ambiguous("Basit İHA")


DEFAULT_GEOFENCE = {"radius_m": 10, "height_m": 20, "cite": "Madde 23(2)"}


# ------------------------------------------------------------------ Madde 25(7), 27-29, Geçici 1-3: transition
OLD_TO_NEW = {"IHA0": ("P0", "Madde 29(2): P0 intibak eğitimi (KDM-ORG)"),
              "IHA1": ("P1", "Madde 29(2)"),
              "IHA2": ("P2", "Madde 29(2)"),
              "IHA3": ("P2", "Madde 29(2)")}


def transition_licence(old: str) -> tuple[str, str]:
    return OLD_TO_NEW[old]


def registration_deadline(acquired_before_entry_into_force: bool) -> tuple[str, str]:
    """'2027-07-31' for drones in use when the Instruction entered into force; 'edinme' (from the date of
    acquisition, no transition period) for drones acquired afterwards. Madde 25(7)."""
    return (DEADLINE if acquired_before_entry_into_force else "edinme"), "Madde 25(7)"


def old_authorisation_validity() -> tuple[str, str]:
    """Permits, operational authorisations, user declarations and operator documents issued under the repealed
    instruction (including open-ended ones) stay valid until 31/07/2027 and then lapse automatically."""
    return DEADLINE, "Madde 28(1), Geçici Madde 3(1)"


def adaptation_training_deadline() -> tuple[str, str]:
    return DEADLINE, "Madde 29(4)"


def may_operate_after_deadline(converted: bool, software_certified: bool) -> tuple[bool, str]:
    """A drone acquired before entry into force, checked after 31/07/2027."""
    if not converted:
        return False, "Madde 27(4)"
    if not software_certified:
        return False, "Geçici Madde 2(3)"
    return True, "Madde 27(1)"


REPEALED = ("22/2/2016 tarihli İnsansız Hava Aracı Sistemleri Talimatı (SHT-İHA)", "Madde 30(1)")
