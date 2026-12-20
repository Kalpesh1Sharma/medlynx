# Private retrieval and external readiness

## Phase 8 release audit · 20 December 2026

**Share only reviewed source files.** Local scans covered the six reachable commits and 167 historical blobs, current tracked files and release additions. Checks included exact comparisons against local private values without logging them, common key formats, private trace paths, mailbox patterns, credential files, database and screenshot paths. The candidate mailbox appears in original commit identity metadata. No matching secret or personal mailbox was found in file contents. History was not rewritten. The source ZIP omits all Git history, owner materials, local state and screenshots. A direct push of this history is unsuitable for the intended handoff.

[TokenTransport](../src/medlynx/gmail.py) constrains code exchange and refresh to an exact HTTPS POST target. TLS verification is required, redirects are rejected before replay, environment proxies are disabled and the transport uses zero retries with 5 s connect and 30 s read timeouts. Google authentication itself made three requests under a simulated repeated 503. There is no outer token retry. Consent waits up to 180 seconds for the local callback. Mail submission uses an independent one-shot HTTPX transport. The new token guard was tested with doubles. No credential rotation, new consent or genuine delivery occurred during this audit.

Tokens are local files, not an encrypted vault. Review filesystem ACLs on Windows. The optional client path is an operator-supplied local setting. Browser inputs cannot choose a file. Run IDs are parsed as UUIDs before use, reports use fixed internal names and filenames are generated from run IDs. The local database and project files must be trusted. Citations and abstract text are escaped or rendered as text, and public record links must match the numeric PMID. The narrowly scoped prompt filters cannot guarantee detection of all malicious prose. Policy and side effects stay outside the model.

`uv lock --check` and `uv pip check` passed. Public [PyPI release metadata](https://docs.pypi.org/api/json/) was queried for 115 installed third-party package versions using package names and versions only. No nonwithdrawn advisories or yanked releases were reported in that snapshot. The CPU Torch build was compared to its base public version. This check does not establish binary safety or cover OS, browser, Ollama, models, future advisories or every platform-specific dependency. No project files or credentials were uploaded to a scanner. No independent penetration test, host compromise review, exhaustive secret detector, OS permission certification or remote sharing audit was performed.

## Phase 7 workstation boundary

[Streamlit settings](../.streamlit/config.toml) bind to 127.0.0.1 with cross-origin and request forgery protections enabled. Usage telemetry, file watching and detailed browser exceptions are disabled. This is a trusted local, single-user process. Anyone with access to the port or files may see evidence. Do not port-forward, host publicly, use a shared browser or enter patient data. Stop the process with Ctrl+C. Keep local caches, screenshots, saved reports and both SQLite databases private.

Study text and observations are escaped in [HTML helpers](../workstation/ui.py) or rendered as plain code. Source links must match the numeric PMID and official PubMed URL. The public query stays fixed. Verified JSON contains the run ID, source and reviewed evidence draft. It excludes the human snapshot, recipient, private question, credentials, model history and ledger. The browser download is still sensitive and may persist in Downloads.

Review preparation is optional. Opening a frozen message rechecks the checkpoint and requires a reveal action for recipient and body. Decisions, changes, approval and dispatch remain exclusively in the existing private terminal. Never act on an old tab without checking the CLI version and hash. The UI has no OAuth flow, sender, trace publisher or API key input. The local model check uses the existing loopback identity check. The existing graph disables automatic tracing.

The workstation lock serializes UI execution across tabs on the same filesystem. It is not distributed idempotency. A new explicit submission can start a new run. After interruption inspect history and ledger before acting. Screenshots in `artifacts/private/phase7/` stay ignored and require separate review before any sharing.

## Phase 6 export controls

The only new external path is explicit LangSmith publication for the two invented demonstrations. It is separate from ordinary graph execution. See [permissions, payload, tests and screenshot handling](observability.md). A nonempty process `LANGSMITH_API_KEY` takes precedence over the ignored private file. No override was present during verification. Before reading the credential, the exporter validates any workspace UUID and maps `LANGSMITH_ENDPOINT` to a fixed AWS US (default) or GCP US API URL. See [regional origins](https://docs.langchain.com/langsmith/javascript/managed-agents-deploy). Requests use TLS verification, no environment proxies, no redirects and no failover. Only HTTP status codes are reported on refusal. Private dashboard URLs remain in ignored local storage. Neither the service nor a model may authorize delivery. Keep tracing flags off, original assessment materials private, and unreviewed evaluation results, XML reports and database files inside the ignored runtime directory.

The public hybrid input budget was increased only for PubMed after measuring four oversized inputs. The original smaller budgets below describe the prior configuration. No new model was downloaded. An inspection of the completed Gmail ledger confirmed the provider ID without copying it into the report. Only the candidate can record personal receipt using the existing CLI.

## Phase 5 Gmail boundary

The [candidate runbook](gmail.md) links Google's project, consent, API and OAuth guidance. The candidate subsequently configured private OAuth credentials and completed one approved self-delivery. No mailbox read scope was requested. Acceptance and personal confirmation are separate. Keep the ledger, identifiers returned by Gmail, address, token and screenshots private.

- Treat the local OS account, loopback listener, project code and both databases as trusted. Only a human at the interactive CLI chooses a decision. The service does not authenticate multiple reviewers. Someone with local code execution or database write access can subvert this boundary. File restrictions and Git exclusions do not provide encryption.
- The configured mailbox is confirmed twice and compared with the reviewed recipient and saved grant metadata. A login hint cannot prove the selected Google account's identity. A send-only grant cannot provide independent mailbox verification here. The candidate must select and confirm the same personal account. Never use a third-party address.
- No model or retrieved text controls headers, recipient selection, credentials or tool execution. Email uses one validated address for From and To, a fixed subject pattern and a plain-text body from controlled fields. No attachments or recipient lists. Untrusted source caveats are JSON escaped in the local preview. A reviewer still needs to assess deceptive content.
- The client rejects arbitrary OAuth endpoints, uses PKCE and a loopback callback, and stores only the refresh grant and binding metadata under the private directory. Guard the entire directory with OS permissions. Refresh and authorization errors are sanitized. The Gmail [send endpoint](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/send) receives [base64url MIME](https://developers.google.com/workspace/gmail/api/guides/sending) over one POST with redirects, automatic retries and environment proxy inheritance disabled.
- Keep review output, terminal history, diagnostic logs, SQLite sidecars and OAuth files private. Tracing stays disabled during graph execution. The ledger stores a provider ID and coarse error classifications without addresses, response bodies or tokens. Do not copy private run output into remote logs. Losing or restoring old ledger files can defeat replay protection.

## Phase 4 local inference

The existing Ollama listener responded on `127.0.0.1:11434`. Hybrid mode checks the installed `qwen2.5:3b` tag and digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` through `/api/tags` before the first reading. This assumes a trustworthy local service and stable tag throughout the run. A digest mismatch blocks use. No automatic model pull. Do not substitute an unreviewed digest to bypass this check.

Use `ollama list`, inspect `ollama ps` during execution and run `uv run --frozen python scripts/local_preflight.py` before using hybrid mode. Only invented examples enter that script. The application uses synchronous local chat requests, temperature 0, seed 42, 2,048 context tokens and 96 generated tokens at most per response. There are up to two attempts per task and record. Ambiguous output can still be wrong at temperature 0. No tools or redirects are enabled. Abstracts stay subject to the 2,200-byte input cap.

Run reports, SQLite files, process output and local service logs may contain source text. Restrict access to the machine. No encryption or tamper resistance is claimed for checkpoints. Only reduced measurements and generated examples belong in this private repository. The live regression uses public PubMed inputs only. Prior observations and the legacy long-output setup below are historical.

## Phase 3 update

The workflow disables LangSmith tracing with `tracing_context(enabled=False)`. LangSmith is now an indirect LangGraph dependency. Phase 4 excluded external tracing. Phase 6 separately verified explicit metadata export after completion. No Gemini endpoint accepts study content. The optional Ollama HTTP adapter uses a fixed loopback URL, local model tag, no environment proxies, redirects or tools, a 3 s connect timeout and 60 s HTTP operation timeout. A model correction and transient retry share two attempts per candidate. Abstracts exceeding 2,200 UTF-8 bytes fail the local budget check. Never run this mode against an untrusted listener or forwarded port.

**Observed 19 December 2026.** No Gemini key in either supported environment variable. An unauthenticated model list returned 403. No inference, quota or account eligibility was verified. The local Ollama model-list request failed to connect. No Ollama CLI or installed model directory was found. No LLM weights were downloaded.

**Optional local setup.** The GTX 1650 reported compute capability 7.5, driver 621.14, 4,096 MiB VRAM with about 3,664 MiB free. System RAM was 13.86 GiB with about 2.12 GiB available at one check. [Ollama GPU requirements](https://docs.ollama.com/gpu) suggest compatibility. [Qwen2.5 3B Q4_K_M](https://ollama.com/library/qwen2.5:3b) is a 1.9 GB candidate. Weights alone do not determine memory fit. Leave headroom for context, the runtime and the CPU embedding process. Latency and extraction quality are unknown.

1. If you choose a local download, free memory, review the model license, install [Ollama for Windows](https://docs.ollama.com/windows), then explicitly run `ollama pull qwen2.5:3b`. Check `ollama list`. Keep the service bound to loopback.
2. Test [structured JSON output](https://docs.ollama.com/capabilities/structured-outputs) on invented text first. From the repository root use the following PowerShell command.

```powershell
uv run --frozen python -c "from medlynx.provider import Ollama,Extraction; import time; t=time.perf_counter(); raw=Ollama().extract('A randomized trial enrolled 76 adults with type 2 diabetes. We compared metformin with placebo. The endpoint was stroke.',correction=False); print(Extraction.model_validate_json(raw)); print(time.perf_counter()-t)"
```

3. Check total, polarity, exact quotes and cold/warm timings manually. Inspect GPU usage with `ollama ps`. Only after confirming a trusted local installation, add `--mode ollama` to the synthetic workflow. Inspect every decision and model_attempts. A schema-valid answer alone is insufficient.

**Gemini preflight.** Where eligible, use [AI Studio](https://aistudio.google.com/apikey) to select a free project and check active limits. Store a key locally through a secret manager, never in a command history, chat or tracked file. Use only invented data for a future authorized test. A key alone does not authorize sending assessment content. No Gemini runtime path is enabled here.

## Phase 2 baseline

Checked on 19 December 2026. The CLI reads process environment variables only. See the blank [.env.example](../.env.example). Store any future credentials outside the repository. Never use private clinical data. Do not turn on automatic tracing of raw inputs, model prompts, provider request URLs, keys, addresses or OAuth files.

| Service | Observation | Next gate |
| --- | --- | --- |
| PubMed | Live ESearch and EFetch succeeded without an API key. Only public search terms and identifiers were submitted. | Use optional NCBI_EMAIL for contact and NCBI_API_KEY only if needed. The client paces requests below the [three-per-second baseline](https://support.nlm.nih.gov/knowledgebase/article/KA-05317/en-us) within a single process. |
| Gemini | Unauthenticated model listing returned 403. Neither common key variable was set. No inference attempted. | Verify [actual project quota](https://ai.google.dev/gemini-api/docs/rate-limits) and terms using an invented example. Hosted processing of supplied fixtures remains unauthorized. [Unpaid service terms](https://ai.google.dev/gemini-api/terms) restrict sensitive, confidential and personal data. Consider local inference if permission or terms preclude use. |
| Gmail | Google OAuth discovery and Gmail discovery returned 200. The latter lists [gmail.send](https://developers.google.com/workspace/gmail/api/auth/scopes). No configured client path detected. | Desktop OAuth, test user, consent, send-only authorization, limits and explicit approval remain unverified. No emails attempted. |
| LangSmith | Public info endpoint returned 200. No key variable detected. No traces sent. | Verify [plan](https://www.langchain.com/pricing), project access and a redacted test trace. Use Opik if necessary. |

Future provider SDKs and LangGraph are deliberately absent from Phase 2 dependencies. Their local compatibility and authenticated account quotas remain untested. Public discovery responses establish reachability only.

The embedding model loads from a pinned local folder, with remote code disabled. Qdrant holds local metadata and vectors. Treat local storage as private and trusted, and evidence as untrusted input. The CLI prints full search results locally. Never forward its output automatically. PubMed receives the explicit query, so do not pass fixture text or secrets. Keep HTTP request logging disabled because optional NCBI parameters appear in URLs. Metadata-only evaluation files omit abstract bodies.
