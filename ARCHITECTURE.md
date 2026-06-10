# Dual Authentication System - Architecture Overview

## 📋 Project Overview

This is a **Dual Authentication (2FA) System** built with Flask that implements two-factor authentication using:
1. **Password-based authentication** (something you know)
2. **TOTP-based authentication** (something you have - Google Authenticator app)

---

## 🏗️ Simple Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT (Browser)                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ Register │  │  Login   │  │   OTP    │  │  Dashboard   │  │
│  │   Page   │  │   Page   │  │   Page   │  │    Page      │  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └──────┬───────┘  │
│       │             │              │                │           │
└───────┼─────────────┼──────────────┼────────────────┼───────────┘
        │             │              │                │
        │ HTTP        │ HTTP         │ HTTP           │ HTTP
        │ Requests    │ Requests     │ Requests       │ Requests
        │             │              │                │
┌───────▼─────────────▼──────────────▼────────────────▼───────────┐
│                    FLASK WEB SERVER (app.py)                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    ROUTES / ENDPOINTS                     │  │
│  │  /register  │  /login  │  /otp  │  /dashboard  │  /logout │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    BUSINESS LOGIC                        │  │
│  │  • Password Hashing (Werkzeug)                           │  │
│  │  • TOTP Secret Generation (pyotp)                        │  │
│  │  • QR Code Generation (qrcode)                            │  │
│  │  • OTP Verification (pyotp)                              │  │
│  │  • Session Management                                    │  │
│  └──────────────────────────────────────────────────────────┘  │
└───────┬──────────────────────────────────────────────────────────┘
        │
        │ SQL Queries
        │
┌───────▼──────────────────────────────────────────────────────────┐
│                    SQLITE DATABASE (users.db)                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    users TABLE                            │  │
│  │  ┌────┬──────────┬──────────────┬──────────────┐        │  │
│  │  │ id │ username │ password_hash│ totp_secret  │        │  │
│  │  └────┴──────────┴──────────────┴──────────────┘        │  │
│  └──────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│              EXTERNAL: Google Authenticator App                 │
│  (User's Mobile Device - Generates 6-digit OTP codes)          │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Authentication Flow

### **Registration Flow:**
```
1. User → /register (GET) → Shows registration form
2. User submits form → /register (POST)
3. Server:
   - Generates TOTP secret (random_base32)
   - Hashes password (Werkzeug)
   - Stores: username, password_hash, totp_secret in DB
   - Generates QR code from TOTP secret
4. Server → /register_success → Shows QR code
5. User scans QR code with Google Authenticator app
```

### **Login Flow (Dual Authentication):**
```
┌─────────────────────────────────────────────────────────────┐
│                    STEP 1: Password Auth                     │
│  1. User → /login → Enters username & password              │
│  2. Server verifies password hash                            │
│  3. If valid: Sets session['username'] & session['authenticated']=False │
│  4. Redirects to /otp                                        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                    STEP 2: OTP Auth                          │
│  1. User → /otp → Enters 6-digit code from Google Auth app  │
│  2. Server:                                                  │
│     - Retrieves user's totp_secret from DB                  │
│     - Generates expected OTP using pyotp.TOTP()              │
│     - Compares user's OTP with expected OTP                 │
│  3. If valid: Sets session['authenticated']=True            │
│  4. Redirects to /dashboard                                  │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                    STEP 3: Access Dashboard                  │
│  1. User → /dashboard                                        │
│  2. Server checks: session['authenticated'] == True          │
│  3. If authenticated: Shows secure dashboard                │
│  4. If not: Redirects to /login                               │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
mobilecomputing/
│
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── users.db                  # SQLite database (auto-created)
│
├── static/
│   └── style.css            # CSS styling for all pages
│
└── templates/
    ├── register.html         # Registration form
    ├── register_success.html # Shows QR code after registration
    ├── login.html            # Login form (Step 1)
    ├── otp.html              # OTP verification form (Step 2)
    └── dashboard.html        # Secure dashboard (protected)
```

---

## 🔧 Key Components

### **1. Database Layer (SQLite)**
- **Table**: `users`
- **Fields**:
  - `id`: Primary key
  - `username`: Unique username
  - `password_hash`: Hashed password (Werkzeug)
  - `totp_secret`: Base32 secret for TOTP generation

### **2. Authentication Components**

#### **Password Authentication:**
- Uses `werkzeug.security.generate_password_hash()` to hash passwords
- Uses `werkzeug.security.check_password_hash()` to verify passwords
- Passwords are never stored in plain text

#### **TOTP Authentication:**
- Uses `pyotp` library for TOTP generation and verification
- Generates a random base32 secret during registration
- Creates QR code in `otpauth://` format for Google Authenticator
- Verifies 6-digit codes with 1-time-window tolerance

### **3. Session Management**
- Flask sessions store:
  - `session['username']`: After password verification
  - `session['authenticated']`: `False` after password, `True` after OTP
- Session-based access control for dashboard

### **4. QR Code Generation**
- Uses `qrcode` library to generate QR codes
- Embeds TOTP secret in Google Authenticator format
- Converts to base64 for HTML embedding

---

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Web Framework** | Flask 3.0.0 | HTTP server and routing |
| **Database** | SQLite3 | User data storage |
| **Password Security** | Werkzeug 3.0.1 | Password hashing |
| **2FA** | pyotp 2.9.0 | TOTP generation/verification |
| **QR Codes** | qrcode 8.2 | QR code generation |
| **Image Processing** | Pillow 11.3.0 | Image handling for QR codes |
| **Frontend** | HTML + CSS | User interface |

---

## 🔐 Security Features

1. **Password Hashing**: Passwords are hashed using Werkzeug (not stored in plain text)
2. **TOTP Time-based**: OTP codes expire every 30 seconds
3. **Session Protection**: Dashboard requires both authentications
4. **SQL Injection Prevention**: Uses parameterized queries (`?` placeholders)
5. **Unique Usernames**: Database constraint prevents duplicate usernames

---

## 🚀 How It Works

1. **Registration**:
   - User creates account with username/password
   - System generates unique TOTP secret
   - QR code is displayed for Google Authenticator setup
   - User scans QR code to link their device

2. **Login (2-Step Process)**:
   - **Step 1**: User enters username/password → Server verifies
   - **Step 2**: User enters 6-digit OTP from Google Authenticator → Server verifies
   - **Step 3**: If both pass, user gains access to dashboard

3. **TOTP Verification**:
   - Server and Google Authenticator app both use the same secret
   - Both generate OTP based on current time (30-second windows)
   - Server compares user's input with expected OTP
   - Allows 1-time-window tolerance for clock drift

---

## 📊 Data Flow Example

**Registration:**
```
User Input → Flask Route → Generate TOTP Secret → Hash Password 
→ Store in DB → Generate QR Code → Display to User
```

**Login:**
```
User Input (password) → Verify Hash → Store in Session 
→ User Input (OTP) → Retrieve TOTP Secret → Generate Expected OTP 
→ Compare → Set authenticated=True → Access Dashboard
```

---

## 🎯 Key Functions

- `init_db()`: Creates users table if it doesn't exist
- `get_db_connection()`: Returns database connection
- `generate_qr_code()`: Creates QR code from TOTP secret
- `register()`: Handles user registration
- `login()`: Handles password authentication (Step 1)
- `otp_verify()`: Handles OTP authentication (Step 2)
- `dashboard()`: Protected route requiring full authentication
- `logout()`: Clears session

---

This architecture provides a secure, two-factor authentication system that protects user accounts with both password and time-based one-time password verification.

