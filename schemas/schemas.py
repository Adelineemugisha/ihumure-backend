from pydantic import BaseModel, EmailStr
from datetime import date, datetime
from typing import Optional, List

class UserRegister(BaseModel):
    username: str
    email: EmailStr
    date_of_birth: date
    password: str
    preferred_language: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TherapyVerificationRequest(BaseModel):
    email: str
    national_id: str
    legal_name: str
    age: int

class OTPCheckRequest(BaseModel):
    email: str
    otp_code: str

class TestimonyCreateRequest(BaseModel):
    author: Optional[str] = "Anonymous User"
    is_anonymous: bool = True
    post_type: str  
    content: str
    media_label: Optional[str] = ""
