from pymongo import MongoClient
from datetime import datetime
from bson.objectid import ObjectId

class Database:
    def __init__(self):
        self.client = MongoClient("mongodb://localhost:27017/")
        self.db = self.client["MIS"]
        
        # Collections
        self.users = self.db["users"]
        self.courses = self.db["courses"]
        self.students = self.db["students"]
        self.trainings = self.db["trainings"]
        self.exams = self.db["exams"]
        self.enrollments = self.db["enrollments"]
        self.exam_results = self.db["exam_results"]
        
        
    # Course operations
    def get_courses(self, role=None, department=None, sub_department=None, semester=None):
        query = { "isDeleted": {"$ne": True}, "isCompleted": {"$ne": True}}

        if role == "Student" and department:
            today = datetime.now().strftime("%Y-%m-%d")
            query["registrationEndDate"] = {"$gte": today}

        # Departments filter
            allowed_departments = [department, sub_department, "ALL-ST"]
            query["eligiblecourseDepartment"] = {"$in": allowed_departments}

        # Semester filter
            if semester:
                query["eligibleSemesters"] = {"$in": [semester, "ALL"]}  # include "ALL" for courses open to all semesters

        courses_list = list(self.courses.find(query, {"_id": 0}))

        # Add currentEnrollment for each course
        for course in courses_list:
            course_id = course.get('id')
            course['currentEnrollment'] = self.enrollments.count_documents({
                "courseId": course_id,
                "isDeleted": {"$ne": True}
            })

        return courses_list


    def add_course(self, course_data):
        course_data['created_at'] = datetime.now()
        course_data['isCompleted'] = False   
        result = self.courses.insert_one(course_data)
        return str(result.inserted_id)
    
    def update_course(self, course_id, course_data):
        course = self.courses.find_one({'id': int(course_id)})
        if not course:
            return None
        history_record = {
            "updated_courseId": course.get('id', 'N/A'),
            "updated_title": course.get('title', 'N/A'),
            "updated_category": course.get('category', 'N/A'),
            "updated_description": course.get('description', 'N/A'),
            "updated_duration": course.get('duration', 'N/A'),
            "updated_price": course.get('price', 'N/A'),
            "updated_startDate": course.get('startDate', 'N/A'),
            "updated_registrationEndDate": course.get('registrationEndDate', 'N/A'),
            "updated_maxEnrollment": course.get('maxEnrollment', 'N/A'), 
            "updated_eligiblecourseDepartment": course.get('eligiblecourseDepartment', 'N/A'),
            "updated_eligibleSemesters": course.get('eligibleSemesters', 'N/A'),
            "updatedAt": course.get('updatedAt', 'N/A'),
            "updated_by_user_id": course.get('updated_by_user_id', 'N/A'),
            "updated_by_username": course.get('updated_by_username', 'N/A'),
            "updated_by_email": course.get('updated_by_email', 'N/A'),
            "updated_by_phone": course.get('updated_by_phone', 'N/A'),
            "updated_by_role": course.get('updated_by_role', 'N/A'),
            "updated_by_department": course.get('updated_by_department', 'N/A'),
            "updated_by_college_name": course.get('updated_by_college_name', 'N/A')
        }

        result = self.courses.update_one(
            {'id': int(course_id)},
                {
                    '$push': {'update_history': history_record},
                    '$set': course_data
                })
        return result
    
    def get_enrolled_students(self,course_id):
        return list(self.enrollments.find({"courseId": course_id, "isDeleted": {"$ne": True},"status": {"$ne": "Completed"}},  {"email": 1}))
    
    def delete_course(self, course_id, reason, deleted_by_data):
        # Soft delete the course
        course_result = self.courses.update_one(
        {"id": int(course_id)},
        {
            "$set": {
                "isDeleted": True,
                "deleteReason": reason,
                "deletedAt": datetime.now(),
                **deleted_by_data
            }
        })
        enrollment_result = self.enrollments.update_many(
        {"courseId": int(course_id), "isDeleted": { "$ne": True }},
        {
            "$set": {
                "isDeleted": True,
                "courseDeleted": True,
                "deletedAt": datetime.now(),
                "deleteReason": f"Parent course deleted: {reason}",
                **deleted_by_data
            }
        })
        training_result = self.trainings.update_many(
        {"courseId": int(course_id), "isDeleted": { "$ne": True }},
        {
            "$set": {
                "isDeleted": True,
                "courseDeleted": True,
                "deletedAt": datetime.now(),
                "deleteReason": f"Parent course deleted: {reason}",
                **deleted_by_data
            }
        })  
        exam_result = self.exams.update_many(
        {"courseId": int(course_id), "isDeleted": { "$ne": True }},
        {
            "$set": {
                "isDeleted": True,
                "courseDeleted": True,
                "deletedAt": datetime.now(),
                "deleteReason": f"Parent course deleted: {reason}",
                **deleted_by_data
            }
        })
        return {
                "course": course_result.modified_count,
                "enrollments": enrollment_result.modified_count,
                "trainings": training_result.modified_count,
                "exams": exam_result.modified_count
                }
    #     return self.courses.update_one(
    #     {"id": int(course_id)},
    #     {
    #         "$set": {
    #             "isDeleted": True,
    #             "deleteReason": reason,
    #             "deletedAt": datetime.now(),
    #             **deleted_by_data 
    #         }
    #     }
    # )


    # Student operations
    def get_students(self):
        return list(self.enrollments.find(
            {"isDeleted": {"$ne": True},
            "status": {"$ne": "Completed"}},
            {"_id": 0}                   
        ))

    def add_student(self, student_data):
        student_data['created_at'] = datetime.now()
        result = self.students.insert_one(student_data)
        return str(result.inserted_id)
    
    
    def soft_delete_student(self, student_id, reason, deleted_by_data):
        student = self.enrollments.find_one({'id': int(student_id)})
        history_record = {
            "modified_deleteReason":student.get("deleteReason", 'N/A'),
            "modified_deletedAt":student.get("deletedAt", 'N/A'),
            "modified_reenrolled_at":student.get("reenrolled_at", 'N/A'),
            "modified_by_user_id": student.get("modified_by_user_id", 'N/A'),
            "modified_by_username": student.get("modified_by_username", 'N/A'),
            "modified_by_email": student.get("modified_by_email", 'N/A'),
            "modified_by_phone": student.get("modified_by_phone", 'N/A'),
            "modified_by_role": student.get("modified_by_role", 'N/A'),
            "modified_by_department": student.get("modified_by_department", 'N/A'),
            "modified_by_college_name": student.get("modified_by_college_name", 'N/A')
       }
        return self.enrollments.update_one(
        {"id": int(student_id)},
        {
            '$push': {'update_history': history_record},
            "$set": {
                "isDeleted": True,
                "deleteReason": reason,
                "deletedAt": datetime.now(),
                **deleted_by_data
            },
            "$unset": {
                "reenrolled_at": ""
                
            }
            
            
        }
    )
        
    def reenroll_student(self, enrollment_id,modified_by_data):
        student = self.enrollments.find_one({'id': int(enrollment_id)})
        if not student or not student.get("isDeleted", False):
            return None
        history_record = {
            "modified_deleteReason":student.get("deleteReason", 'N/A'),
            "modified_deletedAt":student.get("deletedAt", 'N/A'),
            "modified_reenrolled_at":student.get("reenrolled_at", 'N/A'),
            "modified_by_user_id": student.get("modified_by_user_id", 'N/A'),
            "modified_by_username": student.get("modified_by_username", 'N/A'),
            "modified_by_email": student.get("modified_by_email", 'N/A'),
            "modified_by_phone": student.get("modified_by_phone", 'N/A'),
            "modified_by_role": student.get("modified_by_role", 'N/A'),
            "modified_by_department": student.get("modified_by_department", 'N/A'),
            "modified_by_college_name": student.get("modified_by_college_name", 'N/A')
       }
        result = self.enrollments.update_one(
        {
            "id": int(enrollment_id),
            "isDeleted": True
        },
        {
            '$push': {'update_history': history_record},
            "$set": {
                "isDeleted": False,
                "reenrolled_at": datetime.now(),
                **modified_by_data
                },
            
            "$unset": {
                "deleteReason": "",
                "deletedAt":"" 
            }
        }
        )
        return result.modified_count
            
            
            
        
    def get_enrolled_course_ids(self, student_id):
        enrollments = list(self.enrollments.find(
        {
            "enrollmentNo": student_id,
            "$or": [{"isDeleted": {"$exists": False}}, {"isDeleted": False},{"status": {"$ne": "Completed"}}]
        },
        {"_id": 0, "courseId": 1}  
    ))
        print(f"[DEBUG] Enrollments for student {student_id}: {enrollments}")
        course_ids = [e['courseId'] for e in enrollments]
        print(f"[DEBUG] Enrolled course IDs: {course_ids}")

        return course_ids


    
    
    
    
    
    
    
    # Training operations
    def get_trainings(self):
        return list(self.trainings.find(
            {"isDeleted": {"$ne": True},
             "isCompleted": {"$ne": True}},
            {"_id": 0}                     
        ))

    def add_training(self, training_data):
        training_data['created_at'] = datetime.now()
        result = self.trainings.insert_one(training_data)
        return str(result.inserted_id)
    
    def soft_delete_training(self, training_id):
        return self.trainings.update_one(
            {"id": int(training_id)},
            {"$set": {"isDeleted": True}}
        )
        
        
    def update_training(self, training_id, training_data):     
        try:
            training = self.trainings.find_one({'id': int(training_id)})
            if not training:
                return None     
            
            history_record = {
                "modified_id": training.get('id', 'N/A'),
                "modified_courseId":training.get('courseId', 'N/A'),
                "modified_topic": training.get('topic', 'N/A'),
                "modified_instructor": training.get('instructor', 'N/A'),
                "modified_date": training.get('date', 'N/A'),
                "updatedAt": training.get('updatedAt', 'N/A'),
                "modified_by_user_id": training.get('updated_by_user_id', 'N/A'),
                "modified_by_username": training.get('updated_by_username', 'N/A'),
                "modified_by_email": training.get('updated_by_email', 'N/A'),
                "modified_by_phone": training.get('updated_by_phone', 'N/A'),
                "modified_by_role": training.get('updated_by_role', 'N/A'),
                "modified_by_department": training.get('updated_by_department', 'N/A'),
                "modified_by_college_name":training.get('updated_by_college_name', 'N/A')
            }
            
            result = self.trainings.update_one(
            {'id': int(training_id)},
                {
                    '$push': {'update_history': history_record},
                    '$set': training_data
                })
            return result.matched_count > 0  

        except Exception as e:
            print("Update error:", e)
            return False    
        
        
        
        
        
        
        
        
        
        
        
        
    def get_student_trainings(self, course_ids):
        today = datetime.now().strftime("%Y-%m-%d")
        return list(self.trainings.find(
            {
                "isDeleted": {"$ne": True},
                "isCompleted": {"$ne": True},
                "courseId": {"$in": course_ids},
                "date": {"$gte": today}
            },
            {"_id": 0}
        ))
    
    
    
    # Exam operations
    # def get_exams(self, student_course_ids=None,student_id=None):
    #     base_filter = {"isDeleted": {"$ne": True}, "isDeclared": {"$ne": True}}

    #     if student_course_ids:
    #         base_filter["courseId"] = {"$in": student_course_ids}

    #     return list(self.exams.find(base_filter, {"_id": 0}))
    
    
    def get_exams(self, student_course_ids=None,student_id=None):
        active_enrollments = self.enrollments.find(
        {
            "enrollmentNo": int(student_id),   # student identifier
            "isDeleted": {"$ne": True},        # not deleted
            "status": {"$ne": "Completed"}     # not completed
        },
        {"courseId": 1, "_id": 0}
        )
        active_course_ids = [enr["courseId"] for enr in active_enrollments]
        
        # Step 2: build exam filter
        base_filter = {"isDeleted": {"$ne": True}, "isDeclared": {"$ne": True}}

        # Only exams from active enrollments
        if active_course_ids:
            base_filter["courseId"] = {"$in": active_course_ids}
            
        # Extra restriction if caller also passed course_ids
        if student_course_ids:
            base_filter["courseId"] = {
            "$in": list(set(active_course_ids) & set(student_course_ids))
        }
        # Step 3: fetch exams
        return list(self.exams.find(base_filter, {"_id": 0}))



    def get_exams_coordinator(self):
        return list(self.exams.find(
        {
            "isDeleted": {"$ne": True},
            "isCompleted": {"$ne": True}
        },
        {"_id": 0}
    ))




    def add_exam(self, exam_data):
        exam_data['created_at'] = datetime.now()  
        result = self.exams.insert_one(exam_data)
        return str(result.inserted_id)
    
    
    
    
    
    
    def update_exam(self, exam_id, exam_data):
        
        try:
            exam = self.exams.find_one({'id': int(exam_id)})
            if not exam:
                return None     
            
            history_record = {
                "modified_id": exam.get('id', 'N/A'),
                "modified_courseId": exam.get('courseId', 'N/A'),
                "modified_title": exam.get('title', 'N/A'),
                "modified_type": exam.get('type', 'N/A'),
                "modified_date": exam.get('date', 'N/A'),
                "modified_time": exam.get('time', 'N/A'),
                "modified_duration": exam.get('duration', 'N/A'),
                "modified_totalMarks": exam.get('totalMarks', 'N/A'),
                "modified_passingMarks": exam.get('passingMarks', 'N/A'),
                "modified_mode": exam.get('mode', 'N/A'),
                "modified_url": exam.get('url', 'N/A'),
                "modified_instructions": exam.get('instructions', 'N/A'),
                "modified_isCompleted":exam.get('isCompleted','N/A'),
                "updatedAt": exam.get('updatedAt', 'N/A'),
                "modified_by_user_id": exam.get('updated_by_user_id', 'N/A'),
                "modified_by_username": exam.get('updated_by_username', 'N/A'),
                "modified_by_email": exam.get('updated_by_email', 'N/A'),
                "modified_by_phone": exam.get('updated_by_phone', 'N/A'),
                "modified_by_role": exam.get('updated_by_role', 'N/A'),
                "modified_by_department": exam.get('updated_by_department', 'N/A'),
                "modified_by_college_name": exam.get('updated_by_college_name', 'N/A')
            }
            
            result = self.exams.update_one(
            {'id': int(exam_id)},
                {
                    '$push': {'update_history': history_record},
                    '$set': exam_data
                })
            return result.matched_count > 0  

        except Exception as e:
            print("Update error:", e)
            return False


    
    def soft_delete_exam(self, exam_id):
        return self.exams.update_one(
            {"id": int(exam_id)},
            {"$set": {"isDeleted": True}}
        )
        
    def get_student_exams(self, course_ids):
        today = datetime.now().strftime("%Y-%m-%d")
        return list(self.exams.find(
            {
                "isDeleted": {"$ne": True},
                "isDeclared": {"$ne": True},
                "courseId": {"$in": course_ids},
                "date": {"$gte": today}
            },
            {"_id": 0}
        ))
    
    # def get_student_exams(self, course_ids, student_id):
    #     today = datetime.now().strftime("%Y-%m-%d")

    #     # ✅ Step 1: Get only active enrollments of this student (not deleted, not completed)
    #     active_enrollments = self.enrollments.find(
    #     {
    #         "enrollmentNo": int(student_id),
    #         "isDeleted": {"$ne": True},
    #         "status": {"$ne": "Completed"},
    #         "courseId": {"$in": course_ids}
    #     },
    #     {"courseId": 1, "_id": 0}
    #     )
    #     active_course_ids = [enr["courseId"] for enr in active_enrollments]

    #     if not active_course_ids:
    #         return []

    #     return list(self.exams.find(
    #     {
    #         "isDeleted": {"$ne": True},
    #         "isDeclared": {"$ne": True},
    #         "courseId": {"$in": active_course_ids},
    #         "date": {"$gte": today}
    #     },
    #     {"_id": 0}
    #     ))

    
    
    
    
    
    
    
    # Enrollment operations
    def get_enrollments(self):
        return list(self.enrollments.find(
            {"isDeleted": {"$ne": True},"courseDeleted": {"$ne": True},"status": {"$ne": "Completed"}},
            {"_id": 0}                    
        ))
        
        
        
        
        
        
    
    def enroll_student(self, enrollment_data):
        enrollment_data['enrolled_at'] = datetime.now()
        result = self.enrollments.insert_one(enrollment_data)
        return str(result.inserted_id)
    
    def get_students_by_course(self, course_id):
        enrollments = list(self.enrollments.find(
        {
            'course_id': int(course_id),
            '$or': [{'isDeleted': False}, {'isDeleted': {'$exists': False}},{"status": {"$ne": "Completed"}}]
        },
        {'_id': 0}
    ))
    
        student_ids = [e['student_id'] for e in enrollments]
    
        return list(self.students.find(
        {
            'id': {'$in': student_ids},
            '$or': [{'isDeleted': False}, {'isDeleted': {'$exists': False}}]
        },
        {'_id': 0}
    ))

    
    # def get_enrollment_stats(self):
    #     filter_not_deleted = {"isDeleted": {"$ne": True}}
    #     stats = {
    #         'total_courses': self.courses.count_documents(filter_not_deleted),
    #         'total_students': self.enrollments.count_documents(filter_not_deleted),
    #         'total_trainings': self.trainings.count_documents(filter_not_deleted),
    #         'total_exams': self.exams.count_documents(filter_not_deleted)
    #     }
    #     return stats
    def get_enrollment_stats(self):
        course_filter = {"isDeleted": {"$ne": True},"isCompleted": {"$ne": True}}
        
        student_filter = {
        "isDeleted": {"$ne": True},
        "courseDeleted": {"$ne": True},
        "status": {"$ne": "Completed"}   
    }
        training_filter = {
        "isDeleted": {"$ne": True},
         "courseDeleted": {"$ne": True},
        "isCompleted": {"$ne": True}          
    }
        exam_filter = {
        "isDeleted": {"$ne": True},
         "courseDeleted": {"$ne": True},
        "isDeclared": {"$ne": True}             
    }

        stats = {
        'total_courses': self.courses.count_documents(course_filter),
        'total_students': self.enrollments.count_documents(student_filter),
        'total_trainings': self.trainings.count_documents(training_filter),
        'total_exams': self.exams.count_documents(exam_filter)
    }
        return stats

    
    
        # Get all unenrolled students
    def get_unenrolled_students(self):
        pipeline = [
    {"$match": {"isDeleted": True,"status": {"$ne": "Completed"},"courseDeleted": {"$ne": True}}},  # only unenrolled
    {"$lookup": {
        "from": "courses",
        "localField": "courseId",
        "foreignField": "id",
        "as": "course_info"
    }},
    {"$unwind": "$course_info"},
    {"$project": {
        "_id": 0,
        "enrollment_id": "$id",
        "student_name": "$name",
        "enrollmentNo": 1,
        "course_id": "$courseId",
        "course_title": "$course_info.title",
        "contact": 1  # fetch contact directly from enrollments
    }}
]
        return list(self.enrollments.aggregate(pipeline))

    
    def get_student_by_uid(self, uid):
        print("Searching for UID:", uid)
        student = self.users.find_one({
        "user_id": int(uid),
        "role": "Student"
        }, {"_id": 0})
        return student
 
    def check_enrollment(self, course_id, student_id):
        print("Checking enrollment for Course ID:", course_id, "and Student ID:", student_id)
        result = self.enrollments.find_one({
        "courseId": int(course_id),
        "enrollmentNo": int(student_id),
        "isDeleted": {"$ne": True},
        "status": {"$ne": "Completed"}
    })
    
    # Debug: print the result to console
        print("DEBUG - check_enrollment result:", result)
    
        return result

        
    def add_enrollment(self, enrollment_data):
        enrollment_data['enrolled_at'] = datetime.utcnow()
        enrollment_data['isDeleted'] = False
        self.enrollments.insert_one(enrollment_data)  # Corrected here
        return True
    
    def get_students_filtered(self, courses=None, semesters=None, departments=None, include_deleted=False):
        engineering_departments = ["CSE", "EE", "CE", "ME", "BCA"]
        medical_departments = ["MBBS", "BDS", "BPT", "Nursing", "Pharmacy"]

    # Expand ALL-* options
        if departments:
            departments = [d.strip() for d in departments]
            expanded = []
            for d in departments:
                if d == "ALL-MED":
                    expanded += medical_departments
                elif d == "ALL-ENG":
                    expanded += engineering_departments
                elif d == "ALL-ST":
                    expanded += engineering_departments + medical_departments
                else:
                    expanded.append(d)
            departments = list(set(expanded))

        query = {}

    # Map course names to IDs
        if courses:
            course_docs = list(self.courses.find({"title": {"$in": courses}}, {"_id": 0, "id": 1}))
            course_ids = [c['id'] for c in course_docs]
            query["courseId"] = {"$in": course_ids}

        if semesters:
            query["semester"] = {"$in": semesters}

        if departments:
            query["department"] = {"$in": departments}

        if not include_deleted:
            query["isDeleted"] = {"$ne": True}
            query["courseDeleted"] = {"$ne": True}
            query["status"] = {"$ne": "Completed"}
            
            
            

        print("DEBUG: MongoDB query:", query)
        return list(self.enrollments.find(query, {"_id": 0}))
    
    

    def get_course_titles(self, include_deleted=False):
        query = {} if include_deleted else {"isDeleted": {"$ne": True}, "isCompleted": {"$ne": True}}
        courses_list = list(self.courses.find(query, {"_id": 0, "title": 1}))
        return [c['title'] for c in courses_list]
    
    
    
    
    # #result operations
    # def get_exams_by_course(self,course_id):
    #     return list(self.exams.find({"courseId": course_id, "isDeleted": {"$ne": True}}))
    
    def get_exams_by_course(self, course_id):
        now = datetime.now()

        exams = list(self.exams.find(
            {"courseId": course_id, "isDeleted": {"$ne": True}}
        ))

        finished_exams = []
        for exam in exams:
            exam_date = exam.get("date")  
            exam_time = exam.get("time")   # e.g. "14:30"

            if exam_date and exam_time:
                try:
                    exam_dt = datetime.strptime(f"{exam_date} {exam_time}", "%Y-%m-%d %H:%M")

                    if exam_dt < now:
                        finished_exams.append(exam)
                except ValueError:
                    pass 

        return finished_exams
    
    
    
    
    
    
    
    
    
    def get_exam_by_id(self,exam_id):
        return list(self.exams.find({"id": exam_id, "isDeleted": {"$ne": True}}))
    
    
    
    
    # def get_exam_by_id(self, exam_id):
    #     now = datetime.now()

    #     exams = list(self.exams.find(
    #         {"id": exam_id, "isDeleted": {"$ne": True}}
    #     ))

    #     finished_exams = []
    #     for exam in exams:
    #         exam_date = exam.get("date")   # "2025-09-07"
    #         exam_time = exam.get("time")   # "14:30"
    #         if exam_date and exam_time:
    #             exam_dt = datetime.strptime(f"{exam_date} {exam_time}", "%Y-%m-%d %H:%M")

    #             if exam_dt < now:  
    #                 finished_exams.append(exam)

    #     return finished_exams
      
    

    def get_students_by_course_and_exam(self,course_id, exam_id):
        return list(self.enrollments.find({"courseId": course_id}))
    
    
    
    
    def save_exam_results(self, exam_id, course_id,results, entered_by_data):
        
        current_doc = self.exam_results.find_one({"examId": exam_id}) or {}

        # If already declared, do not overwrite
        if current_doc and current_doc.get("isDeclared"):
            return False

        history_record = {
            "entered_by_user_id":current_doc.get("entered_by_user_id", 'N/A'),
            "entered_by_username":current_doc.get("entered_by_username", 'N/A'),
            "entered_by_email":current_doc.get("entered_by_email", 'N/A'),
            "entered_by_phone": current_doc.get("entered_by_phone", 'N/A'),
            "entered_by_role": current_doc.get("entered_by_role", 'N/A'),
            "entered_by_department": current_doc.get("entered_by_department", 'N/A'),
            "entered_by_college_name": current_doc.get("entered_by_college_name", 'N/A'),
            "updateAt": current_doc.get("updateAt", 'N/A'),
            "results": current_doc.get("results", 'N/A')
       }

        # Otherwise, save results (keep isDeclared=False)
        self.exam_results.update_one(
            {"examId": exam_id},
            {
                "$push": {"update_history": history_record},
                "$set": {"results": results,"courseId":course_id, "isDeclared": False, **entered_by_data}
            },
            upsert=True
            )

        return True

        
        
        
        
        
    def get_exam_results(self, exam_id):
        doc = self.exam_results.find_one({"examId": exam_id})
        return doc if doc else {"results": [], "isDeclared": False}

