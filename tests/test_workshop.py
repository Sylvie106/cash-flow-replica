import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from main import demo_payload
from engine.engine import run_engine
from engine.metrics import irr, npv
from engine.timeline import _build_weights
from excel_formatter.writer import write_excel


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        self.payload = demo_payload()
        self.result = run_engine(self.payload)

    def test_cash_flow(self):
        net = [p.net_after_financing for p in self.result.cash_flow_timeline]
        self.assertEqual(net, [-1200, -150, 450, 1200])
        self.assertAlmostEqual(npv(self.result.project_irr, net), 0, places=5)

    def test_stage_reconciliation(self):
        def net(p):
            return (sum(p.inflows.values()) - sum(p.outflows.values())
                    + sum(p.global_allocations.values()))

        rows = self.result.stage_cash_flows
        self.assertEqual([sum(map(net, rows[s])) for s in ("A", "B")], [450, -150])
        for i, period in enumerate(self.result.cash_flow_timeline):
            self.assertEqual(sum(net(stage[i]) for stage in rows.values()),
                             period.net_after_financing)

    def test_distributions(self):
        for kind in ["even", "s_curve", [1, 2, 7]]:
            self.assertAlmostEqual(sum(_build_weights(kind, 3)), 1)
        for invalid in [[0, 0], [-1, 3], [2], "other"]:
            with self.assertRaises(ValueError):
                _build_weights(invalid, 2)

    def test_reject_truncated_periods(self):
        self.payload.cashFlowItems[-1].duration = 3
        self.payload.cashFlowItems[-1].distribution = "even"
        with self.assertRaises(ValueError):
            run_engine(self.payload)

    def test_metrics(self):
        self.assertIsNone(irr([0, 2, 5]))
        self.assertIsNone(irr([-5, 0, -1]))
        self.assertIsNone(irr([-100, 125], iterations=0))
        self.assertAlmostEqual(irr([-100, 125]), 0.25)
        self.assertAlmostEqual(irr([-100, 90]), -0.1)
        with self.assertRaises(ValueError):
            npv(-1, [10, 20])

    def test_export(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "result.xlsx"
            write_excel(self.result, self.payload, str(path))
            book = load_workbook(path)
            self.assertEqual(book.sheetnames, ["Cash Flow", "Stage CF"])
            self.assertEqual(book["Cash Flow"]["E5"].value, 300)
            self.assertEqual(book["Stage CF"].max_row, 9)
            book.close()


if __name__ == "__main__":
    unittest.main()
