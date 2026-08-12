from datetime import date, datetime
import bcrypt
import random
from fastapi import HTTPException
from cryptography.fernet import Fernet

# ⚠️ REPLACE THIS placeholder string with the exact key generated from Step 2
SECRET_CRYPTO_KEY = b"PASTE_YOUR_NEWLY_GENERATED_32_BYTE_KEY_HERE="
cipher_suite = Fernet(SECRET_CRYPTO_KEY)


class IhumureService:
    @staticmethod
    def calculate_age(born: date) -> int:
        today = date.today()
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))

    @classmethod
    def verify_registration_age(cls, dob: date):
        if cls.calculate_age(dob) < 19:
            raise HTTPException(status_code=400, detail="Registration failed. You must be 19 years old or older.")

    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    @staticmethod
    def check_password(plain_password: str, hashed_password: str) -> bool:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

    @staticmethod
    def generate_otp() -> str:
        return str(random.randint(100000, 999999))

    # 🔐 TWO-WAY AES ENCRYPTION MECHANISMS FOR DOB
    @staticmethod
    def encrypt_dob(dob_date: date) -> str:
        # Convert date to text format YYYY-MM-DD, then encrypt it
        dob_str = dob_date.strftime("%Y-%m-%d")
        encrypted_bytes = cipher_suite.encrypt(dob_str.encode('utf-8'))
        return encrypted_bytes.decode('utf-8')

    @staticmethod
    def decrypt_dob(encrypted_dob_str: str) -> date:
        # Decrypt text back, then parse it back into a valid Python Date object
        decrypted_bytes = cipher_suite.decrypt(encrypted_dob_str.encode('utf-8'))
        return datetime.strptime(decrypted_bytes.decode('utf-8'), "%Y-%m-%d").date()
