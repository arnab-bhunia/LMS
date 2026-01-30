from flask import Flask, render_template, request, redirect, url_for, session, jsonify,request,Response,send_file,flash
from pymongo import MongoClient
from models import Database
import datetime
import time
from datetime import datetime,timedelta
from flask_mail import Mail, Message  
from bson.objectid import ObjectId
import traceback
import pytz
import pandas as pd
import io
import os, base64
import json
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment
from email.mime.image import MIMEImage
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

db = Database()

client = MongoClient("mongodb://localhost:27017/")
legacy_db = client["MIS"]
users_collection = legacy_db["users"]

roles = ["Student", "MFT", "HOD", "Principal", "Coe Coordinator"]

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465  # Use 587 for TLS
app.config['MAIL_USE_SSL'] = True
app.config['MAIL_USE_TLS'] = False  # Set to True if using port 587
app.config['MAIL_USERNAME'] = ''
app.config['MAIL_PASSWORD'] = ''  # Or App Pass
app.config['MAIL_DEFAULT_SENDER'] = ('Centre of Excellence', 'no-reply@paruluniversity.ac.in')
mail = Mail(app)

# -------------------- Routes for Authentication and Dashboard --------------------
@app.route('/')
def login():
    return render_template('home.html')

@app.route('/login', methods=['POST'])
def login_post():
    user_id = int(request.form.get('user_id'))
    password = request.form.get('password')

    user = users_collection.find_one({"user_id": user_id, "password": password})

    if user:
        session['user_id'] = user_id
        session['role'] = user['role']
        session['name'] = user.get('full_name')
        session['email'] = user.get('email')
        session['department'] = user.get('department')
        session['phone'] = user.get('phone')
        session['college_name'] = user.get('college_name')
        session['status'] = user.get('status')
        session['gender']= user.get('gender')
        session['semester'] = user.get('semester', 'N/A')
        session['sub_department']=user.get('sub_department','N/A')

        if user['role'] == 'Student':
            return redirect(url_for('studentdashboard'))
        elif user['role'] in ['MFT', 'HOD', 'Principal', 'Coe Coordinator']:
            return redirect(url_for('facultydashboard'))
        else:
            return "Role not recognized", 403
    else:
        return "Invalid credentials", 401

@app.route('/studentdashboard')
def studentdashboard():
    if session.get('role') == 'Student':
        return render_template('studentdashboard.html')
    else:
        return redirect(url_for('login'))

@app.route('/facultydashboard')
def facultydashboard():
    name = session.get('name')
    if session.get('role') in ['MFT', 'HOD', 'Principal', 'Coe Coordinator']:
        return render_template('facultydashboard.html', name=name)
    else:
        return redirect(url_for('login'))


@app.route('/studentdashboard/coe/student/dashboard')
def coe_student():
    if session.get('role') == 'Student':
        try:
            student_id = session.get('user_id')
            role = session.get('role')
            all_courses = db.get_courses()
            
            enrolled_course_ids = db.get_enrolled_course_ids(student_id)
 
            my_exams = db.get_student_exams(enrolled_course_ids)
            my_trainings = db.get_student_trainings(enrolled_course_ids)

            stats = db.get_enrollment_stats()
            
            return render_template(
                'coe_student.html',
                all_courses=all_courses,
                enrolled_course_ids=enrolled_course_ids,
                my_exams=my_exams,
                my_trainings=my_trainings,
                stats=stats,
                role=role,
                student_name=session.get('name', 'Student')
            )
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    
@app.route('/coe_coordinator')
def coe_coordinator():
    role=session.get('role')
    if session.get('role') in ['Principal', 'Coe Coordinator']:
        return render_template('coe_coordinator.html',role=role)
    else:
        return render_template('unauthorized.html'), 403
    
@app.route('/api/user_session_role')
def get_session_user_role():
    if 'role' not in session:
        return {"error": "Unauthorized"}, 401
    return {"role": session.get("role")}
    
@app.route('/coe_analysis')
def coe_analysis():
    if session.get('role') in ['HOD', 'Principal', 'Coe Coordinator']:
        return render_template('coe_analysis.html')
    else:
        return render_template('unauthorized.html'), 403
    
@app.route('/existing-student')
def existing_student_page():
    user_role = session.get('role')
    if user_role not in ["Coe Coordinator", "Principal"]:
        return render_template("unauthorized.html"), 403

    courses = db.get_courses()  
    return render_template('existing_student.html', courses=courses)

@app.route('/coe/reenroll')
def coe_reenroll():
    role = session.get('role')
    if role not in ['Coe Coordinator', 'Principal']:
        return render_template('unauthorized.html'), 403
    try:
        students_list = db.get_unenrolled_students()
        courses_list = db.get_courses() 
        return render_template('coe_reenroll.html', students=students_list, courses=courses_list)
    except Exception as e:
        return str(e), 500
    
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/api/users')
def get_users():
    try:
        users = list(users_collection.find({}, {'_id': 0}))
        return jsonify(users)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
@app.context_processor
def inject_user():
    return dict(name=session.get('name'))



# -------------------- API Routes for Dynamic Data --------------------

# Courses API
@app.route('/api/courses', methods=['GET'])
def get_courses():
    try:
        role = session.get('role')
        department = session.get('department')
        sub_department = session.get('sub_department')
        semester = session.get('semester')  # get student's semester from session

        courses = db.get_courses(role=role, department=department, sub_department=sub_department, semester=semester)
        return jsonify(courses)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/courses', methods=['POST'])
def add_course():
    try:
        course_data = request.get_json()
        course_data['added_by_user_id'] = session.get('user_id')
        course_data['added_by_username'] = session.get('name')
        course_data['added_by_email'] = session.get('email')
        course_data['added_by_phone'] = session.get('phone')
        course_data['added_by_role'] = session.get('role')
        course_data['added_by_department'] = session.get('department')
        course_data['added_by_college_name'] = session.get('college_name')
        
        course_id = db.add_course(course_data)
        
        return jsonify({"status": "success", "message": "Course added successfully", "id": course_id}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    

@app.route('/api/courses/<int:course_id>', methods=['PUT'])
def update_course(course_id):
    try:
        course_data = request.get_json()
        send_email = course_data.get('sendEmail', False)
        
        course_data['updatedAt'] = datetime.now()
        course_data['updated_by_user_id'] = session.get('user_id')
        course_data['updated_by_username'] = session.get('name')
        course_data['updated_by_email'] = session.get('email')
        course_data['updated_by_phone'] = session.get('phone')
        course_data['updated_by_role'] = session.get('role')
        course_data['updated_by_department'] = session.get('department')
        course_data['updated_by_college_name'] = session.get('college_name')
        
        result = db.update_course(course_id, course_data)
        if result.modified_count == 0:
            return jsonify({"status": "error", 'message': 'Course not found'}), 404

        email_status = "Email sent successfully"
        
        if send_email:
            try:
                enrolled_students = db.get_enrolled_students(course_id)
                emails = [s['email'] for s in enrolled_students if 'email' in s]

                if not emails:
                    email_status = "No registered students to send email"
                else:
                    msg = Message(
    subject=f"Course Updated: {course_data.get('title')}",
    recipients=emails,
    html=f"""
        <p>Dear Student,</p>
        <p>The course <strong style="color:red;">{course_data.get('title')}</strong> has been updated on <strong>{datetime.now(pytz.timezone('Asia/Kolkata')).strftime('%d-%m-%Y, %I:%M %p')}</strong>.</p>
        <p>Please check the course details in your dashboard.</p>
        <br>
        <p style="text-align:left;">
            Regards,<br>
            Centre of Excellence, Parul University (<strong style="color:red;">NAAC A++</strong>)<br>
            Vadodara, Gujarat, 391760
        </p>
    """
)
                    mail.send(msg)

            except Exception as e:
                email_status = f"Failed to send email: {str(e)}"

        return jsonify({
            "status": "success",
            "message": f"Course updated successfully. {email_status if send_email else ''}".strip()
        })

    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500
    
    
    

@app.route('/api/courses/<int:course_id>', methods=['DELETE'])
def delete_course(course_id):
    try:
        data = request.get_json(silent=True) or {}  
        reason = data.get("reason", "").strip()
        
        if not reason:
            return jsonify({"status": "error", "message": "Reason is required"}), 400
        
        deleted_by_data = {
            "deleted_by_user_id": session.get("user_id"),
            "deleted_by_username": session.get("name"),
            "deleted_by_email": session.get("email"),
            "deleted_by_phone": session.get("phone"),
            "deleted_by_role": session.get("role"),
            "deleted_by_department": session.get("department"),
            "deleted_by_college_name": session.get("college_name")
        }
        result = db.delete_course(course_id,  reason, deleted_by_data)
        
        if result["course"] > 0:
            return jsonify({"status": "success", 'message': 'Course deleted successfully'})
        return jsonify({"status": "error",'message': 'Course not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
    
    
    

    
@app.route('/api/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    try:
        data = request.get_json(silent=True) or {}
        reason = data.get("reason", "").strip()

        if not reason:
            return jsonify({"status": "error", "message": "Reason is required"}), 400

        # collect user info from session
        deleted_by_data = {
            "modified_by_user_id": session.get("user_id"),
            "modified_by_username": session.get("name"),
            "modified_by_email": session.get("email"),
            "modified_by_phone": session.get("phone"),
            "modified_by_role": session.get("role"),
            "modified_by_department": session.get("department"),
            "modified_by_college_name": session.get("college_name")
        }

        result = db.soft_delete_student(student_id, reason, deleted_by_data)

        if result.matched_count > 0:
            return jsonify({"status": "success", "message": "Student unenrolled successfully"})
        return jsonify({"status": "error", "message": "Student not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500



@app.route('/api/trainings/<int:training_id>', methods=['DELETE'])
def delete_training(training_id):
    try:
        result = db.soft_delete_training(training_id)
        if result.matched_count > 0:
            return jsonify({"status": "success", 'message': 'Training deleted successfully'})
        return jsonify({"status": "error",'message': 'Training not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/exams/<int:exam_id>', methods=['DELETE'])
def delete_exam(exam_id):
    try:
        result = db.soft_delete_exam(exam_id)
        if result.matched_count > 0:
            return jsonify({"status": "success", 'message': 'Exam deleted successfully'})
        return jsonify({"status": "error",'message': 'Exam not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Students API
@app.route('/api/students', methods=['GET'])
def get_students():
    try:
        students = db.get_enrollments()
        return jsonify(students)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
        
    
    

@app.route('/api/students', methods=['POST'])
def add_student():
    try:
        student_data = request.get_json()        
        student_data["Added_by_user_id"] = session.get("user_id")
        student_data["Added_by_username"]= session.get("name")
        student_data["Added_by_email"]= session.get("email")
        student_data["Added_by_phone"]= session.get("phone")
        student_data["Added_by_role"]= session.get("role")
        student_data["Added_by_department"]= session.get("department")
        student_data["Added_by_college_name"]= session.get("college_name")        
        student_id = db.add_student(student_data)
        return jsonify({"status": "success", 'message': 'Student added successfully', 'id': student_id}), 201

    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
    
@app.route('/api/enrollments', methods=['POST'])
def add_enrollment():
    try:
        enrollment_data = request.get_json()
        enrollment_id = db.enroll_student(enrollment_data)
        return jsonify({"status": "success", 'message': 'Enrollment added', 'id': enrollment_id}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/students/course/<int:course_id>', methods=['GET'])
def get_students_by_course(course_id):
    try:
        students = db.get_students_by_course(course_id)
        return jsonify(students)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Trainings API
@app.route('/api/trainings', methods=['GET'])
def get_trainings():
    try:
        trainings = db.get_trainings()
        return jsonify(trainings)
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@app.route('/api/trainings', methods=['POST'])
def add_training():
    try:
        training_data = request.get_json()   
        training_data['added_by_user_id'] = session.get('user_id')
        training_data['added_by_username'] = session.get('name')
        training_data['added_by_email'] = session.get('email')
        training_data['added_by_phone'] = session.get('phone')
        training_data['added_by_role'] = session.get('role')
        training_data['added_by_department'] = session.get('department')
        training_data['added_by_college_name'] = session.get('college_name')
        
        training_id = db.add_training(training_data)
        return jsonify({"status": "success", 'message': 'Training scheduled successfully', 'id': training_id}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
    
@app.route('/api/trainings/<training_id>', methods=['PUT'])
def training_route(training_id):
    try:
        training_data = request.get_json()
        training_data['updatedAt'] = datetime.now()
        training_data['modified_by_user_id'] = session.get('user_id')
        training_data['modified_by_username'] = session.get('name')
        training_data['modified_by_email'] = session.get('email')
        training_data['modified_by_phone'] = session.get('phone')
        training_data['modified_by_role'] = session.get('role')
        training_data['modified_by_department'] = session.get('department')
        training_data['modified_by_college_name'] = session.get('college_name')
        
        success = db.update_training(training_id, training_data)
        if success:
            return jsonify({"status": "success", "message": "training updated successfully"}), 200
        else:
            return jsonify({"status": "error", "message": "training not found or not updated"}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500    
    
    
    
    
    
    
    

# Exams API
@app.route('/api/exams', methods=['GET'])
def api_get_exams():
    try:
        role = session.get("role")
        print(f"[DEBUG] User role from session: {role}")

        if role == "Student":
            student_id = session.get("user_id")
            print(f"[DEBUG] Student user_id from session: {student_id}")

            enrolled_course_ids = db.get_enrolled_course_ids(student_id)
            print(f"[DEBUG] Enrolled course IDs for student {student_id}: {enrolled_course_ids}")

            exams = db.get_exams(student_course_ids=enrolled_course_ids,student_id=student_id)
            print(f"[DEBUG] Exams fetched for student {student_id}: {len(exams)} exams found")

        else:
            exams = db.get_exams_coordinator()
            print(f"[DEBUG] Exams fetched for role {role}: {len(exams)} exams found")

        return jsonify(exams)

    except Exception as e:
        print(f"[ERROR] api_get_exams failed: {e}")
        return jsonify({'error': str(e)}), 500
    
    

@app.route('/api/exams', methods=['POST'])
def add_exam():
    try:
        exam_data = request.get_json()
        exam_data = request.get_json()
        exam_data['added_by_user_id'] = session.get('user_id')
        exam_data['added_by_username'] = session.get('name')
        exam_data['added_by_email'] = session.get('email')
        exam_data['added_by_phone'] = session.get('phone')
        exam_data['added_by_role'] = session.get('role')
        exam_data['added_by_department'] = session.get('department')
        exam_data['added_by_college_name'] = session.get('college_name')
        exam_id = db.add_exam(exam_data)
        return jsonify({"status": "success", 'message': 'Exam scheduled successfully', 'id': exam_id}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    


    
@app.route('/api/exams/<exam_id>', methods=['PUT'])
def update_exam_route(exam_id):
    try:
        exam_data = request.get_json()
        exam_data['updatedAt'] = datetime.now()
        exam_data['updated_by_user_id'] = session.get('user_id')
        exam_data['updated_by_username'] = session.get('name')
        exam_data['updated_by_email'] = session.get('email')
        exam_data['updated_by_phone'] = session.get('phone')
        exam_data['updated_by_role'] = session.get('role')
        exam_data['updated_by_department'] = session.get('department')
        exam_data['updated_by_college_name'] = session.get('college_name')
        success = db.update_exam(exam_id, exam_data)
        if success:
            return jsonify({"status": "success", "message": "Exam updated successfully"}), 200
        else:
            return jsonify({"status": "error", "message": "Exam not found or not updated"}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

 
    


# Dashboard API
@app.route('/api/dashboard/stats')
def get_dashboard_stats():
    try:
        stats = db.get_enrollment_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Enrollment API

@app.route('/api/enroll', methods=['POST'])
def enroll_course():
    try:
        data = request.get_json()
        print("Request JSON data:", data)

        if not data:
            return jsonify({'success': False, 'error': 'No data provided', 'details': 'Request body is empty'}), 200

        student_id = session.get('user_id')
        if not student_id:
            return jsonify({'success': False, 'error': 'Not authenticated', 'details': 'Please log in to enroll'}), 200

        course_id = data.get('course_id')
        if course_id is None:
            return jsonify({'success': False, 'error': 'Missing course_id', 'details': 'course_id is required in request body'}), 200

        try:
            course_id = int(course_id)
            student_id = int(student_id)
        except (ValueError, TypeError):
            return jsonify({'success': False, 'error': 'Invalid course_id', 'details': 'course_id must be an integer'}), 200

        # Validate course exists
        course = db.courses.find_one({'course_id': course_id}) \
              or db.courses.find_one({'id': course_id}) \
              or db.courses.find_one({'_id': course_id})

        print("Course found:", course)
        if not course:
            return jsonify({'success': False, 'error': 'Course not found', 'details': f'Course with ID {course_id} does not exist'}), 200

        # Check if enrollment exists AND is NOT deleted
        existing_active = db.enrollments.find_one({
            'enrollmentNo': student_id,
            'courseId': course_id,
            'isDeleted': {"$ne": True}   # active enrollment
        })

        if existing_active:
            return jsonify({
                'success': False,
                'error': 'You are already enrolled in this course',
                'details': 'You are already enrolled in this course'
            }), 200

# Check if enrollment exists but marked as deleted (soft deleted)
        existing_deleted = db.enrollments.find_one({
            'enrollmentNo': student_id,
            'courseId': course_id,
            'isDeleted': True
        })  
    
        if existing_deleted:
            return jsonify({
                'success': False,
                'error': 'Your enrollment was previously removed. Please contact the course coordinator or faculty for assistance.',
                'details': 'Your enrollment was previously removed. Please contact the course coordinator or faculty for assistance.'
            }), 200

# If none found — proceed with normal enrollment
        enrollment_data = {
            'id': int(time.time() * 1000),
            'name': session.get('name', 'N/A'),
            'enrollmentNo': session.get('user_id', 'N/A'),
            'email': session.get('email', 'N/A'),
            'courseId': course_id,
            'semester': session.get('semester', 'N/A'),
            'contact': session.get('phone', 'N/A'),
            'department':session.get('department'),
            'gender':session.get('gender'),
            'college_name':session.get('college_name')
        }
        enrollment_id = db.enroll_student(enrollment_data)

        return jsonify({
            'success': True,
            'message': 'Successfully enrolled in course',
            'data': {
                'enrollment_id': enrollment_id,
                'course_name': course.get('course_name') or course.get('title', 'Unknown Course'),
                'course_id': course_id
            }
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'error': 'Enrollment failed', 'details': str(e)}), 200


@app.route('/api/my-enrollments', methods=['GET'])
def get_my_enrollments():
    try:
        student_id = session.get('user_id')
        if not student_id:
            return jsonify({'error': 'Not logged in'}), 401

        pipeline = [
            {
                '$match': {
                    'enrollmentNo': student_id,
                    'isDeleted': {'$ne': True},
                    'status': {'$ne': "Completed"}
                }
            },
            {
                '$lookup': {
                    'from': 'courses',
                    'let': {'course_id': '$courseId'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {
                                    '$or': [
                                        {'$eq': ['$course_id', '$$course_id']},
                                        {'$eq': ['$id', '$$course_id']}
                                    ]
                                },
                                'isDeleted': {'$ne': True}  # Also exclude deleted courses
                            }
                        }
                    ],
                    'as': 'course_details'
                }
            },
            {'$unwind': '$course_details'},
            {
                '$project': {
                    '_id': 0,
                    'course_id': 1,
                    'title': '$course_details.title',             # use 'title' as in DB
                    'course_code': '$course_details.id',       # may be None if missing
                    'description': {'$ifNull': ['$course_details.description', 'Intermediate']
                    },
                    'level': {
                        '$ifNull': ['$course_details.level', 'Intermediate']
                    },
                    'category': {
                        '$ifNull': ['$course_details.category', 'General']
                    },
                    'price': {
                        '$ifNull': ['$course_details.price', 0]
                    },
                    
                    'duration':{
                        '$ifNull':['$course_details.duration','N/A']
                    },

                    'enrollment_date': 1
                }
            }
        ]

        enrollments = list(db.enrollments.aggregate(pipeline))

        return jsonify({
            'success': True,
            'enrollments': enrollments
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
# -------------------- Routes for analysis --------------------
@app.route('/api/coe/principal-dashboard', methods=['GET'])
def principal_dashboard():
    try:
        # Total courses (not deleted)
        total_courses = legacy_db.courses.count_documents({'isDeleted': {'$ne': True}})

        # Active students this month (students enrolled within last 30 days and not deleted)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        
        active_students = legacy_db.enrollments.distinct(
            'student_id',
            {'isDeleted': {'$ne': True}}
        )

        active_students_count = len(active_students)


        # Unenrolled students (enrollments marked deleted)
        unenrolled_students_count = legacy_db.enrollments.count_documents({'isDeleted': True})

        # Total trainings conducted (not deleted)
        total_trainings = legacy_db.trainings.count_documents({'isDeleted': {'$ne': True}})

        # Total exams conducted (not deleted)
        total_exams = legacy_db.exams.count_documents({'isDeleted': {'$ne': True}})

        # Enrollment count per course
        pipeline_enrollments_per_course = [
            {'$match': {'isDeleted': {'$ne': True}}},
            {'$group': {'_id': '$course_id', 'count': {'$sum': 1}}},
            {'$lookup': {
                'from': 'courses',
                'localField': '_id',
                'foreignField': 'id',
                'as': 'course'
            }},
            {'$unwind': '$course'},
            {'$match': {'course.isDeleted': {'$ne': True}}},
            {'$project': {'course': '$course.title', 'count': 1}},
            {'$sort': {'count': -1}}
        ]
        enrollments_per_course = list(legacy_db.enrollments.aggregate(pipeline_enrollments_per_course))

        # Top 5 most enrolled courses
        top5_courses = enrollments_per_course[:5]

        # Department-wise enrollment count
        pipeline_department_wise = [
            {'$match': {'isDeleted': {'$ne': True}}},
            {'$lookup': {
                'from': 'courses',
                'localField': 'course_id',
                'foreignField': 'id',
                'as': 'course'
            }},
            {'$unwind': '$course'},
            {'$match': {'course.isDeleted': {'$ne': True}}},
            {'$group': {
                '_id': '$course.category',
                'count': {'$sum': 1}
            }},
            {'$project': {'department': '$_id', 'count': 1, '_id': 0}},
            {'$sort': {'count': -1}}
        ]
        department_wise = list(legacy_db.enrollments.aggregate(pipeline_department_wise))

        return jsonify({
            'totalCourses': total_courses,
            'activeStudents': active_students_count,
            'unenrolledStudents': unenrolled_students_count,
            'totalTrainings': total_trainings,
            'totalExams': total_exams,
            'enrollmentsPerCourse': enrollments_per_course,
            'top5Courses': top5_courses,
            'departmentWise': department_wise
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500






# API route to reenroll student
@app.route('/api/reenroll', methods=['POST'])
def api_reenroll():
    data = request.get_json()
    enrollment_id = data.get('enrollment_id')
    modified_by_data = {
            "modified_by_user_id": session.get("user_id"),
            "modified_by_username": session.get("name"),
            "modified_by_email": session.get("email"),
            "modified_by_phone": session.get("phone"),
            "modified_by_role": session.get("role"),
            "modified_by_department": session.get("department"),
            "modified_by_college_name": session.get("college_name")
        }
    if not enrollment_id:
        return jsonify({'success': False, 'error': 'No enrollment ID provided'}), 400

    try:
        updated_count = db.reenroll_student(enrollment_id,modified_by_data) 
        if updated_count:
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': 'Enrollment not found or already active'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    
    
    
    
@app.route('/api/delete-details/<enrollment_id>')
def get_delete_details(enrollment_id):
    record = db.enrollments.find_one({"id":int(enrollment_id)}, {
        "deleteReason": 1,
        "modified_by_username": 1,
        "modified_by_role": 1,
        "deletedAt": 1
    })
    print(record)
    if record:
        return jsonify({
            "success": True,
            "reason": record.get("deleteReason"),
            "modified_by_name": record.get("modified_by_username"),
            "modified_by_role": record.get("modified_by_role"),
            "deleted_at": record.get("deletedAt")
        })
    return jsonify({"success": False, "error": "No details found"})




@app.route('/api/existing/courses', methods=['GET'])
def get_existing_courses():
    return get_courses()

@app.route('/api/existing/students/<string:uid>', methods=['GET'])
def get_existing_student(uid):
    student = db.get_student_by_uid(int(uid))
    if not student:
        return jsonify({"status": "error", "message": "Student not found"}), 404
    return jsonify(student)

@app.route('/api/existing/enrollments/check', methods=['GET'])
def check_existing_enrollment():
    course_id = int(request.args.get('courseId'))
    student_id = int(request.args.get('studentId'))
    enrolled = db.check_enrollment(course_id, student_id)
    return jsonify({"alreadyEnrolled": bool(enrolled)})

@app.route('/api/existing/enrollments/manual', methods=['POST'])
def manual_existing_enrollment():
    data = request.get_json()
    course_id = int(data.get("courseId"))
    student_id = int(data.get("studentId"))

    # Check if already enrolled
    if db.check_enrollment(course_id, student_id):
        return jsonify({"status": "error", "message": "Student already enrolled in this course"}), 400

    # Get student details from users collection
    student = db.get_student_by_uid(student_id)
    if not student:
        return jsonify({"status": "error", "message": "Student not found"}), 400

    # Prepare enrollment data with actual student info
    enrollment_data = {
        'id': int(time.time() * 1000),
        "courseId": course_id,
        "name": student.get("full_name"),
        "email": student.get("email"),
        "enrollmentNo": student.get("user_id"),
        "semester": student.get("semester"),
        "department": student.get("department"),
        "contact": student.get("phone"),
        "college_name": student.get("college_name"),
        "gender": student.get("gender"),
        "Added_by_user_id": session.get("user_id"),
        "Added_by_username": session.get("name"),
        "Added_by_email": session.get("email"),
        "Added_by_phone": session.get("phone"),
        "Added_by_role": session.get("role"),
        "Added_by_department": session.get("department"),
        "Added_by_college_name": session.get("college_name")         
    }

    db.add_enrollment(enrollment_data)

    # Return student info so front-end can show name/email
    return jsonify({"status": "success", "message": "Student enrolled successfully", "student": student}), 200


@app.route('/students/download-page', methods=['GET', 'POST'])
def students_download_page():
    user_role = session.get('role')
    if user_role not in ["Coe Coordinator", "Principal"]:
        return render_template("unauthorized.html"), 403

    # Courses for dropdown
    include_deleted_courses = request.args.get("include_deleted_courses") == "on"
    courses_query = {} if include_deleted_courses else {"isDeleted": {"$ne": True}, "isCompleted": {"$ne": True}}
    courses_list = list(db.courses.find(courses_query, {"_id": 0, "title": 1}))
    courses = [c['title'] for c in courses_list]

    # Button action
    action = request.args.get("action")

    # Filters from request
    selected_courses = request.args.getlist("course")
    if len(selected_courses) == 1 and ',' in selected_courses[0]:
        selected_courses = [c.strip() for c in selected_courses[0].split(',')]

    selected_semesters = request.args.get("semester_selected", "")
    selected_semesters = [int(s.strip()) for s in selected_semesters.split(',')] if selected_semesters else []

    selected_departments = request.args.get("department_selected", "")
    selected_departments = [d.strip() for d in selected_departments.split(',')] if selected_departments else []

    include_deleted_students = request.args.get("include_deleted") == "on"

    # Validation: all three fields required if applying filter
    error = None
    if action == "apply":
        if not (selected_courses and selected_semesters and selected_departments):
            error = "All filters (Course, Semester, Department) are required."

    students = []
    if not error:
    # Prepare filters only if action is apply
        query_courses = selected_courses if action == "apply" else None
        query_semesters = selected_semesters if action == "apply" else None
        query_departments = selected_departments if action == "apply" else None

    # Fetch students using new Database method
    students = db.get_students_filtered(
        courses=query_courses,
        semesters=query_semesters,
        departments=query_departments,
        include_deleted=include_deleted_students
        )
    
    students = sorted(students, key=lambda s: str(s.get("enrollmentNo", "")))

    # DEBUG
    print("DEBUG: Number of students found:", len(students))
    if students:
        print("DEBUG: First student record:", students[0])
        
    # Python side
    display_fields = [
    ("Name", "name"),
    ("Enrollment No", "enrollmentNo"),
    ("Email", "email"),
    ("Course Id", "courseId"),
    ("Semester", "semester"),
    ("Department", "department"),
    ("status","isDeleted")
]
    
    export_fields = [
    ("Name", "name"),
    ("Enrollment No", "enrollmentNo"),
    ("Email", "email"),
    ("Course ID", "courseId"),
    ("Semester", "semester"),
    ("Department", "department"),
    ("college_name", "college_name"),
    ("contact", "contact"),
    ("gender", "gender")
    # ... add more if needed
]
    
    if request.method == "POST" and request.form.get("download_action") == "export":
        export_data = json.loads(request.form.get("download_data", "{}"))
        students = export_data.get("students", [])
        export_fields = export_data.get("exportFields", [])

        wb = Workbook()
        ws = wb.active
        ws.title = "Students"

        total_columns = len(export_fields) + 1  # +1 for Sl No

        # --- First row: merged title ---
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=total_columns)
        title_cell = ws.cell(row=1, column=1, value="Coe_students list")
        title_cell.fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
        title_cell.font = Font(bold=True)
        title_cell.alignment = Alignment(horizontal="center", vertical="center")

        # --- Second row: column headers ---
        ws.cell(row=2, column=1, value="Sl No")
        for col, (header, key) in enumerate(export_fields, start=2):
            ws.cell(row=2, column=col, value=header)

        # Write rows starting from row 3
        for row_index, s in enumerate(students, start=1):
            ws.cell(row=row_index + 2, column=1, value=row_index)  # Sl No
            for col, (header, key) in enumerate(export_fields, start=2):
                ws.cell(row=row_index + 2, column=col, value=s.get(key, ""))

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)

        return send_file(output, as_attachment=True, download_name="Coe_students.xlsx")

    return render_template(
        "students_download.html",
        courses=courses,
        departments=selected_departments,
        students=students,
        selected_courses=selected_courses,
        selected_semesters=selected_semesters,
        selected_departments=selected_departments,
        include_deleted=include_deleted_students,
        include_deleted_courses=include_deleted_courses,
        action=action,
        display_fields=display_fields,
        export_fields=export_fields,  # pass export fields for download
        error=error  # pass the error message to template
    )







 
@app.route('/coe/results')
def coe_results_page():
    user_role = session.get('role')
    if user_role not in ["Coe Coordinator", "Principal"]:
        return render_template("unauthorized.html"), 403

    courses = db.get_courses()

    course_id = request.args.get("course_id")
    exam_id = request.args.get("exam_id")

    exams = []
    students = []
    selected_exam_list = None

    if course_id:
        exams = db.get_exams_by_course(int(course_id))

    if exam_id:
        selected_exam_list = db.get_exam_by_id(int(exam_id))

        # Fetch existing results
        existing_results = db.get_exam_results(exam_id)  # returns {"results": [...], "isDeclared": ...}
    else:
        existing_results = {"results": []}
        
    selected_exam = selected_exam_list[0] if selected_exam_list else None 
    
    # Determine if "final result" checkbox should be shown
    show_final_checkbox = False
    if selected_exam:
        other_exams = list(db.exams.find({
        "courseId": int(selected_exam["courseId"]),
        "id": {"$ne": int(selected_exam["id"])},
        "isDeleted": {"$ne": True}  
        }))
    
        print(f"Total other exams: {len(other_exams)}")
        for ex in other_exams:
            print(f"Exam {ex['id']} isDeclared={ex.get('isDeclared', False)}")
    
        if all(exam.get("isDeclared", False) for exam in other_exams):
            show_final_checkbox = True


    
    if course_id and exam_id:
        students = db.get_students_by_course_and_exam(int(course_id), int(exam_id))
        # Merge existing marks into students
        results_map = {r['studentId']: r.get('obtainedMarks') for r in existing_results.get('results', [])}
        for s in students:
            s['obtainedMarks'] = results_map.get(str(s['enrollmentNo']))  # use str key

    return render_template(
        "coe_results.html",
        courses=courses,
        exams=exams,
        students=students,
        selected_course_id=course_id,
        selected_exam_id=exam_id,
        selected_exam=selected_exam,
        is_declared=existing_results.get("isDeclared", False),
        show_final_checkbox=show_final_checkbox
    )
    
    
    
    
    
@app.route('/coe/save_results', methods=['POST'])
def save_results():
    user_role = session.get('role')
    if user_role != "Coe Coordinator":
        return render_template("unauthorized.html"), 403

    exam_id = request.form.get('exam_id')

    exam_course = db.exams.find_one({"id": int(exam_id)})
    if "courseId" in exam_course:
        course_id = exam_course["courseId"]
    else:
        print("CourseId not found for this exam")

    
    if not exam_id:
        flash("No exam selected!", "danger")
        return redirect(url_for('coe_results_page'))
    
    
    entered_by_data = {
            "entered_by_user_id": session.get("user_id"),
            "entered_by_username": session.get("name"),
            "entered_by_email": session.get("email"),
            "entered_by_phone": session.get("phone"),
            "entered_by_role": session.get("role"),
            "entered_by_department": session.get("department"),
            "entered_by_college_name": session.get("college_name"),
            "updateAt":datetime.now()
        }

    results = []
    for key, value in request.form.items():
        if key.startswith("marks_"):
            enrollment_no = key.split("_")[1]
            try:
                marks = int(value)
            except ValueError:
                marks = None
            results.append({
                "studentId": enrollment_no,
                "obtainedMarks": marks
            })

    # Try saving results
    success = db.save_exam_results(exam_id,course_id, results,entered_by_data)
    

    if not success:
        flash("This exam’s results are already declared. You cannot modify them.", "danger")
    else:
        flash("Results saved successfully!", "success")

    return redirect(url_for('coe_results_page'))



@app.route('/coe/declare_results', methods=['POST'])
def declare_results():
    user_role = session.get('role')

    if user_role != "Principal":
        return render_template("unauthorized.html"), 403

    exam_id = request.form.get('exam_id')
    password = request.form.get('password')
    course_completed = request.form.get('course_completed')

    if not exam_id:
        flash("No exam selected to declare!", "danger")
        return redirect(url_for('coe_results_page'))

    # ✅ Verify password
    user = db.users.find_one({"user_id": session.get("user_id")})
    if user["password"] != password:
        flash("Invalid password. Please try again.", "danger")
        return redirect(url_for('coe_results_page', exam_id=exam_id))

    # 1️⃣ Always mark results declared
    db.exam_results.update_one(
        {"examId": exam_id},
        {"$set": {"isDeclared": True}}
    )
    db.exams.update_one(
        {"id": int(exam_id)},
        {"$set": {"isDeclared": True}}
    )

    # 2️⃣ If final/checkbox clicked, update course and enrollments
    if course_completed == "on":
        try:
            exam = db.exam_results.find_one({"examId": exam_id})
            if exam and "courseId" in exam:
                course_id = exam["courseId"]

                db.courses.update_one(
                    {"id": course_id},
                    {"$set": {"isCompleted": True}}
                )
                db.enrollments.update_many(
                    {"courseId": course_id},
                    {"$set": {"status": "Completed"}}
                )
                # Also mark exam as completed
                db.exams.update_many(
                    {"courseId": course_id},
                    {"$set": {"isCompleted": True}}
                )
                db.trainings.update_many(
                    {"courseId": int(course_id)},
                    {"$set": {"isCompleted": True}}
                )

        except Exception as e:
            flash(f"Results declared, but course update failed: {str(e)}", "warning")
            return redirect(url_for('coe_results_page', exam_id=exam_id))

    flash("Results declared successfully!", "success")
    return redirect(url_for('coe_results_page'))




@app.route("/coe/student/results", methods=["GET", "POST"])
def coe_results_student():
    user_role = session.get("role")
    if user_role != "Student":
        return render_template("unauthorized.html"), 403

    user_id = int(session.get("user_id"))  # ensure integer
    print("DEBUG: Student user_id:", user_id)

    # Only fetch declared exams
    exams = list(db.exam_results.find({"isDeclared": True}))
    selected_exam = None
    student_result = None

    if request.method == "POST":
        exam_id = request.form.get("exam_id")
        print("DEBUG: Selected exam_id from form:", exam_id)

        if exam_id:
            selected_exam = db.exam_results.find_one({"examId": exam_id, "isDeclared": True})
            print("DEBUG: Selected exam document:", selected_exam)

            if selected_exam:
                # search for student's result
                for res in selected_exam.get("results", []):
                    try:
                        studentId = int(res.get("studentId"))
                    except (ValueError, TypeError):
                        continue

                    if studentId == user_id:
                        student_result = res
                        break

    return render_template(
        "coe_results_student.html",
        exams=exams,
        selected_exam=selected_exam,
        student_result=student_result,
    )



@app.route('/api/courses/<int:course_id>/history')
def get_course_history(course_id):
    course = db.courses.find_one({"id": course_id}, {"_id": 0, "update_history": 1, 
                                                      "added_by_user_id": 1, "added_by_username": 1, 
                                                      "added_by_role": 1, "added_by_department": 1, 
                                                      "added_by_email": 1, "added_by_phone": 1, 
                                                      "created_at": 1})
    return jsonify(course or {})

































@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy', 'message': 'Flask app is running!'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
