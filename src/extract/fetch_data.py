"""Extract and normalize data from the Spotify Web API."""

import pandas as pd
import requests

from src.auth import get_valid_token


BASE_URL = "https://api.spotify.com/v1"
RECENTLY_PLAYED_COLUMNS = [
    "played_at_utc",
    "name",
    "artist",
    "album",
    "track_duration_ms",
    "ms_played",
    "track_id",
]


def get_headers():
    token = get_valid_token()
    return {"Authorization": f"Bearer {token}"}


def _get_json(path, params=None):
    """Return a validated Spotify JSON object or raise a Requests exception."""
    response = requests.get(
        f"{BASE_URL}{path}", headers=get_headers(), params=params, timeout=30
    )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise requests.exceptions.InvalidJSONError(
            f"Spotify returned {type(data).__name__}; expected a JSON object"
        )
    return data


def get_user_profile():
    """Fetch and return the current Spotify profile."""
    return _get_json("/me")


def get_top_artists(time_range="medium_term", limit=20):
    """Fetch Spotify's ranked artists and return a normalized DataFrame."""
    data = _get_json(
        "/me/top/artists", params={"time_range": time_range, "limit": limit}
    )
    artists = [
        {
            "rank": i + 1,
            "name": artist.get("name", "Unknown"),
            "genres": ", ".join(artist.get("genres", [])[:2])
            if artist.get("genres")
            else "N/A",
        }
        for i, artist in enumerate(data.get("items") or [])
    ]
    return pd.DataFrame(artists, columns=["rank", "name", "genres"])


def get_top_tracks(time_range="medium_term", limit=20):
    """Fetch Spotify's ranked tracks and return a normalized DataFrame."""
    data = _get_json(
        "/me/top/tracks", params={"time_range": time_range, "limit": limit}
    )
    tracks = []
    for i, track in enumerate(data.get("items") or []):
        tracks.append(
            {
                "rank": i + 1,
                "name": track.get("name", "Unknown"),
                "artist": ", ".join(
                    artist.get("name", "Unknown")
                    for artist in track.get("artists", [])
                ),
                "album": track.get("album", {}).get("name", "Unknown"),
                "track_duration_ms": track.get("duration_ms"),
                "track_id": track.get("id", ""),
            }
        )
    return pd.DataFrame(
        tracks,
        columns=[
            "rank",
            "name",
            "artist",
            "album",
            "track_duration_ms",
            "track_id",
        ],
    )


def get_recently_played(limit=50):
    """Fetch recent plays while retaining Spotify's canonical UTC timestamps.

    Spotify supplies the track's full duration but not the amount listened, so
    ``ms_played`` is deliberately null for every API record.
    """
    data = _get_json("/me/player/recently-played", params={"limit": limit})
    tracks = []
    for item in data.get("items") or []:
        track = item.get("track") or {}
        tracks.append(
            {
                "played_at_utc": item.get("played_at") or None,
                "name": track.get("name", "Unknown"),
                "artist": ", ".join(
                    artist.get("name", "Unknown")
                    for artist in track.get("artists", [])
                ),
                "album": track.get("album", {}).get("name", "Unknown"),
                "track_duration_ms": track.get("duration_ms"),
                "ms_played": None,
                "track_id": track.get("id", ""),
            }
        )
    return pd.DataFrame(tracks, columns=RECENTLY_PLAYED_COLUMNS)


if __name__ == "__main__":
    from terminal import dashboard

    selected_range = "short_term"
    dashboard(
        get_user_profile(),
        get_top_artists(selected_range, 20),
        get_top_tracks(selected_range, 20),
        get_recently_played(50),
        selected_range,
    )
