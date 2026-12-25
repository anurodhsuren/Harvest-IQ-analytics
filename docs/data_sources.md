

\# Public Market Data — August 2026



\## 1. Data Source

\- Source: AGMARKNET

\- Portal: https://agmarknet.gov.in/

\- Commodity: Apple

\- Reporting period: 1–31 August 2026

\- Download date: 23 December 2026

\- Price unit in source: Rs. per quintal

\- Client reporting unit: Rs. per kg



\## 2. Source Files



Original downloaded files (preserved unchanged):



\- agmarknet\_shimla\_apple\_aug2026\_raw.csv

\- agmarknet\_Delhi\_apple\_aug2026\_raw.csv

\- agmarknet\_Chandigarh\_apple\_aug2026\_raw.csv



All files are stored in:

`data/public\_market/daily\_raw/`



\## 3. Market Mapping



| Source market name | Required market |

|---|---|

| APMC Azadpur | APMC Azadpur |

| SMY Parala | SMY Parala |

| SMY Bhattakufar | SMY Bhattakufar |



Chandigarh and other additional markets were retained in the raw source files but excluded from the three-market working dataset.



\## 4. Processing



\- Combined the three downloaded CSV files.

\- Filtered records to the three required markets.

\- Preserved the original price values in the processed source-unit file.

\- Created a separate Rs. per kg working file.

\- Conversion: Rs. per quintal divided by 100.

\- Original raw files were not modified.

\- No missing dates were filled or estimated.

\- No records were removed based on Grade.



\## 5. Validation Results



| Check | Result |

|---|---:|

| Combined source records | 225 |

| Required-market records | 121 |

| APMC Azadpur | 65 |

| SMY Bhattakufar | 28 |

| SMY Parala | 28 |

| Missing values in working file | 0 |

| Non-positive prices | 0 |

| Invalid price ordering | 0 |



\## 6. Missing Days



| Market | Available days | Missing days |

|---|---:|---:|

| APMC Azadpur | 24 | 7 |

| SMY Bhattakufar | 28 | 3 |

| SMY Parala | 28 | 3 |



Detailed dates are recorded in:

`data/public\_market/processed/august\_2026\_missing\_days\_report.csv`



\## 7. Output Files



\- `august\_2026\_required\_markets.csv`

\- `august\_2026\_required\_markets\_rs\_per\_kg.csv`

\- `august\_2026\_missing\_days\_report.csv`



Location:

`data/public\_market/processed/`



\## 8. Limitations



\- Daily source CSVs contain minimum, maximum and modal prices.

\- Daily arrivals are not included in these downloaded files.

\- No daily arrival quantities have been estimated.

\- The dataset covers August 2026 only.

\- Source download date is 23 December 2026.
