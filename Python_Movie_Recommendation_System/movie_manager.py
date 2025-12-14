from datetime import datetime
import re
from urllib.parse import urlparse
import urllib.request
import io
from PIL import Image, ImageDraw

from database import Database

db = Database("movies.db")


class Movie:

    @staticmethod
    def fetch_movies(order_by, limit=12):
        return db.fetch_all(f"SELECT movie_id, title, image FROM movie ORDER BY {order_by} DESC LIMIT {limit}")

    @staticmethod
    def fetch_related_data(table, column, movie_id):
        return ", ".join([row[0] for row in db.fetch_all(f"""
            SELECT {column}_name FROM {table} 
            JOIN movie_{table} ON {table}.{column}_id = movie_{table}.{column}_id
            WHERE movie_id = ?
        """, (movie_id,))])

    @staticmethod
    def get_recommended_movies(user_id):
        favorite_ids = Movie.get_favourites_ids(user_id)

        recommended = []
        seen_movie_ids = set()

        for fav_id in favorite_ids:
            similar_movies_data = Movie.get_similar_movies_data(fav_id, 20)
            for data in similar_movies_data:
                movie_id, title, image, score = data
                if movie_id not in seen_movie_ids and movie_id not in favorite_ids:
                    recommended.append((movie_id, title, image, score))
                    seen_movie_ids.add(movie_id)

        recommended.sort(key=lambda x: x[3], reverse=True)

        return [(mid, title, image) for mid, title, image, score in recommended[:12]]

    @staticmethod
    def get_favourite(user_id, movie_id):
        return db.fetch_one("SELECT * FROM favourite_movie WHERE user_id = ? AND movie_id = ?", (user_id, movie_id))

    @staticmethod
    def get_favourites_ids(user_id):
        return {row[0] for row in db.fetch_all("SELECT movie_id FROM favourite_movie WHERE user_id = ?", (user_id,))}

    @staticmethod
    def get_favourites_data(user_id):
        return db.fetch_all("""
                            SELECT movie.movie_id, movie.title, movie.image
                            FROM favourite_movie
                                     JOIN movie ON favourite_movie.movie_id = movie.movie_id
                            WHERE favourite_movie.user_id = ?
                            """, (user_id,))

    @staticmethod
    def add_to_favourites(user_id, movie_id):
        db.execute("INSERT INTO favourite_movie (user_id, movie_id) VALUES (?, ?)", (user_id, movie_id))

    @staticmethod
    def delete_from_favourites(user_id, movie_id):
        db.execute("DELETE FROM favourite_movie WHERE user_id = ? AND movie_id = ?", (user_id, movie_id))

    @staticmethod
    def get_movie_details(movie_id):
        return db.fetch_one("""
                            SELECT m.title,
                                   m.overview,
                                   GROUP_CONCAT(DISTINCT g.genre_name),
                                   m.release_date,
                                   m.runtime,
                                   m.vote_average,
                                   m.image,
                                   (SELECT GROUP_CONCAT(pp.name)
                                    FROM role rr
                                             JOIN person pp ON rr.person_id = pp.person_id
                                    WHERE rr.movie_id = m.movie_id
                                      AND rr.role = 'Actor'),
                                   (SELECT GROUP_CONCAT(pp.name)
                                    FROM role rr
                                             JOIN person pp ON rr.person_id = pp.person_id
                                    WHERE rr.movie_id = m.movie_id
                                      AND rr.role = 'Director'),
                                   GROUP_CONCAT(DISTINCT pc.company_name),
                                   GROUP_CONCAT(DISTINCT country.country_name)
                            FROM movie m
                                     LEFT JOIN movie_genre mg ON m.movie_id = mg.movie_id
                                     LEFT JOIN genre g ON mg.genre_id = g.genre_id
                                     LEFT JOIN movie_production_company mpc ON m.movie_id = mpc.movie_id
                                     LEFT JOIN production_company pc ON mpc.company_id = pc.company_id
                                     LEFT JOIN movie_production_country mprc ON m.movie_id = mprc.movie_id
                                     LEFT JOIN production_country country ON mprc.country_id = country.country_id
                            WHERE m.movie_id = ?
                            GROUP BY m.movie_id;
                            """, (movie_id,))

    @staticmethod
    def get_similar_movies_data(movie_id_to_search, limit):
        return db.fetch_all("""
                            SELECT CASE
                                       WHEN ms.movie_id_1 = ? THEN m2.movie_id
                                       ELSE m1.movie_id
                                       END AS similar_movie_id,
                                   CASE
                                       WHEN ms.movie_id_1 = ? THEN m2.title
                                       ELSE m1.title
                                       END AS similar_movie_title,
                                   CASE
                                       WHEN ms.movie_id_1 = ? THEN m2.image
                                       ELSE m1.image
                                       END AS similar_movie_image,
                                   ms.similarity_score
                            FROM movie_similarity ms
                                     JOIN movie m1 ON ms.movie_id_1 = m1.movie_id
                                     JOIN movie m2 ON ms.movie_id_2 = m2.movie_id
                            WHERE (ms.movie_id_1 = ? OR ms.movie_id_2 = ?)
                              AND ms.similarity_score > 0
                            ORDER BY ms.similarity_score DESC
                            LIMIT ?;
                            """,
                            (
                                movie_id_to_search, movie_id_to_search, movie_id_to_search, movie_id_to_search,
                                movie_id_to_search, limit)
                            )

    @staticmethod
    def get_movie_data(movie_id):
        return db.fetch_one("SELECT title, overview, release_date, runtime, image FROM movie WHERE movie_id = ?",
                            (movie_id,))

    @staticmethod
    def get_all_movies():
        movies = db.fetch_all("SELECT movie_id, title FROM movie;")

        all_movies = {}

        for movie_id, title in movies:
            genres = [row[0] for row in db.fetch_all("""
                                                     SELECT g.genre_name
                                                     FROM genre g
                                                              JOIN movie_genre mg ON g.genre_id = mg.genre_id
                                                     WHERE mg.movie_id = ?
                                                     """, (movie_id,))]

            keywords = [row[0] for row in db.fetch_all("""
                                                       SELECT k.keyword_name
                                                       FROM keyword k
                                                                JOIN movie_keyword mk ON k.keyword_id = mk.keyword_id
                                                       WHERE mk.movie_id = ?
                                                       """, (movie_id,))]

            production_companies = [row[0] for row in db.fetch_all("""
                                                                   SELECT pc.company_name
                                                                   FROM production_company pc
                                                                            JOIN movie_production_company mpc ON pc.company_id = mpc.company_id
                                                                   WHERE mpc.movie_id = ?
                                                                   """, (movie_id,))]

            all_movies[title] = {
                "title": title,
                "genres": genres,
                "keywords": keywords,
                "production_companies": production_companies,
            }

        return all_movies

    @staticmethod
    def get_all_people(movie_id):
        return db.fetch_all("""
                            SELECT p.person_id, p.name, r.role
                            FROM person p
                                     JOIN role r ON p.person_id = r.person_id
                            WHERE r.movie_id = ?
                            """, (movie_id,))

    @staticmethod
    def update_movie_similarity(movie_id):

        all_movies = Movie.get_all_movies()

        movie_title = db.fetch_one("SELECT title FROM movie WHERE movie_id = ?", (movie_id,))
        if not movie_title:
            return

        movie_title = movie_title[0]

        similarity_scores = Movie.get_cosine_similarity(movie_title, all_movies)

        db.execute("DELETE FROM movie_similarity WHERE movie_id_1 = ?", (movie_id,))

        for title, score in similarity_scores:
            other_movie_id = db.fetch_one("SELECT movie_id FROM movie WHERE title = ?", (title,))
            print(f"{title}: {score}")
            if other_movie_id:
                other_movie_id = other_movie_id[0]
                db.execute(
                    "INSERT INTO movie_similarity (movie_id_1, movie_id_2, similarity_score) VALUES (?, ?, ?)",
                    (movie_id, other_movie_id, score)
                )

    @staticmethod
    def save_movie(entries, fields, many_to_many_entries, many_to_many_fields, person_roles):
        movie_data = [entries[field].get() for field in fields]

        db.execute("""
                   INSERT INTO movie (title, overview, release_date, runtime, image)
                   VALUES (?, ?, ?, ?, ?)
                   """, tuple(movie_data))

        movie_id = db.get_last_id()
        print(movie_id)

        def update_m2m(field, save_table, save_column):
            db.execute(f"DELETE FROM movie_{save_table} WHERE movie_id = ?", (movie_id,))
            items = [item.strip() for item in many_to_many_entries[field].get().split(",") if item.strip()]
            for item in items:
                db.execute(f"INSERT OR IGNORE INTO {save_table} ({save_column}_name) VALUES (?)", (item,))
                item_id = db.fetch_one(f"SELECT {save_column}_id FROM {save_table} WHERE {save_column}_name = ?", (item,))[0]
                db.execute(f"INSERT INTO movie_{save_table} (movie_id, {save_column}_id) VALUES (?, ?)", (movie_id, item_id))

        for label, (table, column) in many_to_many_fields.items():
            update_m2m(label, table, column)

        for person_name, role in person_roles:
            db.execute("INSERT OR IGNORE INTO person (name) VALUES (?)", (person_name,))
            person_id = db.fetch_one("SELECT person_id FROM person WHERE name = ?", (person_name,))[0]
            db.execute("INSERT INTO role (movie_id, person_id, role) VALUES (?, ?, ?)", (movie_id, person_id, role))

        Movie.update_movie_similarity(movie_id)

    @staticmethod
    def save_update(movie_id, entries, fields, many_to_many_entries, many_to_many_fields, person_roles):
        old_title = db.fetch_one(
            "SELECT title FROM movie WHERE movie_id = ?",
            (movie_id,)
        )[0]

        def fetch_m2m_names(fetch_table, fetch_column):
            rows = db.fetch_all(f"""
                    SELECT {fetch_column}_name
                    FROM {fetch_table}
                    JOIN movie_{fetch_table} USING ({fetch_column}_id)
                    WHERE movie_id = ?
                """, (movie_id,))
            return sorted(row[0].lower() for row in rows)

        old_genres = fetch_m2m_names("genre", "genre")
        old_keywords = fetch_m2m_names("keyword", "keyword")
        old_companies = fetch_m2m_names("production_company", "company")

        movie_data = [entries[field].get() for field in fields]
        db.execute("""
                   UPDATE movie
                   SET title        = ?,
                       overview     = ?,
                       release_date = ?,
                       runtime      = ?,
                       image        = ?
                   WHERE movie_id = ?
                   """, tuple(movie_data) + (movie_id,))

        def update_m2m(field, update_table, update_column):
            db.execute(f"DELETE FROM movie_{update_table} WHERE movie_id = ?", (movie_id,))
            items = [item.strip() for item in many_to_many_entries[field].get().split(",") if item.strip()]
            for item in items:
                db.execute(f"INSERT OR IGNORE INTO {update_table} ({update_column}_name) VALUES (?)", (item,))
                item_id = \
                    db.fetch_one(f"SELECT {update_column}_id FROM {update_table} WHERE {update_column}_name = ?",
                                 (item,))[
                        0]
                db.execute(f"INSERT INTO movie_{update_table} (movie_id, {update_column}_id) VALUES (?, ?)",
                           (movie_id, item_id))

        for label, (table, column) in many_to_many_fields.items():
            update_m2m(label, table, column)

        db.execute("DELETE FROM role WHERE movie_id = ?", (movie_id,))
        for person_name, role in person_roles:
            db.execute("INSERT OR IGNORE INTO person (name) VALUES (?)", (person_name,))
            person_id = db.fetch_one("SELECT person_id FROM person WHERE name = ?", (person_name,))[0]
            db.execute("INSERT INTO role (movie_id, person_id, role) VALUES (?, ?, ?)", (movie_id, person_id, role))

        new_title = entries["Title"].get().strip()

        def parse_entry(entry_label):
            return sorted(
                item.strip().lower()
                for item in many_to_many_entries[entry_label].get().split(",")
                if item.strip()
            )

        new_genres = parse_entry("Genres")
        new_keywords = parse_entry("Keywords")
        new_companies = parse_entry("Production Companies")

        should_update_similarity = (
                old_title.lower() != new_title.lower()
                or old_genres != new_genres
                or old_keywords != new_keywords
                or old_companies != new_companies
        )

        if should_update_similarity:
            Movie.update_movie_similarity(movie_id)

    @staticmethod
    def delete_movie(movie_id):
        db.execute("DELETE FROM movie_genre WHERE movie_id = ?", (movie_id,))
        db.execute("DELETE FROM movie_keyword WHERE movie_id = ?", (movie_id,))
        db.execute("DELETE FROM movie_production_company WHERE movie_id = ?", (movie_id,))
        db.execute("DELETE FROM movie_production_country WHERE movie_id = ?", (movie_id,))
        db.execute("DELETE FROM movie_spoken_language WHERE movie_id = ?", (movie_id,))
        db.execute("DELETE FROM role WHERE movie_id = ?", (movie_id,))
        db.execute("DELETE FROM favourite_movie WHERE movie_id = ?", (movie_id,))
        db.execute("DELETE FROM movie_similarity WHERE movie_id_1 = ? OR movie_id_2 = ?", (movie_id, movie_id))
        db.execute("DELETE FROM movie WHERE movie_id = ?", (movie_id,))

    @staticmethod
    def add_person_to_movie(movie_id, person_name, role):
        db.execute(
            "INSERT OR IGNORE INTO person (name) VALUES (?)",
            (person_name,)
        )

        person_id = db.fetch_one(
            "SELECT person_id FROM person WHERE name = ?",
            (person_name,)
        )[0]

        db.execute("""
                   INSERT INTO role (movie_id, person_id, role)
                   VALUES (?, ?, ?)
                   """, (movie_id, person_id, role))

    @staticmethod
    def save_person(person_id, movie_id, name, role):
        db.execute("UPDATE person SET name = ? WHERE person_id = ?", (name, person_id))
        db.execute("UPDATE role SET role = ? WHERE person_id = ? AND movie_id = ?",
                   (role, person_id, movie_id))

    @staticmethod
    def delete_person_role(person_id, movie_id, role):
        db.execute("""
                   DELETE
                   FROM role
                   WHERE person_id = ?
                     AND movie_id = ?
                     AND role = ?
                   """, (person_id, movie_id, role))

        remaining = db.fetch_one("""
                                 SELECT 1
                                 FROM role
                                 WHERE person_id = ?
                                 LIMIT 1
                                 """, (person_id,))

        if remaining is None:
            db.execute("DELETE FROM person WHERE person_id = ?", (person_id,))

    @staticmethod
    def download_image(image, width, height):
        req = urllib.request.Request(image, headers={'User-Agent': 'Mozilla/5.0'})
        raw_data = urllib.request.urlopen(req).read()
        image = Image.open(io.BytesIO(raw_data)).convert("RGBA").resize((width, height))
        mask = Image.new("L", image.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle((0, 0, image.size[0], image.size[1]), 20, fill=255)
        rounded_image = Image.new("RGBA", image.size)
        rounded_image.paste(image, (0, 0), mask)
        return rounded_image

    @staticmethod
    def find_closet_movie_id(input_title):
        all_movies = db.fetch_all("SELECT movie_id, title FROM movie;")
        movie_dict = {title.lower(): movie_id for movie_id, title in all_movies}
        for key in movie_dict:
            if input_title in key.split():
                return movie_dict[key]

        closest_match = LevenstainSearch.find_closest_movie(input_title, movie_dict)
        if closest_match:
            return movie_dict[closest_match.lower()]
        return None

    @staticmethod
    def get_cosine_similarity(title, all_movies):
        input_movie_data = all_movies[title]

        input_features = {
            "title": title.split(),
            "genres": input_movie_data["genres"],
            "keywords": input_movie_data["keywords"],
            "production_companies": input_movie_data["production_companies"]
        }

        input_vector = CosineSimilarity.create_feature_vector(input_movie_data, input_features)

        similarity_scores = []

        for title, movie_data in all_movies.items():
            movie_vector = CosineSimilarity.create_feature_vector(movie_data, input_features)
            similarity = CosineSimilarity.cosine_similarity(input_vector, movie_vector)
            similarity_scores.append((title, similarity))

        return similarity_scores

    @staticmethod
    def validate_movie(entries, many_to_many_entries, person_roles):
        for field, entry in entries.items():
            value = entry.get().strip()
            if not value:
                return f"{field} is required."

        release_date = entries["Release Date"].get().strip()
        runtime = entries["Runtime"].get().strip()
        image = entries["Image"].get().strip()

        def is_valid_date(date_str):
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
                return False
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
                return True
            except ValueError:
                return False

        def is_valid_image_url(url):
            parsed = urlparse(url)
            return all([parsed.scheme, parsed.netloc]) and url.lower().endswith(('.jpg', '.jpeg', '.png', '.gif'))

        if not is_valid_date(release_date):
            return "Release Date must be valid date in YYYY-MM-DD format."

        if not runtime.isdigit() or int(runtime) <= 0:
            return "Runtime must be a positive number."

        if not is_valid_image_url(image):
            return "Image must be a valid image URL (jpg, png, etc)."

        for label, entry in many_to_many_entries.items():
            value = entry.get().strip()
            if not value:
                return f"{label} is required."
            parts = [p.strip() for p in value.split(',')]
            if any(not part for part in parts):
                return f"{label} contains an empty value."

        if not person_roles:
            return "At least one person (e.g. director or actor) must be added."

        return None


class LevenstainSearch:
    @staticmethod
    def find_closest_movie(input_title, movie_dict):
        threshold = 3
        input_title_lower = input_title.lower().strip()
        best_match = None
        best_distance = float("inf")
        all_titles = [title for title in movie_dict.keys()]

        for movie in all_titles:
            movie_lower = movie.lower().strip()
            distance = LevenstainSearch.levenshtein_distance(input_title_lower, movie_lower)

            if distance < best_distance and distance <= threshold:
                best_match = movie
                best_distance = distance

        return best_match

    @staticmethod
    def levenshtein_distance(str1, str2):
        len_str1, len_str2 = len(str1), len(str2)
        dp = [[0] * (len_str2 + 1) for _ in range(len_str1 + 1)]

        for i in range(len_str1 + 1):
            for j in range(len_str2 + 1):
                if i == 0:
                    dp[i][j] = j
                elif j == 0:
                    dp[i][j] = i
                else:
                    cost = 0 if str1[i - 1] == str2[j - 1] else 1
                    dp[i][j] = min(
                        dp[i - 1][j] + 1,
                        dp[i][j - 1] + 1,
                        dp[i - 1][j - 1] + cost
                    )

        return dp[len_str1][len_str2]


class CosineSimilarity:

    @staticmethod
    def create_feature_vector(movie_data, input_features):
        vector = [1 if feature in movie_data["genres"] else 0
                  for feature in input_features["genres"]]
        vector += [1 if feature in movie_data["keywords"] else 0
                   for feature in input_features["keywords"]]
        vector += [1 if feature in movie_data["production_companies"] else 0
                   for feature in input_features["production_companies"]]
        vector += [2 if feature in movie_data["title"].split(" ") else 0
                   for feature in input_features["title"]]

        return vector

    @staticmethod
    def cosine_similarity(vector1, vector2):
        dot_product = 0
        divisor_vector1 = 0
        divisor_vector2 = 0

        if len(vector1) > len(vector2):
            vector2 += [0] * (len(vector1) - len(vector2))
        elif len(vector2) > len(vector1):
            vector1 += [0] * (len(vector2) - len(vector1))

        for i in range(len(vector1)):
            dot_product += vector1[i] * vector2[i]
            divisor_vector1 += vector1[i] ** 2
            divisor_vector2 += vector2[i] ** 2

        divisor = (divisor_vector1 ** 0.5) * (divisor_vector2 ** 0.5)

        if divisor == 0:
            return 0

        return dot_product / divisor
