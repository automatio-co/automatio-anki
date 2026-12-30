"""A small client for the Automatio API, standard library only (Anki add-ons cannot install packages)."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
import uuid

BASE_URL = "https://automatio.ai/api/v1"
KEYS_URL = "https://automatio.ai/integrations?tab=api-keys"


class AutomatioError(Exception):
    """A refused or failed call. The message says what to do about it."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """The key goes to automatio.ai only, so a redirect is an error and is not followed."""

    def redirect_request(self, *args):
        return None


def _open(request: urllib.request.Request, timeout: float):
    return urllib.request.build_opener(_NoRedirect).open(request, timeout=timeout)


class Client:
    def __init__(self, api_key: str, opener=_open, sleep=time.sleep):
        self.api_key = (api_key or "").strip()
        self.opener = opener
        self.sleep = sleep
        if not self.api_key:
            raise AutomatioError(f"No API key. Make one at {KEYS_URL} and put it in the add-on's config.")

    def _request(self, path: str, body: dict | None = None) -> dict:
        request = urllib.request.Request(
            BASE_URL + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
                "User-Agent": "automatio-anki/1.0",
                **({} if body is None else {"Content-Type": "application/json"}),
            },
        )
        try:
            with self.opener(request, 90) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            try:
                answer = json.load(error)
            except ValueError:
                answer = {}
            said = answer.get("error") or "The call was refused."
            fix = (answer.get("remedy") or {}).get("action") or ""
            raise AutomatioError(f"Automatio ({error.code}): {said} {fix}".strip()) from None
        except (urllib.error.URLError, TimeoutError) as error:
            raise AutomatioError(f"Could not reach Automatio: {error}") from None

    def _tool(self, name: str, body: dict) -> dict:
        answer = self._request(f"/tools/{name}", body)
        if answer.get("success") is False or not answer.get("data"):
            raise AutomatioError(answer.get("error") or "Automatio returned an answer without data.")
        return answer["data"]

    def read_page(self, url: str) -> str:
        return self._tool("web_read_url", {"url": url})["content"]

    def search(self, query: str) -> list[dict]:
        return self._tool("web_search", {"query": query}).get("results") or []

    def run_task(self, goal: str, max_wait: float = 600, cancelled=lambda: False) -> str:
        """Gives the agent a task and returns its written answer."""
        started = self._request("/agent", {"goal": goal, "idempotencyKey": f"anki-{uuid.uuid4()}"})
        job = started.get("jobId")
        if not job:
            raise AutomatioError("Automatio returned an answer without a task id.")
        deadline = time.monotonic() + max_wait
        while True:
            task = self._request(f"/agent/{job}")
            status = task.get("status")
            if status == "completed":
                return task.get("result") or ""
            if status != "running":
                raise AutomatioError(f"The task is {status}. Open your Automatio chats to see why.")
            if cancelled():
                raise AutomatioError("Stopped. The task keeps running in your Automatio chats.")
            if time.monotonic() > deadline:
                raise AutomatioError("The task is still running. Look in your Automatio chats.")
            self.sleep(4)
