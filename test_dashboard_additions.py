import pandas as pd

from provider_analysis import (
    dashboard_outputs,
    income_rate_join,
    load_acs_income,
    provider_type_mix,
    specialty_location_comparison,
)


def sample_providers():
    return pd.DataFrame({
        "Provider_Number": ["P1", "P1", "P2", "P3"],
        "Service_Location_Number": [1, 1, 2, 3],
        "CountyName": ["Alameda", "Alameda", "Alameda", "Alameda"],
        "FI_Provider_Type": ["Physician", None, "Clinic", "Physician"],
        "FI_Provider_Specialty": ["Cardiology", "Neurology", "Cardiology", "Other"],
        "specialty_status": ["specified", "specified", "specified", "specified"],
        "geo_status": ["california"] * 4,
        "ca_county": ["Alameda", "Alameda", "Alameda", "Alameda"],
        "ca_county_fips": ["06001"] * 4,
    })


def test_type_mix_includes_unknown_and_sums_to_100_percent():
    df = sample_providers()
    mix, county_n, statewide_n = provider_type_mix(df, "Alameda")
    assert county_n == 4 and statewide_n == 4
    assert mix["provider_type"].eq("Unknown").any()
    assert abs(mix["county_pct"].sum() - 100) < 1e-10
    assert abs(mix["statewide_pct"].sum() - 100) < 1e-10


def test_specialty_locations_deduplicate_after_specialty_filter_and_coverage():
    df = sample_providers()
    result, coverage = specialty_location_comparison(df, "Alameda", ["Cardiology", "Neurology"])
    values = result.set_index("FI_Provider_Specialty")["provider_locations"].to_dict()
    # P1/L1 occurs twice, once under each specialty: one location in each.
    assert values == {"Cardiology": 2, "Neurology": 1}
    assert coverage == {"specified_records": 4, "total_records": 4, "coverage_pct": 100}


def test_multispecialty_control_is_independent_of_single_specialty_filter():
    df = sample_providers()
    eligible = pd.DataFrame({"CountyName": ["Alameda"], "reporting_month": ["2026-09"], "eligible_count": [100]})
    all_output = dashboard_outputs(df, eligible, specialty="All specialties", county="Alameda")
    cardio_output = dashboard_outputs(df, eligible, specialty="Cardiology", county="Alameda")
    mix_all = all_output["provider_type_mix"][0]
    mix_specialty_filter = cardio_output["provider_type_mix"][0]
    pd.testing.assert_frame_equal(mix_all, mix_specialty_filter)
    full, _ = specialty_location_comparison(df, "Alameda", ["Cardiology", "Neurology"])
    cardio, _ = specialty_location_comparison(df, "Alameda", ["Cardiology"])
    assert full["provider_locations"].sum() > cardio["provider_locations"].sum()
    assert all_output["provider_location_counts"]["provider_locations"].sum() > cardio_output["provider_location_counts"]["provider_locations"].sum()
    assert all_output["selected_county"]["locations_per_10k"].iloc[0] > cardio_output["selected_county"]["locations_per_10k"].iloc[0]


def test_acs_local_file_and_all_58_fips_join():
    income = load_acs_income("data/auxiliary/ca_county_acs_2024.csv")
    assert len(income) == income["county_fips"].nunique() == 58
    assert income["county_fips"].str.fullmatch(r"06\d{3}").all()
    assert income["median_household_income_estimate"].notna().all()
    rates = pd.DataFrame({"CountyName": income["county_name"], "locations_per_10k": 1.0})
    providers = pd.DataFrame({
        "geo_status": ["california"] * 58,
        "ca_county": income["county_name"].tolist(),
        "ca_county_fips": income["county_fips"].tolist(),
    })
    joined = income_rate_join(rates, providers, income)
    assert len(joined) == 58
    assert joined["median_household_income_estimate"].notna().all()
    assert set(joined["county_fips"]) == set(income["county_fips"])


def test_real_provider_data_profile():
    providers = pd.read_parquet("data/clean/providers_clean.parquet")
    assert len(providers) == 372_778
    assert providers["FI_Provider_Type"].notna().sum() == 330_934
    assert providers["Threshold_Languages"].notna().sum() == 2_107
    assert providers["Other_Languages"].notna().sum() == 199
    assert providers.loc[providers["geo_status"].eq("california"), "ca_county_fips"].nunique() == 58

