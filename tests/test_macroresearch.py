"""Synthetic inputs exercise the public CLI without contacting either provider."""

import csv
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from macroresearch import data
from macroresearch.__main__ import main


def wb_row(country="USA", year="2023", value=2, code="FP.CPI.TOTL.ZG"):
    return {"countryiso3code": country, "date": year, "indicator": {"id": code}, "value": value}


def wb(*rows):
    return json.dumps([{"sourceid": "2", "pages": 1, "total": len(rows)}, rows])


HEADER = "DATAFLOW,FREQ,REF_AREA,TIME_PERIOD,OBS_VALUE,UNIT_MEASURE,UNIT_MULT\n"


def bis(region, period, value):
    return f"BIS:WS_CBPOL(1.0),M,{region},{period},{value},368,0\n"


class ProviderTests(unittest.TestCase):
    def fetch(self, body, name="inflation"):
        with patch.object(data, "download", return_value=body) as transport:
            result = data.compare(name, 2022, 2023)
        self.assertEqual(transport.call_count, 1)
        return result

    def test_all_world_bank_series(self):
        for name, series in data.CATALOG.items():
            if not series.monthly:
                with self.subTest(name=name):
                    self.assertEqual(self.fetch(wb(wb_row(code=series.code)), name)[1]["us"], 2)

    def test_alignment_null_and_zero(self):
        rows = self.fetch(wb(wb_row("EMU", "2023", -0.25), wb_row("USA", "2022", 0), wb_row(value=None)))
        self.assertEqual(rows, [{"period": "2022", "us": 0, "euro_area": None},
                                {"period": "2023", "us": None, "euro_area": -0.25}])

    def test_bis_months_and_positions(self):
        rows = self.fetch(HEADER + bis("XM", "2023-12", -0.5) + bis("US", "2022-01", 0), "policy-rate")
        self.assertEqual(len(rows), 24)
        self.assertEqual(rows[0], {"period": "2022-01", "us": 0, "euro_area": None})
        self.assertEqual(rows[-1]["euro_area"], -0.5)

    def test_world_bank_rejects_wrong_dimensions(self):
        for row in [wb_row("FRA"), wb_row(year="2020"), wb_row(code="other")]:
            with self.subTest(row=row), self.assertRaises(data.DataError):
                self.fetch(wb(row))

    def test_duplicate_period_region(self):
        with self.assertRaises(data.DataError):
            self.fetch(wb(wb_row(), wb_row()))

    def test_world_bank_rejects_bad_values(self):
        for value in [True, "=fixture", float("inf"), float("nan")]:
            with self.subTest(value=value), self.assertRaises(data.DataError):
                self.fetch(wb(wb_row(value=value)))

    def test_world_bank_error_envelopes(self):
        for body in ["<html>", "null", "[{}, null]", wb(wb_row()).replace('"pages": 1', '"pages": 2'),
                     wb(wb_row()).replace('"total": 1', '"total": 3')]:
            with self.subTest(body=body), self.assertRaises(data.DataError):
                self.fetch(body)

    def test_bis_rejects_schema_changes(self):
        valid = HEADER + bis("US", "2022-01", 1)
        for old, new in [("OBS_VALUE", "VALUE"), (",M,", ",D,"), (",368,", ",999,"),
                         (",0\n", ",3\n"), ("2022-01", "2022-13"), (",US,", ",DE,")]:
            with self.subTest(old=old), self.assertRaises(data.DataError):
                self.fetch(valid.replace(old, new), "policy-rate")

    def test_no_observations(self):
        for name, body in [("inflation", wb(wb_row(value=None))), ("policy-rate", HEADER)]:
            with self.subTest(name=name), self.assertRaisesRegex(data.DataError, "No published"):
                self.fetch(body, name)

    def test_reversed_range_never_requests(self):
        with patch.object(data, "download") as get, self.assertRaises(ValueError):
            data.compare("policy-rate", 2024, 2023)
        get.assert_not_called()


class TransportTests(unittest.TestCase):
    def test_response_bounds_and_closure(self):
        with patch.object(data.http.client, "HTTPSConnection") as factory:
            connection = factory.return_value
            response = connection.getresponse.return_value
            response.status = 200
            response.length = None
            response.read.return_value = b"a" * (data.LIMIT + 1)
            with self.assertRaises(data.DataError):
                data.download("example.invalid", "/", "text/csv")
            response.read.assert_called_once_with(data.LIMIT + 1)
            connection.close.assert_called_once()

    def test_short_transfer(self):
        with patch.object(data.http.client, "HTTPSConnection") as factory:
            response = factory.return_value.getresponse.return_value
            response.status, response.length = 200, 20
            response.read.return_value = b"short"
            with self.assertRaisesRegex(data.DataError, "incomplete"):
                data.download("example.invalid", "/", "text/csv")

    def test_errors_and_redirects_are_not_followed(self):
        for status in [301, 404, 429, 503]:
            with self.subTest(status=status), patch.object(data.http.client, "HTTPSConnection") as factory:
                response = factory.return_value.getresponse.return_value
                response.status = status
                with self.assertRaisesRegex(data.DataError, str(status)):
                    data.download("example.invalid", "/", "application/json")
                response.read.assert_not_called()
                self.assertEqual(factory.call_count, 1)

    def test_timeout(self):
        with patch.object(data.http.client, "HTTPSConnection") as factory:
            factory.return_value.request.side_effect = TimeoutError
            with self.assertRaises(data.DataError):
                data.download("example.invalid", "/", "application/json")
            factory.return_value.close.assert_called_once()


class CLITests(unittest.TestCase):
    def run_cli(self, *args, body=None):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch.object(data, "download", return_value=body):
            result = main(args)
        return result, out.getvalue(), err.getvalue()

    def query(self, fmt, body=None):
        if body is None:
            body = wb(wb_row("USA", "2023", 0), wb_row("EMU", "2023", None))
        return self.run_cli("compare", "inflation", "--start", "2023", "--end", "2023", "--format", fmt, body=body)

    def test_list(self):
        result, out, _ = self.run_cli("list")
        self.assertEqual(result, 0)
        for name in data.CATALOG:
            self.assertIn(name, out)

    def test_csv(self):
        result, out, err = self.query("csv")
        self.assertEqual((result, err), (0, ""))
        row, = csv.DictReader(io.StringIO(out))
        self.assertEqual((row["period"], row["us"], row["euro_area"]), ("2023", "0", ""))
        self.assertEqual(row["source"], data.CATALOG["inflation"].source)

    def test_json(self):
        result, out, err = self.query("json")
        self.assertEqual((result, err), (0, ""))
        payload = json.loads(out)
        self.assertEqual(payload["frequency"], "annual")
        self.assertEqual(payload["observations"], [{"period": "2023", "us": 0, "euro_area": None}])

    def test_table(self):
        _, out, _ = self.query("table")
        self.assertIn("United States", out)
        self.assertIn("Euro area", out)
        self.assertIn("—", out)
        self.assertIn("annual %", out)

    def test_failure_leaves_stdout_empty(self):
        result, out, err = self.query("csv", "<html>")
        self.assertEqual((result, out), (1, ""))
        self.assertIn("Error:", err)
