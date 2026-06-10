# Mobile Computing Based Dual Authentication System

A simple demo application implementing dual authentication using password + TOTP (Time-based One-Time Password).

## Features

1. **User Registration** - Register with username and password, receive QR code for Google Authenticator
2. **Login (First Authentication)** - Username and password verification
3. **OTP Verification (Second Authentication)** - 6-digit TOTP code verification from Google Authenticator
4. **Secure Dashboard** - Access granted after successful dual authentication

## Tech Stack

- **Backend**: Python Flask
- **Frontend**: HTML + CSS (mobile-friendly)
- **Database**: SQLite
- **Security**: Password hashing (Werkzeug) + TOTP (pyotp) + QR Code generation

## Database Schema

The application uses SQLite with the following table:

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    totp_secret TEXT NOT NULL
)
```

## Installation & Setup

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Steps to Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application:**
   ```bash
   python app.py
   ```

3. **Access the application:**
   - Open your browser and navigate to: `http://localhost:5000`
   - The application will automatically create the SQLite database (`users.db`) on first run

## Usage

1. **Register a new user:**
   - Go to `/register`
   - Enter username and password
   - After registration, you'll see a QR code
   - **Scan the QR code with Google Authenticator app** on your phone
   - The account will be automatically added to your authenticator

2. **Login:**
   - Go to `/login`
   - Enter your username and password
   - After successful login, you'll be redirected to OTP verification

3. **OTP Verification:**
   - Open Google Authenticator on your phone
   - Enter the 6-digit code shown in the app
   - If valid, you'll be redirected to the dashboard

4. **Dashboard:**
   - Shows "Secure Transaction Access Granted" message
   - Only accessible after completing both authentications

## Project Structure

```
mobilecomputing/
├── app.py                 # Flask backend application
├── requirements.txt       # Python dependencies
├── users.db              # SQLite database (created automatically)
├── templates/
│   ├── register.html     # Registration page
│   ├── login.html        # Login page
│   ├── otp.html          # OTP verification page
│   └── dashboard.html    # Secure dashboard
└── static/
    └── style.css         # Mobile-friendly CSS styles
```

## Security Notes

- Passwords are hashed using Werkzeug's password hashing
- TOTP secrets are stored in the database (in production, consider encryption)
- Session-based authentication for maintaining login state
- OTP verification uses a valid window of 1 (allows slight time drift)
- QR codes are generated in Google Authenticator's standard `otpauth://` format

## Important

- **Change the secret key** in `app.py` for production use
- QR codes are displayed during registration for easy Google Authenticator setup
- Manual entry option is available if QR code scanning fails
- This is a demo application for academic purposes

