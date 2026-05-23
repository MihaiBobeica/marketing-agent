from typing import Protocol



from scrapper_agent.models.candidate import RawCandidate





class SearchProvider(Protocol):

    def search(

        self,

        query: str,

        max_results: int = 5,

        *,

        time_range: str | None = None,

    ) -> list[RawCandidate]: ...





class TavilySearch:

    def __init__(self, api_key: str, timeout: int = 10, time_range: str | None = None) -> None:

        self.api_key = api_key

        self.timeout = timeout

        self.time_range = time_range



    def search(

        self,

        query: str,

        max_results: int = 5,

        *,

        time_range: str | None = None,

    ) -> list[RawCandidate]:

        import httpx



        if not self.api_key:

            raise ValueError("TAVILY_API_KEY is required")



        effective_range = time_range if time_range is not None else self.time_range

        payload: dict = {

            "api_key": self.api_key,

            "query": query,

            "max_results": max_results,

            "include_raw_content": False,

        }

        if effective_range is not None:

            payload["time_range"] = effective_range



        response = httpx.post(

            "https://api.tavily.com/search",

            json=payload,

            timeout=self.timeout,

        )

        response.raise_for_status()

        data = response.json()

        candidates: list[RawCandidate] = []

        for item in data.get("results", []):

            published = item.get("published_date") or item.get("publishedDate")

            candidates.append(

                RawCandidate(

                    url=item.get("url", ""),

                    title=item.get("title", ""),

                    snippet=item.get("content", "") or item.get("snippet", ""),

                    date=str(published) if published else None,

                    source_query=query,

                    source_queries=[query],

                )

            )

        return candidates


