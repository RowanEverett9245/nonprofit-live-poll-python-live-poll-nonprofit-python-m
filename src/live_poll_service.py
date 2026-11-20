"""Small nonprofit live-poll service using Infrai realtime channels."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """A business response returned by the realtime API."""

    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, base_url="https://api.infrai.cc/v1") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = json.dumps(body).encode() if body is not None else None
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
            headers["Idempotency-Key"] = str(uuid.uuid4())
        for attempt in range(4):
            try:
                response = urlopen(Request(self.base_url + path, data=payload, headers=headers, method=method), timeout=20)
                status = response.status
                raw = response.read()
            except HTTPError as error:
                status = error.code
                raw = error.read()
                if status == 429 and attempt < 3:
                    delay = float(error.headers.get("Retry-After", 2**attempt))
                    time.sleep(delay)
                    continue
                if status >= 500:
                    raise RuntimeError(f"Infrai transport response: {status}") from error
            except URLError as error:
                raise RuntimeError("Unable to reach Infrai") from error
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status)
            return envelope
        raise RuntimeError("Request retry budget exhausted")

    def create_channel(self, channel: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/channel/create", {"channel": channel, "type": "public", "vendor": "tencent_im"})

    def publish(self, channel: str, event: str, data: dict[str, Any], account_id: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/publish", {"channel": channel, "event": event, "data": data, "account_id": account_id})


@dataclass(frozen=True)
class PollQuestion:
    prompt: str
    options: tuple[str, ...]


def poll_status(votes: dict[str, int], target: int) -> str:
    """Keep the session open until the target number of votes is reached."""
    return "closed" if sum(votes.values()) >= target else "open"


def publish_poll(client: InfraiClient, question: PollQuestion, account_id: str, target: int) -> dict[str, Any]:
    channel = "nonprofit-session"
    result = client.publish(
        channel,
        "poll.opened",
        {"prompt": question.prompt, "options": list(question.options), "target": target, "status": "open"},
        account_id,
    )
    return {"channel": channel, "question": question.prompt, "status": poll_status({}, target), "response": result}


def main() -> None:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise SystemExit("Set INFRAI_API_KEY before running the example")
    question = PollQuestion("Which program should receive the next volunteer day?", ("Food pantry", "Tutoring", "Shelter support"))
    client = InfraiClient(key)
    client.create_channel("nonprofit-session")
    output = publish_poll(client, question, "community-session", 20)
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
