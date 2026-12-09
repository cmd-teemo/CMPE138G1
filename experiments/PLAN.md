# Phase 3 predictions recorded before execution

Project: `elated-lotus-508716-v7`, dataset: `cmpe138_project`, US.
Each query uses named parameters, query cache disabled and a 500,000,000-byte cap.
No new benchmark is substituted for the frozen November 25 Phase 2 measurements.

1. **FD audit.** A subcategory-to-category rule is a plausible catalog taxonomy
   rule, pending confirmation of its intended meaning. City-to-state is unsafe;
   different states can contain cities with the same name. Neither product ID nor
   current catalog price determines a historical line price. Check grouped
   distinct dependent values, counting NULL explicitly. Data can reject a rule;
   passing this check cannot establish its meaning.
2. **MCP agent (G1).** Three read tools reuse Q02, Q03-after and Q05-after. A
   Gemini model on Vertex AI in the dataset project should select a tool and
   parameters without writing SQL. Expect Q03 to process approximately 25.4 MB,
   Q05 about 1.03 MB, and Q02 about 75 kB on the seeded snapshot. No latency or
   recommendation-quality improvement is assumed. Test tool/parameter selection,
   grounded product IDs, invalid arguments, query cap and transcript completeness.
   Model/billing verification remains subject to the user's credit/budget input.
3. **Concurrency (G3).** Two optimistic product edits load the same original
   values. Expect one commit and either one concurrent-transaction abort or one
   failed stale-value assertion; no silent lost update. A fresh reload is required
   before retry. Restore the exact original product fields in a finally block and
   record restoration. Simultaneous submission is not proof of overlapping writes.
4. **Constraint checks (G5).** Check all eight logical keys and all modeled
   references in one script, including the three undeclared summary references
   and the known unresolved item-to-product references. A controlled duplicate in
   an isolated copy should be reported, followed by a successful reset check.
   Isolation protects application tables and avoids asserting invalid declared
   constraints to the query optimizer.
5. **Mapping (G4).** Map scalar entities and 1:N relationships directly; make
   separate, position-keyed relations for repeated/nested values so duplicate
   array entries and order survive. Expect more tables and joins than the current
   BigQuery design. List every added relation and every omitted domain entity.
6. **Build Part D (G2).** The exact decomposition and its predicted columns/scan
   cost will be recorded after FD audit and before building any experimental
   tables. Build beside originals; compare full rows and three uncached runs per
   affected statement. Do not infer a speedup from smaller scans alone.
