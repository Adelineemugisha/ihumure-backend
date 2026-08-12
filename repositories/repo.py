import psycopg2
from typing import Optional, List

class IhumureRepository:
    @staticmethod
    def get_user_by_email(cursor, email: str) -> Optional[dict]:
        cursor.execute("SELECT * FROM users WHERE email = %s;", (email,))
        return cursor.fetchone()

    @staticmethod
    def create_user(cursor, username: str, email: str, dob_encrypted_str: str, password_hash: str, language: str) -> dict:
        cursor.execute(
            """
            INSERT INTO users (username, email, date_of_birth, password_hash, preferred_language)
            VALUES (%s, %s, %s, %s, %s) RETURNING id, username, email;
            """,
            (username, email, dob_encrypted_str, password_hash, language)
        )
        return cursor.fetchone()


    @staticmethod
    def save_therapy_otp(cursor, user_id: int, national_id: str, legal_name: str, age: int, otp: str):
        cursor.execute(
            """
            INSERT INTO therapy_access (user_id, national_id_or_passport, legal_name, age_at_verification, latest_otp_code)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET latest_otp_code = EXCLUDED.latest_otp_code;
            """,
            (user_id, national_id, legal_name, age, otp)
        )

    @staticmethod
    def get_therapy_record_by_email(cursor, email: str) -> Optional[dict]:
        cursor.execute(
            """
            SELECT ta.* FROM therapy_access ta 
            JOIN users u ON ta.user_id = u.id WHERE u.email = %s;
            """, 
            (email,)
        )
        return cursor.fetchone()

    @staticmethod
    def verify_therapy_status(cursor, record_id: int):
        cursor.execute("UPDATE therapy_access SET is_verified = TRUE WHERE id = %s;", (record_id,))

    @staticmethod
    def fetch_all_groups(cursor) -> List[dict]:
        cursor.execute("SELECT * FROM support_groups ORDER BY id ASC;")
        return cursor.fetchall()

    @staticmethod
    def update_group_occupancy(cursor, group_name: str, increment: int) -> Optional[dict]:
        cursor.execute(
            """
            UPDATE support_groups 
            SET current_members = current_members + %s,
                is_full = CASE WHEN (current_members + %s) >= 8 THEN TRUE ELSE FALSE END
            WHERE group_name = %s RETURNING *;
            """,
            (increment, increment, group_name)
        )
        return cursor.fetchone()

    @staticmethod
    def create_testimony(cursor, display_author: str, is_anon: bool, post_type: str, content: str, media_label: str) -> dict:
        cursor.execute(
            """
            INSERT INTO testimonies (author_display_name, is_anonymous, post_type, content, media_label)
            VALUES (%s, %s, %s, %s, %s) RETURNING *;
            """,
            (display_author, is_anon, post_type, content, media_label)
        )
        return cursor.fetchone()

    @staticmethod
    def fetch_all_testimonies(cursor) -> List[dict]:
        cursor.execute("SELECT * FROM testimonies ORDER BY created_at DESC;")
        return cursor.fetchall()

    @staticmethod
    def update_testimony_likes(cursor, testimony_id: int, increment: int) -> Optional[dict]:
        cursor.execute(
            """
            UPDATE testimonies 
            SET likes_count = GREATEST(0, likes_count + %s) 
            WHERE id = %s RETURNING *;
            """,
            (increment, testimony_id)
        )
        return cursor.fetchone()

    @staticmethod
    def delete_testimony_by_id(cursor, testimony_id: int) -> bool:
        cursor.execute("DELETE FROM testimonies WHERE id = %s RETURNING id;", (testimony_id,))
        return cursor.fetchone() is not None
