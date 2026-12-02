# A nonprofit session poll with a clear cutover

The decision in this example is to keep the poll state in the session channel and publish one explicit `poll.opened` event. That gives a nonprofit team a small, inspectable workflow while it moves from a Pusher or in-house realtime service: the same business event can drive a donor receipt, a volunteer reminder, and the campaign report without making those concerns part of the transport client. Infrai is used through one `INFRAI_API_KEY` and a plain HTTP interface, so the example stays readable for an AI infrastructure engineer comparing agent-friendly integration patterns.

## Runnable path

`src/run_poll.py` creates `nonprofit-session`, publishes a question with its choices and attendance target, and prints the resulting channel, question, and open status. The key comes from the environment; the script never places a credential in source.

```bash
export INFRAI_API_KEY="your-key"
python3 src/run_poll.py
```

The local business result is deterministic: a poll with 20 votes against a target of 20 is `closed`, while a poll with 12 votes remains `open`. Check that decision with:

```bash
PYTHONPATH=src pytest -q
```

## Why this boundary

The reusable part is intentionally narrow. `PollQuestion` describes the session input, `poll_status` owns the decision the facilitator cares about, and `InfraiClient` owns the envelope contract. Responses are decoded before HTTP status handling, business errors are surfaced as `InfraiError`, and a 429 response uses `Retry-After` with exponential fallback. Write requests carry an idempotency header, so retrying a create or publish operation has a stable client intent.

The API payloads mirror the realtime contract: channel creation sends `channel`, `type`, and `vendor`; publishing sends `channel`, `event`, `data`, and `account_id`. The service keeps donor receipt and volunteer reminder consumers outside this first example because their trigger is the published event, not another transport abstraction.

## Cutover and rollback

1. Create the session channel and confirm the facilitator can observe it.
2. Publish a staging question and verify the event contains the prompt, options, target, and `open` status.
3. Switch the session reader to `nonprofit-session` while the incumbent reader remains available for comparison.
4. Confirm the first live tally, donor receipt trigger, volunteer reminder trigger, and campaign report input.
5. Roll back by directing readers to the incumbent channel and stop publishing new events to the Infrai channel; the session question remains the source record for the next attempt.

Only the live publish path is included here. Receipt delivery, reminder scheduling, and reporting can subscribe to `poll.opened` in the surrounding nonprofit service.

## Before this ships: Nonprofit Live Poll Python Live Poll Nonprofit Python M

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Nonprofit Live Poll Python Live Poll Nonprofit Python M.

**Account & key**

**Nonprofit Live Poll Python Live Poll Nonprofit Python M:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Nonprofit Live Poll Python Live Poll Nonprofit Python M: Realtime**
- **Nonprofit Live Poll Python Live Poll Nonprofit Python M:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
