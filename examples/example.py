"""FloodReady library example.

Run from the repository root:
    PYTHONPATH=src python3 examples/example.py
"""

from floodready import assess_flood_risk, build_go_bag
from floodready.core import render_assessment_text, render_go_bag_text


def main() -> None:
    # Heavy rain (lebat) plus a river at 87% of bankfull -> Siaga.
    result = assess_flood_risk(rain_mm=80, river_cm=260, bankfull_cm=300)
    print(render_assessment_text(result))
    print()

    # Family of four (incl. grandmother), one cat, ongoing medication.
    bag = build_go_bag(
        adults=2, children=1, elderly=1, pets=1, medical_needs=True, days=3
    )
    print(render_go_bag_text(bag, markdown=True))


if __name__ == "__main__":
    main()
