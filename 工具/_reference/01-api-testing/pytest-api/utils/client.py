"""Small, explicit HTTP client for authorized test endpoints."""

from urllib.parse import urljoin, urlparse

import requests


class ApiClient:
    def __init__(self, base_url: str, *, timeout: float = 10, token: str | None = None):
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("base_url 必须为完整的 HTTP(S) 地址")
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        self.session = requests.Session()
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"

    def request(self, method: str, path: str, **kwargs) -> requests.Response:
        if path.startswith("/"):
            path = path[1:]
        url = urljoin(self.base_url, path)
        target = urlparse(url)
        origin = urlparse(self.base_url)
        if (target.scheme, target.netloc) != (origin.scheme, origin.netloc):
            raise ValueError("请求路径不得跳转到其他主机")
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("allow_redirects", False)
        return self.session.request(method, url, **kwargs)

    def close(self) -> None:
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
