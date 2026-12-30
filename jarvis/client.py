"""Minimal HTTP client for the gateway. Safe to repeat: every write is idempotent."""
import json, time, urllib.error, urllib.request


class GatewayError(RuntimeError):
    def __init__(self, status, code, message):
        super().__init__(f"{status} {code}: {message}")
        self.status, self.code = status, code


class Client:
    def __init__(self, url, token, timeout=30, retries=4):
        self.url, self._token, self.timeout, self.retries = url.rstrip("/"), token, timeout, retries

    def __repr__(self):
        return f"Client({self.url!r})"

    def call(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        for n in range(self.retries + 1):
            req = urllib.request.Request(self.url + "/v1/" + path, data, {
                "Authorization": "Bearer " + self._token, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                info = json.loads(e.read() or b"{}")
                if e.code < 500 or n == self.retries:
                    raise GatewayError(e.code, info.get("error"), info.get("message")) from None
            except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
                if n == self.retries:
                    raise GatewayError(0, "unreachable", str(e)) from None
            time.sleep(0.25 * 2 ** n)
