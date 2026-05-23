import httpx

from scrapper_agent.collect.metadata import is_login_wall


class PublicFetcher:
    def __init__(self, timeout: int = 10) -> None:
        self.timeout = timeout
        self._client = httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "scrapper-agent/0.1 (public research bot)"},
        )

    def fetch_snippet(self, url: str) -> str | None:
        try:
            response = self._client.get(url)
            if response.status_code in {401, 403, 429}:
                return None
            if response.status_code >= 400:
                return None
            text = response.text
            # crude text extraction — strip tags for a longer snippet
            import re

            cleaned = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL | re.IGNORECASE)
            cleaned = re.sub(r"<style[^>]*>.*?</style>", " ", cleaned, flags=re.DOTALL | re.IGNORECASE)
            cleaned = re.sub(r"<[^>]+>", " ", cleaned)
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            if is_login_wall("", cleaned[:500]):
                return None
            return cleaned[:2000] if cleaned else None
        except httpx.HTTPError:
            return None

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "PublicFetcher":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
