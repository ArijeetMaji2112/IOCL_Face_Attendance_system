import firebase_admin
from firebase_admin import credentials, auth
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Firebase Admin
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)

def create_admin_user():
    email = "admin@iocl.com"
    password = "admin123"
    
    try:
        # Check if user exists
        try:
            user = auth.get_user_by_email(email)
            print(f"User {email} already exists. UID: {user.uid}")
            # Optionally update password
            auth.update_user(user.uid, password=password)
            print(f"Password updated to: {password}")
            return
        except auth.UserNotFoundError:
            pass

        # Create user
        user = auth.create_user(
            email=email,
            email_verified=True,
            password=password,
            display_name="Super Admin",
            disabled=False
        )
        print(f"Successfully created user: {user.email}")
        print(f"UID: {user.uid}")
        print(f"Password: {password}")
        
    except Exception as e:
        print(f"Error creating user: {e}")

if __name__ == "__main__":
    create_admin_user()
