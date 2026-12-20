# CINEVERSE — Pro Movie Discovery

## Features
- Prominent movie-title search with language selection
- Discover by Telugu, Tamil, Hindi, Malayalam, Kannada and English original-language catalogues
- Genre filters and sorting
- Trending movies today or this week
- Similar-film recommendations
- TMDB posters, ratings, release years and descriptions
- Private API token stored in Streamlit secrets

## Setup on Windows
1. Extract this folder.
2. Open `.streamlit`.
3. Copy `secrets.toml.example` and rename the copy to `secrets.toml`.
4. Open `secrets.toml` in Notepad and replace the placeholder with your TMDB API Read Access Token.
5. Save the file.
6. Double-click `START_CINEVERSE.bat`.

The launcher creates a local `.venv`, installs requirements and starts Streamlit.
If Windows asks about changing the file extension, confirm the `.toml` extension.

## Security
- Never share `.streamlit/secrets.toml`.
- Never commit your token to GitHub.
- `.gitignore` excludes the private secrets file.

## Attribution
This product uses the TMDB API but is not endorsed or certified by TMDB.
Movie data and images are provided by TMDB and their respective owners.

Use TMDB data according to the applicable API terms and your approved usage.
