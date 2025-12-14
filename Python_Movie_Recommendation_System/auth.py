import bcrypt
import re
from database import Database

db = Database("movies.db")

class User:
    def __init__(self, email, password):
        self.email = email
        self.password = password
        self.user_id = None
        self.role = None
        self.username = None
        self.profile_image = None

    def hash_password(self):
        hashed_bytes = bcrypt.hashpw(self.password.encode('utf-8'), bcrypt.gensalt())
        return hashed_bytes.decode('utf-8')

    def verify_password(self, hashed_password):
        return bcrypt.checkpw(self.password.encode('utf-8'), hashed_password.encode('utf-8'))

    def is_valid_email(self):
        return re.match(r"^[\w.-]+@[\w.-]+\.\w+$", self.email) is not None

    def is_valid_password(self):
        return (
                len(self.password) >= 8
                and any(char.isdigit() for char in self.password)
                and any(char.islower() for char in self.password)
                and any(char.isupper() for char in self.password)
                and any(char in ".-_/\!@#$%^&*()" for char in self.password)
        )

    @staticmethod
    def check_property(property, new_property):
        return db.fetch_one(f"SELECT COUNT(*) FROM user WHERE {property} = ?", (new_property,))

    @staticmethod
    def update_property(property, user_id, new_username):
        db.execute(f"UPDATE user SET {property} = ? WHERE user_id = ?", (new_username, user_id))

    @staticmethod
    def update_profile_image(user_id, new_profile_image):
        db.execute("UPDATE user SET profile_image = ? WHERE user_id = ?", (new_profile_image, user_id))

    def save_user(self, username):
        db.execute("INSERT INTO user (username, email, password) VALUES (?, ?, ?)",
                   (username, self.email, self.password))

    def get_data(self, columns):
        return db.fetch_one(f"SELECT {columns} FROM user WHERE email = ?", (self.email,))

