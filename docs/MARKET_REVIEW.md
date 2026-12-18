# Archived return coverage and timing sensitivity

Run scripts/17_selection.py against the checked source freeze and the pinned CAR archive. The script emits only aggregates under output/tables/market_review and hashes in output/audit/market_review/summary.json. No archival score enters the match or the estimate. The [separate reviewed workflow](MARKET_INPUTS.md) requires actual event timestamps, issue histories, sessions, returns and factors.

## Sample

Among 7,460 annual candidates, exclude all 42 records in repeated firm and notice-day groups. Reject duplicate archival keys. There are 7,374 one-to-one pairs with consistent supplied CUSIP and delay. Require the archived security code to match exactly, a nonempty security number, the same recorded market date and a populated short-window v field. This leaves 2,070 observations across 1,046 firms and 737 notice dates. The source dates and security identifiers remain provisional.

annual.csv counts matches by notice year among unambiguous records. selection.csv compares included and other unambiguous records with available values. Each standardized difference divides the mean gap by the square root of the average within-group sample variance. Mean words were 147.94 among matches and 75.61 among 5,324 other readable notices. Repeat-filing shares were 54.7% and 70.5%. The remaining records therefore cannot be assumed interchangeable with the matched sample.

## Sensitivities

means.csv preserves the archive's v and e labels for symmetric windows of one, five and thirty days on either side of the notice. Report available observations within the short-window sample, the common set with all six archived returns and a separate timing screen retaining supplied annual filings strictly later than the window width in calendar days. Calendar gaps cannot reconstruct trading days. The timing screen conditions on subsequent behavior and changes the sample. It does not isolate uncontaminated windows.

For each descriptive arithmetic mean, an intercept-only regression clusters by supplied firm and notice date. Independently recompute variance by summing squared group residual sums times G/(G−1) divided by n² for each dimension and subtracting the analogous firm-date intersection variance. Compare against statsmodels. Use the smaller cluster count minus one for pointwise 95% t intervals and two-sided tests of zero mean. Holm adjustment spans all 18 rows, retaining duplicate estimates and counting any failed tests conservatively. Nearby dates can still share trading days, especially at longer horizons. No inference accounts for missing firms or archival model uncertainty.

The short-window v mean was −0.02025 in stored units with two-way standard error 0.00213. It was −0.01939 across the 2,030 common observations and −0.02108 among 1,849 records with later supplied reports. Of 2,030 available long-window v records, 1,735 had the supplied annual report within 30 calendar days. Neither these differences nor tests of zero means identify investor inattention, disclosure trust effects or causal responses. Archived CAR construction remains independently unverified.
