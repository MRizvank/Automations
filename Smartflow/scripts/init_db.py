import os
from pymongo import MongoClient
from dotenv import load_dotenv
from pathlib import Path

# Load env from config/.env
env_path = Path(__file__).resolve().parent.parent / "config" / ".env"
load_dotenv(dotenv_path=env_path)

MONGO_URI = os.getenv("MONGO_URI")

def init_db():
    if not MONGO_URI:
        print("❌ MONGO_URI not found in .env")
        return

    try:
        client = MongoClient(MONGO_URI)
        db = client.get_database("smartflow")
        
        # Check if users collection exists and has an admin
        if db.users.count_documents({"username": "admin"}) == 0:
            print("👤 Creating default admin user in MongoDB...")
            db.users.insert_one({
                "username": "admin",
                "password": "password123", # Default
                "role": "admin",
                "created_at": "2026-02-28"
            })
            print("✅ Admin user created. (User: admin, Pwd: password123)")
        else:
            print("✅ Admin user already exists in MongoDB.")
            
    except Exception as e:
        print(f"❌ Error initializing DB: {e}")

if __name__ == "__main__":
    init_db()
