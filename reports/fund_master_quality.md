# Fund Master and NAV History Quality Summary

Fund master source: `1788499983024-b042c300-01_fund_master.csv`
NAV history source: `1788499983331-4389156d-02_nav_history.csv`
Fund master shape: `(40, 15)` (rows, columns)
NAV history shape: `(46000, 3)` (rows, columns)

## Fund master values

### Fund houses

- `Aditya Birla Sun Life MF` — `3` row(s)
- `Axis Mutual Fund` — `4` row(s)
- `DSP Mutual Fund` — `3` row(s)
- `HDFC Mutual Fund` — `5` row(s)
- `ICICI Prudential MF` — `5` row(s)
- `Kotak Mahindra MF` — `4` row(s)
- `Mirae Asset MF` — `3` row(s)
- `Nippon India MF` — `5` row(s)
- `SBI Mutual Fund` — `5` row(s)
- `UTI Mutual Fund` — `3` row(s)

### Categories

- `Debt` — `6` row(s)
- `Equity` — `34` row(s)

### Sub-categories

- `ELSS` — `1` row(s)
- `Flexi Cap` — `2` row(s)
- `Gilt` — `2` row(s)
- `Index` — `1` row(s)
- `Index/ETF` — `1` row(s)
- `Large & Mid Cap` — `1` row(s)
- `Large Cap` — `14` row(s)
- `Liquid` — `3` row(s)
- `Mid Cap` — `7` row(s)
- `Short Duration` — `1` row(s)
- `Small Cap` — `6` row(s)
- `Value` — `1` row(s)

### Risk values

The source column is `risk_category`; the values below are its distinct risk classifications.

- `High` — `8` row(s)
- `Low` — `6` row(s)
- `Moderate` — `16` row(s)
- `Moderately High` — `4` row(s)
- `Very High` — `6` row(s)

## AMFI scheme-code comparison

- Distinct non-missing codes in fund master: **40**
- Distinct non-missing codes in NAV history: **40**
- Fund-master codes with at least one NAV-history row: **40 / 40**
- Missing code values in fund master rows: **0**
- Missing code values in NAV history rows: **0**
- Repeated AMFI codes in fund master rows: **0**
- Repeated `(amfi_code, date)` rows in NAV history: **0**

### Fund-master codes absent from NAV history

None

### NAV-history codes absent from fund master

None


## Data quality summary

Every non-missing fund-master code appears at least once in NAV history.
No missing codes, unmatched codes, or repeated code records were found by these checks.
