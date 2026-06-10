from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import pyotp
from werkzeug.security import generate_password_hash, check_password_hash
import qrcode
import io
import base64

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'  # Change this in production

DATABASE = 'users.db'

def init_db():
    """Initialize the database with users table"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            totp_secret TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    """Redirect to login page"""
    return redirect(url_for('login'))

def generate_qr_code(totp_secret, username, issuer_name='Dual Auth System'):
    """Generate QR code for Google Authenticator"""
    # Create otpauth URL in Google Authenticator format
    totp_uri = pyotp.totp.TOTP(totp_secret).provisioning_uri(
        name=username,
        issuer_name=issuer_name
    )
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(totp_uri)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64 for embedding in HTML
    img_buffer = io.BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
    
    return img_base64

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Username and password are required', 'error')
            return render_template('register.html')
        
        # Generate TOTP secret
        totp_secret = pyotp.random_base32()
        
        # Hash password
        password_hash = generate_password_hash(password)
        
        # Store in database
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO users (username, password_hash, totp_secret) VALUES (?, ?, ?)',
                (username, password_hash, totp_secret)
            )
            conn.commit()
            
            # Generate QR code for Google Authenticator
            qr_code_base64 = generate_qr_code(totp_secret, username)
            
            return render_template('register_success.html', 
                                 username=username, 
                                 qr_code=qr_code_base64,
                                 totp_secret=totp_secret)
        except sqlite3.IntegrityError:
            flash('Username already exists', 'error')
            return render_template('register.html')
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """First authentication: username and password"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Username and password are required', 'error')
            return render_template('login.html')
        
        # Verify username and password
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            # Store username in session for OTP verification
            session['username'] = username
            session['authenticated'] = False  # Not fully authenticated yet
            return redirect(url_for('otp_verify'))
        else:
            flash('Invalid username or password', 'error')
            return render_template('login.html')
    
    return render_template('login.html')

@app.route('/otp', methods=['GET', 'POST'])
def otp_verify():
    """Second authentication: OTP verification"""
    # Check if user passed first authentication
    if 'username' not in session:
        flash('Please login first', 'error')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        otp = request.form.get('otp')
        
        if not otp or len(otp) != 6:
            flash('Please enter a valid 6-digit OTP', 'error')
            return render_template('otp.html')
        
        # Get user's TOTP secret
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT totp_secret FROM users WHERE username = ?', (session['username'],))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            totp_secret = user['totp_secret']
            totp = pyotp.TOTP(totp_secret)
            
            # Verify OTP
            if totp.verify(otp, valid_window=1):
                session['authenticated'] = True
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid OTP. Please try again.', 'error')
                return render_template('otp.html')
        else:
            flash('User not found', 'error')
            return redirect(url_for('login'))
    
    return render_template('otp.html')

@app.route('/dashboard')
def dashboard():
    """Secure dashboard - only accessible after dual authentication"""
    if 'username' not in session or not session.get('authenticated'):
        flash('Please complete authentication first', 'error')
        return redirect(url_for('login'))
    
    return render_template('dashboard.html', username=session['username'])

@app.route('/logout')
def logout():
    """Logout and clear session"""
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)

