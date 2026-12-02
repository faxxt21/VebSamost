Веб-застосунок на Flask для пошуку музичних треків через публічний iTunes Search API і ведення власної колекції. Збережені треки зберігаються в SQLite, а також доступні через власний REST API.

## Можливості

- пошук треків за назвою, виконавцем або альбомом (iTunes Search API);
- сторінка треку з обкладинкою та 30-секундним аудіофрагментом;
- збереження треків до колекції з оцінкою (0–5) та нотаткою;
- перегляд колекції з пошуком, фільтром за жанром і сортуванням;
- редагування та видалення збережених треків;
- історія пошукових запитів (індивідуальна функція);
- REST API для роботи з колекцією (`/api/tracks`).

## Технології

Python 3.11, Flask, requests, SQLite (`sqlite3`), Jinja2, Bootstrap 5.

## Структура проєкту

music catalog/
├── app.py
├── api_client.py  
├── database.py
├── music.db
├── templates/
└── static/style.css

## Запуск

bash
python3 -m venv venv
source venv/bin/activate
pip install flask requests
python3 app.py

Застосунок буде доступний за адресою http://127.0.0.1:5000.
Базу даних створено автоматично під час першого запуску.

## База даних

**saved_tracks**
| Поле | Тип | Обмеження |
|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT |
| external_id | TEXT | ідентифікатор треку в iTunes |
| title | TEXT | NOT NULL |
| artist | TEXT | NOT NULL |
| album | TEXT | DEFAULT 'Сингл' |
| genre | TEXT | DEFAULT 'Не вказано' |
| release_year | INTEGER | може бути NULL |
| duration | TEXT | DEFAULT '0:00' |
| artwork | TEXT | URL обкладинки |
| preview_url | TEXT | URL аудіофрагмента |
| rating | REAL | DEFAULT 0.0 (допустимо 0–5, перевіряється в коді) |
| note | TEXT | DEFAULT '' |

**search_history**
| Поле | Тип | Обмеження |
|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT |
| query | TEXT | NOT NULL |
| searched_at | TEXT | DEFAULT CURRENT_TIMESTAMP |

## Веб-маршрути

| Маршрут                | Метод     | Призначення                               |
| ---------------------- | --------- | ----------------------------------------- |
| `/`                    | GET       | головна, форма пошуку, останні запити     |
| `/search?query=...`    | GET       | результати пошуку в iTunes                |
| `/track/<external_id>` | GET       | деталі треку                              |
| `/save`                | POST      | зберегти трек у колекцію                  |
| `/saved`               | GET       | колекція (параметри `q`, `genre`, `sort`) |
| `/edit/<id>`           | GET, POST | редагування треку                         |
| `/delete/<id>`         | POST      | видалення треку                           |
| `/history`             | GET       | історія пошукових запитів                 |

## REST API

Усі відповіді у форматі JSON.
| Метод | Адреса | Опис | Успіх |
|---|---|---|---|
| GET | `/api/tracks` | список треків (`?q=`, `?genre=`, `?sort=newest\|rating\|year\|title`) | 200 |
| GET | `/api/tracks/<id>` | один трек | 200 |
| POST | `/api/tracks` | створити трек | 201 |
| PATCH | `/api/tracks/<id>` | змінити окремі поля | 200 |
| DELETE | `/api/tracks/<id>` | видалити трек | 200 |

Обов'язкові поля при створенні: `title`, `artist`. Додаткові: `album`, `genre`,
`release_year`, `duration`, `artwork`, `preview_url`, `rating` (0–5), `note`, `external_id`.

## Зовнішній API: iTunes Search API

- Документація: https://developer.apple.com/library/archive/documentation/AudioVideo/Conceptual/iTuneSearchAPI/
- Ключ не потрібен.
- Використовуються `https://itunes.apple.com/search` (пошук) та
  `https://itunes.apple.com/lookup` (деталі треку за id).
- **Обмеження:** за документацією Apple, Search API обмежений приблизно
  20 запитами на хвилину (значення може змінюватися). Apple рекомендує кешувати
  відповіді. При перевищенні ліміту сервіс може повертати помилку 403.
- Аудіофрагменти (`previewUrl`) тривають близько 30 секунд.
- Застосунок навчальний, дані та зображення належать їхнім правовласникам.
