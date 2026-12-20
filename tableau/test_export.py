import tempfile
import unittest
from pathlib import Path

if __package__:
    from .export import build, metrics, write
else:
    from export import build, metrics, write


class Checks(unittest.TestCase):
    def test_ranking(self):
        p, r, a, ap, b = metrics([(0.1, 0), (0.4, 1), (0.35, 0), (0.8, 1)], 0.5)
        self.assertEqual((p, r, a, ap), (1, 0.5, 1, 1))
        self.assertAlmostEqual(b, 0.133125)
        self.assertEqual(
            metrics([(0.2, 1), (0.2, 0)], 0.5), (None, 0, 0.5, 0.5, 0.3400000000000001)
        )

    def test_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "private.csv"
            header = "case_key,default,model_1,model_2\n"
            lines = [
                f"private{i},{i % 2},{p},{1 - i % 2}\n"
                for i, p in enumerate([0.05, 0.1, 0.2, 0.3, 1] * 20)
            ]
            path.write_text(header + "".join(lines))
            data = build(path, 100, 0.5)
            self.assertEqual(data["credit_portfolio"][0][:2], (100, 50))
            first = [r for r in data["lending_scenarios"] if r[0] == 0.1]
            self.assertEqual(
                [sum(r[i] for r in first) for i in (3, 4, 8, 9)], [20, 80, 2000, 50]
            )
            self.assertEqual(data["model_performance"][1][7], 0)
            write(root / "a", data)
            path.write_text(header + "".join(reversed(lines)))
            write(root / "b", build(path, 100, 0.5))
            self.assertEqual(len(list((root / "a").glob("*.csv"))), 8)
            for f in (root / "a").iterdir():
                self.assertNotIn("private", f.read_text())
                self.assertEqual(f.read_bytes(), (root / "b" / f.name).read_bytes())
            self.assertIsNone(build(path)["lending_scenarios"][0][-1])
            for bad in (lines[:-1], lines + lines[:1], ["x,0,nan,0\n"] + lines):
                path.write_text(header + "".join(bad))
                with self.assertRaises(ValueError):
                    build(path)


if __name__ == "__main__":
    unittest.main()
