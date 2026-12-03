# Hotel Management System

A beginner-friendly Hotel Management System made with HTML, CSS, JavaScript, Python Flask and SQLite.

## 1. Requirements
- Python 3.10 or newer
- VS Code (recommended)
- A web browser

## 2. Open and run
1. Extract `Hotel_Management_System_Full_Code.zip`.
2. Open the extracted folder in VS Code.
3. Open Terminal in VS Code: Terminal -> New Terminal.
4. Create a virtual environment (recommended):
   - Windows: `python -m venv venv`
   - Activate: `venv\Scripts\activate`
5. Install Flask: `pip install -r requirements.txt`
6. Run: `python app.py`
7. Open this address in your browser: `http://127.0.0.1:5000`

If `python` does not work on Windows, try `py app.py` and `py -m pip install -r requirements.txt`.

## 3. Demo login
- Username: `admin`
- Password: `admin123`

Change the demo password and `app.secret_key` before any real deployment.

## 4. Main modules
- Admin login/logout
- Dashboard
- Customer records
- Room records and room status
- Room booking with date-overlap checking
- Check-in, check-out and cancellation
- Payment recording and balance calculation
- Booking and revenue reports

## 5. Database
SQLite creates `hotel.db` automatically the first time `app.py` is run. Sample rooms are inserted automatically.

## 6. Important notes
This is an academic demonstration project, not a production-ready hotel system. Before real use, add CSRF protection, stronger role-based access, password reset, audit logs, backups, HTTPS, secure configuration, and proper validation. The development server and debug mode must not be used in production.
