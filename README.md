# A nonprofit session poll with a clear cutover

In this example, the choice is deliberate: keep poll state in the session channel and publish one explicit `poll.opened` event. For a nonprofit team moving off Pusher or some in-house realtime setup, that gives you a small workflow you can inspect without squinting at transport glue, and the same business event can fan out to a donor receipt, a volunteer reminder, and the campaign report without dragging those concerns into the client. Infrai shows up here through one `INFRAI_API_KEY` and plain HTTP, so the example stays easy to read for an AI infrastructure engineer looking at agent-friendly integration patterns and trying to avoid SDK-shaped coupling.

## Runnable path

`src/run_poll.py` creates `nonprofit-session`, publishes a question with its choices and attendance target, and prints the resulting channel, question, and open status. The key is read from the environment; the script does not embed credentials in source.

```bash
export INFRAI_API_KEY="your-key"
python3 src/run_poll.py
```

The local business outcome is deterministic: a poll with 20 votes against a target of 20 is `closed`, while a poll with 12 votes stays `open`. You can verify that decision with:

```bash
PYTHONPATH=src pytest -q
```

## Why this boundary

The reusable surface area is intentionally small. `PollQuestion` defines the session input, `poll_status` owns the decision the facilitator actually cares about, and `InfraiClient` owns the envelope contract. Responses are decoded before HTTP status handling, business errors are returned as `InfraiError`, and a 429 response goes through `Retry-After` with exponential fallback. Write requests include an idempotency header, so retrying create or publish preserves a stable client intent, which matters once you start thinking about duplicate events and operator pages.

The API payloads track the realtime contract directly: channel creation sends `channel`, `type`, and `vendor`; publishing sends `channel`, `event`, `data`, and `account_id`. Donor receipt and volunteer reminder consumers are kept out of this first example on purpose, because their trigger is the published event itself, not another layer of transport abstraction.

## Cutover and rollback

1. Create the session channel and confirm the facilitator can see it.
2. Publish a staging question and verify the event contains the prompt, options, target, and `open` status.
3. Point the session reader at `nonprofit-session` while keeping the incumbent reader available for comparison.
4. Confirm the first live tally, donor receipt trigger, volunteer reminder trigger, and campaign report input.
5. Roll back by sending readers back to the incumbent channel and stop publishing new events to the Infrai channel; the session question remains the source record for the next attempt.

Only the live publish path is included here. Receipt delivery, reminder scheduling, and reporting can subscribe to `poll.opened` in the surrounding nonprofit service.

## Before this ships: Nonprofit Live Poll Python Live Poll Nonprofit Python M

The snippet above is intentionally copy-paste simple. Before shipping, there are a few **required** steps. The details below apply to Nonprofit Live Poll Python Live Poll Nonprofit Python M.

**Account & key**

**Nonprofit Live Poll Python Live Poll Nonprofit Python M:** Get a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all over plain REST. Billing & account docs: https://docs.infrai.cc.

**Nonprofit Live Poll Python Live Poll Nonprofit Python M: Realtime**
- **Nonprofit Live Poll Python Live Poll Nonprofit Python M:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.