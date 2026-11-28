# Aura Wealth – Complete (5 pages)

A Flask backend and a vanilla JavaScript single-page frontend with five pages:

1. **Dashboard** – business overview, financial parameters, revenue vs expenses chart, break-even target, recommendations and roadmap.
2. **Currency Converter** – converts between 12 currencies. Uses live rates when the internet is available, otherwise sample rates.
3. **Inflation Calculator** – future cost of goods and purchasing power of money, by country default or custom rate.
4. **SIP Calculator** – monthly investment growth with optional annual step-up, plus a year-by-year schedule.
5. **Investment Management** – add, price-update and delete holdings; totals, gain/loss and allocation by asset type.

Styled with the **Opulent Fintech System** tokens from `DESIGN_1.md`.

## Run it

**Windows:** double-click `start.bat`, then open http://127.0.0.1:5000

**macOS / Linux / manual:**
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Requires Python 3.9+. Google Fonts and icons load from the internet; without it the layout still works and icon names show as text.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

## Project layout

```
aura_wealth_complete/
├── run.py                       entry point
├── start.bat                    Windows one-click setup and run
├── requirements.txt             Flask
├── README.md
├── backend/
│   ├── app.py                   routes for all five pages + static files
│   ├── config.py                paths, host/port, FX live toggle
│   ├── store.py                 thread-safe, atomic JSON store
│   └── services/
│       ├── finance.py           dashboard metrics, break-even, recommendations
│       ├── validation.py        dashboard form validation
│       ├── calculators.py       inflation + SIP maths and input parsing
│       ├── fx.py                currency rates (live with offline fallback)
│       └── portfolio.py         holdings validation and summary
├── data/
│   ├── business.json            dashboard business profile
│   ├── history.json             5 prior months for the chart
│   ├── roadmap.json             improvement roadmap
│   ├── inflation_rates.json     default inflation rate per country
│   ├── fx_rates.json            sample currency rates (offline fallback)
│   └── portfolio.json           sample investment holdings (INR)
├── frontend/
│   ├── index.html               all five pages (one section each)
│   ├── css/styles.css
│   └── js/
│       ├── common.js            shared helpers (API, formatting, errors)
│       ├── app.js               router (switches pages by URL hash)
│       ├── dashboard.js
│       ├── currency.js
│       ├── inflation.js
│       ├── sip.js
│       └── investments.js
└── tests/
    ├── test_api.py              dashboard API tests
    └── test_tools.py            calculator, currency and investment tests
```

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/dashboard` | Dashboard payload |
| POST | `/api/diagnostic` | Save business parameters, return recalculated dashboard |
| POST | `/api/calc/inflation` | `{amount, years, country?, rate?}` → future cost, purchasing power, year-by-year |
| GET | `/api/calc/inflation-rates` | Default inflation rates by country |
| POST | `/api/calc/sip` | `{monthly, return_rate, years, step_up?}` → invested, value, gains, year-by-year |
| GET | `/api/fx/currencies` | Currency list and rate source |
| GET | `/api/fx/rates?base=INR` | All rates relative to a base currency |
| GET | `/api/fx/convert?amount=&from=&to=` | Convert an amount |
| GET | `/api/investments` | Holdings, totals, allocation |
| POST | `/api/investments` | Add a holding |
| PATCH | `/api/investments/<id>/price` | Update a holding's current price |
| DELETE | `/api/investments/<id>` | Delete a holding |

Validation errors return HTTP 400 with `{"error": "...", "errors": {"field": "message"}}`.

## Formulas

- **Inflation:** future cost = amount × (1 + r)^years; purchasing power = amount ÷ (1 + r)^years; value lost = 1 − 1 ÷ (1 + r)^years
- **SIP:** monthly contributions at the start of each month, compounded monthly at annual rate ÷ 12. Step-up raises the monthly amount once per year.
- **Investments:** invested = units × average cost; value = units × current price; gain = value − invested
- **Break-even (dashboard):** operating costs × 1.5 (from the original prototype)

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `AURA_HOST` | `127.0.0.1` | Bind address |
| `AURA_PORT` | `5000` | Port |
| `AURA_DEBUG` | `0` | Flask debug mode (development only) |
| `AURA_DATA_DIR` | `<project>/data` | Data folder |
| `AURA_FX_LIVE` | `1` | Set `0` to always use sample currency rates |

## Notes and limitations

- **Inflation rates** in `data/inflation_rates.json` are approximate defaults for illustration. Update them from official CPI releases.
- **Currency sample rates** in `data/fx_rates.json` are placeholders for offline use. Live rates come from the European Central Bank via Frankfurter (not every currency is covered; the converter labels which source was used).
- **Investment holdings** and business figures are sample data stored as local JSON. There is no login or database; add these before multi-user use.
- Calculators are educational estimates, not financial advice.
