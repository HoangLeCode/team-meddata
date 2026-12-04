# Chart Clarity Review

## Recommendation disposition

1. **Accepted and implemented — clarify income-scatter filters.** The caption now says the single-specialty filter updates rates on the vertical axis and county selection highlights one county while keeping all other counties visible. This preserves the existing rate calculation.
2. **Adapted and implemented — compact provider-type comparison.** The chart now shows the ten largest types by selected-county enrollment-record share, plus Unknown when it is not already in the top ten. The same categories are compared with statewide shares using the original full-county and full-California denominators; the values are not renormalized. A searchable, sortable table contains all 89 categories. This adaptation was chosen because a compact chart supports quick comparison, while the full table preserves access to rare categories.
3. **Accepted and implemented — enrich scatter hover.** Point hover now includes the published ACS 90% margin of error, provider-location count, and eligible count, alongside county, income estimate, rate, and ACS period.
4. **Partially supported by user-reported visual evidence — keep headings and captions with charts.** The user reports that the income caption displays; there is still no browser screenshot available to independently assess how headings and captions sit with all charts.

## Changes and verification (2026-12-04)

- Updated `app.py` with the income-filter explanation, compact provider-type chart, full category table with search and sort controls, and scatter hover additions. Extracted the scatter builder to `dashboard_charts.py` to test the Plotly hover data directly.
- Added `provider_type_chart_subset` in `provider_analysis.py`. It selects the top ten county shares and adds Unknown only when absent. Both displayed shares remain byte-for-byte the calculated category percentages from the full denominators.
- Expanded `test_dashboard_additions.py` to check the top subset, original denominators and percentage formulas, all 89 searchable/sortable table rows, hover values, selected-county highlighting with the other 57 counties retained, specialty-filter rate changes, and unchanged All-specialties and Allergy rates for Los Angeles and San Diego.
- Verification: `.venv/bin/pytest -q` passed **35 tests**. The selected county table showed 89 categories, county enrollment records summed to 93,414 for Los Angeles, and California records summed to 360,870. Searching `Unknown` returned that one row; ascending sort by county share was monotonic. Top-chart shares were verified against the original category percentages and were not renormalized.
- Hover-data checks reconciled Los Angeles's ACS estimate/MOE and provider numerator/eligible denominator to the local tables. AppTest showed one highlighted Los Angeles point plus 57 other county points; switching from All specialties to Allergy changed the selected county rate while preserving the other counties in the scatter.
- Existing rates remain unchanged: All specialties—Los Angeles 228.2669506848, San Diego 290.5820288852; Allergy—Los Angeles 0.2747853652, San Diego 0.5805006285 locations per 10,000 eligibles.

## Manual visual observations (reported by the user; not independent data validation)

- The income caption and expanded hover fields display.
- The compact provider-type chart and full provider-type table display.
- Searching for `Unknown` returns 1 of 89 categories.
- With Madera selected and Allergy and Anesthesiology selected for the multi-specialty comparison, the chart displays 1 and 5 locations respectively, and the specialty-data coverage caption displays 35.93%.

These are rendering observations supplied by the user. They do not independently validate the underlying income values, margins of error, rate calculations, provider counts, or coverage calculation. Table sorting was exercised in AppTest, but it was not manually verified.

## Baseline inspection record (before these improvements)

| State | Exact selections | Charts and visible state checked |
|---|---|---|
| Starting view | County = All counties; Provider specialty = All specialties; multi-specialty selection = empty | Streamlit AppTest rendered three Plotly charts: existing county map, existing statewide-median county comparison, and income/rate scatter. Provider-type and multi-specialty sections show county-selection prompts. No exceptions. |
| Los Angeles, empty multi-select | County = Los Angeles; Provider specialty = All specialties; multi-specialty selection = empty | AppTest rendered four charts: map, existing county comparison, provider-type mix, and income/rate scatter. Multi-specialty section prompts for one or more specialties. No exceptions. Provider-type caption reports 93,414 county records and 360,870 California records. |
| San Diego, empty multi-select | County = San Diego; Provider specialty = All specialties; multi-specialty selection = empty | Same four charts and empty-selection prompt, with no exceptions. Provider-type caption reports 27,685 county records and the same 360,870-record California baseline. |
| Los Angeles, populated multi-select | County = Los Angeles; Provider specialty = All specialties; multi-specialty selection = Allergy and Anesthesiology | Five charts including the multi-specialty bar chart. The visible caption reports 35,140 of 93,414 county records with specified specialty (37.62%) and warns that locations overlap across specialties. No exceptions. Then Provider specialty was changed to Allergy; the multi-select values remained Allergy and Anesthesiology and the app still rendered five charts. |
| San Diego, populated multi-select | County = San Diego; Provider specialty = All specialties; multi-specialty selection = Allergy and Anesthesiology | Five charts; caption reports 11,719 of 27,685 records with specified specialty (42.33%) and warns that locations overlap. No exceptions. |

## Baseline findings and supporting evidence (before these improvements)

### Observed in AppTest

- The starting view clearly defers county-specific comparisons while County is All counties. For Los Angeles and San Diego, the provider-type comparison appears and the empty specialty comparison gives a direct prompt rather than an empty chart.
- Provider-type captions explicitly say enrollment records, distinguish them from providers and locations, identify the full California baseline, mention independence from the single-specialty control, and state that Unknown is included and percentages total 100%.
- The multi-specialty caption states county coverage, overlap between specialties, and independence from the single-specialty rate control.
- AppTest showed no app exceptions in the states above. With one specialty filter change, the independent multi-specialty selection remained selected.

### Confirmed by backend/data inspection (not visual observations)

- The provider-type comparison contains 89 categories in Los Angeles and San Diego. Calculated county and statewide shares each sum to 100% (floating point may display as 99.99999999999997 before formatting). Unknown is 10.17% in Los Angeles and 11.07% in San Diego; its statewide share is 11.25%. These are calculations from the cleaned extract, not claims about service capacity.
- With Allergy and Anesthesiology selected, unique location counts are Los Angeles: 100 and 2,021; San Diego: 49 and 635. Locations may contribute once to each specialty, as described in the caption.
- Source code labels the multi-specialty chart's x-axis as unique provider locations and its hover count the same way. The scatter axes label income in 2024 dollars and rate per 10,000 eligibles; its hover contains county, income, rate, and ACS period, but not the ACS MOE or rate numerator/denominator.
- The ACS source metadata identifies 2024 ACS 5-year Table B19013, 2020–2024, all households, 2024 inflation-adjusted dollars, and a 90% MOE. All 58 California counties match by five-digit FIPS; no income estimate is currently unavailable or suppressed. Thus, the unavailable-income warning does not appear in the inspected data state.
- The rate chart and income scatter use the existing selected-specialty county rate. For example, Los Angeles and San Diego are 228.27 and 290.58 locations per 10,000 eligibles under All specialties; under Allergy, they are 0.27 and 0.58. This illustrates that the single-specialty control affects rate values. It does not imply a causal relationship with income or prove a shortage.
- Source cleaning documentation records `FI_Provider_Type` missing on 41,844 of 372,778 rows. It reports language fields as very sparse (`Threshold_Languages`: 2,107 nonmissing; `Other_Languages`: 199 nonmissing), which supports not using provider-language coverage as one of these comparisons.

## Remaining browser-inspection limitation

Browser discovery returned no available browser, so I could not independently inspect typography, grouped-bar label legibility, the table toolbar/controls, responsive layout, or the rendered hover popovers. The manual observations above were provided by the user; they are not a browser inspection performed by the reviewer. AppTest and direct Plotly figure inspection verify that the app builds without exceptions and that hover templates/data contain the requested values, but do not independently confirm on-screen rendering. AppTest exercised table search and sort; only the `Unknown` search result has manual visual evidence.

Please capture these screenshots in the local or deployed app to finish the visual review:

1. **All counties starting view:** show the sidebar set to All counties and All specialties, the retained county charts, and the income scatter with its explanation that specialty changes rates and county selection highlights one point while retaining the other counties.
2. **Los Angeles or San Diego:** show the compact top-10-plus-Unknown provider-type chart, its non-renormalization caption, and the full table. Include the search and sort controls; the `Unknown` search has been observed, but table sorting has not been manually verified.
3. **Scatter hover:** show the selected county's hover popover with income estimate, 90% MOE, provider locations, eligible count, rate, and ACS period; keep the other counties visible.
4. **Madera, Allergy + Anesthesiology:** show the specialty-location chart and 35.93% coverage caption. The user has reported these rendering values, but a screenshot would allow independent visual inspection of the labels and chart context.
