# Module 3 Project Starter

## Run the provider-availability dashboard

This repository now includes the Phase 3 dashboard described in `BUILD_SPEC.md`.
It uses the canonical provider Parquet and the checked county-level eligible
population file; it does not contain hard-coded analytical values.

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL Streamlit prints in the terminal. The dashboard supports
county and specialty selection, a county-rate map, summary metrics, a
priority-county table, and a statewide-median comparison chart. If the
canonical Parquet is not present, first run the established provider-cleaning
pipeline to recreate `data/clean/providers_clean.parquet`.

The dashboard also compares provider-type enrollment-record shares for a
selected county against all California records. Its compact chart shows the
top ten types by county share plus Unknown when needed, without renormalizing;
a searchable, sortable table retains every category. It also compares multiple
specialties by unique location within a selected county and plots county
household income against the existing provider-location rate. Scatter hover
includes the ACS 90% margin of error, provider-location count, and eligible
count. The multi-specialty selector is independent of the single-specialty
rate filter. Local ACS source data and
provenance are in `data/auxiliary/`; the application makes no runtime Census
API call. Provider extract snapshot timing has not been verified and is
disclosed as such in the app.

The cleaned Parquet profile found 41,844 of 372,778 provider records lack
`FI_Provider_Type`; 370,671 lack `Threshold_Languages`; and 372,579 lack
`Other_Languages`. Unknown provider types are included in both percentage
denominators. The ACS extract contains all 58 counties joined by five-digit
FIPS, and includes B19013 estimates, 90% margins of error, 2020–2024 period
metadata, and income availability status. See `BUILD_SPEC.md` and
`data/auxiliary/README.md` for definitions and source details.

## Intended Users and Decisions

The dashboard is designed for healthcare planners, public health researchers, and healthcare organizations.

It helps users compare provider availability across counties and specialties, identify areas with relatively low provider availability, and support healthcare planning decisions.

## Live App and Demo Video

**Live App:** https://team-meddata-cxmo62uydkuuygelakawi8.streamlit.app

**Demo Video:** https://www.youtube.com/watch?v=xMJg7_EqEZ8

## Data Scope

The dashboard focuses on Medi-Cal Fee-for-Service (FFS) provider availability across all 58 California counties.

It uses the cleaned provider dataset and county-level Medi-Cal eligible population data. The cleaned provider dataset contains 372,778 enrollment records. The eligible population data is from September 2026.

The dashboard loads the cleaned provider dataset and keeps the columns needed for analysis rather than using a random sample.

The exact provider data snapshot date has not been confirmed, so the two datasets may represent different reporting periods.

## Current Limitations

- Results depend on the accuracy and completeness of the available data.
- Provider availability does not necessarily reflect actual appointment availability.
- County-level comparisons may not capture differences within individual counties.
---

Use this repository to investigate two candidate project Visions, combine the
team's evidence, and record a provisional starting point. The files are
scaffolds: replace the bracketed prompts with your team's own checked work.

## Start here

1. Choose one project area as a team.
2. Write two distinct candidate Vision statements in `project-start.md`.
3. Copy the same area and candidate statements to the top of every assigned
   role file.
4. Assign one role file to each teammate:

   - `objectives.md`
   - `alternatives.md`
   - `data-fit.md`
   - `auxiliary.md`
   - `technical.md`
   - `objections.md` - only for teams of six

5. Each teammate investigates both candidate Visions in their assigned file.
6. Reconvene and synthesize the team's evidence in `project-start.md`.
7. Put every teammate's GitHub username on its own line in `members.md`.

Do not force a final project choice in Module 3. Preserve the real questions
that the team still needs to answer.

## Required files

| File | Owner | Main question |
|---|---|---|
| `members.md` | coordinator | Who needs access to the private team repository? |
| `project-start.md` | coordinator, reviewed by everyone | What provisional starting point did the team establish? |
| `objectives.md` | Role 1 | What matters when this person makes the decision? |
| `alternatives.md` | Role 2 | How might the person make the decision today? |
| `data-fit.md` | Role 3 | What can the core data honestly support? |
| `auxiliary.md` | Role 4 | What decision-important input is missing? |
| `technical.md` | Role 5 | Can the team access and work with a promising source? |
| `objections.md` | Role 6, teams of six only | What could block trust, adoption, or action? |

## Evidence rules

- Separate sourced facts from AI-generated hypotheses.
- Link original sources for factual claims.
- Record what you checked and what remains uncertain.
- Do not claim the actual organization follows a process unless you verified it.
- Do not claim the data supports something that was not observed.
- Do not commit downloaded data, credentials, `.env` files, or private data.

## Safe Git contribution sequence

1. Pull the latest team work before beginning.
2. Edit only your assigned Markdown file.
3. Review `git status` and your file diff.
4. Commit with a clear message.
5. Pull again if a teammate may have pushed.
6. Resolve any conflict deliberately, then push one person at a time.

The coordinator commits `project-start.md` once. Other teammates should review
and contribute to its wording without creating competing copies.

## Pandas quiz tutor

Open a coding-agent session in this repository and say:

> Read `tutor.md` and tutor me for the Module 3 Pandas quiz.

The tutor generates difficult, one-at-a-time tracing questions covering the
Module 1–3 Pandas vocabulary, including `.loc`, `.iloc`, filtering, sorting,
cleaning, summaries, typed functions, and `.map()`. It deliberately excludes
`groupby` and later-course shortcuts.
