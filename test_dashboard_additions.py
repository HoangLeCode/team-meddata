import pandas as pd

from provider_analysis import (
    county_analysis,
    dashboard_outputs,
    income_rate_join,
    load_acs_income,
    load_eligible_data,
    load_provider_data,
    provider_type_chart_subset,
    provider_type_mix,
    specialty_location_comparison,
)
from dashboard_charts import make_income_scatter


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


def test_provider_type_chart_subset_keeps_full_record_denominators():
    providers = load_provider_data("data/clean/providers_clean.parquet")
    mix, county_records, statewide_records = provider_type_mix(providers, "Los Angeles")
    subset = provider_type_chart_subset(mix)
    assert len(mix) == 89
    assert len(subset) in (10, 11)
    assert subset["provider_type"].eq("Unknown").sum() == 1
    original = mix.set_index("provider_type")
    for row in subset.itertuples():
        assert row.county_pct == original.loc[row.provider_type, "county_pct"]
        assert row.statewide_pct == original.loc[row.provider_type, "statewide_pct"]
    assert (mix["county_pct"] - mix["county_records"] / county_records * 100).abs().max() < 1e-12
    assert (mix["statewide_pct"] - mix["statewide_records"] / statewide_records * 100).abs().max() < 1e-12
    assert subset["county_pct"].sum() < 100
    assert subset["statewide_pct"].sum() < 100
    assert int(mix["county_records"].sum()) == county_records == 93_414
    assert int(mix["statewide_records"].sum()) == statewide_records == 360_870


def test_income_scatter_hover_has_moe_numerator_denominator_and_keeps_counties():
    providers = load_provider_data("data/clean/providers_clean.parquet")
    eligible = load_eligible_data("eligible_clean.csv")
    income = load_acs_income("data/auxiliary/ca_county_acs_2024.csv")
    rates = county_analysis(providers, eligible, "All specialties")["county_table"]
    table = income_rate_join(rates, providers, income)
    figure = make_income_scatter(table, "Los Angeles")
    assert figure.layout.yaxis.title.text == "Provider locations per 10,000 Medi-Cal eligibles"
    assert len(figure.data) == 2
    others = next(trace for trace in figure.data if trace.name == "Other counties")
    selected = next(trace for trace in figure.data if trace.name == "Selected county")
    assert len(others.x) == 57 and len(selected.x) == 1
    custom = selected.customdata[0]
    la = table.loc[table["CountyName"].eq("Los Angeles")].iloc[0]
    assert custom[0] == "Los Angeles"
    assert custom[1] == "2020-2024"
    assert selected.x[0] == la["median_household_income_estimate"]
    assert selected.y[0] == la["locations_per_10k"]
    assert custom[2] == f"±${la['median_household_income_moe']:,.0f}"
    assert custom[3] == f"{int(la['provider_locations']):,}"
    assert custom[4] == f"{int(la['eligible_count']):,}"
    hover = selected.hovertemplate
    assert "Income margin of error" in hover and "90% confidence" in hover
    assert "Provider locations" in hover and "Medi-Cal eligibles" in hover
    assert "ACS period" in hover

    allergy_rates = county_analysis(providers, eligible, "Allergy")["county_table"]
    allergy_table = income_rate_join(allergy_rates, providers, income)
    allergy_figure = make_income_scatter(allergy_table, "Los Angeles")
    allergy_selected = next(trace for trace in allergy_figure.data if trace.name == "Selected county")
    assert allergy_selected.y[0] != selected.y[0]
    allergy_others = next(trace for trace in allergy_figure.data if trace.name == "Other counties")
    assert len(allergy_others.x) == 57 and len(allergy_selected.x) == 1


def test_existing_county_rates_are_unchanged_for_allergy_and_all_specialties():
    providers = load_provider_data("data/clean/providers_clean.parquet")
    eligible = load_eligible_data("eligible_clean.csv")
    all_rates = county_analysis(providers, eligible, "All specialties")["county_table"].set_index("CountyName")
    allergy_rates = county_analysis(providers, eligible, "Allergy")["county_table"].set_index("CountyName")
    assert abs(all_rates.loc["Los Angeles", "locations_per_10k"] - 228.2669506848) < 1e-9
    assert abs(all_rates.loc["San Diego", "locations_per_10k"] - 290.5820288852) < 1e-9
    assert abs(allergy_rates.loc["Los Angeles", "locations_per_10k"] - 0.2747853652) < 1e-9
    assert abs(allergy_rates.loc["San Diego", "locations_per_10k"] - 0.5805006285) < 1e-9


def test_streamlit_provider_type_table_is_searchable_sortable_and_complete():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file("app.py", default_timeout=60).run()
    assert not app.exception
    app.selectbox[0].select("Los Angeles").run()
    type_table = next(frame.value for frame in app.dataframe if "Provider type" in frame.value.columns)
    assert len(type_table) == 89
    assert type_table["Provider type"].eq("Unknown").sum() == 1
    assert int(type_table["County enrollment records"].sum()) == 93_414
    assert int(type_table["California enrollment records"].sum()) == 360_870

    app.text_input[0].set_value("unknown").run()
    filtered_table = next(frame.value for frame in app.dataframe if "Provider type" in frame.value.columns)
    assert len(filtered_table) == 1 and filtered_table.iloc[0]["Provider type"] == "Unknown"

    app.text_input[0].set_value("").run()
    sort_widget = next(widget for widget in app.selectbox if widget.label == "Sort provider-type table by")
    sort_widget.select("County share (%)").run()
    app.checkbox[0].set_value(False).run()
    sorted_table = next(frame.value for frame in app.dataframe if "Provider type" in frame.value.columns)
    assert sorted_table["County share (%)"].is_monotonic_increasing

    app.multiselect[0].set_value(["Allergy", "Anesthesiology"]).run()
    specialty_widget = next(widget for widget in app.selectbox if widget.label == "Provider specialty")
    specialty_widget.select("Allergy").run()
    assert not app.exception
    assert app.multiselect[0].value == ["Allergy", "Anesthesiology"]

