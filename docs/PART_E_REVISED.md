# Part E. Team, spend and tools

## E1. Project spending

**Cloud Billing reported total project spending of $0.00, read November 25, 2026**, for **elated-lotus-508716-v7** (cmpe138-fa25). Reports was filtered to this one project, all services/SKUs/locations, all savings, and charge period September 15-November 25, 2026. September 15 is the project's creation date. Monthly grouping expands the displayed range to full September-November calendar months; on the reading date this still covers its lifetime. The page showed no cost rows and a $0.00 filtered total; it did not itemize a discount cause.

![Recorded Cloud Console evidence](../output/pdf/report-figures/total.png)

Figure E1. Actual Cloud Billing report, framed to show the selected period and total; browser chrome and billing-account identifiers are excluded. The page warns that usage costs can take hours, and sometimes more than 24 hours, to appear. This is the displayed total as read, not a final invoice or a claim that the recent verification incurred no usage.

The 171.86 GB/day before and 69.09 GB/day after figures in Part C are hypothetical frequency-weighted processed bytes. They are not the project's accumulated spending and are not substituted for the Billing total.

## E2. Confirmed ownership and repository evidence

The team confirmed these full names and responsibilities. Named files and repository references are listed below.

| Member | Team-confirmed work / named files | Repository reference |
| --- | --- | --- |
| Timothy Fan | Part A: sql/seed.sql, sql/check-seed.sql and README.md data/setup content. | fa31b59 (seed), ac762a8 (checks), bc32cb3/c68234c (README), November 12. |
| Jonathan Ogunfunmi | Part B: original workload.sql and workload statements; canonical replacement is sql/workload.sql. | cc002b2, November 12, JonathanOgu. The old root file was replaced in the verified release. |
| Leo Nguyen | Part C analysis. Current verified app/SQL/evidence are in app/, sql/ and evidence/; editable revision: docs/PART_C_CORRECTED.md. | 99d9c54, November 25, cmd-teemo; earlier README commits October 13. Revised report files are included in this release. |
| Yashas Satheesh | Assigned Part D review. | docs/PART_D_REVISED.md |

The history has work on October 13, November 12 and November 25. The existing phase-3 tag continues to identify the verified release. The revised report is not yet in that tag.

## E3. AI disclosure

Verified context for that paragraph: this session used OpenAI Codex for application/SQL repairs, measurement tooling and verification, and report drafting/assembly. Existing SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery lookup and tutorials.

## E4. Credentials

The instructor's review reported no credentials in the repository history. The current app uses the signed-in gcloud identity and keeps access tokens in memory. .env, credentials and service-account JSON patterns are ignored; raw customer results and browser evidence remain local. No authentication tokens or private billing-account identifiers are included in this report.
