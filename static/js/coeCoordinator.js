const API_BASE_URL = '/api';

let courses = [];
let students = [];
let trainings = [];
let exams = [];

document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

async function initializeApp() {
    try {
        await loadAllData();
        setupEventListeners();
        renderAll();
    } catch (error) {
        console.error('Error initializing app:', error);
        showError('Failed to load application data');
    }
}

async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json',
        }
    };
    
    if (data) {
        options.body = JSON.stringify(data);
    }
    
    const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
    
    if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return response.json();
}

async function loadAllData() {
    const [coursesData, studentsData, trainingsData, examsData, statsData] = await Promise.all([
        apiCall('/courses'),
        apiCall('/students'),
        apiCall('/trainings'),
        apiCall('/exams'),
        apiCall('/dashboard/stats')
    ]);
    const userRoleData = await apiCall('/user_session_role');
   

    courses = coursesData;
    students = studentsData;
    trainings = trainingsData;
    exams = examsData;
    userRole = userRoleData.role; 
    updateDashboardCards(statsData);
    populateCourseFilter();
}

function updateDashboardCards(stats) {
    document.getElementById('totalCourses').textContent = stats.total_courses || 0;
    document.getElementById('totalStudents').textContent = stats.total_students || 0;
    document.getElementById('totalTrainings').textContent = stats.total_trainings || 0;
    document.getElementById('totalExams').textContent = stats.total_exams || 0;
}


function interpolateColor(color1, color2, factor) {
    let result = color1.slice();
    for (let i = 0; i < 3; i++) {
        result[i] = Math.round(result[i] + factor * (color2[i] - color1[i]));
    }
    return `rgba(${result[0]}, ${result[1]}, ${result[2]}, 1)`;
}

function getProgressColor(percent) {
    const teal = [22, 160, 133];   
    const gray = [22, 160, 133];    
    const red  = [231, 76, 60];   

    if (percent <= 50) {
        const factor = percent / 50; // 0 → 1
        return interpolateColor(teal, gray, factor);
    } else {
        const factor = (percent - 50) / 50; // 0 → 1
        return interpolateColor(gray, red, factor);
    }
}


function renderCourses() {
    const tbody = document.getElementById('courseTableBody');
    tbody.innerHTML = '';

    const searchTitle = document.getElementById('courseSearchTitle')?.value.trim().toLowerCase() || "";
    const searchId = document.getElementById('courseSearchId')?.value.trim().toLowerCase() || "";

    let filteredCourses = courses.filter(course => {
        const matchTitle = searchTitle ? course.title.toLowerCase().includes(searchTitle) : true;
        const matchId = searchId ? course.id.toString().toLowerCase().includes(searchId) : true;
        return matchTitle && matchId;  
    });

    if (filteredCourses.length === 0) {
    const tr = document.createElement('tr');
    tr.innerHTML = `
        <td colspan="6" class="text-center text-muted py-3">
            <i class="bi bi-exclamation-circle"></i> No courses available
        </td>
    `;
    tbody.appendChild(tr);
    return; 
}

    filteredCourses.forEach(course => {
        const enrolledCount = students.filter(s => s.courseId === course.id).length;

        const startDate = new Date(course.startDate);
        const endDate = new Date(startDate);
        endDate.setMonth(endDate.getMonth() + course.duration);
        const today = new Date();

        let durationHTML = `${course.duration} ${course.duration === 1 ? "month" : "months"}<br>`;

        if (today < startDate) {
            durationHTML += `<small class="text-muted" style="font-size:12px; color: #da4d4dff !important;">Starts on ${startDate.toLocaleDateString()}</small>`;
        } else if (today >= startDate && today <= endDate) {
            const total = endDate - startDate;
            const elapsed = today - startDate;
            const percent = Math.min(100, Math.round((elapsed / total) * 100));
            const color = getProgressColor(percent);

            durationHTML += `
                <div class="progress mt-1" style="height:4px; border-radius:0; cursor: pointer;" 
                     title="${percent}% completed (Ends on ${endDate.toLocaleDateString()})">
                    <div class="progress-bar" role="progressbar" 
                         style="width: ${percent}%; background-color:${color}; 
                         transition: width 0.5s ease, background-color 0.5s ease; border-radius:0;" 
                         aria-valuenow="${percent}" aria-valuemin="0" aria-valuemax="100">
                    </div>
                </div>
            `;
        } else {
            durationHTML += `<small class="badge bg-success">Completed on ${endDate.toLocaleDateString()}</small>`;
        }

        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${course.title}</td>
            <td><span class="badge bg-secondar rounded-0" style="background-color:  #f8f8f4ff; color:#16a085;padding:5px;">${course.id}</span></td>
            <td>${durationHTML}</td>
            <td>${course.price === 0 ? '<span class="badge bg-success">FREE</span>' : `₹${course.price.toLocaleString('en-IN')}`}</td>
            <td>
                <span data-bs-toggle="tooltip" title="Current enrolled / Maximum enrollment">
                    ${enrolledCount} / ${course.maxEnrollment}
                </span>
            </td>
            <td class="text-center">
                ${userRole === 'Principal' ? `
                <button class="btn btn-sm btn-outline-secondary history-btn rounded-0" data-type="course" data-id="${course.id}">
                    <i class="bi bi-clock-history"></i>
                </button>` : ''}

                <button class="btn btn-sm btn-outline-info view-btn rounded-0" data-type="course" data-id="${course.id}">
                    <i class="bi bi-eye-fill"></i>
                </button>

                <button class="btn btn-sm btn-outline-primary edit-btn rounded-0" data-type="course" data-id="${course.id}">
                    <i class="bi bi-pencil-square"></i>
                </button>

                <button class="btn btn-sm btn-outline-danger remove-btn rounded-0" data-type="course" data-id="${course.id}">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);

        tr.querySelector('.view-btn').addEventListener('click', (e) => {
            const courseId = e.currentTarget.getAttribute('data-id');
            showCourseDetails(parseInt(courseId));
        });
    });

    populateCourseSelects();
}









// function renderStudents() {
//     const tbody = document.getElementById('studentTableBody');
//     tbody.innerHTML = '';
    
//     students.forEach(student => {
//         const course = courses.find(c => c.id === student.courseId);
//         const tr = document.createElement('tr');
//         tr.innerHTML = `
//             <td>${student.name}</td>
//             <td>${student.enrollmentNo}</td>
//             <td>${student.email}</td>
//             <td>${course ? course.title : 'N/A'}</td>
//             <td class="text-end">
//                 <button class="btn btn-sm btn-outline-danger remove-btn" data-type="student" data-id="${student.id}">
//                     <i class="bi bi-person-dash"></i> Unenroll
//                 </button>
//             </td>
//         `;
//         tbody.appendChild(tr);
//     });
// }
function renderStudents() {
    const tbody = document.getElementById('studentTableBody');
    tbody.innerHTML = '';

    // Get search/filter values (live)
    const searchName = document.getElementById('studentSearchName')?.value.trim().toLowerCase() || "";
    const searchEnroll = document.getElementById('studentSearchEnroll')?.value.trim().toLowerCase() || "";
    const courseFilter = document.getElementById('studentCourseFilter')?.value || "";

    // Filter students
    let filteredStudents = students.filter(student => {
        const course = courses.find(c => c.id === student.courseId);

        const matchName = searchName ? student.name.toLowerCase().includes(searchName) : true;
        const matchEnroll = searchEnroll ? student.enrollmentNo.toString().toLowerCase().includes(searchEnroll) : true;
        const matchCourse = courseFilter ? (course && course.id.toString() === courseFilter) : true;

        return matchName && matchEnroll && matchCourse;
    });
    
if (filteredStudents.length === 0) {
    const tr = document.createElement('tr');
    tr.innerHTML = `
        <td colspan="5" class="text-center text-muted py-3">
            <i class="bi bi-exclamation-circle"></i> No students available
        </td>
    `;
    tbody.appendChild(tr);
    return;
}
    // Render rows
    filteredStudents.forEach(student => {
        const course = courses.find(c => c.id === student.courseId);
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${student.name}</td>
            <td>${student.enrollmentNo}</td>
            <td>${student.email}</td>
            <td>${course ? course.title : 'N/A'}</td>
            <td class="text">
                <button class="btn btn-sm btn-outline-danger remove-btn rounded-0" data-type="student" data-id="${student.id}">
                    <i class="bi bi-person-dash"></i> Unenroll
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}



function populateCourseFilter() {
    const select = document.getElementById('studentCourseFilter');
    if (!select) return;

    select.innerHTML = `<option value="">All Courses</option>`;
    courses.forEach(course => {
        const opt = document.createElement('option');
        opt.value = course.id;
        opt.textContent = course.title;
        select.appendChild(opt);
    });
}

document.addEventListener("DOMContentLoaded", () => {
    populateCourseFilter();
    renderStudents();

    // Live update on typing or selecting
    document.getElementById("studentSearchName").addEventListener("input", renderStudents);
    document.getElementById("studentSearchEnroll").addEventListener("input", renderStudents);
    document.getElementById("studentCourseFilter").addEventListener("change", renderStudents);
});








function renderTrainings() {
    const tbody = document.getElementById('trainingTableBody');
    tbody.innerHTML = '';

    if (trainings.length === 0) {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td colspan="6" class="text-center text-muted py-3">
                <i class="bi bi-exclamation-circle"></i> No trainings available
            </td>
        `;
        tbody.appendChild(tr);
        return;
    }

    trainings.forEach(training => {
        const course = courses.find(c => c.id === training.courseId);
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${course ? course.title : 'N/A'}</td>
            <td>${training.topic}</td>
            <td>${training.date}</td>
            <td>${training.time}</td>
            <td>${training.instructor}</td>
            <td class="text-en">
                <button class="btn btn-sm btn-outline-primary edit-btn" data-type="training" data-id="${training.id}">
                    <i class="bi bi-pencil-square"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger remove-btn" data-type="training" data-id="${training.id}">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}


function renderExams() {
    const tbody = document.getElementById('examTableBody');
    tbody.innerHTML = '';

    if (exams.length === 0) {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td colspan="6" class="text-center text-muted py-3">
                <i class="bi bi-exclamation-circle"></i> No exams available
            </td>
        `;
        tbody.appendChild(tr);
        return;
    }

    exams.forEach(exam => {
        const course = courses.find(c => c.id === exam.courseId);
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${course ? course.title : 'N/A'}</td>
            <td>${exam.title}</td>
            <td>${exam.date}</td>
            <td>${exam.time}</td>
            <td><span class="badge bg-warning text-dark">${exam.type}</span></td>
            <td class="text-eng">
                <button class="btn btn-sm btn-outline-primary edit-btn" data-type="exam" data-id="${exam.id}">
                    <i class="bi bi-pencil-square"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger remove-btn" data-type="exam" data-id="${exam.id}">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}










function showCourseDetails(courseId) {
    const course = courses.find(c => c.id === courseId);
    if (!course) return;

    // ✅ Calculate end date
    const startDate = new Date(course.startDate);
    const endDate = new Date(startDate);
    endDate.setMonth(endDate.getMonth() + course.duration);

    // ✅ Calculate progress
    const today = new Date();
    let percent = 0;
    if (today > startDate && today < endDate) {
        const total = endDate - startDate;
        const elapsed = today - startDate;
        percent = Math.round((elapsed / total) * 100);
    } else if (today >= endDate) {
        percent = 100;
    }

    // ✅ Enrollment stats
    const enrolledStudents = students.filter(s => s.courseId === courseId);
    const enrolledCount = enrolledStudents.length;

    // 🔹 Start building HTML
    let detailsHTML = `
      <div class="row mb-4">
        <div class="col-md-5 text-center">
          <canvas id="enrollmentChart"></canvas>
          <p class="mt-2"><strong>${enrolledCount}</strong> enrolled out of <strong>${course.maxEnrollment}</strong></p>
        </div>
        <div class="col-md-5 text-center">
          <canvas id="durationChart"></canvas>
          <p class="mt-2"><strong>Start:</strong> ${startDate.toLocaleDateString()}</p>
        </div>
      </div>
          `;

const createdDate = new Date(course.created_at).toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric'
});


detailsHTML += `<div class="mb-2"style="display: flex; align-items: center; color: #3CB4AC;font-size: 22px; gap: 8px; padding-bottom: 5px; border-bottom:1px solid #edededff">
  <i class="fa fa-cogs font-green-sharp"></i>
    <span style="font-size: 20px; font-weight: bold;font-family: Arial, sans-serif;">Basic Course Details</span>
</div>`;
detailsHTML += `
    <div class="row pb-2 mb-3">
        <div class="col-md-6 mb-2">
            <small><strong>Course Name:</strong> ${course.title}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Course ID:</strong> ${course.id}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Course Category:</strong> ${course.category}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Max Enrollments:</strong> ${course.maxEnrollment}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Start Date:</strong> ${course.startDate}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Price:</strong> ${course.price}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Eligible Departments:</strong> ${course.eligiblecourseDepartment}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Elible Semestars:</strong> ${course.eligibleSemesters}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Course Added At:</strong> ${createdDate}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Registration End:</strong> ${course.registrationEndDate}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Course Added By:</strong> ${course.added_by_username}</small>
        </div>
        <div class="col-md-6 mb-2">
            <small><strong>Added By (ID):</strong> ${course.added_by_user_id}</small>
        </div>
        <div class="col-12">
            <small><strong>Description:</strong> ${course.description || 'No description available'}</small>
        </div>
    </div>
`;

    // 🔹 Exams
    const courseExams = exams.filter(e => e.courseId === courseId);
    detailsHTML += `<div class="mb-2"style="display: flex; align-items: center; color: #3CB4AC;font-size: 22px; gap: 8px; padding-bottom: 5px; border-bottom:1px solid #edededff">
  <i class="fa fa-cogs font-green-sharp"></i>
    <span style="font-size: 20px; font-weight: bold;font-family: Arial, sans-serif;">Exams</span>
</div>`;
    if (courseExams.length > 0) {
        detailsHTML += `<ul>`;
        courseExams.forEach(exam => {
            detailsHTML += `<li><strong>${exam.title}</strong> - ${exam.date} at ${exam.time}</li>`;
        });
        detailsHTML += `</ul>`;
    } else {
        detailsHTML += `<div class="alert alert-danger mb-0 rounded-0" style="padding:10px;">
                                    <i class="bi bi-exclamation-triangle-fill me-1" ></i> No Exams Found
                                </div>`;
    }
    
    // 🔹 Trainings
    const courseTrainings = trainings.filter(t => t.courseId === courseId);
    detailsHTML += `<div class="mb-2"style="display: flex; align-items: center; color: #3CB4AC;font-size: 22px; gap: 8px; padding-bottom: 5px; border-bottom:1px solid #edededff">
  <i class="fa fa-cogs font-green-sharp"></i>
    <span style="font-size: 20px; font-weight: bold;font-family: Arial, sans-serif;">Trainings</span>
</div>`;
    if (courseTrainings.length > 0) {
        detailsHTML += `<ul>`;
        courseTrainings.forEach(training => {
            detailsHTML += `<li><strong>${training.topic}</strong> - ${training.date} (${training.time}), Instructor: ${training.instructor}</li>`;
        });
        detailsHTML += `</ul>`;
    } else {
        detailsHTML += `<div class="alert alert-danger mb-0 rounded-0" style="padding:10px;">
                                    <i class="bi bi-exclamation-triangle-fill me-1" ></i> No trainings found
                                </div>`;
    }

    // 🔹 Enrolled Students
    detailsHTML += `<div class="mb-2"style="display: flex; align-items: center; color: #3CB4AC;font-size: 22px; gap: 8px; padding-bottom: 5px; border-bottom:1px solid #edededff">
  <i class="fa fa-cogs font-green-sharp"></i>
    <span style="font-size: 20px; font-weight: bold;font-family: Arial, sans-serif;">Enrolled Students</span>
</div>`;
    if (enrolledStudents.length > 0) {
    detailsHTML += `
        <table class="table table-sm align-middle text-center">
          <thead class="table-light">
            <tr>
              <th>Name</th>
              <th>Enrollment No</th>
              <th>Department</th>
            </tr>
          </thead>
          <tbody>`;
    enrolledStudents.forEach(st => {
        detailsHTML += `
            <tr>
              <td>${st.name}</td>
              <td>${st.enrollmentNo}</td>
              <td>${st.department || 'N/A'}</td>
            </tr>`;
    });
    detailsHTML += `</tbody></table>`;
} else {
    detailsHTML += `
        <div class="alert alert-danger mb-0 rounded-0 text-center" style="padding:10px;">
            <i class="bi bi-exclamation-triangle-fill me-1"></i> No students enrolled
        </div>`;
}


    // Inject HTML
    document.getElementById('courseDetailsBody').innerHTML = detailsHTML;
    document.getElementById('courseDetailsLabel').textContent = `Course Details - ${course.title}`;

    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('courseDetailsModal'));
    modal.show();

    // Render Charts
    setTimeout(() => {
    // Enrollment Pie
    new Chart(document.getElementById('enrollmentChart'), {
        type: 'pie',  // ✅ full pie chart
        data: {
            labels: ['Enrolled', 'Available Slots'],  // ✅ better label
            datasets: [{
                data: [enrolledCount, course.maxEnrollment - enrolledCount],
                backgroundColor: ['#16a085', '#e0e0e0']
            }]
        },
        options: {
            plugins: {
                legend: { position: 'bottom' },
                title: {
                    display: true,
                    text: 'Enrollment Status'  // ✅ Title above chart
                }
            }
        }
    });

    // Duration Pie
    new Chart(document.getElementById('durationChart'), {
        type: 'pie',  // ✅ full pie chart
        data: {
            labels: ['Completed %', 'Remaining %'],  // ✅ descriptive labels
            datasets: [{
                data: [percent, 100 - percent],
                backgroundColor: ['#3498db', '#e0e0e0']
            }]
        },
        options: {
            plugins: {
                legend: { position: 'bottom' },
                title: {
                    display: true,
                    text: 'Course Duration Progress'  // ✅ Title above chart
                }
            }
        }
    });
}, 200);

}


// PDF Download
document.getElementById("downloadPdfBtn").addEventListener("click", async () => {
    const btn = document.getElementById("downloadPdfBtn");
    btn.disabled = true;
    btn.innerHTML = `<i class="bi bi-hourglass-split"></i> Preparing...`;

    try {
        const { jsPDF } = window.jspdf;
        const element = document.getElementById("courseDetailsBody");

        // 🔹 Clone content into hidden container
        const clone = element.cloneNode(true);
        clone.style.position = "absolute";
        clone.style.left = "-9999px";
        clone.style.top = "0";
        clone.style.width = element.scrollWidth + "px";
        document.body.appendChild(clone);

        // 🔹 Replace <canvas> in the clone with real images
        const originalCanvases = element.querySelectorAll("canvas");
        const clonedCanvases = clone.querySelectorAll("canvas");

        originalCanvases.forEach((canvas, i) => {
            const img = document.createElement("img");
            img.src = canvas.toDataURL("image/png"); // copy rendered chart
            img.style.maxWidth = "250px";
            img.style.height = "auto";
            img.style.display = "block";
            img.style.margin = "10px auto";
            clonedCanvases[i].replaceWith(img);
        });

        // 🔹 Capture full clone
        const canvas = await html2canvas(clone, {
            scale: 2,
            useCORS: true,
            windowWidth: clone.scrollWidth,
            windowHeight: clone.scrollHeight
        });
        const imgData = canvas.toDataURL("image/png");

        // 🔹 Remove the cloned element
        document.body.removeChild(clone);

        // 🔹 Generate PDF with margins
        const pdf = new jsPDF("p", "mm", "a4");
        const pageWidth = pdf.internal.pageSize.getWidth();
        const pageHeight = pdf.internal.pageSize.getHeight();

        const margin = 10; // mm margin all sides
        const usableWidth = pageWidth - margin * 2;
        const imgHeight = (canvas.height * usableWidth) / canvas.width;

        let heightLeft = imgHeight;
        let position = margin + 20; // leave space for header

        // Function to draw header
        function addHeader(pageNum) {
            pdf.setFontSize(12);
            pdf.setTextColor(40, 40, 40);
            pdf.text("CoE Parul University NAAC A++", pageWidth / 2, margin, { align: "center" });
            pdf.setLineWidth(0.2);
            pdf.line(margin, margin + 3, pageWidth - margin, margin + 3); // underline header
        }

        // Add first page
        addHeader(1);
        pdf.addImage(imgData, "PNG", margin, position, usableWidth, imgHeight);
        heightLeft -= pageHeight - position - margin;

        let pageNum = 2;
        while (heightLeft > 0) {
            pdf.addPage();
            addHeader(pageNum);
            position = margin + 20;
            pdf.addImage(imgData, "PNG", margin, position, usableWidth, imgHeight);
            heightLeft -= pageHeight - position - margin;
            pageNum++;
        }

        pdf.save("Course_Details.pdf");

    } catch (error) {
        console.error("PDF generation failed:", error);
        alert("Something went wrong while generating the PDF.");
    } finally {
        btn.disabled = false;
        btn.innerHTML = `<i class="bi bi-file-earmark-pdf-fill"></i> Download PDF`;
    }
});


function populateCourseSelects() {
    const selects = [
        document.getElementById('courseSelect'),
        document.getElementById('trainingCourseSelect'),
        document.getElementById('examCourseSelect')
    ];
    
    selects.forEach(select => {
        select.innerHTML = '<option selected disabled value="">Choose...</option>';
        courses.forEach(course => {
            const option = document.createElement('option');
            option.value = course.id;
            option.textContent = course.title;
            select.appendChild(option);
        });
    });
}

function setupEventListeners() {
    document.getElementById('addCourseBtn').addEventListener('click', () => showCourseModal());
    document.getElementById('addTrainingBtn').addEventListener('click', () => showTrainingModal());
    document.getElementById('addExamBtn').addEventListener('click', () => showExamModal());
    
    // Form submissions
    document.getElementById('courseForm').addEventListener('submit', handleCourseSubmit);
    document.getElementById('trainingForm').addEventListener('submit', handleTrainingSubmit);
    document.getElementById('examForm').addEventListener('submit', handleExamSubmit);
    document.getElementById('enrollStudentForm').addEventListener('submit', handleStudentEnroll);
    
    // Event delegation for edit/remove buttons
    document.body.addEventListener('click', handleButtonClick);
}

function showAddCourseModal() {
    const modal = new bootstrap.Modal(document.getElementById('courseModal'));
    const form = document.getElementById('courseForm');
    form.reset();

    document.getElementById('courseId').value = '';
    document.getElementById('courseModalLabel').textContent = 'Add New Course';
    document.querySelector('#courseForm button[type="submit"]').textContent = 'Save Course';

    document.getElementById('sendEmailWrapper').style.display = 'none';
    modal.show();
}

function showEditCourseModal(course) {
    const modal = new bootstrap.Modal(document.getElementById('courseModal'));
    const form = document.getElementById('courseForm');
    form.reset();
    
    document.getElementById('courseId').value = course.id;
    document.getElementById('courseModalLabel').textContent = 'Edit Course';
    document.querySelector('#courseForm button[type="submit"]').textContent = 'Update Course';

    document.getElementById('sendEmailWrapper').style.display = 'block';
    document.getElementById('sendEmailOnUpdate').checked = false;
    document.getElementById('courseTitle').value = course.title;
    document.getElementById('courseCategory').value = course.category;
    document.getElementById('courseDescription').value = course.description;
    document.getElementById('courseDuration').value = course.duration;
    document.getElementById('coursePrice').value = course.price;
    document.getElementById('isFreeCourse').checked = course.price === 0;
    document.getElementById('courseStartDate').value = course.startDate;
    document.getElementById('registrationEndDate').value = course.registrationEndDate;
    document.getElementById('maxEnrollment').value = course.maxEnrollment;

    // Show last updated time if exists
    const lastUpdatedLabel = document.getElementById('courseLastUpdated');
    lastUpdatedLabel.textContent = '';
    lastUpdatedLabel.style.display = 'none';
    if (course.updatedAt) {
        const updatedDate = new Date(course.updatedAt);
        lastUpdatedLabel.textContent = `Last updated:  ${updatedDate.toUTCString()}`;
        lastUpdatedLabel.style.display = 'block';
    } else {
        lastUpdatedLabel.textContent = '';
        lastUpdatedLabel.style.display = 'none';
    }

    modal.show();
}



// ====== Add Course Button ======
document.getElementById('addCourseBtn').addEventListener('click', () => {
    showAddCourseModal();
});

// ====== Edit Buttons ======
document.getElementById('courseTableBody').addEventListener('click', (e) => {
    const btn = e.target.closest('.edit-btn');
    if (!btn) return;

    const courseId = parseInt(btn.dataset.id);
    const course = courses.find(c => c.id === courseId);
    showEditCourseModal(course);
});

function showTrainingModal(training = null) {
    const modal = new bootstrap.Modal(document.getElementById('trainingModal'));
    const form = document.getElementById('trainingForm');
    
    form.reset();
    document.getElementById('trainingId').value = training ? training.id : '';
    
    if (training) {
        document.getElementById('trainingCourseSelect').value = training.courseId;
        document.getElementById('trainingTopic').value = training.topic;
        document.getElementById('trainingInstructor').value = training.instructor;
        document.getElementById('trainingDate').value = training.date;
        document.getElementById('trainingTime').value = training.time;
        document.getElementById('trainingModalLabel').textContent = 'Edit Training';
    } else {
        document.getElementById('trainingModalLabel').textContent = 'Schedule New Training';
    }
    
    modal.show();
}

function showExamModal(exam = null) {
    const modal = new bootstrap.Modal(document.getElementById('examModal'));
    const form = document.getElementById('examForm');
    
    form.reset();
    document.getElementById('examId').value = exam ? exam.id : '';
    
    if (exam) {
        document.getElementById('examCourseSelect').value = exam.courseId;
        document.getElementById('examTitle').value = exam.title;
        document.getElementById('examType').value = exam.type;
        document.getElementById('examDate').value = exam.date;
        document.getElementById('examTime').value = exam.time;
        document.getElementById('examDuration').value = exam.duration;
        document.getElementById('totalMarks').value = exam.totalMarks;
        document.getElementById('passingMarks').value = exam.passingMarks;
        document.getElementById('examMode').value = exam.mode;
        document.getElementById('examUrl').value = (exam.url && exam.url !== "N/A") ? exam.url : "";
        document.getElementById('examInstructions').value = (exam.instructions && exam.instructions !== "N/A") ? exam.instructions : "";
        document.getElementById('examModalLabel').textContent = 'Edit Exam';
    } else {
        document.getElementById('examModalLabel').textContent = 'Schedule New Exam';
    }
    
    modal.show();
}


async function handleCourseSubmit(e) {
    e.preventDefault();

    const submitBtn = document.querySelector('#courseForm button[type="submit"]');
    submitBtn.disabled = true;  
    const originalText = submitBtn.textContent;
    submitBtn.textContent = 'Updating...';

    const courseId = document.getElementById('courseId').value;
    const isUpdate = !!courseId;

    const courseData = {
        id: isUpdate ? parseInt(courseId) : Date.now(),
        title: document.getElementById('courseTitle').value.trim(),
        description: document.getElementById('courseDescription').value.trim(),
        category: document.getElementById('courseCategory').value.trim(),
        duration: parseInt(document.getElementById('courseDuration').value.trim(), 10),
        price: document.getElementById('isFreeCourse').checked
               ? 0
               : parseInt(document.getElementById('coursePrice').value),
        startDate: document.getElementById('courseStartDate').value,
        registrationEndDate: document.getElementById('registrationEndDate').value,
        eligiblecourseDepartment: document.getElementById('eligiblecourseDepartment')?.value || 'ALL-ST',
        eligibleSemesters: ($('#eligibleSemesters').val() || ['ALL']).map(s => s === 'ALL' ? 'ALL' : parseInt(s)),
        maxEnrollment: parseInt(document.getElementById('maxEnrollment').value)
    };

    if (isUpdate) {
        courseData.sendEmail = document.getElementById('sendEmailOnUpdate')?.checked || false;
    }

    try {
        let data;
        if (isUpdate) {
            data = await apiCall(`/courses/${courseId}`, 'PUT', courseData);
        } else {
            data = await apiCall('/courses', 'POST', courseData);
        }

        if (data.status === 'success') {
            showSuccess(data.message);
            await loadAllData();
            renderAll();
            bootstrap.Modal.getInstance(document.getElementById('courseModal')).hide();
        } else {
            showError(data.message);
        }
    } catch (error) {
        console.error(error);
        showError('Failed to save course');
    } finally {
        submitBtn.disabled = false; // Re-enable button after request finishes
        submitBtn.textContent = originalText; // Restore original text
    }
}

async function handleTrainingSubmit(e) {
    e.preventDefault();
    
    const trainingId = document.getElementById('trainingId').value;

    const trainingData = {
        id: trainingId ? parseInt(trainingId) : Date.now(),
        courseId: parseInt(document.getElementById('trainingCourseSelect').value),
        topic: document.getElementById('trainingTopic').value.trim(),
        instructor: document.getElementById('trainingInstructor').value.trim(),
        date: document.getElementById('trainingDate').value,
        time: document.getElementById('trainingTime').value
    };
    
    try {
        let data;

        if (trainingId) {
            data = await apiCall(`/trainings/${trainingId}`, 'PUT', trainingData);
        } else {
            data = await apiCall('/trainings', 'POST', trainingData);
        }


        
        if (data.status === 'success') {
            showSuccess(data.message);
            await loadAllData();
            renderAll();
            bootstrap.Modal.getInstance(document.getElementById('trainingModal')).hide();
        } else {
            showError(data.message);
        }
    } catch (error) {
        showError('Failed to save training');
    }
}



async function handleExamSubmit(e) {
    e.preventDefault();
    
    const examId = document.getElementById('examId').value;

    const examData = {
        id: examId ? parseInt(examId) : Date.now(),
        courseId: parseInt(document.getElementById('examCourseSelect').value),
        title: document.getElementById('examTitle').value.trim(),
        type: document.getElementById('examType').value,
        date: document.getElementById('examDate').value,
        time: document.getElementById('examTime').value,
        duration: parseInt(document.getElementById('examDuration').value),
        totalMarks: parseInt(document.getElementById('totalMarks').value),
        passingMarks: parseInt(document.getElementById('passingMarks').value),
        mode: document.getElementById('examMode').value,
        url: document.getElementById('examUrl').value.trim() || "N/A",
        instructions: document.getElementById('examInstructions').value.trim() || "N/A"
    };

    try {
        let data;
        if (examId) {
            data = await apiCall(`/exams/${examId}`, 'PUT', examData);
        } else {
            data = await apiCall('/exams', 'POST', examData);
        }
        
        if (data.status === 'success') {
            showSuccess(data.message);
            await loadAllData();
            renderAll();
            bootstrap.Modal.getInstance(document.getElementById('examModal')).hide();
        } else {
            showError(data.message);
        }
    } catch (error) {
        console.error(error);
        showError('Failed to save exam');
    }
}

async function handleStudentEnroll(e) {
    e.preventDefault();
    
   const studentData = {
    id: Date.now(),
    name: document.getElementById('studentName').value.trim(),
    enrollmentNo: Number(document.getElementById('enrollmentNumber').value.trim()),
    email: document.getElementById('studentEmail').value.trim(),
    courseId: parseInt(document.getElementById('courseSelect').value),
    semester: parseInt(document.getElementById('studentSemester').value),
    contact: document.getElementById('studentContact').value.trim(),
    gender: document.getElementById('gender').value, 
    department: document.getElementById('department').value,
    college_name: document.getElementById('college_name').value.trim() 
};
    
    try {
        const data = await apiCall('/students', 'POST', studentData);
        
        if (data.status === 'success') {
            // Create enrollment record
            const enrollData = await apiCall('/enrollments', 'POST', studentData);
            
            if (enrollData.status === 'success') {
                showSuccess(enrollData.message);
                await loadAllData();
                renderAll();
                e.target.reset();
            } else {
                showError(enrollData.message);
            }
        } else {
            showError(data.message);
        }
    } catch (error) {
        showError('Failed to enroll student');
    }
}


// ================= STUDENT DELETE ================= //
// Keep a reference to the Bootstrap modal
const studentDeleteModalEl = document.getElementById("studentDeleteModal");
const studentDeleteModal = new bootstrap.Modal(studentDeleteModalEl);

let deleteStudentId = null;

// ================= COURSE DELETE ================= //
const courseDeleteModalEl = document.getElementById("courseDeleteModal");
const courseDeleteModal = new bootstrap.Modal(courseDeleteModalEl);

let deleteCourseId = null;

// ================= HANDLE BUTTON CLICK ================= //
async function handleButtonClick(e) {
    const target = e.target.closest('button.edit-btn, button.remove-btn');
    if (!target) return;

    const id = parseInt(target.dataset.id);
    const type = target.dataset.type;

    if (target.classList.contains('edit-btn')) {
        if (type === 'course') {
            const course = courses.find(c => c.id === id);
            showCourseModal(course);
        } else if (type === 'training') {
            const training = trainings.find(t => t.id === id);
            showTrainingModal(training);
        } else if (type === 'exam') {
            const exam = exams.find(ex => ex.id === id);
            showExamModal(exam);
        }
    } else if (target.classList.contains('remove-btn')) {
        if (type === 'student') {
            // Open Bootstrap modal for Student Delete
            deleteStudentId = id;
            const student = students.find(s => s.id === id);

            document.getElementById("studentDeleteInfo").innerText =
                `You are about to unenroll: ${student.name} (${student.enrollmentNo})`;

            document.getElementById("studentDeleteReason").value = "";
            document.getElementById("wordCount").textContent = "0 / 100 words";

            studentDeleteModal.show();

        } else if (type === 'course') {
            // Open Bootstrap modal for Course Delete
            deleteCourseId = id;
            const course = courses.find(c => c.id === id);

            document.getElementById("courseDeleteInfo").innerText =
                `You are about to delete course: ${course.title}`;

            document.getElementById("courseDeleteReason").value = "";
            document.getElementById("courseWordCount").textContent = "0 / 100 words";

            courseDeleteModal.show();

        } else {
            // keep your old confirm() for training, exam etc.
            if (confirm(`Are you sure you want to remove this ${type}?`)) {
                try {
                    let data;
                    if (type === 'training') {
                        data = await apiCall(`/trainings/${id}`, 'DELETE');
                    } else if (type === 'exam') {
                        data = await apiCall(`/exams/${id}`, 'DELETE');
                    }

                    if (data.status === 'success') {
                        showSuccess(data.message);
                        await loadAllData();
                        renderAll();
                    } else {
                        showError(data.message);
                    }
                } catch (error) {
                    showError(`Failed to remove ${type}`);
                }
            }
        }
    }
}

// ================= STUDENT MODAL BUTTONS ================= //
document.getElementById("cancelStudentDeleteBtn").addEventListener("click", () => {
    studentDeleteModal.hide();
});

document.getElementById("confirmStudentDeleteBtn").addEventListener("click", async () => {
    const reason = document.getElementById("studentDeleteReason").value.trim();
    if (!reason) {
        showError("Please provide a reason for unenroll");
        return;
    }

    try {
        const data = await apiCall(`/students/${deleteStudentId}`, 'DELETE', { reason });

        if (data.status === 'success') {
            showSuccess(data.message);
            await loadAllData();
            renderAll();
        } else {
            showError(data.message);
        }
    } catch (error) {
        showError("Failed to unenroll student");
    }

    studentDeleteModal.hide();
});

// ================= COURSE MODAL BUTTONS ================= //
document.getElementById("cancelCourseDeleteBtn").addEventListener("click", () => {
    courseDeleteModal.hide();
});

document.getElementById("confirmCourseDeleteBtn").addEventListener("click", async () => {
    const reason = document.getElementById("courseDeleteReason").value.trim();
    if (!reason) {
        showError("Please provide a reason for deleting the course");
        return;
    }

    try {
        const data = await apiCall(`/courses/${deleteCourseId}`, 'DELETE', { reason });

        if (data.status === 'success') {
            showSuccess(data.message);
            await loadAllData();
            renderAll();
        } else {
            showError(data.message);
        }
    } catch (error) {
        showError("Failed to delete course");
    }

    courseDeleteModal.hide();
});

// ================= WORD COUNT (STUDENT) ================= //
const studentReasonInput = document.getElementById("studentDeleteReason");
const studentWordCountEl = document.getElementById("wordCount");

studentReasonInput.addEventListener("input", () => {
    let words = studentReasonInput.value.trim().split(/\s+/).filter(w => w.length > 0);
    let count = words.length;

    if (count > 100) {
        words = words.slice(0, 100);
        studentReasonInput.value = words.join(" ");
        count = 100;
    }

    studentWordCountEl.textContent = `${count} / 100 words`;
});

// ================= WORD COUNT (COURSE) ================= //
const courseReasonInput = document.getElementById("courseDeleteReason");
const courseWordCountEl = document.getElementById("courseWordCount");

courseReasonInput.addEventListener("input", () => {
    let words = courseReasonInput.value.trim().split(/\s+/).filter(w => w.length > 0);
    let count = words.length;

    if (count > 100) {
        words = words.slice(0, 100);
        courseReasonInput.value = words.join(" ");
        count = 100;
    }

    courseWordCountEl.textContent = `${count} / 100 words`;
});



// Utility Functions
function showAlert(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    document.body.appendChild(alertDiv);
    setTimeout(() => alertDiv.remove(), 5000);
}

function showSuccess(message) {
    showAlert(message, 'success');
}

function showError(message) {
    showAlert(message, 'danger');
}

function renderAll() {
    renderCourses();
    renderStudents();
    renderTrainings();
    renderExams();
}

// Free course checkbox handler
document.getElementById('isFreeCourse').addEventListener('change', function() {
    document.getElementById('coursePrice').disabled = this.checked;
    if (this.checked) {
        document.getElementById('coursePrice').value = 0;
    }
});

// Initialize all tooltips
var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
  return new bootstrap.Tooltip(tooltipTriggerEl);
});

