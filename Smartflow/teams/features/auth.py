# Placeholder for authentication code
import hashlib

def generate_password_hash(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hash):
    return generate_password_hash(password) == hash