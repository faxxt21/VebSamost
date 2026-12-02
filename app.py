from flask import Flask, render_template, request, redirect, url_for, jsonify
import requests
import api_client
import database

app = Flask(__name__)
app.json.ensure_ascii = False
database.create_database()

def parse_year(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Рік має бути цілим числом")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    raise ValueError("Рік має бути цілим числом")

@app.route("/")
def home():
    recent_history = database.get_search_history()[:5]
    return render_template("index.html", recent_history=recent_history)

@app.route("/search")
def search():
    query = request.args.get("query", "").strip()
    if not query:
        return render_template(
            "index.html",
            error="Введіть назву треку, виконавця або альбому",
            query=query
        )
    database.add_search_history(query)
    try:
        tracks = api_client.search_tracks(query, limit=15)
    except requests.exceptions.RequestException:
        return render_template(
            "results.html",
            error="Не вдалося отримати дані із зовнішнього сервісу iTunes API",
            query=query
        )
    except ValueError:
        return render_template(
            "results.html",
            error="Зовнішній сервіс повернув некоректний формат даних",
            query=query
        )
    if not tracks:
        return render_template(
            "results.html",
            error="За вашим запитом треків не знайдено",
            query=query
        )
    return render_template("results.html", tracks=tracks, query=query)

@app.route("/track/<external_id>")
def track_detail(external_id):
    if not external_id.isdigit():
        return render_template("track_detail.html", error="Некоректний ідентифікатор треку"), 400

    try:
        track = api_client.get_track_by_external_id(external_id)
    except requests.exceptions.RequestException:
        return render_template(
            "track_detail.html",
            error="Сервіс iTunes API тимчасово недоступний"
        ), 502
    except ValueError:
        return render_template(
            "track_detail.html",
            error="Помилка обробки відповіді зовнішнього сервісу"
        ), 502
    if track is None:
        return render_template("track_detail.html", error="Трек не знайдено"), 404
    return render_template("track_detail.html", track=track)

@app.route("/save", methods=["POST"])
def save_track():
    title = request.form.get("title", "").strip()
    artist = request.form.get("artist", "").strip()
    if not title or not artist:
        return redirect(url_for("home"))
    raw_year = request.form.get("release_year", "").strip()
    release_year = int(raw_year) if raw_year.isdigit() else None
    try:
        rating = float(request.form.get("rating") or 0.0)
    except ValueError:
        rating = 0.0
    database.add_saved_track(
        external_id=request.form.get("external_id", "").strip(),
        title=title,
        artist=artist,
        album=request.form.get("album", "Сингл").strip() or "Сингл",
        genre=request.form.get("genre", "Не вказано").strip() or "Не вказано",
        release_year=release_year,
        duration=request.form.get("duration", "0:00").strip() or "0:00",
        artwork=request.form.get("artwork", "").strip(),
        preview_url=request.form.get("preview_url", "").strip(),
        rating=rating,
        note=request.form.get("note", "").strip()
    )
    return redirect(url_for("saved_page"))

@app.route("/saved")
def saved_page():
    q = request.args.get("q", "").strip()
    selected_genre = request.args.get("genre", "").strip()
    sort_by = request.args.get("sort", "newest").strip()
    tracks = database.search_saved_tracks(
        search_query=q,
        genre=selected_genre,
        sort_by=sort_by
    )
    genres = database.get_distinct_genres()
    return render_template(
        "saved.html",
        tracks=tracks,
        genres=genres,
        q=q,
        selected_genre=selected_genre,
        sort_by=sort_by
    )

@app.route("/edit/<int:track_id>", methods=["GET", "POST"])
def edit_track(track_id):
    track = database.get_track_by_id(track_id)
    if track is None:
        return "Запис не знайдено", 404
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        artist = request.form.get("artist", "").strip()
        album = request.form.get("album", "").strip() or "Сингл"
        genre = request.form.get("genre", "").strip() or "Не вказано"
        note = request.form.get("note", "").strip()

        if not title or not artist:
            return render_template(
                "edit.html",
                track=track,
                error="Назва треку та виконавець є обов'язковими полями"
            )
        raw_year = request.form.get("release_year", "").strip()
        if raw_year:
            if not raw_year.isdigit():
                return render_template(
                    "edit.html",
                    track=track,
                    error="Рік випуску повинен бути числом"
                )
            release_year = int(raw_year)
        else:
            release_year = None
        try:
            rating = float(request.form.get("rating", 0))
            if rating < 0 or rating > 5:
                raise ValueError
        except ValueError:
            return render_template(
                "edit.html",
                track=track,
                error="Оцінка повинна бути числом від 0 до 5"
            )
        database.update_track(
            track_id=track_id,
            title=title,
            artist=artist,
            album=album,
            genre=genre,
            release_year=release_year,
            duration=track["duration"],
            artwork=track["artwork"],
            preview_url=track["preview_url"],
            rating=rating,
            note=note
        )
        return redirect(url_for("saved_page"))
    return render_template("edit.html", track=track)

@app.route("/delete/<int:track_id>", methods=["POST", "GET"])
def delete_track(track_id):
    database.delete_track(track_id)
    return redirect(url_for("saved_page"))

@app.route("/history")
def history_page():
    history = database.get_search_history()
    return render_template("history.html", history=history)

@app.route("/api/tracks", methods=["GET"])
def api_get_tracks():
    q = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()
    sort_by = request.args.get("sort", "newest").strip()

    if q or genre or sort_by != "newest":
        tracks = database.search_saved_tracks(search_query=q, genre=genre, sort_by=sort_by)
    else:
        tracks = database.get_all_saved_tracks()

    return jsonify([dict(track) for track in tracks]), 200

@app.route("/api/tracks/<int:track_id>", methods=["GET"])
def api_get_track(track_id):
    track = database.get_track_by_id(track_id)
    if track is None:
        return jsonify({"error": "Трек не знайдено"}), 404
    return jsonify(dict(track)), 200

@app.route("/api/tracks", methods=["POST"])
def api_create_track():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Помилка"}), 400
    title = data.get("title", "")
    artist = data.get("artist", "")
    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "Поле з назвою є обов'язковим"}), 400
    if not isinstance(artist, str) or not artist.strip():
        return jsonify({"error": "Поле з ім'ям артиста є обов'язковим"}), 400
    album = data.get("album", "Сингл")
    genre = data.get("genre", "Не вказано")
    duration = data.get("duration", "0:00")
    artwork = data.get("artwork", "")
    preview_url = data.get("preview_url", "")
    note = data.get("note", "")
    external_id = str(data.get("external_id", "")).strip()
    if not all(isinstance(val, str) for val in (album, genre, duration, artwork, preview_url, note)):
        return jsonify({"error": "Текстові поля повинні бути рядками"}), 400

    try:
        release_year = parse_year(data.get("release_year"))
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    rating = data.get("rating", 0.0)
    if isinstance(rating, bool) or not isinstance(rating, (int, float)):
        return jsonify({"error": "Поле оцінки повинно бути числом"}), 400
    if rating < 0 or rating > 5:
        return jsonify({"error": "Оцінка повинна бути в межах від 0 до 5"}), 400
    new_id = database.add_saved_track(
        external_id=external_id,
        title=title.strip(),
        artist=artist.strip(),
        album=album.strip() or "Сингл",
        genre=genre.strip() or "Не вказано",
        release_year=release_year,
        duration=duration.strip() or "0:00",
        artwork=artwork.strip(),
        preview_url=preview_url.strip(),
        rating=float(rating),
        note=note.strip()
    )
    created_track = database.get_track_by_id(new_id)
    return jsonify(dict(created_track)), 201

@app.route("/api/tracks/<int:track_id>", methods=["PATCH"])
def api_update_track(track_id):
    track = database.get_track_by_id(track_id)
    if track is None:
        return jsonify({"error": "Трек не знайдено"}), 404
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Помилка"}), 400
    title = data.get("title", track["title"])
    artist = data.get("artist", track["artist"])
    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "Поле з назвою не може бути порожнім"}), 400
    if not isinstance(artist, str) or not artist.strip():
        return jsonify({"error": "Поле з ім'ям артиста не може бути порожнім"}), 400
    album = data.get("album", track["album"])
    genre = data.get("genre", track["genre"])
    duration = data.get("duration", track["duration"])
    artwork = data.get("artwork", track["artwork"])
    preview_url = data.get("preview_url", track["preview_url"])
    note = data.get("note", track["note"])
    if not all(isinstance(val, str) for val in (album, genre, duration, artwork, preview_url, note)):
        return jsonify({"error": "Текстові поля повинні бути рядками"}), 400
    if "release_year" in data:
        try:
            release_year = parse_year(data.get("release_year"))
        except ValueError as err:
            return jsonify({"error": str(err)}), 400
    else:
        release_year = track["release_year"]
    rating = data.get("rating", track["rating"])
    if isinstance(rating, bool) or not isinstance(rating, (int, float)):
        return jsonify({"error": "Поле оцінки повинно бути числом"}), 400
    if rating < 0 or rating > 5:
        return jsonify({"error": "Оцінка повинна бути в межах від 0 до 5"}), 400
    database.update_track(
        track_id=track_id,
        title=title.strip(),
        artist=artist.strip(),
        album=album.strip() or "Сингл",
        genre=genre.strip() or "Не вказано",
        release_year=release_year,
        duration=duration.strip() or "0:00",
        artwork=artwork.strip(),
        preview_url=preview_url.strip(),
        rating=float(rating),
        note=note.strip()
    )
    updated_track = database.get_track_by_id(track_id)
    return jsonify(dict(updated_track)), 200

@app.route("/api/tracks/<int:track_id>", methods=["DELETE"])
def api_delete_track(track_id):
    track = database.get_track_by_id(track_id)
    if track is None:
        return jsonify({"error": "Трек не знайдено"}), 404

    database.delete_track(track_id)
    return jsonify({"message": "Трек успішно видалено"}), 200

if __name__ == "__main__":
    app.run(debug=True)