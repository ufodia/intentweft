# Choose and verify where a route runs

Start with one user action and the public or private data it needs. For an AI-generated build, follow the actual click through the framework route, rewrites, middleware, handler, cache, upstream calls and persisted result. Check the installed framework, adapter, compatibility settings and build output. A preview may still use a local fixture or an unsupported server API. Identify the first unverified boundary and keep local, simulated and deployed observations distinct.

## Decide per route

Record the client regions that matter, the observed execution and data regions, read/write consistency, acceptable staleness, failure budget, cost constraints and rollback path. Serverless describes an execution model. Edge describes placement. The same function can have both properties.

| Workload | First option to compare against the current path | Evidence that could change the choice |
| --- | --- | --- |
| Public, reusable content | Static delivery or a shared CDN response | Frequent invalidations, variants, origin load on misses, or a freshness requirement |
| Small request-local decision | An edge handler near the visitor | Additional per-request database calls or unsupported runtime APIs |
| Personalized read or transaction | A regional handler near the authoritative store | Data residency, connection limits, replica lag, measured client latency and failover behavior |
| Work longer than the response budget | Durable enqueue and a retriable consumer | Acknowledgement semantics, duplicate deliveries, terminal errors, recovery cost and actual completion time |

Draw the serial hops on the critical path. Three dependent queries across a 70 ms round trip add roughly 210 ms of network time even with a fast initial connection. Independent calls may overlap. Try removing redundant trips before adding regions. Verify the actual placement when the provider can move or fail over work. Check current runtime, connection, billing and placement rules against the project plan. [Cloudflare placement](https://developers.cloudflare.com/workers/configuration/placement/) · [Vercel function regions](https://vercel.com/docs/functions/configuring-functions/region)

## Exercise the proposed boundary

- **Shared content.** Define the cache key, authority for freshness, invalidation trigger and maximum stale interval. Include meaningful representation variants such as locale and currency. On isolated fixtures, request a cold variant, repeat it, change the variant, then update the source and verify the expected content after invalidation or expiry. Inspect effective cache headers, status and origin traffic at each layer. [Cache policy and precedence](https://vercel.com/docs/caching/cache-control-headers)
- **Personal data.** Keep user-specific responses out of shared caches. For an authorized test, use distinct synthetic accounts and a signed-out state with the same URL. Check the expected body and cache behavior across switches. Re-read after a write using the required consistency model.
- **Writes and background work.** Verify that a success indicator corresponds to the promised durable state. In a disposable environment lose the acknowledgement after a commit, repeat with the same operation ID and [verify the retry reached duplicate handling](review-protocol.md#check-whether-the-retry-exercised-duplicate-handling). For queued work, follow the job to its terminal state. Test a bounded timeout and recovery, including any duplicate cost.

For example, a generated booking site might put room descriptions and a private reservation on the same cached page. Split the reusable public description from account data. Keep the seat transaction close to its store, recheck availability at commit and display a confirmed reservation only after the durable outcome. Verify the saved reservation exactly once after retry, then reopen it from a fresh session.

## Compare matched route timings

Define the decision before sampling. Select the request mix, end-to-end metric, minimum observations, acceptable tail and error limits for each material path. Use separate files for first byte and task completion. Pair identical input, network profile, client location, runtime-start state and cache condition across builds. Interleave runs and use comparable load. Derive cold starts from runtime evidence. The first visit can hit a running instance. Keep build IDs, observed compute regions, data locations and collection windows alongside the source.

From the skill folder, run the [offline comparator](../scripts/compare_routes.py) with Python 3.10+ on the [synthetic CSV](../assets/route-timings.synthetic.csv) or your own sanitized observations.

```sh
python -B scripts/compare_routes.py assets/route-timings.synthetic.csv
```

Use the exact header and one unique `case_id` per pair. Use a route template without personal identifiers or credentials. Set `start` to `cold`, `warm`, `none` (no function ran) or `unknown`. Set `cache` to `hit`, `miss`, `bypass` or `unknown` for the layer under review. If the two paths took different states, enter separate rows with distinct IDs and `missing` on each unmatched side. Compare the change in state mix separately.

Enter nonnegative milliseconds for correct responses. Preserve unsuccessful observations as `timeout`, `error`, `mismatch` (wrong result) or `missing`. The output counts these per side. Only successful pairs contribute to nearest-rank p50 and p95. Each delta is candidate percentile minus baseline percentile. With zero pairs both percentiles are null. With fewer than 20 pairs, nearest-rank p95 is the sample maximum. Keep sparse or unknown-state groups descriptive. Exit 0 means the comparison ran. Invalid input exits 2.

In the synthetic EU warm misses, p50 improves from 99 to 89 ms while p95 rises from 108 to 240 ms. A 150 ms p95 budget fails even though the median improved. The cold timeout and missing Asia-Pacific sample remain visible. Compare outcomes against the stated requirements, report uncovered paths and weigh any extra invocations, egress or stale results before recommending a change.

The placement questions draw on [Cloudflare's Workers skill](https://github.com/cloudflare/skills/blob/a1a43d22585ad23bc4e51dc45dd70be030315939/skills/workers-best-practices/SKILL.md) and [Vercel's region investigation](https://github.com/vercel-labs/agent-skills/blob/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/vercel-optimize/references/support-topics/function-region-misconfiguration-ttfb.md).
