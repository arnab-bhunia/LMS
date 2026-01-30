# LMS (Learning Management System)

A Flask-based Learning Management System with MongoDB integration and email functionality.

## Project Overview

This LMS system includes features for student management, COE (Centre of Excellence) coordination, intern dashboards, and more.

## Prerequisites

- Python 3.x
- MongoDB
- pip (Python package manager)

## Installation

1. **Clone the repository**
   ```bash
   git clone <your-repository-url>
   cd LMS
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   # source venv/bin/activate  # On macOS/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install flask pymongo flask-mail pandas openpyxl
   ```

## Configuration

### Environment Variables

Create a `.env` file in the root directory with the following variables:

```
MONGODB_URI=mongodb://localhost:27017/
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
SECRET_KEY=your-secret-key-here
```

### Setup Instructions

1. **MongoDB Connection String**
   - Install MongoDB locally or use MongoDB Atlas (cloud)
   - Update `MONGODB_URI` in `.env` with your connection string
   - Default: `mongodb://localhost:27017/`

2. **Email Configuration (Gmail)**
   - Enable 2-factor authentication on your Gmail account
   - Generate an [App Password](https://myaccount.google.com/apppasswords)
   - Use the generated app password as `MAIL_PASSWORD` in `.env`
   - Update `MAIL_USERNAME` with your Gmail address

3. **Secret Key**
   - Generate a secure secret key:
     ```bash
     python -c "import secrets; print(secrets.token_hex(32))"
     ```
   - Add it to the `SECRET_KEY` variable in `.env`

## Running the Application

```bash
python app.py
```

The application will start on `http://localhost:5000`

## Project Structure

```
LMS/
├── app.py              # Main Flask application
├── models.py           # Database models
├── static/             # Static files (CSS, JS, images)
├── templates/          # HTML templates
└── README.md           # This file
```

## Features

- User authentication and role-based access
- Student dashboard
- COE (Centre of Excellence) management
- Intern dashboard
- Faculty dashboard
- Document download functionality
- Email notifications

## Security Notes

- **Never commit `.env` file** - Add it to `.gitignore`
- Always use environment variables for sensitive data
- Never hardcode credentials in source code
- Change `SECRET_KEY` in production

## Database

The application uses MongoDB with the following database structure:
- Database: `MIS`
- Collections: `users`, and others as defined in `models.py`

## Support

For issues or questions, please contact the development team.

## License

© 2024. All rights reserved.
