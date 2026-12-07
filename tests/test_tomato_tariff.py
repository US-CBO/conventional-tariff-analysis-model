"""Run from the repository root: python -m unittest discover -s tests -v."""

import importlib.util
from pathlib import Path
import unittest

import pandas as pd


SPEC = importlib.util.spec_from_file_location(
    "ctam_tariffs", Path(__file__).resolve().parents[1] / "code" / "tariffs.py"
)
tariffs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tariffs)


class TomatoTariffTest(unittest.TestCase):
    def check_rates(self, tomato_rate):
        # Fresh tomatoes from each seasonal group, onions, and prepared tomatoes.
        tomato_codes = {"0702002002", "0702004002", "0702006002"}
        products = sorted(tomato_codes) + ["0703102000", "2002100000"]
        countries = ["2010", "2011", "1220", "1221", "5700"]
        starting_rate = 3.0
        frame = pd.DataFrame([
            {"I_COMMODITY": product, "CTY_CODE": country,
             "new_rate": starting_rate}
            for country in countries for product in products
        ])
        rates = {
            "ca_base_rate": 35, "mx_base_rate": 25,
            "ca_energy_rate": 10, "camx_potash_rate": 10,
            "mx_tomato_rate": tomato_rate,
        }
        result = tariffs.set_camx_rates(
            None, frame,
            {"autos_232": set(), "auto_parts_232": set(), "ca_energy": set()},
            None, rates, {},
        )
        self.assertEqual(len(result), 25)
        for row in result.to_dict("records"):
            country, product = row["CTY_CODE"], row["I_COMMODITY"]
            expected = {"2010": 25, "1220": 35}.get(country, starting_rate)
            if country in {"2010", "2011"} and product in tomato_codes:
                expected += tomato_rate
            with self.subTest(country=country, product=product, rate=tomato_rate):
                self.assertEqual(row["new_rate"], expected)

    def test_default_tomato_increment_all_seasons_and_controls(self):
        self.check_rates(17)

    def test_tomato_increment_respects_configuration(self):
        self.check_rates(8.5)


if __name__ == "__main__":
    unittest.main()
