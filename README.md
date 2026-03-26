# Student Resource Management System

A Flask web app to manage study resources, assignments, and timetables.

## Setup (5 minutes)

### 1. Make sure Python is installed
```
python --version
```
Should say Python 3.8 or above.

### 2. Install dependencies
```
pip install flask flask-sqlalchemy werkzeug
```

### 3. Run the app
```
python app.py
```

### 4. Open in browser
Go to: http://127.0.0.1:5000

That's it! The database (srms.db) is created automatically on first run.

## Features
- Upload and browse study resources (PDFs, notes, etc.)
- Track assignments with due dates and status
- View and manage your weekly timetable

## Project Structure
```
student-resource-app/
├── app.py               # Main Flask app + database models + routes
├── requirements.txt     # Dependencies
├── static/
│   └── uploads/         # Uploaded files stored here
└── templates/
    ├── base.html         # Shared layout and styles
    ├── dashboard.html    # Home page
    ├── resources.html    # Resources list
    ├── add_resource.html # Upload resource form
    ├── assignments.html  # Assignments list
    ├── add_assignment.html
    ├── timetable.html    # Weekly timetable grid
    └── add_slot.html     # Add timetable slot form
```
