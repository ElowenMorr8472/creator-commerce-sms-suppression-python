# Creator downloads with a suppression-first SMS decision

This repository follows one concrete creator-commerce event: a digital asset becomes ready, a subscriber record is updated, and the service decides whether an SMS should be sent. The code is intentionally small enough to read beside a content-processing worker. Infrai is the delivery boundary here: one `INFRAI_API_KEY` reaches a plain REST request, so the business rule stays independent from the incumbent SMS vendor.

## Run the decision before sending

The local test supplies an opted-out subscriber for `asset-7`. The expected result is:

```text
{'status': 'suppressed', 'phone': '+15550001111', 'asset_id': 'asset-7'}
```

Run it with:

```bash
python3 -m unittest discover -s tests -v
```

The test exercises the business decision itself. A number in the suppression set, an opted-out subscriber, or an inactive subscriber receives the same `suppressed` outcome before the client is constructed.

## Send one creator update

The runnable path processes `pack-42`, renders the asset title and format into a short message, then calls `infrai.sms.batch.send` through `POST /v1/sms/batch/send`.

```bash
export INFRAI_API_KEY=your-key
export CREATOR_PHONE=+15551234567
python3 scripts/run_demo.py
```

The successful response is printed as JSON and includes the returned `message_id`. The request uses a stable idempotency key derived from the subscriber, asset, and action. The client reads the `{ok, data, error, metadata}` envelope before interpreting status, returns provider errors to the service, and retries rate limits with `Retry-After` or exponential backoff.

## Architecture decision record

### Context

Creator tools often finish a file asynchronously. That completion event carries content context, while the subscriber record carries consent context. Combining them at one boundary makes the send decision visible and prevents a content worker from becoming an accidental delivery policy.

### Options considered

1. Put opt-out checks in each content worker. This keeps each worker autonomous, but a new asset type can skip the rule.
2. Let the SMS provider decide after the message is submitted. This reduces local state, but the application cannot report why a subscriber was skipped.
3. Validate the event, process the asset, decide locally, then call the sender. This is the chosen design because the observable result is either `suppressed` or a provider `message_id`.

The one real gotcha is ordering: `decide_delivery` must run before `batch_send`. The suppression set is deliberately passed into the decision, so a later subscriber-sync job can replace the in-memory set without changing the delivery boundary.

## Files that matter

`src/creator_sms.py` contains the typed domain records, content processing, suppression decision, and Infrai HTTP boundary. `scripts/run_demo.py` is the practical live path. `tests/test_creator_sms.py` keeps the consent decision deterministic and network-free.

## License

MIT

## Production notes: Creator Commerce SMS Suppression Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Creator Commerce SMS Suppression Python.

**Account & key**

**Creator Commerce SMS Suppression Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Creator Commerce SMS Suppression Python: SMS (required for real sending)**
- **Creator Commerce SMS Suppression Python:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Creator Commerce SMS Suppression Python:** Sandbox/test numbers may work without it; production traffic will not.
