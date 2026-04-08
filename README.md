<<<<<<< HEAD
#  VoteSecure - Online Voting System

A secure, full-featured digital voting platform built with Flask and SQLite.

##  Features

-  **User Registration & Authentication** - Bcrypt password hashing, Flask-Login sessions
-  **Vote Casting** - One-vote-per-user integrity enforced at database level
-  **Live Results** - Real-time vote counts with percentage bars
-  **Admin Panel** - Manage candidates, monitor participation, open/close voting, reset votes
-  **Security** - Unique constraint on votes, password hashing, login-required routes

##  Quick Start

### 1. Clone / Download

```bash
git clone https://github.com/Ankita70-max/online-voting-system.git
cd online-voting-system
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the App

```bash
python app.py
```

Open your browser: **http://127.0.0.1:5000**

##  Default Credentials

| Role  | Username | Password  |
|-------|----------|-----------|
| Admin | `admin`  | `admin123` |



##  Project Structure

```
online-voting-system/
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── instance/
│   └── voting.db           # SQLite database (auto-created)
├── static/
│   ├── css/style.css       # Stylesheet
│   └── js/main.js          # Client-side JS
└── templates/
    ├── base.html           # Base layout
    ├── login.html          # Login page
    ├── register.html       # Registration page
    ├── dashboard.html      # Voter dashboard
    ├── results.html        # Results page
    └── admin_dashboard.html # Admin control panel
```

## Database Models

| Model             | Description                                |
|-------------------|--------------------------------------------|
| `User`            | Voter accounts with hashed passwords       |
| `Candidate`       | Election candidates with party info        |
| `Vote`            | Votes with unique user constraint          |
| `ElectionSettings`| Election name and voting open/close state  |

##  Security Features

- Passwords hashed with **bcrypt**
- **Unique constraint** on `Vote.user_id` - enforced at DB level
- Admin-only routes protected by custom decorator
- Session-based auth via Flask-Login
- Vote confirmation dialog before submission

## Built By

Ankita | B.E. Computer Science & Engineering  
Project Duration: Jul - Aug 2025
=======
# online-voting-system
>>>>>>> dc14925cc882347806d32de5c9d06deb75a3e21d
