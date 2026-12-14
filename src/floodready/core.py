"""Core logic for FloodReady.

Offline, standard-library only. No network access, no file I/O, and no
execution of external code happens in this module: it is pure calculation
plus input validation, so it is easy to audit and to reuse.

IMPORTANT: FloodReady is a household *preparedness* aid. It is not an
official warning system. Official warnings from BMKG (weather) and
BPBD/BNPB (disaster management) always take precedence.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from math import ceil
from typing import Any

# --- Validation bounds -------------------------------------------------------
MAX_RAIN_MM = 2000.0       # mm in 24 h
MAX_RIVER_CM = 5000.0      # cm
MAX_PEOPLE_PER_GROUP = 50
MAX_TOTAL_PEOPLE = 50
MAX_PETS = 50
MIN_DAYS = 1
MAX_DAYS = 14
DEFAULT_DAYS = 3
WATER_LITRES_PER_PERSON_PER_DAY = 3.0
PET_WATER_LITRES_PER_DAY = 0.5

LEVELS = ("Normal", "Waspada", "Siaga", "Awas")


def _validate_number(name: str, value: float, low: float, high: float) -> float:
    """Return ``value`` as float, or raise ValueError with a clear message."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number, got {type(value).__name__}")
    number = float(value)
    # Reject NaN/inf: NaN comparisons are False, so check explicitly.
    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"{name} must be a finite number")
    if not low <= number <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}, got {number:g}")
    return number


def _validate_count(name: str, value: int, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}, got {value}")
    return value


# --- Rainfall categories (BMKG-style) ---------------------------------------

def rain_category(rain_mm: float) -> str:
    """BMKG-style 24-hour rainfall category for ``rain_mm`` millimetres.

    Thresholds (mm/day): ringan 5, sedang 20, lebat 50, sangat lebat 100,
    ekstrem 150. Lower bounds are inclusive.
    """
    rain = _validate_number("rain_mm", rain_mm, 0, MAX_RAIN_MM)
    if rain < 5:
        return "sangat ringan (very light)"
    if rain < 20:
        return "ringan (light)"
    if rain < 50:
        return "sedang (moderate)"
    if rain < 100:
        return "lebat (heavy)"
    if rain < 150:
        return "sangat lebat (very heavy)"
    return "ekstrem (extreme)"


def _rain_points(rain_mm: float) -> int:
    if rain_mm < 20:
        return 0
    if rain_mm < 50:
        return 1
    if rain_mm < 100:
        return 2
    if rain_mm < 150:
        return 3
    return 4


def _river_points(ratio: float) -> int:
    """Points from river level as a fraction of the bankfull threshold."""
    if ratio < 0.60:
        return 0
    if ratio < 0.80:
        return 1
    if ratio < 0.95:
        return 2
    if ratio < 1.00:
        return 3
    return 5  # at/above bankfull: immediate Awas on its own


def _upstream_points(upstream_mm: float | None) -> int:
    if upstream_mm is None or upstream_mm < 50:
        return 0
    if upstream_mm < 100:
        return 1
    return 2


_ACTIONS: dict[str, tuple[str, ...]] = {
    "Normal": (
        "Keep monitoring BMKG weather information and local river posts (pos pantau).",
        "Check your go-bag (tas siaga bencana) and evacuation route while conditions are calm.",
        "Clear drains and gutters around the house.",
    ),
    "Waspada": (
        "Monitor BMKG/BPBD updates at least every few hours; charge phones and power banks.",
        "Move valuables, documents, and electronics off the floor to a higher place.",
        "Prepare your go-bag by the door; agree on a family meeting point on high ground.",
        "Avoid riverbanks, underpasses, and flood-prone roads.",
    ),
    "Siaga": (
        "Be ready to evacuate: go-bag packed, vehicle fuelled or transport arranged.",
        "Move elderly family members, children, and pets to higher ground early.",
        "Turn off electricity at the main switch if water starts entering the house.",
        "Follow BPBD instructions; do not wait for water to reach the doorstep.",
        "Never walk or drive through floodwater (banjir) — depth and current are deceptive.",
    ),
    "Awas": (
        "Evacuate now to the nearest safe high ground or official evacuation post (posko pengungsian).",
        "Take your go-bag, documents, medication, phone, and charger; lock the house if time permits.",
        "Do not cross flooded roads, bridges, or rivers under any circumstances.",
        "Call emergency services (112) or your local BPBD if anyone is trapped or injured.",
        "Stay at the evacuation post until officials declare it safe to return.",
    ),
}


@dataclass(frozen=True)
class Assessment:
    """Result of :func:`assess_flood_risk`."""

    level: str
    score: int
    rain_mm: float
    rain_category: str
    river_cm: float
    bankfull_cm: float
    river_ratio: float
    upstream_rain_mm: float | None
    factors: tuple[str, ...]
    actions: tuple[str, ...]
    disclaimer: str = (
        "Preparedness aid only — official BMKG/BPBD warnings take precedence."
    )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["factors"] = list(self.factors)
        data["actions"] = list(self.actions)
        data["river_ratio"] = round(self.river_ratio, 3)
        return data


def assess_flood_risk(
    rain_mm: float,
    river_cm: float,
    bankfull_cm: float = 300.0,
    upstream_rain_mm: float | None = None,
) -> Assessment:
    """Assess household flood alert level from rain and river observations.

    Args:
        rain_mm: Rainfall in the last/forecast 24 hours, in millimetres (0-2000).
        river_cm: Current river level in centimetres (0-5000), measured on the
            same gauge/datum as ``bankfull_cm``.
        bankfull_cm: Level at which the river reaches its banks (siaga/bankfull
            threshold for your gauge), in centimetres (1-5000). Ask your local
            BPBD/pos pantau for the value for your river.
        upstream_rain_mm: Optional rainfall upstream (hulu) in mm/24h (0-2000);
            heavy upstream rain can raise your river hours later.

    Returns:
        An :class:`Assessment` with level Normal/Waspada/Siaga/Awas.

    Scoring (documented, deterministic): rain points 0-4 by BMKG category,
    river points 0-5 by fraction of bankfull, upstream bonus 0-2. Total
    0 = Normal, 1-2 = Waspada, 3-4 = Siaga, >=5 = Awas. Because points add,
    heavy rain *combined* with a high river escalates beyond either alone.
    """
    rain = _validate_number("rain_mm", rain_mm, 0, MAX_RAIN_MM)
    river = _validate_number("river_cm", river_cm, 0, MAX_RIVER_CM)
    bankfull = _validate_number("bankfull_cm", bankfull_cm, 1, MAX_RIVER_CM)
    upstream = (
        None
        if upstream_rain_mm is None
        else _validate_number("upstream_rain_mm", upstream_rain_mm, 0, MAX_RAIN_MM)
    )

    ratio = river / bankfull
    rain_pts = _rain_points(rain)
    river_pts = _river_points(ratio)
    upstream_pts = _upstream_points(upstream)
    score = rain_pts + river_pts + upstream_pts

    if score == 0:
        level = "Normal"
    elif score <= 2:
        level = "Waspada"
    elif score <= 4:
        level = "Siaga"
    else:
        level = "Awas"

    factors = [
        f"Rainfall {rain:g} mm/24h = {rain_category(rain)} (+{rain_pts})",
        f"River {river:g} cm = {ratio:.0%} of bankfull {bankfull:g} cm (+{river_pts})",
    ]
    if upstream is not None:
        factors.append(
            f"Upstream rain {upstream:g} mm/24h = {rain_category(upstream)} "
            f"(+{upstream_pts})"
        )
    if rain_pts >= 2 and river_pts >= 2:
        factors.append("Heavy rain combined with a high river escalates the level.")

    return Assessment(
        level=level,
        score=score,
        rain_mm=rain,
        rain_category=rain_category(rain),
        river_cm=river,
        bankfull_cm=bankfull,
        river_ratio=ratio,
        upstream_rain_mm=upstream,
        factors=tuple(factors),
        actions=_ACTIONS[level],
    )


# --- Go-bag checklist ---------------------------------------------------------

@dataclass(frozen=True)
class ChecklistItem:
    name: str
    quantity: float
    unit: str
    category: str
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        # Present whole quantities as ints in JSON (9, not 9.0).
        if float(data["quantity"]).is_integer():
            data["quantity"] = int(data["quantity"])
        return data


@dataclass(frozen=True)
class GoBag:
    adults: int
    children: int
    elderly: int
    pets: int
    medical_needs: bool
    days: int
    people: int
    items: tuple[ChecklistItem, ...] = field(default_factory=tuple)
    disclaimer: str = (
        "Adapt quantities to your household; official BPBD guidance takes precedence."
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "household": {
                "adults": self.adults,
                "children": self.children,
                "elderly": self.elderly,
                "pets": self.pets,
                "medical_needs": self.medical_needs,
                "people": self.people,
            },
            "days": self.days,
            "items": [item.to_dict() for item in self.items],
            "disclaimer": self.disclaimer,
        }


def build_go_bag(
    adults: int = 1,
    children: int = 0,
    elderly: int = 0,
    pets: int = 0,
    medical_needs: bool = False,
    days: int = DEFAULT_DAYS,
) -> GoBag:
    """Build a go-bag (tas siaga bencana) checklist for a household.

    Quantities default to 3 days. Water is 3 litres/person/day. Each group
    must be 0-50 and at least one person must be present in total.
    """
    adults = _validate_count("adults", adults, 0, MAX_PEOPLE_PER_GROUP)
    children = _validate_count("children", children, 0, MAX_PEOPLE_PER_GROUP)
    elderly = _validate_count("elderly", elderly, 0, MAX_PEOPLE_PER_GROUP)
    pets = _validate_count("pets", pets, 0, MAX_PETS)
    days = _validate_count("days", days, MIN_DAYS, MAX_DAYS)
    if not isinstance(medical_needs, bool):
        raise ValueError("medical_needs must be True or False")

    people = adults + children + elderly
    if people < 1:
        raise ValueError("household must contain at least 1 person")
    if people > MAX_TOTAL_PEOPLE:
        raise ValueError(
            f"total people must be at most {MAX_TOTAL_PEOPLE}, got {people}"
        )

    flashlights = max(1, ceil(people / 2))
    power_banks = max(1, adults)

    items: list[ChecklistItem] = [
        ChecklistItem(
            "Drinking water (air minum)",
            WATER_LITRES_PER_PERSON_PER_DAY * people * days,
            "litres",
            "water & food",
            "3 L/person/day; sealed bottles, rotate every 6 months",
        ),
        ChecklistItem(
            "Ready-to-eat meals (makanan siap santap)",
            people * 3 * days,
            "meals",
            "water & food",
            "3 meals/person/day; no cooking or refrigeration needed",
        ),
        ChecklistItem(
            "Energy bars / snacks",
            people * 2 * days,
            "bars",
            "water & food",
        ),
        ChecklistItem("First aid kit (kotak P3K)", 1, "kit", "health"),
        ChecklistItem(
            "Face masks (masker)", people * days, "masks", "health",
            "1 per person per day",
        ),
        ChecklistItem(
            "Hand sanitizer", ceil(people / 2), "bottles", "hygiene",
        ),
        ChecklistItem(
            "Hygiene kit (toothbrush, soap, towel)", people, "kits", "hygiene",
        ),
        ChecklistItem(
            "Change of clothes (pakaian ganti, sealed in plastic)",
            people * days,
            "sets",
            "clothing",
            "1 set per person per day, kept dry",
        ),
        ChecklistItem("Rain poncho (jas hujan)", people, "ponchos", "clothing"),
        ChecklistItem("Blanket (selimut)", people, "blankets", "shelter"),
        ChecklistItem("Flashlight / headlamp (senter)", flashlights, "units", "tools"),
        ChecklistItem(
            "Spare batteries", flashlights * 2, "sets", "tools",
            "2 sets per flashlight",
        ),
        ChecklistItem(
            "Power bank (fully charged)", power_banks, "units", "tools",
            "1 per adult, minimum 1",
        ),
        ChecklistItem(
            "Phone charging cable", power_banks, "cables", "tools",
        ),
        ChecklistItem("Whistle (peluit)", people, "whistles", "tools",
                      "1 per person to signal rescuers"),
        ChecklistItem(
            "Waterproof pouch for documents (KTP, KK, ijazah copies)",
            1, "pouch", "documents",
            "Originals or clear copies in a sealed pouch, plus phone photos",
        ),
        ChecklistItem(
            "Cash in small denominations (uang tunai)",
            1, "envelope", "documents",
            "ATMs and e-wallets may be down during a flood",
        ),
        ChecklistItem(
            "Plastic bags / dry bags", people * 2, "bags", "tools",
            "Keep clothes, documents, and electronics dry",
        ),
    ]

    if medical_needs:
        items.append(ChecklistItem(
            "Personal medication (obat pribadi)",
            days, "days supply", "health",
            "At least the full period, ideally 7 days; include prescriptions",
        ))
        items.append(ChecklistItem(
            "Medical summary card", 1, "card", "health",
            "Conditions, medication list, allergies, doctor contact",
        ))

    if children:
        items.append(ChecklistItem(
            "Child food / formula (as age-appropriate)",
            children * 3 * days, "servings", "children",
        ))
        items.append(ChecklistItem(
            "Diapers (if infant/toddler)", children * 6 * days, "diapers",
            "children", "Estimate 6/day per child; skip if not needed",
        ))
        items.append(ChecklistItem(
            "Comfort item / small toy", children, "items", "children",
        ))

    if elderly:
        items.append(ChecklistItem(
            "Spare glasses / hearing-aid batteries",
            elderly, "sets", "elderly",
        ))
        items.append(ChecklistItem(
            "Mobility aid check (cane/walker) + non-slip footwear",
            elderly, "sets", "elderly",
            "Plan assisted evacuation early, before water rises",
        ))

    if pets:
        items.append(ChecklistItem(
            "Pet food (makanan hewan)", pets * 2 * days, "servings", "pets",
            "2 servings per pet per day",
        ))
        items.append(ChecklistItem(
            "Pet drinking water",
            PET_WATER_LITRES_PER_DAY * pets * days, "litres", "pets",
            "0.5 L per pet per day",
        ))
        items.append(ChecklistItem(
            "Leash / pet carrier", pets, "sets", "pets",
        ))
        items.append(ChecklistItem(
            "Pet waste bags", pets * 2 * days, "bags", "pets",
        ))

    return GoBag(
        adults=adults,
        children=children,
        elderly=elderly,
        pets=pets,
        medical_needs=medical_needs,
        days=days,
        people=people,
        items=tuple(items),
    )


# --- Rendering ----------------------------------------------------------------

def _fmt_qty(quantity: float) -> str:
    return f"{quantity:g}"


def render_assessment_text(a: Assessment) -> str:
    lines = [
        f"FloodReady alert level: {a.level} (score {a.score})",
        "",
        "Factors:",
        *[f"  - {factor}" for factor in a.factors],
        "",
        "Recommended actions:",
        *[f"  - {action}" for action in a.actions],
        "",
        a.disclaimer,
    ]
    return "\n".join(lines)


def render_go_bag_text(bag: GoBag, markdown: bool = False) -> str:
    who = (
        f"{bag.adults} adult(s), {bag.children} child(ren), "
        f"{bag.elderly} elderly, {bag.pets} pet(s)"
    )
    if markdown:
        lines = [
            f"# Go-bag checklist — {bag.days} day(s) for {who}",
            "",
        ]
        current = None
        for item in bag.items:
            if item.category != current:
                current = item.category
                lines += [f"## {current}", ""]
            note = f" — {item.note}" if item.note else ""
            lines.append(
                f"- [ ] {item.name}: {_fmt_qty(item.quantity)} {item.unit}{note}"
            )
        lines += ["", f"_{bag.disclaimer}_"]
        return "\n".join(lines)

    lines = [f"Go-bag checklist — {bag.days} day(s) for {who}", ""]
    current = None
    for item in bag.items:
        if item.category != current:
            current = item.category
            lines.append(f"[{current}]")
        note = f" ({item.note})" if item.note else ""
        lines.append(
            f"  - {item.name}: {_fmt_qty(item.quantity)} {item.unit}{note}"
        )
    lines += ["", bag.disclaimer]
    return "\n".join(lines)
