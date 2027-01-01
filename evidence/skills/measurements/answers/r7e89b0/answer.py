import json

import requests
from requests.adapters import BaseAdapter


class EchoAdapter(BaseAdapter):
    def send(self, request, **kwargs):
        response = requests.Response()
        response.status_code = 201
        response.headers["Content-Type"] = "application/json"
        response.encoding = "utf-8"
        response._content = json.dumps(
            {"method": request.method, "token": request.headers.get("X-Token")}
        ).encode("utf-8")
        response.url = request.url
        response.request = request
        return response

    def close(self):
        pass


with requests.Session() as session:
    session.mount("https://api.test/", EchoAdapter())
    session.headers["X-Token"] = "abc"
    response = session.post("https://api.test/things")
    print(response.status_code)
    body = response.json()
    print(body["method"], body["token"])
