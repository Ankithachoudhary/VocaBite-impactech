"""auth.py — User registration and login."""
import hashlib, uuid
from modules.database import fetchone, execute

def _hash(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(name, email, password, phone=''):
    existing = fetchone('SELECT user_id FROM users WHERE email=?', (email,))
    if existing:
        return {'error': 'Email already registered'}
    user_id = str(uuid.uuid4())
    execute('INSERT INTO users (user_id,name,email,password,phone) VALUES (?,?,?,?,?)',
            (user_id, name, email, _hash(password), phone))
    return {'user_id': user_id, 'user': {'user_id': user_id, 'name': name, 'email': email, 'phone': phone}}

def login_user(email, password):
    user = fetchone('SELECT * FROM users WHERE email=? AND password=?', (email, _hash(password)))
    if not user:
        return {'error': 'Invalid email or password'}
    return {'user_id': user['user_id'], 'user': {k: user[k] for k in ('user_id','name','email','phone')}}

def get_user_by_id(user_id):
    user = fetchone('SELECT user_id,name,email,phone FROM users WHERE user_id=?', (user_id,))
    return user
