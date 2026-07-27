# EduProgress LMS 📚

**Smart Batch Scheduling & Training Progress Management**

EduProgress LMS is a role-based Learning Management System built with Python (Django), designed to help training organizations manage courses, batches, trainers, and students with automated scheduling and real-time progress tracking. It supports seamless collaboration across executives, trainers, and students — each with their own dedicated dashboard.

## 📌 Features

### 👔 Executive (Admin)
- Create and manage courses with day-wise curriculum plans
- Create batches with automatic teaching-schedule generation
- Auto-skips weekends and configured holidays when building schedules
- Create trainers and students — auto-provisions their login accounts
- Assign trainers and students to batches
- Executive Dashboard with total courses, trainers, students, and batches
- Batch progress monitoring — completion %, status, expected completion date
- Trainer performance tracking — completed, partial, and cancelled sessions
- Real-time notifications for batches falling behind schedule

### 👨‍🏫 Trainer
- Secure login and personalized dashboard
- View assigned batches, batch history, and student lists
- Daily teaching plan with editable session status
- Mark sessions as Completed / Partially Completed / Cancelled with reason
- Visual progress bar comparing expected vs actual batch progress

### 🎓 Student
- Secure, read-only dashboard access
- View assigned batch, course, and trainer details
- Track completed and pending modules
- Progress indicators — On Time / Delayed / Ahead of Schedule
- Visual completion progress bar

### 📅 Smart Scheduling
- Automatic teaching-date generation from a batch's start date
- Weekends automatically excluded
- Custom holiday calendar (e.g. Onam, Diwali) automatically excluded
- Batch completion date auto-adjusts when sessions are cancelled or partially completed

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Django |
| Frontend | HTML, Bootstrap 5 |
| Database | SQLite3 |
| Auth | Django Authentication |

## 🚀 Getting Started

### Prerequisites
- Python 3.x
- pip

### Installation

\`\`\`bash
# Clone the repository
git clone https://github.com/irinmabi/eduprogress-lms.git
cd eduprogress-lms

# Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Start the development server
python manage.py runserver
\`\`\`

Visit `http://127.0.0.1:8000/login/` in your browser.

## 🔑 Demo Login Credentials

| Role | Username | Password |
|---|---|---|
| Admin | Executive | exec1234 |
| Trainer | Rahul | changeme123 |
| Student | arunima | changeme123 |

## 📊 Progress Tracking

EduProgress LMS calculates real-time batch progress by comparing expected vs actual completion, automatically flagging batches as On Schedule, Ahead, or Behind — helping executives and trainers catch delays early and plan accordingly.

## 🔐 Security

Role-based access control ensures Executives, Trainers, and Students only see and interact with data relevant to their role, keeping the platform secure across all workflows.

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

## 📄 License

This project was developed as part of a Python Django Developer evaluation task.
© 2026 irinmabi. All rights reserved.
