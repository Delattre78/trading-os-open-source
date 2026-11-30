# Trading OS Open Source

Open-source tools for macroeconomic analysis and financial research.

Compare the United States and the euro area from a terminal. The tool aligns observations by calendar period, preserves missing values, and writes analysis-ready CSV or JSON with the provider, series identifier, unit, frequency and retrieval time. All queries go directly to public statistical APIs. No API key, account or package installation is required.

## Quick start

Use Python 3.10 or newer and Git. Run the commands from the repository root. On Windows, substitute `py -3` for `python3`.

```sh
git clone https://github.com/Delattre78/trading-os-open-source.git
cd trading-os-open-source
python3 -m macroresearch list
python3 -m macroresearch compare inflation --start 2020 --end 2024
```

## Choose a series

| Command argument | Measure | Frequency and source |
| --- | --- | --- |
| `inflation` | Consumer price inflation, annual change (%) | Annual · [World Bank WDI](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG) |
| `policy-rate` | Central bank policy rate (% at month end) | Monthly · [Bank for International Settlements](https://data.bis.org/topics/CBPOL) |
| `gdp` | Real GDP in constant 2015 US dollars | Annual · [World Bank WDI](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD) |
| `gdp-growth` | Real GDP growth (%) | Annual · [World Bank WDI](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG) |
| `unemployment` | Unemployment as a share of the labor force, modeled ILO estimate (%) | Annual · [World Bank WDI](https://data.worldbank.org/indicator/SL.UEM.TOTL.ZS) |

The World Bank supplies its published euro-area aggregate (`EMU`) and US series (`USA`). WDI consumer price inflation uses the provider's aggregation methodology. For research specifically about the ECB's inflation target, use Eurostat's HICP. The unemployment series uses ILO modeled estimates. The two GDP series answer different questions about economic size and growth.

BIS series `M.US` and `M.XM` report the end-of-month rate. The policy instrument changes over time. For example, the euro-area series switched from the main refinancing rate to the deposit facility rate in September 2024. The US series uses the target midpoint when a range applies. See the [US series](https://data.bis.org/topics/CBPOL/BIS,WS_CBPOL,1.0/M.US) and [euro-area series](https://data.bis.org/topics/CBPOL/BIS,WS_CBPOL,1.0/M.XM) for the historical definitions.

## Export and interpret a comparison

```sh
python3 -m macroresearch compare policy-rate --start 2023 --end 2024 --format csv > rates.csv
python3 -m macroresearch compare gdp --start 2015 --end 2024 --format json > gdp.json
python3 -m macroresearch compare --help
```

Years are inclusive. The default covers the current calendar year and the preceding four years. You can request years from 1960 through the present. Availability varies by series and region. Requests for the current year include months through the current calendar month.

Each period has one row with `us` and `euro_area` columns. An unpublished observation appears as an em dash in the terminal, an empty CSV cell or JSON `null`. Zero remains zero. The terminal rounds to three decimal places. CSV and JSON retain the parsed numeric values. No observation is interpolated or carried forward.

JSON stores metadata next to an `observations` array. CSV repeats the same metadata on every row. `retrieved_at` is the UTC time of the download. Providers can revise historical observations. Keep the original export when citing a result and credit the named provider and series.

Requests need HTTPS access to `api.worldbank.org` or `stats.bis.org`. A provider error, invalid response or completely empty period range produces a message on stderr and a nonzero exit status. Shell redirection creates or truncates the destination before running the command. Use a new filename when refreshing a saved dataset.

## Development

```sh
python3 -m unittest discover -s tests -v
```

The tests use synthetic provider responses and run offline. GitHub Actions runs the suite on pushes and pull requests. See the [contribution guide](CONTRIBUTING.md) and [roadmap](ROADMAP.md).

## Project and data rights

This project was built independently of Trading OS, the maintainer's private commercial application. The public-data client runs on its own.

The software and documentation are available under the [MIT License](LICENSE). Copyright (c) 2026 Delattre78.

Data reuse follows each provider's terms. See the [World Bank terms of use](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets) and [BIS terms of permitted use](https://data.bis.org/help/legal).
