"""Build the compact California county income file from Census ACS sources.

Inputs are the official 2024 ACS 5-year Table B19013 table-based summary file
and the matching geography-label file. See data/auxiliary/README.md for URLs.
"""

import argparse
import csv
import hashlib
import json
from datetime import date
from pathlib import Path

import pandas as pd

from clean_provider_data import CA_COUNTIES


ROOT = Path(__file__).parent
OUTPUT = ROOT / "data" / "auxiliary" / "ca_county_acs_2024.csv"
METADATA = ROOT / "data" / "auxiliary" / "ca_county_acs_2024_metadata.json"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def prepare(table_path, geography_path, output=OUTPUT, metadata=METADATA):
    wanted = {}
    with Path(table_path).open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source, delimiter="|"):
            geoid = row["GEO_ID"]
            if geoid.startswith("0500000US06") and len(geoid) == 14:
                fips = geoid[-5:]
                wanted[fips] = {
                    "county_fips": fips,
                    "GEO_ID": geoid,
                    "median_household_income_estimate": row["B19013_E001"],
                    "median_household_income_moe": row["B19013_M001"],
                }

    with Path(geography_path).open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source, delimiter="|"):
            fips = row.get("TL_GEO_ID", "")
            if row.get("SUMLEVEL") == "050" and row.get("STATE") == "06" and fips in wanted:
                wanted[fips]["county_name"] = row["NAME"].removesuffix(", California").removesuffix(" County")

    county_names = {row.get("county_name") for row in wanted.values()}
    if (len(wanted) != 58 or any("county_name" not in row for row in wanted.values())
            or county_names != set(CA_COUNTIES)):
        raise ValueError(f"Expected 58 California counties joined by FIPS; got {len(wanted)}")

    result = pd.DataFrame(wanted.values())
    result["county_fips"] = result["county_fips"].astype("string").str.zfill(5)
    for col in ("median_household_income_estimate", "median_household_income_moe"):
        raw = pd.to_numeric(result[col], errors="coerce")
        # Census uses negative special values when an estimate is unavailable.
        result[col] = raw.where(raw.ge(0))
    result["income_status"] = result["median_household_income_estimate"].notna().map(
        {True: "available", False: "unavailable_or_suppressed"}
    )
    result["acs_vintage"] = "2024 ACS 5-year"
    result["acs_period"] = "2020-2024"
    result["income_universe"] = "All county households"
    result["income_variable"] = "B19013_E001"
    result["moe_variable"] = "B19013_M001"
    result["moe_confidence_level"] = "90%"
    result["income_dollars"] = "2024 inflation-adjusted dollars"
    result = result.sort_values("county_name").reset_index(drop=True)
    result.to_csv(output, index=False)

    meta = {
        "source_agency": "U.S. Census Bureau",
        "dataset": "American Community Survey 2024 5-year Detailed Tables",
        "period": "2020-2024",
        "table": "B19013",
        "measure": "Median household income in the past 12 months, in 2024 inflation-adjusted dollars",
        "universe": "Households",
        "estimate_field": "B19013_E001",
        "margin_of_error_field": "B19013_M001",
        "margin_of_error_confidence": "90%",
        "geography_join": "Five-digit county FIPS (state 06 + county FIPS); Census GEO_ID",
        "county_rows": len(result),
        "matched_counties": len(set(result["county_name"]) & set(CA_COUNTIES)),
        "unavailable_or_suppressed_counties": int(result["median_household_income_estimate"].isna().sum()),
        "source_table_url": "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b19013.dat",
        "source_geography_url": "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/documentation/Geos20245YR.txt",
        "source_table_sha256": sha256(table_path),
        "source_geography_sha256": sha256(geography_path),
        "prepared_on": date.today().isoformat(),
        "special_values": "Negative Census special values are stored as blank with income_status=unavailable_or_suppressed; estimate annotations are not present in the table-based summary file.",
    }
    Path(metadata).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return result, meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("table")
    parser.add_argument("geography")
    args = parser.parse_args()
    frame, details = prepare(args.table, args.geography)
    print(f"Wrote {len(frame)} California counties; {details['unavailable_or_suppressed_counties']} unavailable income estimates.")
