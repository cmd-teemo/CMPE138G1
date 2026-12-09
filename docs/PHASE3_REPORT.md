# Cymbal Pets
Design retrospective

## Phase 3 report | CMPE 138 | Group 1 | December 8, 2026

**Timothy Fan, Leo Nguyen, Jonathan Ogunfunmi, Yashas Satheesh**

github.com/cmd-teemo/CMPE138G1

| Release | Evidence boundary |
| --- | --- |
| phase-2-redo / 67f6393 | Team-selected corrected Phase 2 baseline. No tag named phase-2 exists. |
| phase-3 / 6d00842 | December 1 demo release. Preserve this tag. |
| phase-3-report | Post-demo report, MCP agent and verified-evidence release. The existing phase-3 demo tag is preserved. |

## Scope and findings

Parts A-F analyze the eight application tables from the corrected Phase 2 design. December 8 live metadata confirms that schema; experimental p3_* tables are separate. Historical November 25 workload jobs remain frozen evidence. New checks, the MCP/Vertex transcript, decomposition, concurrency and integrity experiments have their own SQL, job IDs and outputs.

| Application table | Rows | Logical bytes |
| --- | --- | --- |
| customers | 92,000 | 4,398,001 |
| orders | 1,945,000 | 84,174,995 |
| order_items | 4,316,985 | 172,679,400 |
| products | 205 | 3,703,390 |
| product_images | 205 | 74,391 |
| product_manuals | 9 | 3,486 |
| pc_product_pairs | 42,230 | 1,013,520 |
| pc_customer_profiles | 92,000 | 25,328,723 |

Critical corrections: customer participation is optional (640,900 NULL order customer IDs); repeated fields prevent a blanket 1NF/BCNF claim; 25,535 inherited item references have no catalog product. The team confirmed unit price on December 8, so Q08/Q09 now multiply by quantity. Part G reports executed evidence, with limitations stated where the rubric and the experiment differ.

Before submission: confirm the diagram matches class notation and check Billing > Reports at least a day after the first successful Vertex run. The education billing link is verified; credit balance/charge attribution is not. Submission deadline: December 10, 2026, 11:59 PM Pacific.

## Part A. The schema actually built

Composite attributes: description_embedding and image_embedding each contain result {FLOAT64} and status STRING; image_ref/ref contain uri STRING, version STRING, authorizer STRING, details JSON. Metadata is a repeated (name STRING, value STRING) composite. Object metadata ref.uri is an alternate candidate key; both underlined pair IDs jointly identify a directed aggregate. All other attributes shown are scalar.

Awkward places: purchased IDs/categories are relationships stored as independent arrays, not a dated purchase history. A line can lack a matching catalog product (25,535 cases); pair-anchor and pair-related lookups each miss 205 rows. Orders may have no customer. Images link through the URI column, not product_id; manuals are disconnected. store_id and supplier_id have no corresponding tables in this slice. Repeated embeddings/metadata resist a purely scalar ER drawing. Six base PKs and only two FKs are declared, all NOT ENFORCED; dashed links are not invented declarations.

## Part B. Dependencies from meaning

Let R(T) be exactly the attributes of table T in Part A, with single-valued STRUCT paths expanded for FD analysis. Braces denote sets. Each grouped right-hand side stands for one FD per attribute; this is a generating basis F, and F+ contains its trivial, augmented and transitive consequences. Keys refer to the intended valid relation, not an enforcement promise from BigQuery. Optional values remain explicit in SQL checks.

| Table / grain | FD basis and domain meaning |
| --- | --- |
| customers / a customer | customer_id -> R(customers). One assigned customer identifier denotes one customer record; names/city/state/loyalty can repeat across customers. |
| orders / an order | order_id -> R(orders). One order identifier fixes its optional customer, store, date, type and payment method. NULL customer_id means no attributed customer in this source, not a broken FK. |
| order_items / a line | order_item_id -> R(order_items). A line has one order, product ID, quantity and historical UNIT price. The same product can occupy several lines at different prices. Current product price does not determine historical unit price. |
| products / a catalog item | product_id -> R(products). A product identifier fixes the current catalog values and imported nested assets. uri -> image_ref.uri and image_ref.uri -> uri express the chosen import invariant: both fields name the same image object, even when several products could reuse it. |
| product_images / current image object | uri -> R(images); ref.uri -> uri; generation -> ref.version; ref.version -> generation. URI and ref.uri alias the same object. For pinned GCS metadata, version is the decimal string form of generation. The generation number is not assumed globally unique across objects. |
| product_manuals / current manual object | The same object-metadata basis as images: uri -> R(manuals); ref.uri -> uri; generation <-> ref.version. URI keys apply to the current object snapshot; a version-history design would require a different identifier. |
| pc_product_pairs / directed pair | {product_id, related_product_id} -> orders_purchased_together. The aggregation stores one count of distinct shared orders for each ordered pair. Reversing the IDs is a different row, even if the count is symmetric. |
| pc_customer_profiles / purchasing customer | customer_id -> {purchased_product_ids, purchased_categories}. The GROUP BY produces one profile containing two distinct-value sets. It does not store purchase dates, quantities, prices, counts or product-to-category correspondence. |

The URI equality is an explicit import rule, verified row by row, not a claim that a photo determines a product. It must be removed from F if the application later permits different values in those fields. The GCS generation/version meaning comes from ObjectRef documentation [1]. A data snapshot cannot establish that rule by uniqueness alone. No FD is assumed from city to state, subcategory to category, brand to category, supplier to brand, or current product price to historical line price.

## Part B. Candidate keys by closure

Compute X+ by starting with X and repeatedly applying the basis on the previous page until no new attribute is added. No empty-determinant/constant FD is adopted, so the empty-set closure is empty. Physical constants such as the all-NULL subcategory are not eternal business rules.

| Table | Closure, complete key set and minimality |
| --- | --- |
| customers | Start with {customer_id}; apply customer_id -> R(customers), giving {customer_id}+ = R(customers). No other rule produces the identifier; every key contains it. Removing it leaves empty closure. Sole candidate key: {customer_id}. |
| orders | Start with {order_id}; its FD adds every attribute, so {order_id}+ = R(orders). No other determinant produces order_id. Empty closure cannot recover it. Sole key: {order_id}. Optional customer IDs do not identify orders. |
| order_items | Start with {order_item_id}; its FD adds all attributes, so {order_item_id}+ = R(order_items). No rule produces the line ID otherwise. Empty closure fails. Sole key: {order_item_id}; the live (order_id, product_id) counterexample rules out that tempting alternate key. |
| products | {product_id}+ = R(products), by the product-key FD. {uri}+ = {uri, image_ref.uri}; {image_ref.uri}+ is the same two-attribute set and cannot reach product_id or price. Every key must contain product_id, and removing it fails. Sole key: {product_id}. |
| product_images | {uri}+ = R(images). Starting with {ref.uri}, add uri, then all its dependents: {ref.uri}+ = R(images). Both singleton keys are minimal. {generation}+ = {generation, ref.version}; version has the same closure, missing uri. Every key needs uri or ref.uri. Complete keys: {uri}, {ref.uri}. |
| product_manuals | {uri}+ = R(manuals). Starting with {ref.uri}, add uri and all its dependents: {ref.uri}+ = R(manuals). {generation}+ = {generation, ref.version}. Empty closure fails. Complete keys: {uri}, {ref.uri}. |
| pc_product_pairs | Let p=product_id, r=related_product_id, n=count. {p,r}+={p,r,n}; {p}+={p}; {r}+={r}; neither singleton reaches n or the other ID. Both IDs must be in any key. Sole candidate key: {p,r}. |
| pc_customer_profiles | {customer_id}+ = {customer_id, purchased_product_ids, purchased_categories} = R(profiles), by the profile FD. Arrays cannot derive the identifier under F. Empty closure fails. Sole key: {customer_id}. |

These are all candidate keys relative to the stated semantic basis, not merely the declared primary keys. Snapshot uniqueness of generation, product name or image URI in products does not promote it to a candidate key. Anonymous orders also demonstrate why customer_id is neither a required order attribute nor an order key.

## Observed key checks

The single design-check script reports zero duplicate groups and zero NULL rows for the eight chosen application keys and both ObjectRef URI alternate keys. All declarations remain unenforced. A key duplication would make identity ambiguous and can multiply joins; orders duplicate histories, line IDs double-count units/revenue, product IDs conflict on catalog values, object URIs conflict on metadata, and summary keys duplicate recommendations. Full output is in evidence/phase3-retrospective/constraints/results.json.

## Part B. Checks and counterexamples

Every adopted non-key FD has a grouped distinct-Y check. NULL is encoded in a one-field STRUCT so COUNT(DISTINCT) does not silently ignore it. Each query groups by the real determinant; the report summarizes the group output rather than exposing customer records.

```sql
-- Template instantiated for each X/Y below in sql/phase3/nonkey-fds.sql:
SELECT X, COUNT(DISTINCT TO_JSON_STRING(STRUCT(Y AS dependent))) AS ys
FROM cmpe138_project.TABLE
GROUP BY X;
-- A second aggregation reports COUNTIF(ys > 1), MAX(ys), and repeated-X groups.
```

| Table: X -> Y | X groups | Violations | Max Y |
| --- | --- | --- | --- |
| product_images: generation -> ref.version | 205 | 0 | 1 |
| product_images: ref.version -> generation | 205 | 0 | 1 |
| product_manuals: generation -> ref.version | 9 | 0 | 1 |
| product_manuals: ref.version -> generation | 9 | 0 | 1 |
| products: image_ref.uri -> uri | 205 | 0 | 1 |
| products: uri -> image_ref.uri | 205 | 0 | 1 |

Live job: cmpe138_2f3a86a1b2ba4fca8397254a1b08f069; 45,828 processed bytes, cache disabled. Every X is unique in this snapshot, so these passing results are weak observational support. The rule's meaning comes from the import contract/ObjectRef semantics. A separate equality audit found zero URI/version mismatches, including zero mismatches between ref.version and CAST(generation AS STRING).

## Rules rejected by the data

| Candidate dependency | Groups | Violating groups | Action |
| --- | --- | --- | --- |
| customers: address_city -> address_state | 12,883 | 2,215 | Reject; do not use for keys or decomposition |
| order_items: (order_id,product_id) -> price | 4,291,030 | 19,386 | Reject; do not use for keys or decomposition |
| products: subcategory -> category | 1 | 1 | Reject; do not use for keys or decomposition |

Subcategory has one all-NULL group with four categories: the unconditional grouped-column rule fails, but there are no populated subcategories with which to test a taxonomy rule on known values. We do not adopt it. City names span up to 30 states. Among 4,291,030 (order_id, product_id) groups, 25,857 repeat and 19,386 have different unit prices (maximum three). Keep the line ID. SQL and outputs are in sql/phase3/fd-checks.sql and the fd evidence directory.

## Participation is not a functional dependency

A separate live count found 640,900 NULL orders.customer_id values, zero NULL order_items.order_id values and zero NULL item product IDs. A nullable FK does not require a parent for NULL, so the orders-to-customers declaration can have zero orphans while many orders have no attributed customer. Q03 profiles exclude those orders. Pair counts use all orders and can still contain the missing product ID 122.

## Part C. Highest normal form

Classical 1NF requires scalar values. BigQuery ARRAY/STRUCT storage is useful, but copying it does not prove relational 1NF or BCNF. The table below distinguishes the physical nested table from its scalar projection; JSON details are treated as opaque document values with no internal FD claims. Single-valued STRUCTs are expanded into paths for that projection.

| Table / candidate keys | Non-superkey determinant | Highest form and stopping point |
| --- | --- | --- |
| customers / {customer_id} | None in F | BCNF. Atomic attributes and every adopted nontrivial determinant is the key. City -> state was refuted; no partial/transitive FD is invented. |
| orders / {order_id} | None in F | BCNF under the optional-customer model. One key determines the order; NULL customer IDs affect participation, not decomposition. No partial or transitive FD adopted. |
| order_items / {order_item_id} | None in F | BCNF. Historical price belongs to the line. Product ID and (order_id, product_id) do not determine it. No partial/transitive FD under F. |
| products / {product_id} | uri <-> image_ref.uri in the scalar projection | Physical table is below scalar 1NF: keyword and embedding arrays. Scalar projection is 2NF, not 3NF: product_id -> uri -> image_ref.uri is transitive to a non-prime attribute; URI is not a superkey. Single-attribute key excludes partial dependency. |
| product_images / {uri}, {ref.uri} | generation <-> ref.version | Physical table below scalar 1NF: metadata array. Flattened scalar core is 2NF, not 3NF/BCNF: uri -> generation -> ref.version; neither generation nor version is a semantic superkey, and they are non-prime attributes. No partial dependency on singleton candidate keys. |
| product_manuals / {uri}, {ref.uri} | generation <-> ref.version | Same structural classification as images even though all nine metadata arrays are empty today. Empty arrays do not remove the repeated-field domain. Scalar-core 2NF; same transitive violation. |
| pc_product_pairs / {product_id, related_product_id} | None in F | BCNF. Count depends on the whole directed pair; neither component determines it. Storing an aggregate does not itself violate BCNF. |
| pc_customer_profiles / {customer_id} | None at the top level | Below scalar 1NF: two independent arrays. A customer-key header alone is BCNF; scalar membership children require separate keys. Arrays store sets, not a history with dates or quantities. |

## Anomalies are concrete

The image core can be edited so generation and ref.version disagree; the duplicated URI aliases can diverge. Profiles and pair counts can become stale after order/category edits because they are stored summaries, not automatically maintained views. Their repair is a controlled refresh/rebuild plus validation. If the alias invariants are abandoned, remove those FDs and recompute the scalar-core classifications; the physical arrays still prevent the blanket scalar-1NF claim.

## Part D. A decomposition, step by step

Position: keep the imported product_images structure for this application, with alias checks and controlled rebuilds. To test that decision, first normalize its repeated metadata, then remove the generation/version transitive dependency from the scalar core. These are experimental tables beside the original; the application still reads its original eight tables.

## Step 1. Extract repeated metadata

For the scalar expansion of an image, write U=uri, P=metadata position, N=metadata name, W=metadata value; S={generation, content_type, size, md5_hash, updated, ref_uri, ref_version, ref_authorizer, ref_details}. The expanded relation is R(U,P,N,W,S), with identifier {U,P}. Its partial FD U -> S violates 2NF. Choose X={U}: X+={U} union S. Split into ImageCore(U,S) and ImageMetadata(U,P,N,W).

The intersection is {U}, which determines ImageCore, so the shared-attributes test gives a lossless join for the scalar expansion. U -> S stays in the core, and {U,P} -> {N,W} stays in metadata: dependencies are preserved. Arrays with no entries need a retained core row and an empty array on reconstruction; an inner UNNEST alone would lose them. Ordinals retain duplicate entries and array order rather than assuming names are unique.

## Step 2. Remove the transitive version alias

In the scalar core, choose X={generation}=G and V=ref_version. G+={G,V}; G is not a superkey because multiple object URIs may share a generation value. R1=ImageVersion(G,V). R2=ImageCore'(U,G,content_type,size,md5_hash,updated,ref_uri,ref_authorizer,ref_details).

R1 intersection R2 = {G}; G -> R1, so this split is lossless. G -> V and V -> G remain in R1. URI  ref_uri and URI -> all remaining core attributes remain in R2; URI -> V follows through URI -> G -> V. Thus the listed FDs are dependency-preserving. R1 has candidate keys G and V; R2 has URI and ref_uri; ImageMetadata has {URI,position}. These scalar pieces are BCNF under the stated basis. This does not declare generation globally unique in Cloud Storage [1].

```sql
-- Executed tables; original product_images is unchanged:
p3_image_core(uri,generation,content_type,size,md5_hash,updated,
              ref_uri,ref_authorizer,ref_details)
p3_image_versions(generation,ref_version)
p3_image_metadata(uri,pos,name,value)
-- Core JOIN versions USING(generation), then LEFT JOIN grouped metadata.
-- Reconstruct ref as STRUCT and metadata as an ordered ARRAY.
```

## Losslessness conditions and limits

The build first asserts non-NULL generation/ref and matching aliases, satisfied by all 205 current images. The reconstruction preserves every original field and compares complete row multisets, not only COUNT(*). The successful proof returned 205 original rows, 205 reconstructed rows and zero differing row groups. A future unpinned/NULL ObjectRef version needs an explicit representation change; the current experiment fails its precondition instead of silently losing it.

## Part D. Price and decision

## What the Phase 2 workload pays

None of Q01-Q12 reads product_images or product_manuals. Therefore this proposed image split adds no joins and **0 processed bytes/day** to that historical workload. That is the pre-run Part D price; an image-metadata read would newly require a version join and a grouped metadata join. The original image table occupies 74,391 logical bytes in the Phase 2 inventory. No fictitious Q13 frequency is added to the daily total.

| Measured design probe | Bytes / call | Three elapsed times (ms) | Median (ms) |
| --- | --- | --- | --- |
| Q13: original full metadata | 74,391 | 167, 709, 279 | 279 |
| Q13: reconstructed split | 97,803 | 581, 506, 631 | 581 |

Q13 is an explicitly added design probe, not a Phase 2 workload statement: COUNT(*) plus the byte length of every serialized row forces a full-field read without exporting access-reference payloads. It is run three times per design with cache disabled. Both probes report 205 source rows totaling 125,308 serialized bytes. The predicted direction was more key/join work and no guaranteed latency benefit; observed scan growth is 23,412 bytes (31.47%). Existing workload scan impact remains zero.

The split stores 67,324 + 5,330 + 25,149 = 97,803 logical bytes versus 74,391 originally. Here every generation is distinct and every image has one metadata entry, so removing a duplicate value adds relation keys without meaningful compression. Keep the imported structure; rebuild it from the source and run the URI/version checks after any direct change. If editable image metadata becomes frequent, reassess its anomaly cost and update both aliases in one transaction.

## What Phase 2 already bought us

| November 25 verified statement | Before bytes -> after bytes | Median ms before -> after |
| --- | --- | --- |
| Q03 / customer 29858 | 95,138,341 -> 25,402,504 | 213 -> 342 |
| Q05 / product 102 | 69,084,712 -> 1,026,472 | 332 -> 175 |

Profiles avoid repeatedly joining historical orders/items to find categories and purchased IDs. Pair summaries avoid the item self-join. Historical recurring work falls from 171,855,578,573 to 69,093,560,249 bytes/day including a 164,140,176-byte refresh (59.80%); frequencies are assumptions. Q03 got slower in the three-run sample despite scanning less: scan bytes do not determine scheduling, joins, UNNEST, sort or slot latency. Its larger remaining scan is not a demonstrated cause of the latency increase. These totals describe the exact historical SQL, including its old revenue interpretation.

## Part E. Concurrent changes

Consider two staff members loading the same product and editing it concurrently: an unconditional UPDATE risks a **lost update**, because the later writer can overwrite a decision made from stale values. Our application uses **optimistic concurrency control**: a multi-statement transaction compares the loaded name, price and description using IS NOT DISTINCT FROM, updates only that expected version, and ASSERTs exactly one affected row. BigQuery provides ACID transactions with snapshot isolation; concurrent multi-statement transactions mutating the same table can conflict and one aborts. The application surfaces the abort and requires reload/review, rather than blindly retrying a stale edit. If the second transaction starts after the first commits, the expected-value predicate fails and the assertion rolls it back. This prevents this stale-edit lost update but does not establish serializability for arbitrary business invariants; an ABA change can also escape value-token detection. BigQuery's standalone mutating-DML queue (up to two running, twenty pending, and conflict retries) is distinct from explicit-transaction conflict behavior [2,3].

## Scope of the protection

The token covers the three fields the interface edits. It does not include other catalog fields, a monotonic version number, or automatic summary refresh. A future multi-user application should add a revision token and validate any cross-row invariant in an appropriate atomic operation. The second supported proposal change deletes order items and their order in one transaction; the two DELETEs are one user change. Neither change makes BigQuery enforce declared PK/FKs.

## Verified unit-price correction since the baseline

On December 8 the team confirmed that order_items.price is the historical unit price. Current Q08/Q09A/Q09B therefore use SUM(quantity * price), not SUM(price). Repeated (order,product) lines with different prices are preserved. Catalog price is not substituted. Q03/Q05 SQL is unchanged, so its frozen byte/latency comparison remains applicable. The full historical daily total above is not relabeled as a newly benchmarked workload.

| Corrected query | Processed bytes | Three elapsed times (ms) | Median (ms) |
| --- | --- | --- | --- |
| Q08 | 103,611,496 | 242, 224, 209 | 224 |
| Q09A | 169,267,376 | 3507, 2561, 984 | 2561 |
| Q09B | 169,265,160 | 1020, 1045, 1174 | 1045 |

For Q08, adding quantity raises scan bytes from 69,075,616 to 103,611,496; Q09 already read quantity, so its byte totals are unchanged. Q08 returns Food 249,790,645.41, Accessories 197,895,430.37, Health & Wellness 140,336,360.98 and Toys 50,415,389.44 (display rounded to two decimals). These retain the source FLOAT64 values and the existing inner join, which excludes lines whose product is absent. They are category totals over the available catalog match, not a complete source-ledger reconciliation.

## Reproduction

```bash
python3 -m experiments.retrospective revenue --project elated-lotus-508716-v7
python3 -m unittest discover -v
# New evidence: evidence/phase3-retrospective/revenue/results.json
# Immutable older SQL: evidence/live-benchmark/verification-manifest.json
```

## Part F. Team and tools

REST queries/results use the selected Cloud project. The MCP server executes team SQL; Vertex receives the visible tool result. The review box is a responsibility, not a deployed service.

## Named responsibilities

Timothy Fan: source selection, seed/reset and integrity checks. Jonathan Ogunfunmi: workload queries and workload interpretation. Leo Nguyen: Part C measurements, application, integration, report assembly and MCP/Vertex agent. Yashas Satheesh: design and concurrency review responsibility. Names on boxes identify these responsibilities.

## AI disclosure

Verified context for that paragraph: this session used OpenAI Codex for application/SQL repairs, measurement tooling and verification, and report drafting/assembly. Existing SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery lookup and tutorials. For the December 8 retrospective, OpenAI Codex also helped inspect the rubric/repository, draft dependency/normalization reasoning, implement the fixed-query MCP server and Vertex host, execute bounded verification, and generate this report. The demonstrated Gemini 3.8 Flash agent chose a tool and summarized public catalog rows through Vertex AI; it did not generate SQL. The historical disclosure is retained for team review, and members remain responsible for the claims and code.

## Evidence boundaries and release

BigQuery data/jobs run in elated-lotus-508716-v7; source files, application, MCP and host run on the laptop. Vertex runs in the same project at the global model endpoint; BigQuery remains US. ADC tokens stay in memory. No credentials are committed. The report/agent release is phase-3-report; the phase-3 demo tag is preserved. No Canvas upload/message has been sent.

Verification: 42 automated tests pass, including the real stdio handshake/rejection boundary, parameter binding, byte-cap rejection, product-ID grounding guard, unit-price semantics and local HTTP routes. Cloud outputs are stored separately from fixtures. Part G pages state predictions and observed results; test fixtures are not presented as Vertex evidence.

## Part G1. AI agent through MCP

Expected before execution: the model should select an allowlisted team query and bind its arguments, with no model-authored SQL. A catalog lookup was expected to scan about 75 kB. No recommendation-quality or latency improvement was assumed. The written pre-run plan is experiments/PLAN.md.

## Design and actual transcript

The host negotiates MCP 2025-11-25 over stdio. Fixed tools: recommend_from_history (Q03-after), frequently_bought_together (Q05-after), catalog_by_budget (Q02). Exact arguments are validated and bound, a dry run precedes execution, a 100,000,000-byte cap applies, cache is disabled, and at most five rows return. No tool accepts SQL or writes data. Gemini 3.8 Flash runs through Vertex AI in the dataset project using ADC [4-7].

**User (verbatim):** Find in-stock products in the Toys category costing at most 50 dollars. Recommend from the returned public catalog rows and explain the ranking.

```sql
MODEL -> MCP tools/call: catalog_by_budget({"category":"Toys","budget":50})
TOOL -> Q02: 75,421 estimated/processed bytes; returned rows below.
```

| Returned product | ID | Price | Rating |
| --- | --- | --- | --- |
| Cozy Naps Catnip Toy Ball | 157 | $4.99 | 4.8 |
| Playful Pup Chew Toy | 56 | $8.99 | 4.8 |
| Playful Pup Treat Dispenser | 62 | $19.99 | 4.8 |
| Cozy Naps Catnip Toy | 33 | $6.99 | 4.7 |
| Cozy Naps Catnip Toy Bird | 169 | $6.99 | 4.7 |

**Model (verbatim):** Here are the top in-stock products in the Toys category priced at or below $50: Cozy Naps Catnip Toy Ball (ID: 157, $4.99, rating 4.8), Playful Pup Chew Toy (ID: 56, $8.99, rating 4.8), Playful Pup Treat Dispenser (ID: 62, $19.99, rating 4.8), Cozy Naps Catnip Toy (ID: 33, $6.99, rating 4.7), and Cozy Naps Catnip Toy Bird (ID: 169, $6.99, rating 4.7). The ranking is determined by a fixed SQL heuristic sorting products by rating descending, then price ascending, and is capped at five rows from a static catalog snapshot. It does not reflect real-time inventory updates, machine learning relevance, or causal factors.

Observed: tool/parameter selection 1/1 tested prompt; structured product-ID grounding 5/5; two model turns, 1,206 input tokens and 247 output tokens. End-to-end time 13,522 ms; model requests 4840, 3452 ms; BigQuery 217 ms, 10,485,760 billed bytes. These are one observation, not p95 latency or general routing accuracy. The full model/tool transcript and SQL hash are in agent/catalog.json; BigQuery job cmpe138_b5e4b4b017d04271bb6c639b9e443d71.

## Second live transcript: Q05 co-purchase

Recorded through the webapp's Agent chat with no earlier turns as context; expected Q05 to scan about 1.03 MB (experiments/PLAN.md). **User (verbatim):** Which products are frequently bought together with product 102?

```sql
MODEL -> MCP tools/call: frequently_bought_together({"product_id":102})
TOOL -> Q05-after: 1,026,472 estimated / 1,026,472 processed bytes; top 5 of 204 rows below.
```

| Returned product | ID | Category | Orders together |
| --- | --- | --- | --- |
| K9 Guard Dog Eye Wipes | 154 | Health & Wellness | 1,328 |
| K9 Guard Dog Ear Cleaner | 148 | Health & Wellness | 1,327 |
| Flea Fighter Plus for Cats | 10 | Health & Wellness | 1,230 |
| K9 Guard Dog Brush with Detangling Comb | 172 | Health & Wellness | 1,226 |
| K9 Guard Dog Shampoo and Conditioner Set | 124 | Health & Wellness | 1,222 |

**Model (verbatim):** Based on historical order co-occurrence counts, the products most frequently purchased together with product 102 are: K9 Guard Dog Eye Wipes (Product ID 154, 1,328 orders together), K9 Guard Dog Ear Cleaner (Product ID 148, 1,327 orders together), Flea Fighter Plus for Cats (Product ID 10, 1,230 orders together), K9 Guard Dog Brush with Detangling Comb (Product ID 172, 1,226 orders together), and K9 Guard Dog Shampoo and Conditioner Set (Product ID 124, 1,222 orders together). Please note that this ranking is derived from a fixed SQL co-purchase count heuristic on a historical snapshot and does not reflect machine-learned relevance, personal recommendations, causal relationships, or real-time data.

Observed: tool/parameter selection 1/1; structured product-ID grounding 5/5; two model turns, 920 input tokens and 234 output tokens. End-to-end time 10,545 ms; model requests 4421, 3069 ms; BigQuery 442 ms, 20,971,520 billed bytes, cache off. One observation. Transcript: evidence/phase3-webapp-agent/copurchase.json (SHA-256 in that folder's manifest.json); BigQuery job cmpe138_b14f1c77eeb245c79c1c1ffaa62b94e1.

## Limits and pending evidence

Across both prompts the model chose the intended tool with the intended arguments 2/2 and every structured product ID was grounded. The guard validates structured IDs; prose still needs review. Source names/descriptions can conflict. recommend_from_history (Q03) has local tests only; no customer-history payload was sent to the model. Billing Account for Education is verified; the user identified a $50 credit, but balance and next-day attribution remain unverified. First success: December 8, 7:29 PM Pacific. Check Billing > Reports after December 9, 7:29 PM; stop if usage is not covered.

```sql
gcloud auth application-default login
python3 -m agent --project elated-lotus-508716-v7 --question 'Find Toys below 50 dollars.'
# Full instructions and saved-transcript option: agent/README.md
```

## Part G2. Build and measure the split

Expected: complete-row reconstruction with zero differences; no impact on the existing Q01-Q12 workload because it never reads images; more key/join work for the added full-metadata probe, with no promised latency benefit. The exact prediction, preconditions and expected 205 rows were saved in split/prediction.json before this run.

| Executed table | Rows | Logical bytes |
| --- | --- | --- |
| product_images | 205 | 74,391 |
| p3_image_core | 205 | 67,324 |
| p3_image_versions | 205 | 5,330 |
| p3_image_metadata | 205 | 25,149 |

## One full-row multiset proof

```sql
WITH reconstructed AS ( /* sql/phase3/reconstruct-images.sql */ ),
a AS (SELECT TO_JSON_STRING(t) row_json, COUNT(*) n
      FROM cmpe138_project.product_images t GROUP BY row_json),
b AS (SELECT TO_JSON_STRING(t) row_json, COUNT(*) n
      FROM reconstructed t GROUP BY row_json)
SELECT (SELECT SUM(n) FROM a) original_rows,
       (SELECT SUM(n) FROM b) reconstructed_rows,
       COUNTIF(IFNULL(a.n,0)!=IFNULL(b.n,0)) differing_row_groups
FROM a FULL OUTER JOIN b USING(row_json);
-- Output: 205 | 205 | 0
```

Proof job: cmpe138_b8a4020b204f40b9acc63c0f63445eff. All original fields, metadata positions and ref components are compared; identical row counts alone would be insufficient. Null/ref preconditions passed. None of the application's tables was replaced.

| Uncached run | Original bytes / ms | Split bytes / ms |
| --- | --- | --- |
| 1 | 74,391 / 167 | 97,803 / 581 |
| 2 | 74,391 / 709 | 97,803 / 506 |
| 3 | 74,391 / 279 | 97,803 / 631 |
| Median | 74,391 / 279 | 97,803 / 581 |

The 0-byte historical-workload price holds. The added probe confirms the predicted overhead direction, not a numerically predicted timing: 31.47% more scan bytes and median 279 -> 581 ms. This is not a claim that a Phase 2 workload query gained or lost a join. The rubric's affected-workload comparison is vacuous for this table; Q13 is disclosed as an extension and the grader may require a different case for full G2 credit.

```bash
python3 -m experiments.retrospective split --project elated-lotus-508716-v7
# Code: sql/phase3/split-images.sql, reconstruct-images.sql
# Outputs: split/results.json, prediction.json, table-sizes.json
```

## Part G3. Execute the concurrency case

Expected: one of two edits using the same loaded values commits; the other gets a table-write conflict or fails the stale-value assertion. There should be no silent lost update. Restore the exact original fields afterward. This prediction was written before execution in experiments/PLAN.md.

## Actual operation

Two ADC clients, with credentials warmed in memory, wait on a Python threading barrier and submit the application's exact update-product.sql against product 102. Both append [G3] to the same original name without changing price or description. Local submission times differ by 0.14 ms; BigQuery's returned conflict explicitly demonstrates overlapping writes, rather than assuming a barrier proves overlap.

| Session | Full BigQuery parent job ID | Observed result |
| --- | --- | --- |
| 1 | cmpe138_cdd87d12e21444fea141ef0a7d5c475a | Committed; returned product 102 with [G3] suffix |
| 2 | cmpe138_3dc57847b9624a8d830734f8a4912e65 | Aborted: concurrent update against products |

```sql
Before: product_id=102, name='Ocean Bites Hairball Remedy', price=8.99
After:  product_id=102, name='Ocean Bites Hairball Remedy [G3]', price=8.99
        description unchanged; exactly one guarded update committed
Serial stale follow-up: 'Product changed since loading; reload and review'
Reset:  original name, price and complete description restored
        reset_matches_original = true
```

The committed query processed 3,772,466 bytes and took 4,510 ms. The other session returned BigQuery's concurrent-update error, matching the explicit-transaction expectation [2,3]. After the winner committed, resubmitting the same original expected values failed the application's assertion; this is the serial stale-input comparison. One successful update followed by a rejected stale update produces the same final row. This test does not prove serializable behavior for other operations or cover ABA/revision-token weaknesses.

Reset verification: the restore transaction and a fresh SELECT returned an exact match to the original product fields. The reset job was cmpe138_4f07e601795a413e9462a511476e2202; the fresh verification job was cmpe138_4c8fc94b7cb8402383c0524df70b7c4a. Full before/after descriptions, both returns/errors and local timestamps are in concurrency/concurrency.json. Tokens are absent.

```bash
python3 -m experiments.retrospective concurrency --project elated-lotus-508716-v7
# Do not run while another person edits product 102 or resets the dataset.
# Script restores with a guarded transaction, then checks the exact original row.
```

## Part G4. Map the ER diagram to tables

Expected before running: scalar entities map directly; each repeated attribute needs a child relation, increasing table/join count. The mapping program ran and produced **15 relations from eight entities**, with unique relation names, valid key columns and child-parent references checked. This is the ER-to-relational mapping exercise; it does not claim 15 newly populated Cloud tables.

## Steps applied

1. Strong entity -> relation with its identifier. 2. For 1:N, place the parent identifier in the N-side relation; nullable participation remains nullable. 3. A directed pair has two product roles and a joint key. 4. Expand composite attributes into scalar paths. 5. Map each repeated attribute to a parent-key child relation. Preserve actual array order/duplicates by adding a position identifier (an explicit extension to the usual unordered multivalued-attribute mapping). Nullable STRUCTs also get a presence bit. JSON details remain opaque.

| Actual table | Mapping result beside it | Workload decision |
| --- | --- | --- |
| customers | map_customers: same six attributes; PK customer_id | Keep current scalar table; Q01/Q03 customer lookup needs no new join. |
| orders | map_orders: same six attributes; PK order_id; nullable customer reference | Keep. Optional customer must not become mandatory; attributed history intentionally excludes NULL. |
| order_items | map_order_items: same five attributes; PK order_item_id; order/product references | Keep. Preserve multi-line product occurrences and historical unit price; retain/report missing product references. |
| products | map_products: scalar fields + flattened embedding statuses/image_ref + 3 presence bits; three children for search_keywords, description_embedding.result, image_embedding.result. Child PKs (product_id,position). | Keep nested assets. Current recommendations project catalog scalars and do not need vector/keyword joins. A future scalar-only use may prefer the mapping. |
| product_images | map_product_images: flattened ref + presence bit; map_product_images_metadata(uri,position,name,value). | Keep imported table. Mapping fixes repetition, but generation/version FD still needs the separate Part D split. Metadata reads add joins. |
| product_manuals | map_product_manuals + map_product_manuals_metadata with the same keys/shapes as images. | Keep. No current workload reads manuals. Empty metadata today does not eliminate the child relation's domain. |
| pc_product_pairs | map_pc_product_pairs: unchanged three attributes; PK (product_id,related_product_id). | Keep stored aggregate for Q05. Two product-role references remain logical; orphan 122 is not silently declared valid. |
| pc_customer_profiles | map_pc_customer_profiles(customer_id); separate purchased_product_ids and purchased_categories children, each with customer_id,position,value. | Keep arrays for Q03 membership reads; mapping needs extra joins. It cannot recreate dates, counts or pair correspondence that the summary never stored. |

All column types, full generated child names, keys, mapping steps and differences are in mapping/mapping.json. The seven children are three product arrays, two object metadata arrays and two profile arrays. No store/supplier or product-to-manual table is invented. Source FK declarations and nullable participation are not automatic enforcement. This mapping preserves representation; it is not by itself a BCNF proof.

```bash
python3 -m experiments.retrospective mapping --project elated-lotus-508716-v7
```

## Part G5. Check unenforced constraints

Expected: all valid declared relationships and application keys pass, inherited product orphans remain visible, and one controlled duplicate is caught. sql/phase3/check-design.sql is one executable statement covering eight logical keys, both ObjectRef URI alternate keys, all eight modeled reference paths, six non-key FDs and the object alias invariants. No customer PII is saved.

## Execution and deliberate bad change

```sql
-- Build an isolated product copy WITHOUT declared keys:
CREATE OR REPLACE TABLE cmpe138_project.p3_check_products AS
SELECT * FROM cmpe138_project.products;
-- One bad direct statement; all other application tables stay unchanged:
INSERT INTO cmpe138_project.p3_check_products
SELECT * FROM cmpe138_project.products WHERE product_id=102;
-- Run the same complete check script with the product reference redirected
-- to this copy. Reset the copy from products, then rerun the checks.
```

| Check | Application | Bad copy | Reset copy |
| --- | --- | --- | --- |
| product key duplicate groups | 0 | 1 | 0 |
| Other chosen/alternate key duplicates or NULLs | 0 | 0 | 0 |
| Declared FK orphan rows (each) | 0 | 0 | 0 |
| Items -> products orphan rows | 25535 | 25535 | 25535 |
| Pair anchor -> products orphan rows | 205 | 205 | 205 |
| Pair related -> products orphan rows | 205 | 205 | 205 |
| Remaining modeled reference orphans | 0 | 0 | 0 |
| Six non-key FD violating groups (each) | 0 | 0 | 0 |

Application: cmpe138_0d4d74e5e8c84155a591ee8d0d0eba07 (36 output checks)

Bad copy: cmpe138_1a89ff81e3be4b9eb9e9634aa0949c99 (36 output checks)

Reset copy: cmpe138_6b9137a26fef4a1c9b7b7dc4e3dfefd2 (36 output checks)

Both valid declared FKs pass. The missing catalog product is retained and its FK remains undeclared. NULL customer IDs are allowed, so they are not counted as dangling references. The duplicate is tested in an isolated copy to avoid lying to the optimizer about the application's declared key; this is a controlled fixture, not a claim that the production table was corrupted. A fresh application check and the restored-copy check agree on all pre-existing issues.

```bash
python3 -m experiments.retrospective constraints --project elated-lotus-508716-v7
# The isolated copy is reset even if the deliberate-bad-case assertion fails.
# Output: evidence/phase3-retrospective/constraints/results.json
```

## References and remaining review

[1] ObjectRef schema: URI and version/generation semantics. Accessed December 8, 2026.

[2] BigQuery concurrent DML: standalone queues versus explicit transactions. Accessed December 8, 2026.

[3] BigQuery transactions: snapshot isolation and conflict/rollback behavior. Accessed December 8, 2026.

[4] MCP 2025-11-25 lifecycle and capability negotiation. Accessed December 8, 2026.

[5] MCP tools/list, tools/call and result schemas. Accessed December 8, 2026.

[6] Vertex model lifecycle and supported model IDs. Accessed December 8, 2026.

[7] Vertex Gemini function calling. Accessed December 8, 2026.

[8] BigQuery unenforced primary/foreign keys. Accessed December 8, 2026.

## Repository evidence map

The November 25 42-job manifest/CSV is under evidence/live-benchmark. The new schema, FD/participation checks, three-run unit-price measurements, split/proof, simultaneous writes, key-check fixture, mapping output and ADC/Vertex transcript are under evidence/phase3-retrospective. experiments/PLAN.md and split/prediction.json record expectations. Scripts are in experiments/, SQL in sql/phase3/, and agent code in agent/. PDF content is generated from those saved inputs and never submits a Cloud job.

## Still required before calling this submitted

Use phase-3-report for the report, agent and extra-credit evidence, and phase-3 for the preserved demo release. Confirm the ER symbols against the November 24 class material (the exact class slides were not supplied); this report uses Chen rectangles, attribute ovals and relationship diamonds with min..max/double-line participation. Review the adopted URI import invariant and final AI paragraph as a team. Verify education-credit attribution in Billing > Reports after December 9, 7:29 PM Pacific. The report does not claim those review/billing steps are complete or that optional points are guaranteed; G2's added probe is explicitly not a historical workload query.

## Design metrics where team input would help

| Input needed | Metric / useful next measurement |
| --- | --- |
| Label 10-20 representative questions with the expected tool and arguments. | Routing accuracy and argument accuracy; the current live sample is 1/1, insufficient for a reliability claim. |
| Judge the relevance of the five returned products per test customer/question. | Precision@5 or another agreed relevance measure. Product-ID grounding does not establish useful recommendations. |
| Set a response-time target, expected concurrent users and query/model budget per request. | Collect enough independent runs for p50/p95 latency, failure rate, tokens/request and Cloud cost/request. One agent run cannot supply p95. |
| Choose how stale recommendations may be after an order/category edit. | Refresh interval, measured refresh cost and freshness lag; compare daily rebuild with a requested SLA. |

No additional private credentials or API key is needed. The remaining billing step needs the education account's credit/charge view, not a credential export.
