import requests
ITUNES_SEARCH_URL = "https://itunes.apple.com/search"

def format_duration(duration_ms):
    if not isinstance(duration_ms, (int, float)) or duration_ms <= 0:
        return "0:00"
    total_seconds = int(duration_ms // 1000)
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes}:{seconds:02d}"

def extract_release_year(release_date):
    if not release_date or not isinstance(release_date, str):
        return None
    year_part = release_date[:4]
    if year_part.isdigit():
        return int(year_part)
    return None

def normalize_track(raw_item):
    artwork_small = raw_item.get("artworkUrl100", "")
    artwork_large = artwork_small.replace("100x100bb", "600x600bb") if artwork_small else ""
    return {
        "external_id": str(raw_item.get("trackId", "")),
        "title": raw_item.get("trackName") or "Без назви",
        "artist": raw_item.get("artistName") or "Невідомий виконавець",
        "album": raw_item.get("collectionName") or "Сингл",
        "genre": raw_item.get("primaryGenreName") or "Не вказано",
        "release_year": extract_release_year(raw_item.get("releaseDate", "")),
        "duration": format_duration(raw_item.get("trackTimeMillis")),
        "artwork": artwork_small,
        "artwork_large": artwork_large,
        "preview_url": raw_item.get("previewUrl") or "",
        "itunes_url": raw_item.get("trackViewUrl") or ""
    }

def search_tracks(query, limit=15):
    params = {
        "term": query,
        "media": "music",
        "entity": "song",
        "limit": limit
    }
    response = requests.get(ITUNES_SEARCH_URL, params=params, timeout=7)
    response.raise_for_status()
    payload = response.json()

    raw_results = payload.get("results", [])
    tracks = []
    for item in raw_results:
        if item.get("kind") == "song" or item.get("trackName"):
            tracks.append(normalize_track(item))
    return tracks

def get_track_by_external_id(track_id):
    params = {
        "id": track_id,
        "entity": "song"
    }
    response = requests.get("https://itunes.apple.com/lookup", params=params, timeout=7)
    response.raise_for_status()
    payload = response.json()
    raw_results = payload.get("results", [])
    for item in raw_results:
        if item.get("wrapperType") == "track" or item.get("trackId"):
            return normalize_track(item)
    return None