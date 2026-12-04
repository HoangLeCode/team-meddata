# County income data source

`ca_county_acs_2024.csv` is a compact, locally stored extract of the U.S.
Census Bureau's 2024 American Community Survey (ACS) 5-year Detailed Table
B19013 for all 58 California counties. It contains the 2020–2024 estimates for
median household income in the past 12 months, in 2024 inflation-adjusted
dollars, and the published 90% margins of error. The table universe is all
households in the county, not Medi-Cal households.

The extract is joined to provider county rates on the five-digit county FIPS
code. `GEO_ID`, county name, estimate, margin of error, availability status,
ACS vintage and period, variable IDs, universe, dollar basis, and MOE level are
retained in the CSV. Source URLs and SHA-256 hashes are in
`ca_county_acs_2024_metadata.json`. The raw Census source files are not needed
at runtime.

To regenerate after downloading the two Census sources, run:

```bash
python prepare_acs_income.py path/to/acsdt5y2024-b19013.dat path/to/Geos20245YR.txt
```

Official inputs:

- [B19013 table-based summary file](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b19013.dat)
- [2024 ACS 5-year geography labels](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/documentation/Geos20245YR.txt)
- [B19013 variable definition](https://api.census.gov/data/2024/acs/acs5/variables/B19013_001E.html)

Negative Census special estimate values are treated as unavailable and stored
as blank, with `income_status=unavailable_or_suppressed`. The 2024 source has
no such California county values. The table-based summary file includes
estimates and margins of error but not annotation fields; the metadata records
that limitation.

The provider extract's point-in-time snapshot date remains unverified. The
maximum `Enroll_Status_Eff_DT` is an enrollment effective date, not the date on
which DHCS took the snapshot.
