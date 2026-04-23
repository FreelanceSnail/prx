import tempfile
import unittest
from pathlib import Path

import pandas as pd

from algorithms import TechnicalIndicators
from data_loader import DataLoader
from visualization import ChartBuilder, ReportGenerator


class DataLoaderTests(unittest.TestCase):
    def test_missing_named_column_raises_clear_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "input.csv"
            csv_path.write_text("date,A,B\n20250101,1,2\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Missing"):
                DataLoader().load_csv(str(csv_path), col1="Missing")


class IndicatorTests(unittest.TestCase):
    def test_window_must_be_positive(self):
        df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2025-01-01", "2025-01-02"]),
                "A": [1.0, 2.0],
                "B": [1.0, 1.0],
            }
        )

        with self.assertRaisesRegex(ValueError, "window"):
            TechnicalIndicators().compute_all_indicators(df, "date", "A", "B", window=0)


class ReportGeneratorTests(unittest.TestCase):
    def test_report_escapes_labels_and_uses_chart_id(self):
        df = pd.DataFrame(
            {
                "date": pd.date_range("2025-01-01", periods=20),
                "<A>": [100 + i for i in range(20)],
                "\"B'": [100 for _ in range(20)],
            }
        )
        indicators = TechnicalIndicators().compute_all_indicators(df, "date", "<A>", "\"B'")
        indicators = TechnicalIndicators().generate_trading_signals(indicators)
        fig = ChartBuilder().build_main_chart(indicators, "date", "<A>", "\"B'", table_rows=5)

        html = ReportGenerator()._build_html_template(
            fig=fig,
            col1="<A>",
            col2="\"B'",
            window=20,
            bb_k=2.0,
            current_ratio=1.0,
            max_ratio=1.1,
            min_ratio=0.9,
            change_ratio=0.0,
            current_signal="neutral",
            analysis_results=None,
        )

        self.assertIn("&lt;A&gt;", html)
        self.assertIn("document.getElementById('prx-chart')", html)
        self.assertIn('"assets": ["<A>", "\\"B\'"]', html)
        self.assertIn('src="assets/plotly.min.js"', html)
        self.assertNotIn("cdn.plot.ly", html)


if __name__ == "__main__":
    unittest.main()
