# FloodReady 🌊

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Offline](https://img.shields.io/badge/works-offline-orange)

**Offline flood preparedness toolkit for households** — assess your alert
level from rainfall and river observations, and generate a go-bag
(*tas siaga bencana*) checklist sized to your family. Built with
Indonesia in mind (BMKG rainfall categories, BPBD terminology), usable
anywhere floods happen.

> ⚠️ **FloodReady is a preparedness aid, not an official warning system.**
> Official warnings from **BMKG** (weather) and **BPBD/BNPB** (disaster
> management) always take precedence. If officials tell you to evacuate,
> evacuate — do not check an app first.

## The problem

Floods (*banjir*) are among the most frequent disasters in Indonesia.
Households often know two numbers — how much rain fell, and how high the
river is — but not what those numbers mean together, nor what to pack
before water arrives. Official warnings are authoritative but general;
the step from "heavy rain warning" to "our family of four plus grandmother
and a cat needs 36 litres of water and should move valuables upstairs
now" is left to each household, usually under time pressure.

FloodReady closes that gap, offline, with no account and no network:
two commands, transparent rules, quantities that scale with your household.

## Features

- **`assess`** — alert level **Normal / Waspada / Siaga / Awas** from
  24-hour rainfall (mm), river level (cm) relative to your gauge's
  bankfull threshold, and optional upstream (*hulu*) rainfall.
  Combined signals escalate: heavy rain *plus* a high river is worse
  than either alone. Each level comes with concrete recommended actions.
- **`gobag`** — go-bag checklist generated from your household profile
  (adults, children, elderly, pets, medical needs), quantities for
  3 days by default (water 3 L/person/day, meals, medication, pet food…).
  Output as text, checkbox Markdown, or JSON.
- **Offline & private** — Python standard library only, zero
  dependencies, no network calls, no telemetry, no accounts.
- **Auditable rules** — every threshold is documented below and in the
  source; the whole core is one readable module.
- **JSON output** (`--json`) for scripts, dashboards, and community
  early-warning boards.

## Quickstart

Requires Python 3.10+.

```bash
git clone https://github.com/akuntuyulbayu15-dev/floodready.git
cd floodready
pip install .
floodready --help
```

No install? Run it straight from the source tree:

```bash
PYTHONPATH=src python3 -m floodready --help
```

## Usage

### Assess your alert level

```console
$ floodready assess --rain-mm 80 --river-cm 260 --bankfull-cm 300
FloodReady alert level: Siaga (score 4)

Factors:
  - Rainfall 80 mm/24h = lebat (heavy) (+2)
  - River 260 cm = 87% of bankfull 300 cm (+2)
  - Heavy rain combined with a high river escalates the level.

Recommended actions:
  - Be ready to evacuate: go-bag packed, vehicle fuelled or transport arranged.
  - Move elderly family members, children, and pets to higher ground early.
  - Turn off electricity at the main switch if water starts entering the house.
  - Follow BPBD instructions; do not wait for water to reach the doorstep.
  - Never walk or drive through floodwater (banjir) — depth and current are deceptive.

Preparedness aid only — official BMKG/BPBD warnings take precedence.
```

Add upstream rain when you have it — heavy rain in the *hulu* can raise
your river hours later:

```bash
floodready assess --rain-mm 80 --river-cm 200 --upstream-rain-mm 120 --json
```

`--bankfull-cm` is the level at which *your* river gauge reaches its
banks (default 300 cm). Ask your local BPBD or river monitoring post
(*pos pantau*) for the right value for your river — it differs per gauge.

### Generate a go-bag checklist

```console
$ floodready gobag --adults 2 --children 1 --elderly 1 --pets 1 --medical
Go-bag checklist — 3 day(s) for 2 adult(s), 1 child(ren), 1 elderly, 1 pet(s)

[water & food]
  - Drinking water (air minum): 36 litres (3 L/person/day; sealed bottles, rotate every 6 months)
  - Ready-to-eat meals (makanan siap santap): 36 meals (3 meals/person/day; no cooking or refrigeration needed)
  - Energy bars / snacks: 24 bars
[health]
  - First aid kit (kotak P3K): 1 kit
  - Face masks (masker): 12 masks (1 per person per day)
  - Personal medication (obat pribadi): 3 days supply (...)
  ...
[pets]
  - Pet food (makanan hewan): 6 servings (2 servings per pet per day)
  - Pet drinking water: 1.5 litres (0.5 L per pet per day)
  ...
```

Checkbox Markdown (paste into notes/issues) and JSON:

```bash
floodready gobag --adults 2 --children 1 --format markdown > gobag.md
floodready gobag --adults 2 --children 1 --json
floodready gobag --adults 1 --days 7          # prepare for a week
```

### Use as a library

```python
from floodready import assess_flood_risk, build_go_bag

result = assess_flood_risk(rain_mm=80, river_cm=260, bankfull_cm=300)
print(result.level, result.actions)

bag = build_go_bag(adults=2, children=1, elderly=1, pets=1, medical_needs=True)
for item in bag.items:
    print(item.name, item.quantity, item.unit)
```

See [`examples/`](examples/) for runnable examples.

## How the alert level is calculated

Transparent, deterministic scoring — no black box:

**Rainfall points** (BMKG-style 24-hour categories):

| Rainfall (mm/24h) | Category (BMKG) | Points |
|---|---|---|
| < 5 | sangat ringan (very light) | 0 |
| 5 – <20 | ringan (light) | 0 |
| 20 – <50 | sedang (moderate) | 1 |
| 50 – <100 | lebat (heavy) | 2 |
| 100 – <150 | sangat lebat (very heavy) | 3 |
| ≥ 150 | ekstrem (extreme) | 4 |

**River points** (level as a fraction of bankfull):

| River / bankfull | Points |
|---|---|
| < 60% | 0 |
| 60% – <80% | 1 |
| 80% – <95% | 2 |
| 95% – <100% | 3 |
| ≥ 100% (at/over banks) | 5 |

**Upstream rain bonus:** 50 – <100 mm → +1, ≥ 100 mm → +2.

**Total score → level:** 0 = **Normal**, 1–2 = **Waspada**,
3–4 = **Siaga**, ≥ 5 = **Awas**. Because points add up, combined signals
escalate: *lebat* rain alone is Waspada and a river at 85% alone is
Waspada, but together they are Siaga. A river at bankfull is Awas on
its own.

### Sources

- Rainfall category thresholds follow the categories published by
  **BMKG** (Badan Meteorologi, Klimatologi, dan Geofisika): ringan
  5–20, sedang 20–50, lebat 50–100, sangat lebat 100–150, ekstrem
  >150 mm/day. FloodReady uses inclusive lower bounds (5/20/50/100/150).
- Alert-level names (Normal/Waspada/Siaga/Awas) follow common Indonesian
  disaster-management usage (BPBD/BNPB).
- Go-bag contents follow widely published household preparedness
  guidance (3 days of supplies; 3 L water/person/day), adapted with
  Indonesian document practice (KTP/KK copies in a waterproof pouch).

These are preparedness heuristics, not hydrological modelling. Local
conditions — drainage, tides (*rob*), dam releases, soil saturation —
can make a "Waspada" day flood your street. **Official BMKG/BPBD
warnings always take precedence over this tool.**

## Input validation

Out-of-range input is rejected with a clear error (exit code 2):
rain 0–2000 mm, river/bankfull 0–5000 cm (bankfull at least 1),
each household group 0–50 people with at least 1 person in total,
pets 0–50, days 1–14.

## Development

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 -m compileall -q src tests
```

Standard library only — please keep it that way (see
[CONTRIBUTING.md](CONTRIBUTING.md)).

## Roadmap

- [ ] Bahasa Indonesia UI (`--lang id`)
- [ ] Tidal-flood (*banjir rob*) coastal mode
- [ ] Printable one-page checklist (HTML/PDF export)
- [ ] Per-region bankfull presets contributed by local communities
- [ ] Rainfall accumulation over multiple days (soil saturation factor)

## Contributing

Issues and pull requests are welcome — especially local threshold
knowledge, translations, and checklist improvements from flood-prone
communities. See [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md). Security reports:
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 Bayu Fathan Ilmi
