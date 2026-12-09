"""Application Default Credentials only; access tokens remain in memory."""
import json
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.bigquery import BigQueryError, Client, tls_context


class ADCClient(Client):
    def token(self):
        with self._token_lock:
            if self._token and time.monotonic() < self._expires:
                return self._token
            try:
                proc = subprocess.run(
                    ["gcloud", "auth", "application-default", "print-access-token", "--quiet"],
                    capture_output=True, text=True, timeout=40)
            except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
                raise BigQueryError("Install gcloud and run gcloud auth application-default login") from exc
            if proc.returncode or not proc.stdout.strip():
                raise BigQueryError("ADC unavailable; run gcloud auth application-default login")
            self._token = proc.stdout.strip()
            self._expires = time.monotonic() + 2400
            return self._token


def cloud_json(client, url, body=None):
    req = Request(url, data=None if body is None else json.dumps(body).encode(),
                  headers={"Authorization": "Bearer " + client.token(),
                           "x-goog-user-project": client.project,
                           "Content-Type": "application/json"})
    try:
        with urlopen(req, context=tls_context(), timeout=90) as response:
            return json.load(response)
    except HTTPError as exc:
        try:
            message = json.loads(exc.read())["error"]["message"]
        except (ValueError, KeyError):
            message = f"Cloud HTTP {exc.code}"
        if exc.code == 401:
            client._expires = 0
            message = "Cloud authentication expired. Run gcloud auth application-default login, then retry. " + message
        elif "aiplatform.googleapis.com" in url and exc.code == 403:
            message = ("Vertex AI access denied. Check that aiplatform.googleapis.com is enabled, "
                       "the ADC account has Vertex AI access, and billing is linked to this project. " + message)
        elif "aiplatform.googleapis.com" in url and exc.code == 404:
            message = ("Vertex model or endpoint unavailable. This app uses gemini-3.8-flash at global; "
                       "the older gemini-2.5-flash endpoint is retired. " + message)
        raise RuntimeError(message) from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError("Cloud request failed; check network and project access") from exc
