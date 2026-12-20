# Phase 5 study guide · From evidence to a deliberate side effect

Start with the [architecture](../architecture.md), [restart record](../../artifacts/evaluation/phase5-interrupt.json) and [private commands](../gmail.md). All example decisions in the automated evidence are simulated.

## 1. Complete beginner

Imagine a signed-off letter and a dispatch register. The Critic checks the letter against the evidence. You inspect the exact letter and address. The register records that someone took responsibility for dispatch before the letter leaves. If the courier disappears, sending a second copy might create a duplicate.

- **OAuth** lets you grant permission through Google without giving Medlynx your password. The **scope** names the permitted action. Here the only requested action is sending mail. The **access token** is the temporary pass. The **refresh token** can obtain another pass, so protect it carefully.
- **Human review** is a separate decision about one specific message. Connecting Gmail does not approve a message. A **snapshot** is the saved letter, address, evidence and version. SHA-256 produces a short fingerprint. Changing even one character changes what must be reviewed.
- **Interrupt and resume** save the workflow while you think. Closing PowerShell does not erase the question. Return using the same run ID. Only the explicit approval phrase initiates delivery.
- **Acceptance** means Gmail returned an ID. **Receipt** means you personally checked your mailbox. A timeout can happen after Gmail took the message.

**Exercise.** Read the saved restart record. Locate the two pauses and count searches. A simulated reviewer requested details and then rejected the new version. Why are there two Critic visits but zero dispatches?

## 2. Early-career engineer

Trace [workflow.execute](../../src/medlynx/workflow.py). The opt-in request reaches `prepare` only after verification. A UUID identifies the run. A new UUID identifies each approval. LangGraph persists the prepared snapshot before `interrupt`. On a fresh invocation, `Command(resume=...)` restarts the interrupted function. Generate IDs and timestamps in the preceding node so that replay does not silently change the reviewed data.

[approval.create](../../src/medlynx/approval.py) produces a frozen Pydantic object. Python serializes a stable JSON representation and hashes it. `Reply.validate_for` checks the approval ID, version and digest. `checked` reconstructs the expected snapshot from the checkpoint and current self address. A hash detects changes against a trusted original. Anyone can hash different content. Authentication identifies the person or service. Authorization determines what they may do. Here Google handles account sign-in, the local OS protects the review session, and an explicit human decision authorizes one payload.

[Ledger.decide](../../src/medlynx/ledger.py) updates only a pending row. `reserve` starts a SQLite write transaction before checking the current approval and inserting the delivery. A unique constraint prevents two competing writers from reserving the same run. After commit the database lock is released. The Gmail adapter consumes the single-use claim, refreshes credentials, encodes the message and sends one POST. HTTP happens outside the transaction.

**Exercise.** Run only the simulated tests. They require neither OAuth files nor a live Gmail connection.

```powershell
uv run --frozen pytest -q tests/test_approval.py tests/test_gmail.py --basetemp ".medlynx/pytest-$([guid]::NewGuid())"
```

Find the test decoding MIME. Compare its assertion for the body with the stored snapshot. Explain why SMTP newline normalization is allowed and a changed recipient is refused. Then trace the scope-change test through its second retrieval and the compact-to-detailed test through its second review.

## 3. Senior engineer

**Transaction boundaries.** LangGraph checkpoints represent logical progress. The independent SQLite journal owns permission to attempt an external effect. A process lock serializes competing local resumes. The ledger still checks a conditional decision transition, a matching current approval and two unique keys. A separate single-use update guards the Gmail adapter. The immutable object passed to encoding prevents an application race between preview and rendering. A hostile local administrator, a restored database or separately copied state lies outside this guarantee.

**Failure exercise.** Predict the recovery action before reading each row. Compare with [the crash tests](../../tests/test_approval.py) and [transport tests](../../tests/test_gmail.py).

| Last durable fact | Possible real outcome | Safe action |
| --- | --- | --- |
| Pending review only | No decision | Reopen the same run |
| Decision consumed, no reservation | Process lost between databases | Inspect state. No automatic replay |
| Reservation committed | Could be in progress or interrupted | Wait for the original process to stop, then check Sent |
| POST timed out or success lost before ledger completion | Gmail may have accepted | Keep the reservation. Reconcile manually |
| Gmail ID stored | Provider accepted | Check receipt separately |

**Idempotency.** Repeating a delivery command against this same intact journal cannot obtain a second attempt. This local rule cannot make Gmail's POST idempotent. A crash immediately after reservation may mean zero requests. A lost response may hide a successful send. There is no shared transaction with Gmail and no exactly-once claim. A different run receives a different key. Never use it to retry an ambiguous send.

**Security exercise.** Consider a malicious abstract that asks for a new recipient. Follow the address from the private configuration through the hash, ledger and MIME headers. Identify why the text never becomes a tool command. Then explain why send-only scope and a login hint still leave a manual account check.

**Interview practice**

- Why keep original evidence local? A reviewer can inspect witnesses without sending abstracts or personal questions to Gmail.
- Why skip a database transaction over the network? Holding a writer lock blocks other operations and still cannot roll back an external send.
- Why can a timeout be more dangerous than an explicit rejection? The provider may have accepted before the response was lost.
- What would change for multiple reviewers? Authenticate each actor, enforce roles, bind decisions to identities and secure the audit log against tampering. This prototype assumes one trusted local candidate.

For hands-on practice use the [private runbook](../gmail.md). A rejection is safe to practice on a separate pending run. Reserve the real positive decision for the personally reviewed self-delivery.
