# LangSmith demonstration and privacy boundary

**Both private AWS US traces were published and read back on 20 December 2026.** Use the [sanitized results](../artifacts/evaluation/phase6-external.json) for review. The [local previews](../artifacts/evaluation/phase6-local-traces.json) came from earlier executions and have different IDs.

| Demonstration | Provider trace ID | Authenticated reads | Local elapsed time | Critic findings in order |
| --- | --- | ---: | ---: | --- |
| Hybrid success | `869c359e-5406-43ca-a028-bce306e94534` | 12/12 | 8,841 ms | 0 |
| Rules revision | `e30f3c43-f32d-4ff7-a584-147c415a8b2e` | 10/10 | 71 ms | 1, then 0 |

## Preserve evidence before expiry

A fresh [reduced v2 readback](../artifacts/evaluation/phase8-traces.json) on 20 December 2026 used authenticated GETs only. All 22 spans matched their project, trace and ancestor chain. Four model spans included token counts. The durable copy keeps operations, parent names, offsets, durations, controlled errors, counts and root IDs. It omits private URLs, workspace identifiers, response bodies and credentials. The [original confirmation](../artifacts/evaluation/phase6-external.json) is unchanged. The traces show no approval or send because the demonstrations were deliberately analysis-only. The separate [delivery timeline](../artifacts/evaluation/phase8-audit.json) supplies that evidence.

[LangSmith pricing and retention](https://www.langchain.com/pricing) lists 14 days for base traces and 180 days for extended traces. The actual project tier was not verified. Treat these 20 December runs as short-lived. Capture promptly, before 3 January 2027 if possible, without purchasing an extension. After expiry rely on the saved exports and disclose the limitation.

## Review without republishing

Sign in to [LangSmith AWS US](https://aws.smith.langchain.com/), choose the workspace associated with the key and open **Tracing → Projects → medlynx-evaluation**. Select 20 December 2026 around 06:54 UTC and locate each **Medlynx evaluation** root by ID. Private dashboard links derived from the provider's run paths are in the ignored local file `.medlynx/private/langsmith-review.md`. Keep sharing disabled. Capture one cropped tree per run with its root ID, duration and agent hierarchy. Expand the controlled rejection and second Critic review in a third image. Inspect each image at full size for private URL paths, tenant IDs, avatar, address, other projects and unrelated run contents. Review any timestamp or tooltip before including a sanitized copy. Do not use application screenshots as substitutes for provider captures.

Expand Search to see the MiniLM and Qdrant tool. In the hybrid trace, expand Eligibility and Critic to see four local Ollama calls in total. In the rules trace, the first Critic reports `controlled_draft_rejected`. A second Summarizer and Critic complete the repair. Both roots finish `verified` with approval `not_requested` and delivery `not_attempted`. Crop unrelated projects, account and browser details from any screenshots. Keep them in ignored `artifacts/private/`.

## Why the original requests failed

The exporter always used the GCP US API for a key belonging to AWS US. [LangSmith's region table](https://docs.langchain.com/langsmith/javascript/managed-agents-deploy) pairs each dashboard with its API origin. With the same file key and no workspace override, both original writes and the later GCP US run and project checks returned 403. There was no process, user or machine `LANGSMITH_API_KEY` override. No token change or permission grant was needed.

Before publishing on AWS, authenticated GETs for the two previous local IDs (`ab48ac46-5000-46c8-af18-9a0cdb78fd41` and `00cdfd37-9f38-4997-b200-e74b24e59b5c`) returned 404 there. AWS project lookup returned 200 with no matching project. No partial trace was visible in the intended workspace. The GCP denial prevented inspecting that region's contents. Changing the origin alone enabled publication and authenticated readback.

The first AWS command confirmed hybrid immediately but recorded HTTP 404 during revision readback. Subsequent **GETs only** found both complete traces. A separate authenticated check matched the project, both root IDs, elapsed times and outcomes to the local executions. Every listed child returned 200 with the expected trace, parent relationship, completion and operation. The Critic findings and error marker agreed with the controlled revision. The first AWS report was preserved as `.medlynx/evaluation/phase6-external-aws-first.json` before the candidate reran publication. The later [readback report](../artifacts/evaluation/phase6-external.json) records both results. No span was republished to resolve the transient 404.

## Final acceptance and API maintenance

The candidate confirmed the traces visually in AWS US. The candidate's separate deliberate rerun in `.medlynx/evaluation/phase6-external.json` shows verified and confirmed for hybrid `133d2ecb-606d-4351-bc39-1507f26e9843` (12 spans) and rules `ab42918a-93af-420d-a0d1-167fd52fb557` (10 spans). The original readback evidence above is preserved. Sanitized dashboard screenshots remain a candidate task.

On 20 December 2026 the [AWS US OpenAPI specification](https://aws.api.smith.langchain.com/openapi.json) marked v1 GET sessions and GET runs/{run_id} deprecated. These align with the dashboard warning. The [documented run creation endpoint](https://docs.langchain.com/langsmith/trace-with-api) remained supported. The exporter now resolves the exact project through GET `/api/v2/sessions`, then reads `/api/v2/runs/{run_id}` with the project UUID and explicit field selection. It checks the full ancestor chain. The v2 trace listing and individual reads matched all 22 existing spans without a write. There was no attempt to clear a historical dashboard warning. The initial regional 403 and transient readback delay were separate issues.

## Configuration for future authorized demonstrations

| Dashboard | Allowed `LANGSMITH_ENDPOINT` |
| --- | --- |
| `aws.smith.langchain.com` | `https://aws.api.smith.langchain.com` (Medlynx default) |
| `smith.langchain.com` | `https://api.smith.langchain.com` |

Use only the API origin, optionally with one trailing slash. The [exporter](../evaluation/traces.py) selects fixed URLs before reading the key. A blank value, port, user information, path, query, fragment, lookalike domain or other region fails closed. Redirects, environment proxies and cross-region fallback are disabled. The project does not load dotenv files automatically.

Use an existing workspace key with project access and permission to write and read runs. See [key permissions](https://docs.langchain.com/langsmith/create-account-api-key) and the [REST headers](https://docs.langchain.com/langsmith/trace-with-api). A nonempty process `LANGSMITH_API_KEY` takes priority over the bare ASCII key in ignored `.medlynx/private/langsmith.key`. Set `LANGSMITH_WORKSPACE_ID` to the target UUID for a multi-workspace key. Otherwise the default workspace is used. Invalid UUIDs stop export. If a 403 persists, check the region, credential source, workspace membership and project permissions before any new write.

The following PowerShell commands select AWS US for this shell, check key precedence without revealing a value and run a local preview with MiniLM and the pinned local Ollama model.

```powershell
$env:LANGSMITH_ENDPOINT = 'https://aws.api.smith.langchain.com'
[bool]$env:LANGSMITH_API_KEY
git check-ignore .medlynx/private/langsmith.key .env
uv run --frozen python -m evaluation traces
(Get-Content -Raw .medlynx/evaluation/phase6-local-traces.json | ConvertFrom-Json).trace
```

Only `uv run --frozen python -m evaluation traces --publish` requests publication. It generates new IDs. **Review the existing evidence without rerunning it.** Each span is written once per invocation. The exporter compares IDs, parent, name, completion, empty inputs, outputs and error category on readback. Only GET 404 is retried, with waits of 1, 2, 4 and 8 seconds. A timeout, refusal, mismatch or missing span leaves confirmation outstanding. Inspect the saved root IDs and project before repeating any publication. Export failures never rerun a graph or trigger a delivery.

## Data boundary

These two demonstrations use invented DEV01 and DEV02 studies in an isolated index. Automatic tracing stays disabled. [Timers](../src/medlynx/metrics.py) collect operation names and timing without arguments or return values. After verification, the exporter constructs new objects with empty inputs, fixed labels, UUIDs, timestamps, durations, counts, token usage when available and controlled error categories. It rejects live sources, other study IDs, review and delivery states.

No prompts, abstracts, model responses, study identifiers, workflow states, recipient information, raw exceptions or provider payloads are sent. The key travels only in the authenticated request header. Keep HTTP debugging disabled. [Payload tests](../tests/test_phase6.py) and [regional tests](../tests/test_trace_regions.py) exercise these controls with fake credentials and mocked HTTP. The readback table above comes from the real service.
