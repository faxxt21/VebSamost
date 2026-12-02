import sqlite3
DATABASE = "music.db"

def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection

def create_database():
    connection = get_connection()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS saved_tracks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_id TEXT,
            title TEXT NOT NULL,
            artist TEXT NOT NULL,
            album TEXT DEFAULT 'Сингл',
            genre TEXT DEFAULT 'Не вказано',
            release_year INTEGER,
            duration TEXT DEFAULT '0:00',
            artwork TEXT DEFAULT '',
            preview_url TEXT DEFAULT '',
            rating REAL DEFAULT 0.0,
            note TEXT DEFAULT ''
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT NOT NULL,
            searched_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    connection.commit()
    connection.close()

def add_saved_track(
    title,
    artist,
    external_id="",
    album="Сингл",
    genre="Не вказано",
    release_year=None,
    duration="0:00",
    artwork="",
    preview_url="",
    rating=0.0,
    note=""
):
    connection = get_connection()
    cursor = connection.execute("""
        INSERT INTO saved_tracks (
            external_id, title, artist, album, genre,
            release_year, duration, artwork, preview_url, rating, note
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        external_id, title, artist, album, genre,
        release_year, duration, artwork, preview_url, rating, note
    ))
    connection.commit()
    track_id = cursor.lastrowid
    connection.close()
    return track_id

def get_all_saved_tracks():
    connection = get_connection()
    tracks = connection.execute(
        "SELECT * FROM saved_tracks ORDER BY id DESC"
    ).fetchall()
    connection.close()
    return tracks

def search_saved_tracks(search_query="", genre="", sort_by="newest"):
    connection = get_connection()
    sql = "SELECT * FROM saved_tracks WHERE 1=1"
    params = []

    if search_query:
        sql += " AND (title LIKE ? OR artist LIKE ? OR album LIKE ?)"
        like_pattern = f"%{search_query}%"
        params.extend([like_pattern, like_pattern, like_pattern])

    if genre:
        sql += " AND genre = ?"
        params.append(genre)

    if sort_by == "rating":
        sql += " ORDER BY rating DESC, id DESC"
    elif sort_by == "year":
        sql += " ORDER BY release_year DESC, id DESC"
    elif sort_by == "title":
        sql += " ORDER BY title COLLATE NOCASE ASC"
    else:
        sql += " ORDER BY id DESC"

    tracks = connection.execute(sql, params).fetchall()
    connection.close()
    return tracks

def get_distinct_genres():
    connection = get_connection()
    rows = connection.execute("""
        SELECT DISTINCT genre FROM saved_tracks
        WHERE genre IS NOT NULL AND genre != ''
        ORDER BY genre ASC
    """).fetchall()
    connection.close()
    return [row["genre"] for row in rows]

def get_track_by_id(track_id):
    connection = get_connection()
    track = connection.execute(
        "SELECT * FROM saved_tracks WHERE id = ?",
        (track_id,)
    ).fetchone()
    connection.close()
    return track

def update_track(
    track_id,
    title,
    artist,
    album,
    genre,
    release_year,
    duration,
    artwork,
    preview_url,
    rating,
    note
):
    connection = get_connection()
    connection.execute("""
        UPDATE saved_tracks
        SET title = ?, artist = ?, album = ?, genre = ?,
            release_year = ?, duration = ?, artwork = ?,
            preview_url = ?, rating = ?, note = ?
        WHERE id = ?
    """, (
        title, artist, album, genre,
        release_year, duration, artwork,
        preview_url, rating, note, track_id
    ))
    connection.commit()
    connection.close()

def delete_track(track_id):
    connection = get_connection()
    connection.execute(
        "DELETE FROM saved_tracks WHERE id = ?",
        (track_id,)
    )
    connection.commit()
    connection.close()

def add_search_history(query):
    connection = get_connection()
    connection.execute(
        "INSERT INTO search_history (query) VALUES (?)",
        (query,)
    )
    connection.commit()
    connection.close()

def get_search_history():
    connection = get_connection()
    history = connection.execute(
        "SELECT * FROM search_history ORDER BY id DESC LIMIT 15"
    ).fetchall()
    connection.close()
    return history