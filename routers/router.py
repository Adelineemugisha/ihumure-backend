from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel # Ensure this line is exactly here
from database import get_db
from schemas.schemas import UserRegister, UserLogin, TherapyVerificationRequest, OTPCheckRequest, TestimonyCreateRequest
from repositories.repo import IhumureRepository
from services.service import IhumureService
import psycopg2

router = APIRouter(prefix="/api")

@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(user: UserRegister, conn=Depends(get_db)):
    # 1. Check age using the clear text date payload first
    IhumureService.verify_registration_age(user.date_of_birth)
    
    # 2. Scramble the text credentials cleanly using our encryption helpers
    encrypted_dob = IhumureService.encrypt_dob(user.date_of_birth)
    hashed_pwd = IhumureService.hash_password(user.password)
    
    cursor = conn.cursor()
    try:
        # 3. Write encrypted data to database columns
        new_user = IhumureRepository.create_user(
            cursor, 
            user.username, 
            user.email, 
            encrypted_dob, # Passes scrambled string
            hashed_pwd, 
            user.preferred_language
        )
        conn.commit()
        return {"message": "Account created successfully", "user": new_user}
    except psycopg2.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Username or Email address already registered.")
    finally:
        cursor.close()


@router.post("/login")
def login(user: UserLogin, conn=Depends(get_db)):
    cursor = conn.cursor()
    db_user = IhumureRepository.get_user_by_email(cursor, user.email)
    cursor.close()

    if not db_user or not IhumureService.check_password(user.password, db_user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid email address or password.")
    
    return {"message": "Login successful", "username": db_user['username'], "language": db_user['preferred_language']}

@router.post("/therapy/verify")
def verify_therapy(req: TherapyVerificationRequest, conn=Depends(get_db)):
    cursor = conn.cursor()
    user = IhumureRepository.get_user_by_email(cursor, req.email)
    
    if not user:
        cursor.close()
        raise HTTPException(status_code=404, detail="User account profile not found.")

    otp = IhumureService.generate_otp()
    IhumureRepository.save_therapy_otp(cursor, user['id'], req.national_id, req.legal_name, req.age, otp)
    conn.commit()
    cursor.close()
    
    print(f"--- SECURITY ALERT: OTP Code [{otp}] sent to email: {req.email} ---")
    return {"message": "Identity verified. OTP sent."}

@router.post("/therapy/check-otp")
def check_otp(req: OTPCheckRequest, conn=Depends(get_db)):
    cursor = conn.cursor()
    record = IhumureRepository.get_therapy_record_by_email(cursor, req.email)

    if not record or record['latest_otp_code'] != req.otp_code:
        cursor.close()
        raise HTTPException(status_code=400, detail="Invalid or expired OTP.")

    IhumureRepository.verify_therapy_status(cursor, record['id'])
    conn.commit()
    cursor.close()
    return {"status": "access_granted", "message": "Secure access authorization approved."}

# --- SUPPORT GROUPS READ & UPDATE ---
@router.get("/groups")
def get_groups(conn=Depends(get_db)):
    cursor = conn.cursor()
    groups = IhumureRepository.fetch_all_groups(cursor)
    cursor.close()
    return groups

@router.put("/groups/{group_name}/join")
def join_group(group_name: str, conn=Depends(get_db)):
    cursor = conn.cursor()
    cursor.execute("SELECT current_members FROM support_groups WHERE group_name = %s;", (group_name,))
    group = cursor.fetchone()
    if not group:
        cursor.close()
        raise HTTPException(status_code=404, detail="Support group room not found.")
    if group['current_members'] >= 8:
        cursor.close()
        raise HTTPException(status_code=400, detail="This support group is already full (Max 8 members).")

    updated_group = IhumureRepository.update_group_occupancy(cursor, group_name, 1)
    conn.commit()
    cursor.close()
    return {"message": f"Successfully joined group {group_name}", "group": updated_group}

@router.put("/groups/{group_name}/leave")
def leave_group(group_name: str, conn=Depends(get_db)):
    cursor = conn.cursor()
    updated_group = IhumureRepository.update_group_occupancy(cursor, group_name, -1)
    conn.commit()
    cursor.close()
    return {"message": f"Successfully left group {group_name}", "group": updated_group}


@router.post("/testimonies", status_code=status.HTTP_201_CREATED)
def create_testimony(req: TestimonyCreateRequest, conn=Depends(get_db)):
    cursor = conn.cursor()
    display_author = "Anonymous User" if req.is_anonymous else req.author
    new_post = IhumureRepository.create_testimony(cursor, display_author, req.is_anonymous, req.post_type, req.content, req.media_label)
    conn.commit()
    cursor.close()
    return new_post

@router.get("/testimonies")
def get_testimonies(conn=Depends(get_db)):
    cursor = conn.cursor()
    feed = IhumureRepository.fetch_all_testimonies(cursor)
    cursor.close()
    return feed

@router.put("/testimonies/{testimony_id}/like")
def like_testimony(testimony_id: int, conn=Depends(get_db)):
    cursor = conn.cursor()
    updated_post = IhumureRepository.update_testimony_likes(cursor, testimony_id, 1)
    if not updated_post:
        cursor.close()
        raise HTTPException(status_code=404, detail="Testimony not found.")
    conn.commit()
    cursor.close()
    return updated_post

@router.put("/testimonies/{testimony_id}/unlike")
def unlike_testimony(testimony_id: int, conn=Depends(get_db)):
    cursor = conn.cursor()
    updated_post = IhumureRepository.update_testimony_likes(cursor, testimony_id, -1)
    if not updated_post:
        cursor.close()
        raise HTTPException(status_code=404, detail="Testimony not found.")
    conn.commit()
    cursor.close()
    return updated_post

@router.delete("/testimonies/{testimony_id}")
def delete_testimony(testimony_id: int, conn=Depends(get_db)):
    cursor = conn.cursor()
    success = IhumureRepository.delete_testimony_by_id(cursor, testimony_id)
    if not success:
        cursor.close()
        raise HTTPException(status_code=404, detail="Testimony not found or already deleted.")
    conn.commit()
    cursor.close()
    return {"message": f"Testimony ID {testimony_id} successfully deleted from the database."}
# --- PASSWORD RESET FLOW ---

@router.post("/forgot-password")
def forgot_password(req: UserLogin, conn=Depends(get_db)): # Reusing UserLogin model for email string
    cursor = conn.cursor()
    user = IhumureRepository.get_user_by_email(cursor, req.email)
    
    if not user:
        cursor.close()
        # For security consensus, you can return 200 to prevent user enumeration or 404 to be specific
        raise HTTPException(status_code=404, detail="Email address not found in our records.")

    # Generate a temporary password reset code
    reset_otp = IhumureService.generate_otp()
    
    # We store the temporary OTP code inside the user's password_hash slot temporarily 
    # prefixes with a marker so we know it's a reset code, or you can add a column. Bypassing with simple update:
    cursor.execute("UPDATE users SET password_hash = %s WHERE email = %s;", (f"RESET:{reset_otp}", req.email))
    conn.commit()
    cursor.close()
    
    print(f"--- SECURITY VERIFICATION: Password Reset OTP [{reset_otp}] sent to email: {req.email} ---")
    return {"message": "A temporary 6-digit password reset code has been sent to your email inbox."}

class ResetPasswordSubmit(BaseModel):
    email: str
    otp_code: str
    new_password: str

@router.post("/reset-password")
def reset_password(req: ResetPasswordSubmit, conn=Depends(get_db)):
    cursor = conn.cursor()
    user = IhumureRepository.get_user_by_email(cursor, req.email)
    
    if not user or user['password_hash'] != f"RESET:{req.otp_code}":
        cursor.close()
        raise HTTPException(status_code=400, detail="Invalid or expired reset authentication token.")

    # Password is valid -> hash the new password entry securely
    hashed_pwd = IhumureService.hash_password(req.new_password)
    cursor.execute("UPDATE users SET password_hash = %s WHERE email = %s;", (hashed_pwd, req.email))
    conn.commit()
    cursor.close()
    return {"message": "Your password has been successfully updated. Please login with your new credentials."}
