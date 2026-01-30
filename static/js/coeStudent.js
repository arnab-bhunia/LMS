const API_BASE_URL = '/api';

// Global state
let allCourses = [];
let enrolledCourses = [];
let allExams = [];
let allTrainings = [];
let currentUser = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

async function initializeApp() {
    try {
        await loadCurrentUser();
        await loadAllData();
        setupEventListeners();
        renderAll();
    } catch (error) {
        console.error('Error initializing app:', error);
        showError('Failed to load application data');
    }
}

// API Functions
async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' }
    };
    
    if (data) options.body = JSON.stringify(data);

    const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    
    return response.json();
}

// Load current user info
async function loadCurrentUser() {
    try {
        currentUser = {
            name: document.querySelector('.profile-name strong')?.textContent || 'Student',
            id: null
        };
    } catch {
        currentUser = { name: 'Student', id: null };
    }
}

// Load all required data
async function loadAllData() {
    const [coursesData, enrolledData, examsData, trainingsData] = await Promise.all([
        apiCall('/courses'),
        apiCall('/my-enrollments'),
        apiCall('/exams'),
        apiCall('/trainings')
    ]);

    allCourses = coursesData;
    // Map enrolled courses
    if (enrolledData.success && enrolledData.enrollments) {
        enrolledCourses = enrolledData.enrollments.map(enrollment => ({
            id: Number(enrollment.course_id),
            course_id: Number(enrollment.course_id),
            title: enrollment.title,
            description: enrollment.description,
            price: enrollment.price || 0,
            duration: enrollment.duration,
            level: enrollment.level,
            category: enrollment.category
        }));
    } else {
        enrolledCourses = [];
    }

    // Map exams (safe check)
    allExams = Array.isArray(examsData)
        ? examsData.map(exam => ({
            id: exam.id || exam._id,
            title: exam.title || '',
            courseId: exam.courseId || exam.course_id || null,
            date: exam.date || '',
            time: exam.time || '',
            duration: exam.duration || 0,
            totalMarks: exam.totalMarks || 0,
            passingMarks: exam.passingMarks || 0,
            mode: exam.mode || 'Online',
            instructions: exam.instructions || '',
            url: exam.url || '',
            type: exam.type || 'Final'
        }))
        : [];

    if (!Array.isArray(examsData)) {
        console.warn("Unexpected examsData format:", examsData);
    }

    // Map trainings (safe check)
    allTrainings = Array.isArray(trainingsData)
        ? trainingsData.map(training => ({
            id: training.training_id || training.id,
            topic: training.topic || training.title,
            date: training.training_date || training.date,
            time: training.training_time || training.time,
            courseId: training.courseId,
            instructor: training.instructor || 'TBD'
        }))
        : [];

    if (!Array.isArray(trainingsData)) {
        console.warn("Unexpected trainingsData format:", trainingsData);
    }
}


// Update user info on dashboard
function updateUserInfo() {
    document.querySelectorAll('.profile-name strong').forEach(el => {
        if (currentUser && currentUser.name) el.textContent = currentUser.name;
    });
}

// Update dashboard cards counts
function updateDashboardCards() {
    document.getElementById('enrolledCount').textContent = enrolledCourses.length || 0;
    document.getElementById('totalCourseCount').textContent = allCourses.length || 0;
    document.getElementById('examCount').textContent = allExams.length || 0;
    document.getElementById('trainingCount').textContent = allTrainings.length || 0;
}

// Render all courses
function renderAllCourses(searchTerm = '') {
    const container = document.getElementById('allCoursesContainer');
    if (!container) return;
    container.innerHTML = '';

    const filteredCourses = allCourses.filter(course =>
        (course.title?.toLowerCase().includes(searchTerm.toLowerCase()) || 
        course.description?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        course.category?.toLowerCase().includes(searchTerm.toLowerCase()))
    );

    if (filteredCourses.length === 0) {
        container.innerHTML = `<div class="col-12 text-center"><p class="text-muted">No courses found.</p></div>`;
        return;
    }

    filteredCourses.forEach(course => {
        const enrolled = enrolledCourses.some(ec => ec.id === Number(course.course_id));
        const card = createCourseCard(course, enrolled, false);
        container.appendChild(card);
    });
}

// Render My Courses
function renderMyCourses() {
    const container = document.getElementById('myCoursesContainer');
    const noCoursesMessage = document.getElementById('noCoursesMessage');
    if (!container || !noCoursesMessage) return;

    container.innerHTML = '';

    if (enrolledCourses.length === 0) {
        noCoursesMessage.style.display = 'block';
        return;
    }

    noCoursesMessage.style.display = 'none';

    enrolledCourses.forEach(course => {
        const card = createCourseCard(course, true, true);
        container.appendChild(card);
    });
}



function renderExams() {
    const container = document.getElementById('examList');
    if (!container) return;
    container.innerHTML = '';

    if (!allExams || allExams.length === 0) {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td colspan="10" class="text-center text-muted py-3">
                <i class="bi bi-info-circle me-2"></i>No exams available
            </td>
        `;
        container.appendChild(row);
        return; // ✅ stop further rendering
    }

    allExams.forEach((exam, index) => {
        const course = allCourses.find(c => c.id === exam.courseId);

        const typeBadge = exam.type && exam.type.toLowerCase().includes('mock')
            ? '<span class="badge bg-info">Mock Test</span>'
            : `<span class="badge bg-warning text-dark">${exam.type || "Exam"}</span>`;

        const urlLink = (exam.url && exam.url !== "N/A") 
            ? `<a href="${exam.url}" target="_blank" class="text-decoration-none">Link</a>` 
            : '<span class="text-muted"><i class="bi bi-journal-x text-muted"></i></span>';

        const instructions = (exam.instructions && exam.instructions !== "N/A")
            ? `<span class="badge text-muted">${exam.instructions}</span>`
            : '<span class="text-muted"><i class="bi bi-journal-x text-muted"></i></span>';

        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${index + 1}</td>
            <td><span class="fw-semibold">${exam.title}</span></td>
            <td><i class="bi bi-calendar3 me-1"></i>${exam.date} <br>
                <i class="bi bi-clock me-1 text-danger"></i>${exam.time}
            </td>
            <td>${exam.duration} min</td>
            <td>
                <span class="text-danger fw-semibold">${exam.passingMarks}</span> /
                ${exam.totalMarks}
            </td>
            <td>${exam.mode}</td>
            <td>${course ? course.title : '<span class="text-muted">—</span>'}</td>
            <td>${typeBadge}</td>
            <td>${urlLink}</td>
            <td>${instructions}</td>
        `;
        container.appendChild(row);
    });
}



function renderTrainings(filter = '') {
    const container = document.getElementById('trainingList');
    if (!container) return;
    container.innerHTML = '';

    // Normalize filter
    const searchTerm = filter.trim().toLowerCase();

    // Filter trainings by courseId
    const filteredTrainings = allTrainings.filter(training =>
        !searchTerm || (training.courseId && training.courseId.toString().toLowerCase().includes(searchTerm))
    );

    filteredTrainings.forEach((training, index) => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${index + 1}</td>
            <td class="fw-semibold text-primary">${training.topic}</td>
            <td>${training.description || '<i class="bi bi-journal-x text-muted"></i>'}</td>
            <td>
                <i class="bi bi-calendar3 me-1"></i>${training.date} 
                <br>
                <i class="bi bi-clock me-1 text-danger"></i>${training.time}
            </td>
            <td>${training.courseId ? training.courseId : '<i class="bi bi-journal-x text-muted"></i>'}</td>
            <td>${training.instructor ? training.instructor : '<i class="bi bi-journal-x text-muted"></i>'}</td>
        `;
        container.appendChild(row);
    });

    if (filteredTrainings.length === 0) {
        container.innerHTML = `
            <tr>
              <td colspan="6" class="text-center text-muted">No trainings found</td>
            </tr>
        `;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const searchBox = document.getElementById('trainingSearch');
    if (searchBox) {
        searchBox.addEventListener('input', () => {
            renderTrainings(searchBox.value);
        });
    }

    renderTrainings();
});





// Create course card
function createCourseCard(course, enrolled, isMyCourseView) {
    const card = document.createElement('div');
    card.className = 'col-sm-6 col-lg-4 mb-4';
    
    const priceText = course.price === 0 ? 
        '<span class="badge bg-success fs-6">FREE</span>' : 
        `<span class="price-badge">₹${parseFloat(course.price).toLocaleString('en-IN')}</span>`;

    let buttonHtml = '';
    if (isMyCourseView) {
        buttonHtml = `
            <button class="btn btn-outline-success w-100 rounded-5" onclick="startLearning(${course.course_id})" style="background-color: #16a085; color: white; border: none;">
                <i class="bi bi-play-circle me-1"></i> Start Learning
            </button>
        `;
    } else {
        buttonHtml = `
            <button class="btn btn-green enroll-btn w-100 rounded-5" 
                    onclick="enrollCourse(${course.id}, ${course.price || 0})"
                    ${enrolled ? 'disabled' : ''}    style="background-color: #16a085; color: white; border: none;">
                <i class="bi ${enrolled ? 'bi-check-circle-fill' : 'bi-box-arrow-in-right'} me-1"></i>
                ${enrolled ? 'Enrolled' : 'Enroll Now'}
            </button>
        `;
    }

    // Extra info only for available courses
    let extraInfoHtml = '';
    if (!isMyCourseView) {
        const today = new Date();
        const startDate = course.startDate ? new Date(course.startDate) : null;
        const regEndDate = course.registrationEndDate ? new Date(course.registrationEndDate) : null;

        // Registration ends in X days with color
        let registrationInfo = '';
        if (regEndDate) {
            const diffDays = Math.ceil((regEndDate - today) / (1000 * 60 * 60 * 24));
            let regColor = diffDays <= 1 ? 'text-danger' : 'text-primary';
            registrationInfo = `<span class="fw-bold text-white"><i class="bi bi-hourglass-split me-1"></i>Registration: <span class="${regColor}">${diffDays === 0 ? "ends today" : `ends in ${diffDays} ${diffDays === 1 ? "day" : "days"}`}</span></span>`;
        }

        // Slots left with color
        const currentEnrollment = course.currentEnrollment !== undefined 
            ? course.currentEnrollment 
            : enrolledCourses.filter(ec => ec.id === course.id).length;
        const slotsLeft = course.maxEnrollment - currentEnrollment;
        let slotsColor = '';
        if (slotsLeft < 10) slotsColor = 'text-danger';
        else if (slotsLeft <= 20) slotsColor = 'text-warning';
        else slotsColor = 'text-primary';
        const slotsInfo = `<span class="text-white fw-bold" style="background-color: #2c3e50; position:relative; z-index:1;"><i class="fa fas fa-users me-1 ${slotsColor} fw-bold"></i>Slots left: ${slotsLeft >= 0 ? slotsLeft : 0}</span>`;

        let startInfo = '';
        if (startDate) {
            startInfo = `<div class="text-muted fw-bold" style="color: #ffffff !important;"><i class="bi bi-calendar3 me-1"></i>Starts on: ${startDate.toLocaleDateString('en-GB')}</div>`;
        }

        // Combine registration ends & slots left in a single row, start date in next row
        extraInfoHtml = `
            <div class="d-flex justify-content-between small mb-1">
                ${registrationInfo}
                ${slotsInfo}
            </div>
            <div class="small mb-3">
                ${startInfo}
            </div>
        `;
    }

    card.innerHTML = `
        <div class="course-card card h-100 rounded-0 border-0">
            <div class="card-body d-flex shadow-sm flex-column rounded-0 border-0" style="padding-bottom: 15px;padding-top: 0px !important;padding-left: 0px !important;padding-right: 0px !important;">
            <div class="card-body d-flex flex-column" style="padding:20px !important; padding-bottom: 10px !important;">
                <div class="d-flex justify-content-between align-items-start mb-2">
                    <h5 class="card-title">${course.title}</h5>
                    ${priceText}
                </div>

                <p class="card-text text-secondary small flex-grow-1">${course.description || 'No description available'}</p>
                    <div class="d-flex justify-content-between small mb-0 text-muted">
                        <span><i class="bi bi-clock me-1"></i> 
                        ${course.duration ? `${course.duration} ${course.duration === 1 ? 'month' : 'months'}` : 'N/A'}</span>
                        <span><i class="bi bi-bar-chart-line me-1"></i> ${course.level || 'All Levels'}</span>
                        <span><i class="bi bi-tag me-1"></i> ${course.category || 'General'}</span>
                    </div>
                </div>

                <div style="position: relative; background-color: #2c3e50; margin-right:15px; border-bottom-right-radius:1.7rem; border-top-right-radius: 1.7rem; overflow:hidden;">
                    <div style="padding:10px !important; position: relative;">
                        <div style="position: relative;z-index:1; mix-blend-mode: normal;">
                            ${extraInfoHtml}
                        </div>
                        <div class="mb-2" style="position: absolute;z-index:0; top: 70px; left: 0px; right: -20px; height: 3px; background-color: #ff6200ff; transform: rotateZ(150deg);"></div>
                        <div class="mb-2" style="position: absolute; z-index:0; top: 90px; left: 0; right: -30px; height: 3px; background-color: #ffffffff; transform: rotateZ(150deg);"></div>
                        <div style="position: absolute; top: 110px;z-index:0; left: 0; right: -30px; height: 3px; background-color: #00b01aff; transform: rotateZ(150deg);"></div>
                        <div style="position: relative;z-index:1;">
                            ${buttonHtml}
                        </div>

                    </div>
                </div>           
            </div>
        </div>
    `;

    return card;
}

// Event Listeners
function setupEventListeners() {
    const searchInput = document.getElementById('courseSearchInput');
    if (searchInput) searchInput.addEventListener('input', (e) => renderAllCourses(e.target.value));

    document.querySelectorAll('[data-bs-toggle="tab"]').forEach(tab => {
        tab.addEventListener('shown.bs.tab', (e) => {
            if (e.target.id === 'my-courses-tab') renderMyCourses();
        });
    });
}

// Enroll in a course
async function enrollCourse(course_id, price) {
    if (enrolledCourses.some(c => c.id === course_id)) {
        showError('You are already enrolled in this course.');
        return;
    }

    let confirmed = price > 0 ? confirm(`This course costs ₹${price.toLocaleString('en-IN')}. Proceed?`) : true;

    if (confirmed) {
        try {
            const response = await apiCall('/enroll', 'POST', { course_id });
            if (response.success) {
                showSuccess(response.message || 'Successfully enrolled in course!');
                await loadAllData();
                renderAll();
            } else {
                showError(response.error || response.details || 'Enrollment failed');
            }
        } catch (error) {
            console.error('Error enrolling:', error);
            showError('Error enrolling in course');
        }
    }
}

// Start learning
function startLearning(courseId) {
    window.location.href = `/course/${courseId}`;
}

// Show error message
function showError(message) {
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-danger alert-dismissible fade show position-fixed';
    alertDiv.style.cssText = 'top:20px; right:20px; z-index:9999; min-width:300px;';
    alertDiv.innerHTML = `${message}<button type="button" class="btn-close" data-bs-dismiss="alert"></button>`;
    document.body.appendChild(alertDiv);
    setTimeout(() => alertDiv.remove(), 5000);
}

// Show success message
function showSuccess(message) {
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-success alert-dismissible fade show position-fixed';
    alertDiv.style.cssText = 'top:20px; right:20px; z-index:9999; min-width:300px;';
    alertDiv.innerHTML = `${message}<button type="button" class="btn-close" data-bs-dismiss="alert"></button>`;
    document.body.appendChild(alertDiv);
    setTimeout(() => alertDiv.remove(), 5000);
}

// Render everything
function renderAll() {
    updateUserInfo();
    updateDashboardCards();
    renderAllCourses();
    renderMyCourses();
    renderExams();
    renderTrainings();
}

// Expose global functions
window.startLearning = startLearning;
window.enrollCourse = enrollCourse;
