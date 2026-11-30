"""Tests for graceful failure handling in get_stock_analysis."""

import unittest
from unittest.mock import patch

import pandas as pd

from stock_research.tools import get_stock_analysis


class FakeTicker:
    """Fake Yahoo Finance ticker for a controlled test."""

    @property
    def info(self):
        # Simulate Yahoo Finance company-information failure.
        raise RuntimeError("Simulated company information failure")

    def history(self, period="6mo", interval="1d"):
        """Return sample historical prices without using the internet."""

        dates = pd.date_range(
            start="2026-01-01",
            periods=60,
            freq="B",
            tz="Asia/Kolkata",
        )

        closing_prices = [100 + index for index in range(60)]

        return pd.DataFrame(
            {
                "Open": [price - 1 for price in closing_prices],
                "High": [price + 2 for price in closing_prices],
                "Low": [price - 2 for price in closing_prices],
                "Close": closing_prices,
                "Volume": [100000] * 60,
            },
            index=dates,
        )


class TestGetStockAnalysis(unittest.TestCase):
    """Verify analysis continues when company information is unavailable."""

    @patch("stock_research.tools.yf.Ticker", return_value=FakeTicker())
    def test_returns_historical_data_when_company_info_fails(
        self,
        mock_ticker,
    ):
        result = get_stock_analysis("BEL.NS")

        # Overall analysis should still succeed using historical data.
        self.assertEqual(result["symbol"], "BEL.NS")
        self.assertEqual(result["status"], "success")

        # Company information is built from an empty dictionary.
        self.assertEqual(result["company_information"]["symbol"], "BEL.NS")
        self.assertIsNone(result["company_information"]["current_price"])

        # The company-information failure should be recorded as a warning.
        self.assertTrue(result["warnings"])
        self.assertTrue(
            any(
                "Simulated company information failure" in warning
                for warning in result["warnings"]
            )
        )

        # Technical indicators should still be calculated.
        self.assertIn("technical_indicators", result)
        self.assertNotIn("error", result["technical_indicators"])

        # Historical close and indicator latest price use the same data.
        self.assertEqual(
            result["price_information"]["latest_historical_close"],
            result["technical_indicators"]["latest_price"],
        )

        # Prices that depend on company information should be None.
        self.assertIsNone(
            result["price_information"]["reported_current_price"]
        )
        self.assertIsNone(
            result["price_information"]["previous_close"]
        )

        # Timestamp should still be included.
        self.assertIn("retrieved_at_utc", result)

        # Ticker should be created once for the combined analysis.
        mock_ticker.assert_called_once_with("BEL.NS")


if __name__ == "__main__":
    unittest.main(verbosity=2)
