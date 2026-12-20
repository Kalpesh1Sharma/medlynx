# Private Gmail setup and one self-delivery

The real demonstration is complete. The candidate already recorded receipt. Inspect [the reduced timeline](../artifacts/evaluation/phase8-audit.json) without repeating the action. The setup below documents the original procedure. Only the candidate may authorize the account, review the exact message and approve a send. Use your own Gmail test account for both ends. Never use a recruiter, a shared mailbox, an address that forwards to someone else or any third party. Keep all account details, OAuth files, prompts and unredacted run reports local. Never paste credentials into chat.

## 1. Prepare the desktop client

1. Sign into your test account in a private browser session. In [Google Cloud](https://console.cloud.google.com/projectcreate) create a dedicated project such as Medlynx Private Test and select it in the project picker. See [Google's project guide](https://developers.google.com/workspace/guides/create-project).
2. In APIs & Services → Library find [Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com) and enable it for this project. Google documents [API enablement and desktop client creation](https://developers.google.com/workspace/gmail/api/quickstart/python). The quickstart's example permission differs from this app's permission.
3. Under Google Auth platform → Branding choose Get started if prompted. Supply the app name, your support email and developer contact. For a personal account select External. Keep the audience in Testing. Under Audience → Test users add only your own test Gmail address. For a managed account check administrator restrictions. See [Google's consent setup](https://developers.google.com/workspace/guides/configure-oauth-consent).
4. Under Data Access → Add or remove scopes select only `https://www.googleapis.com/auth/gmail.send` and save. Check the [Gmail scopes list](https://developers.google.com/workspace/gmail/api/auth/scopes). The app never requests read, modify or full mailbox access.
5. In Google Auth platform → Clients choose Create client → Desktop app. Name the client and download its JSON to a protected local folder. Do not use a Web client or service account. Keep the download private.
6. From the repository root in a private interactive PowerShell window run the commands below. Enter your own address twice at the prompt. No password is requested by Medlynx.

```powershell
uv sync --frozen
uv run --frozen medlynx configure-self
```

Place the downloaded JSON at `.medlynx\private\client.json`. Alternatively set `MEDLYNX_GMAIL_CLIENT_FILE` in the current process to the protected file's absolute path. No automatic dotenv loading. Store no credentials in tracked configuration. Check ignore rules before authorization.

```powershell
git check-ignore .medlynx/private/client.json .medlynx/private/token.json .medlynx/private/self.txt
uv run --frozen medlynx authorize
```

Use the system browser on this computer. Confirm the exact project, your own configured account and send-only access. Cancel if anything differs. The authorization uses Google's [desktop OAuth flow](https://developers.google.com/identity/protocols/oauth2/native-app) with PKCE, a loopback callback on a temporary port and a 180-second callback wait. If Google blocks access, check the test user, project, client type, administrator policy and consent settings. Never bypass a warning you cannot explain.

The local file `.medlynx/private/token.json` holds the refresh token, client ID, scope and configured recipient. Access tokens are obtained in memory. This is private file storage without application encryption. Protect the entire directory with your OS account permissions and disk encryption. A login hint assists account selection. With send-only access the application does not independently prove the account owns the typed address. Check both personally.

## 2. Prepare and review exactly one message

Use the existing local index and pinned Ollama model. If the runtime is unavailable, the separately selected `--mode rules` is an explicit deterministic run. Never switch modes to evade a failed review. Run setup in the [README](../README.md) first.

```powershell
$run = uv run --frozen medlynx run --source synthetic --mode hybrid --review --question "Which synthetic studies qualify under the screening rules?" | ConvertFrom-Json
$run.terminal
$id = $run.run_id
$id
```

Proceed only for `awaiting_review`. Save that UUID privately. After restarting PowerShell set `$id` to the original UUID string. Reopen the same run instead of generating another. Use a private terminal without redirection.

```powershell
uv run --frozen medlynx review --run-id $id
```

Read the study limitations, recipient, subject, source, version, citations, evidence table, limitations and entire plain-text body. Original titles, abstracts and supporting quotations stay local. Only the generated summary, derived fields, citation references and reporting caveats in the preview are sent. Treat source quotations as untrusted data.

| Personal input | Effect |
| --- | --- |
| Enter or invalid input | No decision. Reopen the same review |
| `REJECT` | Terminal rejection. No send |
| `CHANGES` | Toggle follow-up details and caveat counts. Recompose and reverify |
| `SCOPE pubmed 3` or `SCOPE synthetic 8` | Retrieve again within the fixed question. Public bound may be 1–100. Synthetic always screens all eight |
| `APPROVE` followed by one space and the full displayed 64-character payload hash | Immediately attempts one real Gmail send. Use only after personally verifying all content and your own address |

A revised version requires reopening the same ID and making a fresh decision. There are two human changes available in total. An exhausted, failed, partial or empty result cannot send.

## 3. Inspect delivery and reconcile manually

```powershell
uv run --frozen medlynx delivery --run-id $id
```

- `accepted` records a Gmail response ID. Check your Sent folder and your receiving mailbox separately. Provider acceptance cannot confirm receipt.
- `failed` means the application stopped before message submission or Gmail returned a definitive rejection. Check client configuration, token validity and account permissions. No automatic resend is available.
- `reserved` can mean in progress or interrupted. Wait until the original process is definitely stopped. A stranded reservation and an `unknown` response both require investigation. Do not create a replacement run to retry.
- No reservation means the local ledger contains no dispatch record. A crash during decision recording can leave a consumed decision without a send. Keep the checkpoint and ledger together for investigation.

In Gmail Sent search for the unique approval UUID shown in the subject. Check the full subject, recipient, time and content. An absent search result does not prove non-delivery. Check your inbox separately. Record only what you personally observed.

```powershell
uv run --frozen medlynx reconcile --run-id $id
uv run --frozen medlynx delivery --run-id $id
```

Enter `seen_sent` or `not_seen` for the Sent observation. Run reconciliation again with `received` only after personally confirming receipt. Reconciliation records an observation without contacting Gmail or enabling another attempt. The local ledger stores the response ID when available. For a shareable record retain only the outcome, timestamps, an abbreviated response ID and the actual receipt confirmation. Omit addresses, bodies and credentials.

## 4. Revoke and retire access

Open [Google Account connections](https://myaccount.google.com/connections), select this test project and remove access. See [Google's revocation guidance](https://developers.google.com/identity/protocols/oauth2/native-app#tokenrevoke). After revocation remove the local refresh token and any unused copies of the client download from private storage. Deleting a local file alone does not revoke a grant. For expired or revoked consent, repeat interactive authorization deliberately. Preserve the delivery ledger throughout.
