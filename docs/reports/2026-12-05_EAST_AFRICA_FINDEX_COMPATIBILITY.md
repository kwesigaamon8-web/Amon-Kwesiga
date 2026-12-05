# Public data for an East African merchant onboarding dashboard

**ENIGMA Research Studio · 5 December 2026**

A regional payments team can use two World Bank Global Findex series as a country-level baseline when planning research for a merchant onboarding application in Kenya, Uganda and Tanzania. Both series carry an explicit CC BY 4.0 label and are comparable by definition and survey year. Keep national statistical data out of the paid export until the licence and geography for each proposed item have been checked. [Account ownership series](https://data.worldbank.org/indicator/FX.OWN.TOTL.ZS) · [Female account ownership series](https://data.worldbank.org/indicator/FX.OWN.TOTL.FE.ZS) · [World Bank dataset terms](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets)

## A verified starting dataset

Account ownership covers a financial institution or mobile-money-service provider among people aged 15 and older. The two percentages for 2024 use different population denominators. The overall measure uses all surveyed adults and the female measure uses female surveyed adults. Display these as survey estimates, at one decimal place, and keep the wave year visible. [Findex country-level data](https://www.worldbank.org/en/publication/globalfindex/download-data) · [2024 survey methodology](https://thedocs.worldbank.org/en/doc/be6615202d1f08a25855c8ac2d615122-0050012025/related/Survey-methodology.pdf)

| Market | All adults, 2021 | All adults, 2024 | Change, percentage points | Female adults, 2024 |
| --- | ---: | ---: | ---: | ---: |
| Kenya (`KEN`) | 79.2% | 90.1% | +10.9 | 86.5% |
| Uganda (`UGA`) | 65.9% | 72.8% | +6.9 | 66.4% |
| Tanzania (`TZA`) | 52.4% | 59.8% | +7.4 | 54.9% |

Source: The World Bank, World Development Indicators, Global Findex Database. Calculations use unrounded values and the table rounds to one decimal. The API returned nulls for 2022 and 2023. Keep these years as gaps in a chart. Use the figures to frame customer interviews and choose where to investigate onboarding barriers. Merchant volumes, payment activity, account access reliability and local demand need separate evidence. Country-level survey results do not resolve county or district differences. [All-adult API response](https://api.worldbank.org/v2/country/KEN;UGA;TZA/indicator/FX.OWN.TOTL.ZS?date=2021:2024&format=json&source=2&per_page=100) · [Female API response](https://api.worldbank.org/v2/country/KEN;UGA;TZA/indicator/FX.OWN.TOTL.FE.ZS?date=2021:2024&format=json&source=2&per_page=100) · [World Bank dataset terms](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets)

## National sources for a later release

| Source | Reuse terms observed | Decision for the paid dashboard |
| --- | --- | --- |
| Kenya National Bureau of Statistics (KNBS) | The repository identifies CC BY-NC 4.0 as its default unless a particular item states different terms. | Use repository material to locate sources. Import rows into the paid product only with item-specific terms or permission allowing the intended commercial use. [KNBS repository licensing section](https://repository.knbs.or.ke/) |
| Uganda Bureau of Statistics (UBOS) | Reproduction guidelines require a citation linking to the source’s original context and disclosure of editorial processing. Passing on the full contents of publications or newsletters commercially requires written permission. | Link to official publications as context. Review the terms of any table proposed for selective inclusion and obtain written permission before passing on full publication contents commercially. [UBOS usage and reproduction guidelines](https://www.ubos.org/about-us/guidelines-on-usage-and-reproduction-of-data/) |
| Tanzania National Bureau of Statistics (NBS) | The public licence allows permitted users to produce commercial value-added works using covered NBS data, subject to conditions. It requires attribution and an adaptation notice. Third-party data follow separate terms. | Confirm that the specific file is covered and that any catalogue access conditions are met. Preserve the prescribed notices in the dashboard and its export. [NBS licence agreement](https://www.nbs.go.tz/nbs/takwimu/references/Licence-Agreement-NBS.pdf) · [NBS site terms](https://www.nbs.go.tz/nbs/takwimu/references/Terms-and-Conditions.pdf) |

## Acceptance criteria for an implementation

1. **Import and label.** Key every row by ISO alpha-3 country code, series code and survey year. Keep the denominator in the indicator definition and store the data provider, licence URL, retrieval date and source update date.
2. **Preserve missing data.** Each Findex response contains 12 rows for 2021 through 2024. Across both series, the loader must produce 12 numeric observations and 12 nulls. Reject duplicate keys, percentages outside 0–100 and unknown country or series codes. Keep nulls distinct from zero.
3. **Control context imports.** Require the exact dataset link, entity type, geographic code system, reference period and permitted use before adding a national series. Link an excluded source from a references panel if it supplies useful context. A `KEN` row establishes a country relation only. A county-level join requires geographic identifiers compatible with the source geography and publication vintage.
4. **Keep attribution with the data.** Show the World Bank and Global Findex attribution on the chart and exported files. Describe rounding and the percentage-point calculation and carry forward the acknowledgment requirement where distributing data. Check the World Bank metadata for exceptions before adding any new series. [World Bank dataset terms and third-party exceptions](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets)

The tested scope is the two public aggregate Findex series. The eligibility, privacy terms and reuse rights of other national files and respondent-level data require separate review.
