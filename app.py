from flask import Flask, request, jsonify, render_template, session, redirect, send_from_directory
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime, timedelta
import bcrypt
import smtplib
from email.mime.text import MIMEText
import random
import os

app = Flask(__name__)
app.secret_key = "super-secret-key-change-in-production-2026"

# ====================== CONFIG - REPLACE THESE ======================
MONGO_URI = "mongodb+srv://contactdb:EjWhmlsamSIF1t0m@cluster0.39fbg5g.mongodb.net/?appName=Cluster0"
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_USER = "geetavpsgayatri@gmail.com"
EMAIL_PASS = "tzmb muod zwwt ykip"

# ====================== DATABASE ======================
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client["contactbook"]
users_collection = db["users"]
contacts_collection = db["contacts"]
otps_collection = db["otps"]
otps_collection.create_index("expires_at", expireAfterSeconds=0)

# ====================== HELPERS ======================
def send_otp_email(email, otp):
    msg = MIMEText(f"Your Contact Book OTP is: {otp}\n\nValid for 10 minutes only.")
    msg['Subject'] = '🔐 Contact Book OTP'
    msg['From'] = EMAIL_USER
    msg['To'] = email
    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_USER, EMAIL_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"SMTP Error: {e}")
        return False

def generate_otp():
    return str(random.randint(100000, 999999))

def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect('/login')
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# ====================== STATIC ======================
@app.route('/static/<path:path>')
def send_static(path):
    return send_from_directory('static', path)

# ====================== PAGES ======================
@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/register')
def register_page():
    if 'user_id' in session:
        return redirect('/')
    return render_template('register.html')

@app.route('/login')
def login_page():
    if 'user_id' in session:
        return redirect('/')
    return render_template('login.html')

@app.route('/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return redirect('/login')

# ====================== AUTH API ======================
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    name = data.get('name', '').strip()
    password = data.get('password', '')

    if not email or not name or not password:
        return jsonify({"error": "All fields required"}), 400
    if users_collection.find_one({"email": email}):
        return jsonify({"error": "Email already registered"}), 409

    otp = generate_otp()
    otps_collection.insert_one({
        "email": email,
        "otp": otp,
        "expires_at": datetime.utcnow() + timedelta(minutes=10),
        "type": "register",
        "name": name,
        "password": password
    })

    if send_otp_email(email, otp):
        return jsonify({"message": "OTP sent", "email": email}), 200
    return jsonify({"error": "Failed to send OTP"}), 500


@app.route('/api/verify-register', methods=['POST'])
def verify_register():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    otp = data.get('otp', '')

    record = otps_collection.find_one({"email": email, "otp": otp, "type": "register"})
    if not record or record['expires_at'] < datetime.utcnow():
        return jsonify({"error": "Invalid or expired OTP"}), 400

    hashed = bcrypt.hashpw(record['password'].encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    users_collection.insert_one({
        "name": record['name'],
        "email": email,
        "password": hashed,
        "created_at": datetime.utcnow()
    })
    otps_collection.delete_one({"email": email})
    return jsonify({"message": "Registration successful", "redirect": "/login"}), 201


@app.route('/api/login', methods=['POST'])
def login_request_otp():
    data = request.get_json()
    email = data.get('email', '').strip().lower()

    if not users_collection.find_one({"email": email}):
        return jsonify({"error": "Email not registered"}), 404

    otp = generate_otp()
    otps_collection.insert_one({
        "email": email,
        "otp": otp,
        "expires_at": datetime.utcnow() + timedelta(minutes=10),
        "type": "login"
    })

    if send_otp_email(email, otp):
        return jsonify({"message": "OTP sent", "email": email}), 200
    return jsonify({"error": "Failed to send OTP"}), 500


@app.route('/api/verify-login', methods=['POST'])
def verify_login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    otp = data.get('otp', '')

    record = otps_collection.find_one({"email": email, "otp": otp, "type": "login"})
    if not record or record['expires_at'] < datetime.utcnow():
        return jsonify({"error": "Invalid or expired OTP"}), 400

    user = users_collection.find_one({"email": email})
    session['user_id'] = str(user['_id'])
    session.permanent = True
    otps_collection.delete_one({"email": email})
    return jsonify({"message": "Login successful", "redirect": "/"}), 200


# ====================== CONTACTS CRUD ======================
@app.route('/api/contacts', methods=['GET'])
@login_required
def get_all_contacts():
    user_id = ObjectId(session['user_id'])
    contacts = list(contacts_collection.find({"user_id": user_id}).sort("name", 1))
    for c in contacts:
        c['_id'] = str(c['_id'])
    return jsonify(contacts)


@app.route('/api/contacts', methods=['POST'])
@login_required
def create_contact():
    data = request.get_json()
    user_id = ObjectId(session['user_id'])

    contact = {
        "user_id": user_id,
        "name": data.get("name", "").strip(),
        "phone": data.get("phone", "").strip(),
        "email": data.get("email", "").strip(),
        "company": data.get("company", "").strip(),
        "jobTitle": data.get("jobTitle", "").strip(),
        "birthday": data.get("birthday"),
        "address": data.get("address", "").strip(),
        "notes": data.get("notes", "").strip(),
        "tags": data.get("tags", []),
        "avatar": data.get("avatar"),
        "is_favorite": False,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    if not contact["name"] or not contact["phone"]:
        return jsonify({"error": "Name and phone are required"}), 400

    result = contacts_collection.insert_one(contact)
    return jsonify({"_id": str(result.inserted_id), "message": "Contact saved successfully"}), 201


@app.route('/api/contacts/<string:contact_id>', methods=['PUT'])
@login_required
def update_contact(contact_id):
    user_id = ObjectId(session['user_id'])
    data = request.get_json()
    update = {k: v for k, v in data.items() if k not in ['_id', 'user_id', 'created_at']}
    update['updated_at'] = datetime.utcnow()

    result = contacts_collection.update_one(
        {"_id": ObjectId(contact_id), "user_id": user_id},
        {"$set": update}
    )
    if result.matched_count == 0:
        return jsonify({"error": "Contact not found"}), 404
    return jsonify({"message": "Contact updated successfully"})


@app.route('/api/contacts/<string:contact_id>', methods=['DELETE'])
@login_required
def delete_contact(contact_id):
    user_id = ObjectId(session['user_id'])
    result = contacts_collection.delete_one({"_id": ObjectId(contact_id), "user_id": user_id})
    if result.deleted_count == 0:
        return jsonify({"error": "Contact not found"}), 404
    return jsonify({"message": "Contact deleted"})


if __name__ == '__main__':
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    print("\n🚀 Contact Book Running - Contacts are now saved and displayed!")
    print("→ Register: http://127.0.0.1:5000/register")
    print("→ Login   : http://127.0.0.1:5000/login")
    print("→ Dashboard: http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)