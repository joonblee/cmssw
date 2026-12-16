"""Run from CMSSW src with python3 GeneratorInterface/RivetInterface/test/testDYSelection.py."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from GeneratorInterface.RivetInterface.python.selectDYWeights import dy_groups, POINTS, SET
from theory_uncertainties import calculate_histogram, validate_groups, weight_inventory


def metadata(powheg):
    base = 306000 if powheg else 325300
    scale = "scale_variation" if powheg else SET
    pdf = "PDF_variation1" if powheg else SET
    rows = {}
    for i, (r, f) in enumerate(sorted(POINTS), 1):
        if powheg:
            rows[i] = f'<weight id="{i}">lhapdf={base} renscfact={r}d0 facscfact={f}D0</weight>'
        else:
            rows[i] = f'<weight id="{i}" PDF="{base}" MUR="{r}" MUF="{f}"/>'
    header = f'<weightgroup name="{scale}">' + "".join(rows.values()) + '</weightgroup>'
    header += f'<weightgroup name="{pdf}">'
    for i in reversed(range(103)):
        if powheg:
            row = f'<weight id="{2000+i}">lhapdf={base+i}</weight>'
        else:
            row = f'<weight id="{2000+i}" PDF="{base+i}">PDF={base}</weight>'
        rows[2000+i] = row
        header += row
    return dict(schema_version=1, preserve_variation_rate=True, generator_weights=[dict(name="")],
                lhe_headers=[dict(tag="initrwgt", text=header + "</weightgroup>")],
                lhe_weights=[dict(id=str(i), name=f"LHE_{i}") for i in rows])


class TestDY(unittest.TestCase):
    def test_layouts(self):
        for powheg in (True, False):
            data = metadata(powheg)
            g = dy_groups(data)
            validate_groups(g, weight_inventory(data))
            self.assertEqual(len(g["scale"]["weights"]), 6)
            self.assertEqual(g["pdf"]["central"], "LHE_2000")
            self.assertEqual(g["pdf"]["weights"], [f"LHE_{i}" for i in range(2001, 2101)])
            self.assertEqual(g["alphas"]["weights"], ["LHE_2101", "LHE_2102"])

    def test_missing(self):
        data = metadata(True)
        data["lhe_weights"].pop()
        with self.assertRaises(ValueError):
            dy_groups(data)

    def test_duplicate(self):
        data = metadata(False)
        data["lhe_weights"].append(data["lhe_weights"][0])
        with self.assertRaises(ValueError):
            dy_groups(data)

    def test_sherpa(self):
        data = dict(generator_weights=[dict(name="")] + [dict(name=f"GEN_{i}_") for i in range(1,107)])
        g = dy_groups(data, True)
        self.assertNotIn("scale", g)
        self.assertEqual(g["pdf"]["method"], "replicas")
        self.assertEqual(len(g["pdf"]["weights"]), 100)
        self.assertEqual(g["alphas"]["weights"], ["GEN_105_", "GEN_106_"])
        data["generator_weights"].pop()
        with self.assertRaises(ValueError):
            dy_groups(data, True)

    def test_undefined_bins(self):
        def points(y):
            return [dict(x=i, xerr=[.5,.5], y=v) for i, v in enumerate((y, 1.))]
        g = {"scale": dict(method="envelope", weights=["v"])}
        ws = {"": points(math.nan), "v": points(math.nan)}
        skipped = []
        result = calculate_histogram(ws, g, path="/CMS_x/h", skipped_bins=skipped)
        self.assertEqual(result[0]["bin"], 1)
        self.assertEqual(skipped[0]["bin"], 0)
        ws["v"] = points(1.)
        with self.assertRaises(ValueError):
            calculate_histogram(ws, g, path="/CMS_x/h", skipped_bins=[])
        self.assertEqual(len(calculate_histogram(ws, g, path="/MC_X/x_pmratio_1", skipped_bins=[])), 1)
        ws["v"] = points(math.inf)
        with self.assertRaises(ValueError):
            calculate_histogram(ws, g, path="/MC_X/x_pmratio_1", skipped_bins=[])


if __name__ == "__main__":
    unittest.main()
