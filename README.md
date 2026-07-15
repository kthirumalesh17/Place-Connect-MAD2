# Placement Portal Application - V2

A comprehensive web application for managing campus placement activities, built with Flask (backend) and Bootstrap (frontend). The system facilitates interactions between the Institute, Companies, and Students.

## Tech Stack

### Backend
- **Flask 3.1.0** - Python web framework
- **SQLite** - Database
- **Redis** - Caching and Celery broker
- **Celery** - Task queue for background jobs
- **Flask-Login** - User authentication and session management
- **Flask-WTF** - Form handling and CSRF protection

### Frontend
- **Bootstrap 5.3** - CSS framework
- **Jinja2** - Template engine
- **Axios** - HTTP client
- **Chart.js** - Data visualization

### Key Features
- Role-based access control (Admin, Company, Student)
- Placement drive management
- Student application tracking
- Company approval workflow
- Redis caching for performance
- Celery async tasks for:
  - Daily reminders to students
  - Monthly placement reports
  - CSV export of applications

## Project Structure

```
placement-portal/
├── app.py                      # Flask application entry point
├── config.py                   # Configuration management
├── models.py                   # Database models
├── cache.py                    # Redis caching utilities
├── celery_tasks.py            # Async background tasks
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
├── run_dev.sh                 # Development startup script
│
├── blueprints/
│   ├── auth.py                # Authentication routes
│   ├── admin.py               # Admin dashboard & management
│   ├── company.py             # Company routes
│   ├── student.py             # Student routes
│   └── api.py                 # API endpoints
│
├── templates/
│   ├── base.html              # Base template
│   ├── auth/
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── register_student.html
│   │   └── register_company.html
│   ├── admin/
│   │   └── dashboard.html
│   ├── company/
│   │   └── dashboard.html
│   ├── student/
│   │   └── dashboard.html
│   └── errors/
│       ├── 404.html
│       └── 403.html
│
├── static/
│   ├── css/                   # Stylesheets
│   ├── js/                    # JavaScript files
│   └── uploads/               # User uploads (resumes)
│
└── frontend/
    └── package.json           # Frontend dependencies
```

## Database Schema

### Users Table
- id, email, password_hash, role, is_active, created_at

### Students Table
- id, user_id, name, roll_number, department, cgpa, phone, resume_path, year_of_passing

### Companies Table
- id, user_id, name, description, website, hr_name, hr_email, hr_phone, approval_status

### Placement Drives Table
- id, company_id, job_title, job_description, package_lpa, eligibility_criteria, application_deadline, status, created_at

### Applications Table
- id, student_id, drive_id, application_date, status, round_details

## Installation & Setup

### Prerequisites
- Python 3.8+
- Redis server (for caching and Celery)
- pip/virtual environment

### Quick Start

1. **Clone and Setup**
```bash
cd placement-portal
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Configure Environment**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start Redis** (in a separate terminal)
```bash
redis-server
```

4. **Run Development Services**
```bash
# Option 1: Use the provided script
./run_dev.sh

# Option 2: Manual startup
python app.py                                    # Flask app
celery -A celery_tasks worker --loglevel=info  # Celery worker
```

The application will be available at `http://localhost:5000`

### Default Admin Credentials
- Email: `22f3002981@ds.study.iitm.ac.in`
- Password: `Korra@123`

## Role Functionalities

### Admin (Institute Placement Cell)
- Dashboard with placement statistics
- Approve/reject company registrations
- Approve/reject placement drives
- Manage all students and companies
- View all applications
- Search and filter features
- Blacklist/deactivate users
- Generate placement reports

### Company
- Register company profile
- Create placement drives (after admin approval)
- View student applications
- Shortlist candidates
- Update selection status
- Schedule interviews
- Track recruitment pipeline

### Student
- Register and maintain profile
- Upload resume
- View approved placement drives
- Apply for drives
- Check application status
- View placement history
- Export application history as CSV

## Background Jobs (Celery Tasks)

### 1. Daily Reminders
- Sends reminders to students about upcoming application deadlines
- Configurable time via Celery Beat
- Supports email, SMS, and Google Chat webhooks

### 2. Monthly Activity Report
- Generates HTML report of placement activities
- Includes: drives conducted, applications, selections
- Sent to admin email on 1st of every month

### 3. CSV Export
- User-triggered task
- Exports student's application history
- Includes: Student ID, Company, Position, Status, Dates

## API Endpoints

### Authentication
- `POST /auth/login` - User login
- `GET /auth/register` - Registration page
- `POST /auth/register/student` - Student registration
- `POST /auth/register/company` - Company registration
- `GET /auth/logout` - User logout

### Admin Routes
- `GET /admin/dashboard` - Admin dashboard
- `GET /admin/companies` - Manage companies
- `GET /admin/students` - Manage students
- `GET /admin/drives` - Manage placement drives
- `GET /admin/applications` - View all applications

### Company Routes
- `GET /company/dashboard` - Company dashboard
- `GET /company/drives` - Company's placement drives
- `GET /company/applications` - Applications for company's drives
- `POST /company/drives` - Create new drive

### Student Routes
- `GET /student/dashboard` - Student dashboard
- `GET /student/drives` - Available drives
- `POST /student/apply/<drive_id>` - Apply for drive
- `GET /student/applications` - Student's applications
- `GET /student/history` - Placement history

### API Routes
- `GET /api/drives` - Get drives (with filtering)
- `GET /api/applications` - Get applications
- `POST /api/applications/<app_id>/export` - Export as CSV

## Caching Strategy

The application uses Redis for caching with the following key patterns:

- `placement_drives:*` - Placement drive cache
- `students:*` - Student data cache
- `companies:*` - Company data cache
- `applications:*` - Application data cache
- `dashboard_stats:*` - Dashboard statistics cache

Cache expiry is set to 3600 seconds (1 hour) by default.

## Performance Optimization

1. **Database Indexing** - Indexes on frequently queried columns
2. **Redis Caching** - Cached queries for frequently accessed data
3. **Lazy Loading** - Templates load related data only when needed
4. **Pagination** - Large datasets are paginated
5. **Async Tasks** - Heavy operations run in background via Celery

## Security Features

1. **Password Hashing** - Using Werkzeug security
2. **CSRF Protection** - Flask-WTF integration
3. **Session Management** - Flask-Login
4. **Role-Based Access Control** - Per-route authorization
5. **SQL Injection Prevention** - Parameterized queries

## Development

### Running Tests
```bash
pytest tests/
```

### Code Formatting
```bash
black .
flake8 .
```

### Database Reset
```bash
# Delete the database file
rm placement_portal.db

# Recreate by running the app
python app.py
```

## Troubleshooting

### Redis Connection Issues
```bash
# Check if Redis is running
redis-cli ping

# Start Redis
redis-server
```

### Database Locked Error
```bash
# Remove the database and restart
rm placement_portal.db
python app.py
```

### Celery Tasks Not Running
- Verify Redis is running: `redis-cli ping`
- Check Celery logs for errors
- Ensure `CELERY_BROKER_URL` is correctly configured

## Deployment

For production deployment:

1. Use a production WSGI server (Gunicorn, uWSGI)
2. Set `SECRET_KEY` to a secure random value
3. Configure proper Redis backend (Redis Cloud, AWS ElastiCache)
4. Use environment-specific configuration
5. Set up SSL/TLS certificates
6. Configure email server for notifications
7. Setup Celery Beat for scheduled tasks
8. Use a production database (PostgreSQL recommended)

## Contributing

1. Follow PEP 8 style guidelines
2. Write meaningful commit messages
3. Test changes thoroughly
4. Update documentation

## License

This project is provided for educational purposes.

## Support

For issues and questions, contact the development team.
