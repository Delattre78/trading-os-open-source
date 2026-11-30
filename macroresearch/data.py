"""Fetch and validate a single economic series for both regions."""

import csv
import http.client
import io
import json
import math
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlencode


class DataError(Exception):
    """A provider request failed or its response cannot be used safely."""


@dataclass(frozen=True)
class Series:
    title: str
    unit: str
    code: str
    monthly: bool = False

    @property
    def source(self):
        if self.monthly:
            return "https://data.bis.org/topics/CBPOL"
        return f"https://data.worldbank.org/indicator/{self.code}"


CATALOG = {
    "inflation": Series("Consumer price inflation", "annual %", "FP.CPI.TOTL.ZG"),
    "policy-rate": Series("Central bank policy rate", "%, month-end", "WS_CBPOL", True),
    "gdp": Series("Real gross domestic product", "constant 2015 USD", "NY.GDP.MKTP.KD"),
    "gdp-growth": Series("Real GDP growth", "annual %", "NY.GDP.MKTP.KD.ZG"),
    "unemployment": Series("Unemployment, modeled ILO estimate", "% of labor force", "SL.UEM.TOTL.ZS"),
}
LIMIT = 2 * 1024 * 1024


def period_grid(series, start, end):
    if not 1960 <= start <= end <= date.today().year:
        raise ValueError(f"Choose years between 1960 and {date.today().year}, in order.")
    if series.monthly:
        return [f"{year}-{month:02d}" for year in range(start, end + 1)
                for month in range(1, 13) if (year, month) <= (date.today().year, date.today().month)]
    return [str(year) for year in range(start, end + 1)]


def download(host, path, accept):
    connection = http.client.HTTPSConnection(host, timeout=45)
    try:
        connection.request("GET", path, headers={"Accept": accept, "User-Agent": "macroresearch/0.1"})
        response = connection.getresponse()
        if response.status != 200:
            raise DataError(f"{host} returned HTTP {response.status}.")
        declared = response.length
        if declared is not None and declared > LIMIT:
            raise DataError(f"{host} exceeded the response size limit.")
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise DataError(f"{host} exceeded the response size limit.")
        if declared is not None and len(raw) != declared:
            raise DataError(f"{host} sent an incomplete response.")
        return raw.decode("utf-8-sig")
    except TimeoutError:
        raise DataError(f"{host} timed out. Try again later.") from None
    except (OSError, http.client.HTTPException, UnicodeError):
        raise DataError(f"Could not read a complete UTF-8 response from {host}. Try again later.") from None
    finally:
        connection.close()


def world_bank_rows(body, series):
    meta, rows = json.loads(body)
    if not isinstance(meta, dict) or str(meta.get("sourceid")) != "2":
        raise DataError("Unexpected World Bank source.")
    if str(meta.get("pages")) != "1" or not isinstance(rows, list) or int(meta["total"]) != len(rows):
        raise DataError("Incomplete World Bank response.")
    for row in rows:
        if row["indicator"]["id"] != series.code:
            raise DataError("Unexpected World Bank series.")
        value = row["value"]
        if value is not None and type(value) not in (int, float):
            raise DataError("Invalid World Bank observation.")
        yield row["date"], {"USA": "us", "EMU": "euro_area"}[row["countryiso3code"]], value


def bis_rows(body):
    reader = csv.DictReader(io.StringIO(body), strict=True)
    required = {"DATAFLOW", "FREQ", "REF_AREA", "TIME_PERIOD", "OBS_VALUE", "UNIT_MULT", "UNIT_MEASURE"}
    header = reader.fieldnames or []
    if not required.issubset(header) or len(header) != len(set(header)):
        raise DataError("Unexpected BIS CSV header.")
    for row in reader:
        if None in row or None in row.values():
            raise DataError("Incomplete or extra BIS CSV fields.")
        if (row["DATAFLOW"], row["FREQ"], row["UNIT_MULT"], row["UNIT_MEASURE"]) != (
            "BIS:WS_CBPOL(1.0)", "M", "0", "368"
        ):
            raise DataError("Unexpected BIS series, frequency or unit.")
        value = None if row["OBS_VALUE"] == "" else float(row["OBS_VALUE"])
        yield row["TIME_PERIOD"], {"US": "us", "XM": "euro_area"}[row["REF_AREA"]], value


def compare(name, start, end):
    series = CATALOG[name]
    periods = period_grid(series, start, end)
    if series.monthly:
        query = urlencode({"startPeriod": periods[0], "endPeriod": periods[-1]})
        body = download("stats.bis.org", f"/api/v1/data/BIS,WS_CBPOL,1.0/M.US+XM?{query}",
                        "application/vnd.sdmx.data+csv;version=1.0.0")
        rows = bis_rows(body)
    else:
        query = urlencode({"source": 2, "format": "json", "date": f"{start}:{end}", "per_page": 1000})
        body = download("api.worldbank.org", f"/v2/country/USA;EMU/indicator/{series.code}?{query}",
                        "application/json")
        rows = world_bank_rows(body, series)

    values = {period: {"us": None, "euro_area": None} for period in periods}
    seen = set()
    try:
        for period, region, value in rows:
            if period not in values or (period, region) in seen:
                raise DataError("Unexpected or duplicate observation period.")
            if value is not None and not math.isfinite(value):
                raise DataError("Non-finite observation.")
            values[period][region] = value
            seen.add((period, region))
    except (KeyError, TypeError, ValueError, OverflowError, RecursionError, csv.Error):
        raise DataError("Provider response does not match the expected format.") from None
    if not any(v is not None for pair in values.values() for v in pair.values()):
        raise DataError("No published observations for the selected years.")
    return [{"period": period, **pair} for period, pair in values.items()]
