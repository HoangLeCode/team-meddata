PURPOSE
Help a DHCS workforce-planning director understand the three new
comparisons and use them to identify counties for further investigation.
Address our professor's feedback to retain the existing dashboard
and add three meaningful comparison dimensions.

OUTPUTS
Produce a review in agents/chart-clarity-review.md containing:
- Exact selections and charts inspected.
- Observed clarity issues and supporting evidence.
- Prioritized recommendations, reasons, and verification steps.
- What could not be inspected.

RULES
Preserve analytical definitions and calculations.
Check titles, units, denominators, legends, hover text, missingness,
and explanations of which filters affect each chart.
Distinguish enrollment records from unique provider locations.
Do not imply income causes provider availability or that low recorded
availability confirms a shortage.
Do not invent findings. Clearly distinguish visual observations
from conclusions based only on code inspection.

TOOLS
Use repository inspection, Python, Streamlit AppTest, and browser
inspection if available.

SOURCES
Use app.py, the analysis backend, BUILD_SPEC.md,
CLEANING_DECISIONS.md, Census source metadata, and this feedback:
"Keep what you have but also add other dimensions of comparisons.
Maybe language spoken by provider, or use census data to add
household income and compare it. Think of 3 different things to add to dashboard."
