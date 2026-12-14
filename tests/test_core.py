"""Tests for floodready.core (stdlib unittest, no network)."""

import unittest

from floodready.core import assess_flood_risk, build_go_bag, rain_category


def item(bag, needle):
    for entry in bag.items:
        if needle.lower() in entry.name.lower():
            return entry
    raise AssertionError(f"no checklist item containing {needle!r}")


class RainCategoryTests(unittest.TestCase):
    def test_boundaries(self):
        cases = [
            (0, "sangat ringan"),
            (4.9, "sangat ringan"),
            (5, "ringan"),
            (19.9, "ringan"),
            (20, "sedang"),
            (49.9, "sedang"),
            (50, "lebat"),
            (99.9, "lebat"),
            (100, "sangat lebat"),
            (149.9, "sangat lebat"),
            (150, "ekstrem"),
            (500, "ekstrem"),
        ]
        for mm, expected in cases:
            with self.subTest(mm=mm):
                self.assertIn(expected, rain_category(mm))

    def test_invalid_rain(self):
        for bad in (-1, 2000.1, float("nan"), float("inf"), "80", True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    rain_category(bad)  # type: ignore[arg-type]


class AssessmentTests(unittest.TestCase):
    def test_calm_is_normal(self):
        result = assess_flood_risk(rain_mm=2, river_cm=100, bankfull_cm=300)
        self.assertEqual(result.level, "Normal")
        self.assertEqual(result.score, 0)
        self.assertTrue(result.actions)

    def test_moderate_rain_alone_is_waspada(self):
        result = assess_flood_risk(rain_mm=30, river_cm=100, bankfull_cm=300)
        self.assertEqual(result.level, "Waspada")

    def test_heavy_rain_alone_is_waspada(self):
        result = assess_flood_risk(rain_mm=80, river_cm=100, bankfull_cm=300)
        self.assertEqual(result.level, "Waspada")

    def test_very_heavy_rain_alone_is_siaga(self):
        result = assess_flood_risk(rain_mm=120, river_cm=100, bankfull_cm=300)
        self.assertEqual(result.level, "Siaga")

    def test_extreme_rain_alone_is_siaga_not_awas(self):
        result = assess_flood_risk(rain_mm=200, river_cm=100, bankfull_cm=300)
        self.assertEqual(result.level, "Siaga")

    def test_bankfull_river_is_awas(self):
        for river in (300, 350):
            with self.subTest(river=river):
                result = assess_flood_risk(rain_mm=0, river_cm=river, bankfull_cm=300)
                self.assertEqual(result.level, "Awas")

    def test_river_just_below_bankfull_is_siaga(self):
        result = assess_flood_risk(rain_mm=0, river_cm=290, bankfull_cm=300)
        self.assertEqual(result.level, "Siaga")

    def test_combined_escalation(self):
        # Heavy rain alone = Waspada, river at 85% alone = Waspada,
        # together they must escalate to Siaga.
        rain_only = assess_flood_risk(rain_mm=80, river_cm=100, bankfull_cm=300)
        river_only = assess_flood_risk(rain_mm=0, river_cm=255, bankfull_cm=300)
        combined = assess_flood_risk(rain_mm=80, river_cm=255, bankfull_cm=300)
        self.assertEqual(rain_only.level, "Waspada")
        self.assertEqual(river_only.level, "Waspada")
        self.assertEqual(combined.level, "Siaga")
        self.assertGreater(combined.score, rain_only.score)

    def test_combined_very_heavy_and_high_river_is_awas(self):
        result = assess_flood_risk(rain_mm=120, river_cm=255, bankfull_cm=300)
        self.assertEqual(result.level, "Awas")

    def test_upstream_rain_escalates(self):
        without = assess_flood_risk(rain_mm=80, river_cm=200, bankfull_cm=300)
        with_upstream = assess_flood_risk(
            rain_mm=80, river_cm=200, bankfull_cm=300, upstream_rain_mm=120
        )
        self.assertGreater(with_upstream.score, without.score)
        self.assertEqual(with_upstream.level, "Awas")

    def test_light_upstream_adds_nothing(self):
        base = assess_flood_risk(rain_mm=10, river_cm=100, bankfull_cm=300)
        light = assess_flood_risk(
            rain_mm=10, river_cm=100, bankfull_cm=300, upstream_rain_mm=30
        )
        self.assertEqual(base.score, light.score)

    def test_actions_differ_per_level_and_awas_mentions_evacuate(self):
        awas = assess_flood_risk(rain_mm=0, river_cm=300, bankfull_cm=300)
        self.assertTrue(any("Evacuate" in a for a in awas.actions))
        normal = assess_flood_risk(rain_mm=0, river_cm=10, bankfull_cm=300)
        self.assertNotEqual(awas.actions, normal.actions)

    def test_to_dict_is_json_friendly(self):
        data = assess_flood_risk(
            rain_mm=80, river_cm=260, bankfull_cm=300, upstream_rain_mm=60
        ).to_dict()
        # rain +2, river 87% of bankfull +2, upstream lebat +1 = 5 -> Awas
        self.assertEqual(data["level"], "Awas")
        self.assertEqual(data["score"], 5)
        self.assertIsInstance(data["factors"], list)
        self.assertIsInstance(data["actions"], list)
        self.assertIn("BMKG/BPBD", data["disclaimer"])

    def test_invalid_inputs(self):
        bad_calls = [
            dict(rain_mm=-1, river_cm=100),
            dict(rain_mm=2001, river_cm=100),
            dict(rain_mm=10, river_cm=-5),
            dict(rain_mm=10, river_cm=5001),
            dict(rain_mm=10, river_cm=100, bankfull_cm=0),
            dict(rain_mm=10, river_cm=100, bankfull_cm=5001),
            dict(rain_mm=10, river_cm=100, upstream_rain_mm=-1),
            dict(rain_mm=10, river_cm=100, upstream_rain_mm=9999),
        ]
        for kwargs in bad_calls:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    assess_flood_risk(**kwargs)

    def test_boundary_values_accepted(self):
        result = assess_flood_risk(
            rain_mm=2000, river_cm=5000, bankfull_cm=5000, upstream_rain_mm=0
        )
        self.assertEqual(result.level, "Awas")


class GoBagTests(unittest.TestCase):
    def test_single_adult_three_days_water(self):
        bag = build_go_bag(adults=1)
        self.assertEqual(bag.people, 1)
        self.assertEqual(bag.days, 3)
        self.assertEqual(item(bag, "drinking water").quantity, 9)  # 3L x 1 x 3

    def test_quantities_scale_with_people_and_days(self):
        small = build_go_bag(adults=1, days=3)
        big = build_go_bag(adults=2, children=2, days=3)
        self.assertEqual(item(big, "drinking water").quantity, 36)  # 3 x 4 x 3
        self.assertEqual(item(big, "ready-to-eat").quantity, 36)     # 3 x 4 x 3
        longer = build_go_bag(adults=1, days=7)
        self.assertEqual(item(longer, "drinking water").quantity, 21)
        self.assertGreater(
            item(big, "drinking water").quantity,
            item(small, "drinking water").quantity,
        )

    def test_family_profile(self):
        bag = build_go_bag(adults=2, children=1, elderly=1, pets=1, medical_needs=True)
        self.assertEqual(bag.people, 4)
        self.assertEqual(item(bag, "drinking water").quantity, 36)
        self.assertEqual(item(bag, "power bank").quantity, 2)

    def test_pets_add_pet_items(self):
        without = build_go_bag(adults=2)
        self.assertFalse(any(i.category == "pets" for i in without.items))
        with_pets = build_go_bag(adults=2, pets=2)
        self.assertEqual(item(with_pets, "pet food").quantity, 12)   # 2 x 2 x 3
        self.assertEqual(item(with_pets, "pet drinking water").quantity, 3)
        self.assertEqual(item(with_pets, "leash").quantity, 2)

    def test_medical_flag_adds_medication(self):
        without = build_go_bag(adults=1)
        self.assertFalse(any("medication" in i.name.lower() for i in without.items))
        with_medical = build_go_bag(adults=1, medical_needs=True, days=5)
        self.assertEqual(item(with_medical, "medication").quantity, 5)
        self.assertEqual(item(with_medical, "medical summary").quantity, 1)

    def test_children_and_elderly_items(self):
        bag = build_go_bag(adults=1, children=2, elderly=1)
        self.assertEqual(item(bag, "diapers").quantity, 36)  # 2 x 6 x 3
        self.assertEqual(item(bag, "comfort item").quantity, 2)
        self.assertEqual(item(bag, "spare glasses").quantity, 1)
        plain = build_go_bag(adults=2)
        self.assertFalse(any(i.category in ("children", "elderly") for i in plain.items))

    def test_at_least_one_person_required(self):
        with self.assertRaises(ValueError):
            build_go_bag(adults=0, children=0, elderly=0, pets=3)

    def test_invalid_household_inputs(self):
        bad_calls = [
            dict(adults=-1),
            dict(adults=51),
            dict(adults=1, children=-1),
            dict(adults=1, elderly=51),
            dict(adults=1, pets=-1),
            dict(adults=1, pets=51),
            dict(adults=30, children=30),   # total > 50
            dict(adults=1, days=0),
            dict(adults=1, days=15),
            dict(adults=1.5),               # type: ignore[dict-item]
            dict(adults=1, medical_needs="yes"),  # type: ignore[dict-item]
        ]
        for kwargs in bad_calls:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    build_go_bag(**kwargs)

    def test_to_dict_structure(self):
        data = build_go_bag(adults=2, pets=1, medical_needs=True).to_dict()
        self.assertEqual(data["household"]["people"], 2)
        self.assertEqual(data["days"], 3)
        self.assertTrue(all("quantity" in i and "unit" in i for i in data["items"]))
        water = next(i for i in data["items"] if "Drinking water" in i["name"])
        self.assertEqual(water["quantity"], 18)
        self.assertIsInstance(water["quantity"], int)


if __name__ == "__main__":
    unittest.main()
