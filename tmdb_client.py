
import requests

BASE_URL = "https://api.themoviedb.org/3"

LANGUAGES = {
    "Telugu cinema": "te",
    "Tamil cinema": "ta",
    "Hindi cinema": "hi",
    "Malayalam cinema": "ml",
    "Kannada cinema": "kn",
    "English / Hollywood": "en",
}

GENRES = {
    "Action": 28,
    "Adventure": 12,
    "Animation": 16,
    "Comedy": 35,
    "Crime": 80,
    "Documentary": 99,
    "Drama": 18,
    "Family": 10751,
    "Fantasy": 14,
    "History": 36,
    "Horror": 27,
    "Music": 10402,
    "Mystery": 9648,
    "Romance": 10749,
    "Science Fiction": 878,
    "Thriller": 53,
    "War": 10752,
    "Western": 37,
}


class TMDBError(Exception):
    """Readable error raised for TMDB API and network failures."""


class TMDBClient:

    def __init__(self, token: str):
        self.session = requests.Session()

        # Fix connection problems caused by environment proxy settings
        self.session.trust_env = False

        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "accept": "application/json",
            "User-Agent": "CINEVERSE/1.0",
        })

    def _get(self, path: str, params: dict | None = None) -> dict:
        try:
            response = self.session.get(
                BASE_URL + path,
                params=params or {},
                timeout=(10, 30),
            )

        except requests.RequestException as exc:
            raise TMDBError(
                f"Could not connect to TMDB. "
                f"Please check your network connection. Details: {exc}"
            ) from exc

        if response.status_code == 401:
            raise TMDBError(
                "TMDB rejected your Read Access Token (401). "
                "Check your private token in .streamlit/secrets.toml."
            )

        if response.status_code == 403:
            raise TMDBError(
                "TMDB denied this request (403). "
                "Check your API permissions and usage terms."
            )

        if response.status_code == 429:
            raise TMDBError(
                "TMDB rate limit reached. Please wait and try again."
            )

        if not response.ok:
            raise TMDBError(
                f"TMDB returned HTTP {response.status_code}: "
                f"{response.text[:250]}"
            )

        try:
            return response.json()
        except ValueError as exc:
            raise TMDBError(
                "TMDB returned an invalid response. Please try again."
            ) from exc

    def discover(self, params: dict | None = None) -> dict:
        return self._get(
            "/discover/movie",
            {
                "language": "en-US",
                "include_adult": "false",
                **(params or {}),
            },
        )

    def search(
        self,
        query: str,
        language: str = "en-US",
        page: int = 1,
    ) -> dict:

        if not query.strip():
            return {"results": [], "page": page, "total_pages": 0, "total_results": 0}

        return self._get(
            "/search/movie",
            {
                "query": query.strip(),
                "language": language,
                "include_adult": "false",
                "page": page,
            },
        )

    def recommendations(
        self,
        movie_id: int,
        page: int = 1,
    ) -> dict:

        return self._get(
            f"/movie/{int(movie_id)}/recommendations",
            {
                "language": "en-US",
                "page": page,
            },
        )

    def trending(self, window: str = "week") -> dict:

        if window not in {"day", "week"}:
            window = "week"

        return self._get(
            f"/trending/movie/{window}",
            {"language": "en-US"},
        )
