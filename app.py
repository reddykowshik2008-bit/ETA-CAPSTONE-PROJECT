from __future__ import annotations

import streamlit as st
from tmdb_client import TMDBClient, TMDBError, LANGUAGES, GENRES

st.set_page_config(
    page_title="CINEVERSE — Movie Recommendation Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Visual system ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { color-scheme: dark; }
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp {
  background: radial-gradient(ellipse at 12% 0%, rgba(105,83,255,.22), transparent 34%),
              radial-gradient(ellipse at 92% 14%, rgba(0,188,212,.10), transparent 30%),
              linear-gradient(180deg,#090d19 0%,#0b1020 55%,#080b14 100%);
  color:#f4f6ff;
}
.block-container { max-width: 1440px; padding-top: 1.3rem; padding-bottom: 3rem; }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif; letter-spacing:-.035em; }
[data-testid="stHeader"] { background:rgba(8,11,20,.72); }
[data-testid="stTabs"] button { font-weight:700; font-size:1rem; padding:.8rem 1.2rem; }
.hero { border:1px solid rgba(160,155,255,.25); border-radius:26px; padding:2.2rem 2.3rem;
  background:linear-gradient(115deg,rgba(99,82,220,.25),rgba(17,29,54,.86) 58%,rgba(12,92,112,.18));
  box-shadow:0 24px 70px rgba(0,0,0,.22); margin-bottom:1.4rem; }
.eyebrow { color:#aaa5ff; font-size:.76rem; font-weight:800; letter-spacing:.22em; }
.hero h1 { font-size:clamp(2.5rem,5vw,4.2rem); margin:.3rem 0 .45rem; line-height:1.05; }
.hero p { color:#c5cbe0; font-size:1.06rem; max-width:760px; margin-bottom:0; }
.pill { display:inline-block; padding:.35rem .75rem; border:1px solid rgba(180,180,255,.24); border-radius:999px;
  color:#d9d7ff; background:rgba(117,102,255,.12); font-size:.78rem; margin:.25rem .3rem .1rem 0; }
.movie-title { font-weight:800; font-size:1rem; line-height:1.25; color:#f7f8ff; min-height:2.5rem; }
.movie-meta { color:#aab4cc; font-size:.82rem; }
.movie-overview { color:#c3c9dc; font-size:.9rem; line-height:1.5; }
div.stButton > button { border-radius:12px; font-weight:700; min-height:2.65rem; border:1px solid rgba(160,155,255,.35); }
div.stButton > button[kind="primary"] { background:linear-gradient(100deg,#7564ed,#4d8be8); border:0; color:white; }
.poster-fallback { height:300px; border-radius:15px; display:flex; align-items:center; justify-content:center;
  background:linear-gradient(145deg,#202b48,#141a2c); font-size:3rem; border:1px solid rgba(255,255,255,.08); }
footer { visibility:hidden; }
#MainMenu { visibility:hidden; }
</style>
""", unsafe_allow_html=True)


def get_token() -> str:
    try:
        return str(st.secrets.get("TMDB_BEARER_TOKEN", "")).strip()
    except Exception:
        return ""


def poster_url(path: str | None, size: str = "w500") -> str | None:
    return f"https://image.tmdb.org/t/p/{size}{path}" if path else None


def year_of(movie: dict) -> str:
    date = movie.get("release_date") or movie.get("first_air_date") or ""
    return date[:4] if len(date) >= 4 else "Year unknown"


def rating_of(movie: dict) -> str:
    rating = movie.get("vote_average")
    return f"★ {rating:.1f}/10" if isinstance(rating, (int, float)) and rating > 0 else "Not rated"


def set_selected(movie_id: int, title: str, original_language: str, genre_ids: list[int]):
    st.session_state["selected_movie"] = {
        "id": int(movie_id),
        "title": title,
        "original_language": original_language or "",
        "genre_ids": genre_ids or [],
    }


def movie_grid(movies: list[dict], key_prefix: str, columns: int = 5):
    if not movies:
        st.info("No films found. Try another title or adjust your filters.")
        return

    cols = st.columns(columns, gap="medium")
    for index, movie in enumerate(movies):
        title = movie.get("title") or movie.get("name") or "Untitled"
        movie_id = movie.get("id")
        with cols[index % columns]:
            path = poster_url(movie.get("poster_path"))
            if path:
                st.image(path, use_container_width=True)
            else:
                st.markdown('<div class="poster-fallback">🎞️</div>', unsafe_allow_html=True)

            st.markdown(f'<div class="movie-title">{title}</div>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="movie-meta">{year_of(movie)} &nbsp;·&nbsp; {rating_of(movie)}</div>',
                unsafe_allow_html=True,
            )

            with st.expander("Movie details"):
                overview = movie.get("overview") or "No synopsis is available for this title."
                st.write(overview)
                st.caption(f"TMDB movie ID: {movie_id or '—'}")
                if movie_id:
                    st.button(
                        "✦ Find similar films",
                        key=f"{key_prefix}_{movie_id}_{index}",
                        on_click=set_selected,
                        args=(movie_id, title, movie.get("original_language", ""), movie.get("genre_ids", [])),
                        use_container_width=True,
                    )


def page_controls(data: dict):
    total_pages = max(1, min(int(data.get("total_pages") or 1), 500))
    current = int(data.get("page") or 1)
    st.caption(
        f"Showing page **{current}** of **{total_pages}** · "
        f"TMDB reports **{int(data.get('total_results') or 0):,}** results"
    )


def get_recommendation_reason(movie: dict, selected: dict, preferred_language: str, preferred_genre: str) -> str:
    reasons = []
    movie_language = movie.get("original_language", "")
    movie_genres = set(movie.get("genre_ids") or [])
    selected_genres = set(selected.get("genre_ids") or [])

    if preferred_language != "All languages" and movie_language == preferred_language:
        reasons.append("matches your language preference")
    if preferred_genre != "All genres" and GENRES[preferred_genre] in movie_genres:
        reasons.append(f"matches your {preferred_genre.lower()} preference")
    if selected_genres.intersection(movie_genres):
        reasons.append("shares a genre with your selected film")

    if reasons:
        return "Why this movie? " + "; ".join(reasons).capitalize() + "."
    return "Why this movie? TMDB recommends it based on your selected film."


def show_recommendations(client: TMDBClient, selected: dict, preferred_language: str,
                         preferred_genre: str, section_key: str):
    movie_id = selected["id"]
    st.markdown(f"### Films similar to {selected['title']}")
    st.caption("These recommendations come from TMDB's recommendation endpoint, not from title matching.")

    try:
        with st.spinner(f"Finding films similar to {selected['title']}…"):
            data = client.recommendations(movie_id)

        # Never show the selected movie itself in its own recommendations.
        results = [m for m in data.get("results", []) if m.get("id") != movie_id]

        # Apply optional language and genre preferences to the TMDB recommendations.
        if preferred_language != "All languages":
            results = [m for m in results if m.get("original_language") == preferred_language]
        if preferred_genre != "All genres":
            genre_id = GENRES[preferred_genre]
            results = [m for m in results if genre_id in (m.get("genre_ids") or [])]

        if preferred_language != "All languages" or preferred_genre != "All genres":
            st.caption("Filtered using your selected language and genre preferences.")

        if not results:
            st.warning("No TMDB recommendations match these preferences. Choose All languages / All genres to see the full recommendation list.")
            return

        st.caption(f"{len(results)} recommended films shown from the returned TMDB page.")
        cols = st.columns(5, gap="medium")
        for index, movie in enumerate(results):
            title = movie.get("title") or movie.get("name") or "Untitled"
            with cols[index % 5]:
                path = poster_url(movie.get("poster_path"))
                if path:
                    st.image(path, use_container_width=True)
                else:
                    st.markdown('<div class="poster-fallback">🎞️</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="movie-title">{title}</div>', unsafe_allow_html=True)
                st.markdown(
                    f'<div class="movie-meta">{year_of(movie)} &nbsp;·&nbsp; {rating_of(movie)}</div>',
                    unsafe_allow_html=True,
                )
                with st.expander("Why this movie?"):
                    st.write(get_recommendation_reason(movie, selected, preferred_language, preferred_genre))
                    st.write(movie.get("overview") or "No synopsis is available for this title.")
                    st.caption(f"TMDB movie ID: {movie.get('id', '—')}")

    except TMDBError as exc:
        st.error(str(exc))


# ---------- Header ----------
st.markdown("""
<div class="hero">
  <div class="eyebrow">DISCOVER · SEARCH · GET PERSONALIZED RECOMMENDATIONS</div>
  <h1>🎬 CINEVERSE</h1>
  <p>Your movie recommendation studio. Choose a film you love and discover what to watch next,
  with optional language and genre preferences.</p>
  <div style="margin-top:1rem">
    <span class="pill">Telugu</span><span class="pill">Tamil</span><span class="pill">Hindi</span>
    <span class="pill">Malayalam</span><span class="pill">Kannada</span><span class="pill">Hollywood</span>
  </div>
</div>
""", unsafe_allow_html=True)

token = get_token()
if not token:
    st.error("TMDB token not configured. Create `.streamlit/secrets.toml` and add your private API Read Access Token.")
    st.code('TMDB_BEARER_TOKEN = "YOUR_PRIVATE_READ_ACCESS_TOKEN"', language="toml")
    st.stop()

client = TMDBClient(token)

# User preferences used to filter the recommendation list.
with st.sidebar:
    st.title("🎯 Your preferences")
    preferred_language_name = st.selectbox(
        "Preferred language", ["All languages"] + list(LANGUAGES.keys()), key="preference_language"
    )
    preferred_language = "All languages" if preferred_language_name == "All languages" else LANGUAGES[preferred_language_name]
    preferred_genre = st.selectbox(
        "Preferred genre", ["All genres"] + list(GENRES.keys()), key="preference_genre"
    )
    st.caption("These preferences filter the recommendations for your selected movie.")

# Navigation
discover_tab, search_tab, trending_tab, recommendations_tab = st.tabs(
    ["✨ Discover", "🔎 Search movies", "🔥 Trending", "✦ For you"]
)

with search_tab:
    st.subheader("Search the movie universe")
    st.write("Search by movie title — from Baahubali and RRR to Inception and Interstellar.")

    with st.form("movie_search_form", clear_on_submit=False):
        q_col, lang_col, page_col = st.columns([3, 1.35, .8])
        with q_col:
            query = st.text_input("Movie title", placeholder="Type a movie name…", label_visibility="collapsed")
        with lang_col:
            search_language = st.selectbox(
                "Search language",
                ["All languages", "English", "Hindi", "Tamil", "Telugu", "Malayalam", "Kannada"],
                label_visibility="collapsed",
            )
        with page_col:
            search_page = st.number_input("Page", min_value=1, max_value=500, value=1, step=1)
        submitted = st.form_submit_button("🔎 Search movies", type="primary", use_container_width=True)

    if submitted:
        if query.strip():
            st.session_state["search_request"] = (query.strip(), search_language, int(search_page))
            # Clear the previous selection when the user starts a new search.
            st.session_state.pop("selected_movie", None)
        else:
            st.warning("Enter a movie title to search.")

    request = st.session_state.get("search_request")
    if request:
        q, lang, pg = request
        language_codes = {
            "All languages": "en-US", "English": "en-US", "Hindi": "hi-IN",
            "Tamil": "ta-IN", "Telugu": "te-IN", "Malayalam": "ml-IN", "Kannada": "kn-IN",
        }
        try:
            with st.spinner(f"Searching TMDB for “{q}”…"):
                data = client.search(q, language=language_codes[lang], page=pg)
            page_controls(data)
            movie_grid(data.get("results", []), "search", columns=5)
        except TMDBError as exc:
            st.error(str(exc))
    else:
        st.info("Search for a movie, open its details, and choose Find similar films.")

    # Recommendations appear directly below the search results after a movie is selected.
    selected = st.session_state.get("selected_movie")
    if selected:
        st.divider()
        show_recommendations(client, selected, preferred_language, preferred_genre, "inline")
        if st.button("Clear selected movie", key="clear_selected_inline"):
            st.session_state.pop("selected_movie", None)
            st.rerun()

with discover_tab:
    st.subheader("Explore by language, genre and mood")
    f1, f2, f3 = st.columns([1.5, 1.2, 1])
    with f1:
        language_name = st.selectbox("Choose a film industry", list(LANGUAGES.keys()), key="discover_language")
    with f2:
        genre_name = st.selectbox("Genre", ["All genres"] + list(GENRES.keys()), key="discover_genre")
    with f3:
        sort_label = st.selectbox("Sort results", ["Popular", "Top rated", "Latest", "Most voted"], key="discover_sort")
    page = st.number_input("Catalogue page", min_value=1, max_value=500, value=1, key="discover_page")
    sort_map = {
        "Popular": "popularity.desc", "Top rated": "vote_average.desc",
        "Latest": "primary_release_date.desc", "Most voted": "vote_count.desc",
    }
    params = {
        "with_original_language": LANGUAGES[language_name], "sort_by": sort_map[sort_label],
        "page": int(page), "vote_count.gte": 10,
    }
    if genre_name != "All genres":
        params["with_genres"] = GENRES[genre_name]
    if st.button("✨ Explore movies", type="primary", key="discover_go"):
        st.session_state["discover_request"] = params
    if "discover_request" not in st.session_state:
        st.session_state["discover_request"] = params
    try:
        with st.spinner("Finding films for you…"):
            data = client.discover(st.session_state["discover_request"])
        page_controls(data)
        movie_grid(data.get("results", []), "discover", columns=5)
    except TMDBError as exc:
        st.error(str(exc))

with trending_tab:
    st.subheader("What's trending")
    period = st.radio("Trending window", ["Today", "This week"], horizontal=True, key="trend_period")
    try:
        with st.spinner("Loading trending movies…"):
            trending = client.trending("day" if period == "Today" else "week")
        page_controls(trending)
        movie_grid(trending.get("results", []), "trending", columns=5)
    except TMDBError as exc:
        st.error(str(exc))

with recommendations_tab:
    st.subheader("Your movie recommendations")
    selected = st.session_state.get("selected_movie")
    if selected:
        show_recommendations(client, selected, preferred_language, preferred_genre, "for_you")
        if st.button("Clear selected movie", key="clear_selected_for_you"):
            st.session_state.pop("selected_movie", None)
            st.rerun()
    else:
        st.info("Search for a movie, open Movie details, and select Find similar films. Recommendations will appear here and below your search results.")

st.divider()
st.markdown(
    '<div style="text-align:center;color:#aab2c8;font-size:.82rem">'
    'This product uses the TMDB API but is not endorsed or certified by TMDB.</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div style="text-align:center;color:#78839d;font-size:.75rem">'
    'Movie data and images © their respective owners · Powered by TMDB</div>',
    unsafe_allow_html=True,
)
