document.addEventListener('click', async (e) => {
    if (e.target.closest('.history-btn')) {
        const courseId = e.target.closest('.history-btn').dataset.id;
        const historyData = await apiCall(`/courses/${courseId}/history`);
        renderCourseHistory(historyData);
        new bootstrap.Modal(document.getElementById('courseHistoryModal')).show();
    }
});

function renderCourseHistory(data) {
    const container = document.getElementById('courseHistoryTimeline');
    container.innerHTML = '';


    const mainline = container.querySelector('.timeline-mainline');
    const items = container.querySelectorAll('.timeline-item');
    if (items.length > 0) {
        const first = items[0].offsetTop;
        const last = items[items.length - 1].offsetTop;
        mainline.style.top = first + "px";
        mainline.style.height = (last - first) + "px";
    }

    container.innerHTML += `
      <div class="timeline-item added">
        <h6 class="text-success fw-bold"><i class="bi bi-file-earmark-plus-fill"></i> Course Added</h6>
        <p>
          <b>By:</b> ${data.added_by_username} (${data.added_by_role}, ${data.added_by_user_id})<br>
          <b>Email:</b> ${data.added_by_email}<br>
          <b>Phone:</b> ${data.added_by_phone}<br>
          <b>Date:</b> ${new Date(data.created_at).toLocaleString()}
        </p>
      </div>
    `;

    if (data.update_history && data.update_history.length > 0) {
        let prev = { ...data, ...renameOriginalKeys(data) }; 

        data.update_history.slice(1).forEach((u, i) => {
            container.innerHTML += `
              <div class="timeline-item updated">
                <h6 class="text-warninng" style="color: #f3b705ff !important;" ><i class="bi bi-pencil-fill"></i> Update #${i + 1}</h6>
                <p>
                  <b>By:</b> ${u.updated_by_username} (${u.updated_by_role}, ${u.updated_by_user_id})<br>
                  <b>Email:</b> ${u.updated_by_email}<br>
                  <b>Date:</b> ${new Date(u.updatedAt).toLocaleString()}<br>
    <button class="btn btn-sm mt-2 see-update-btn rounded-0 border-0" data-index="${i}" style="background: linear-gradient(60deg, #2fdcb9ff, #009c7dff); color: white; box-shadow: 1px 2px 6px #ccc;">
                    <i class="bi bi-ey"></i> See Details >
                  </button>
                </p>
                <div class="update-details d-none rounded-0 border-0" id="update-${i}" style="background-color: #f4f4f4ff !important;">
                  ${formatDiff(prev, u)}
                </div>
              </div>
            `;
            prev = { ...prev, ...u }; 
        });

        container.querySelectorAll('.see-update-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const idx = e.currentTarget.dataset.index;
                document.getElementById(`update-${idx}`).classList.toggle('d-none');
            });
        });
    } else {
        container.innerHTML += `
          <div class="timeline-item">
            <p class="text-muted"><i class="bi bi-exclamation-circle"></i> No updates yet</p>
          </div>
        `;
    }
}

function renameOriginalKeys(course) {
    const renamed = {};
    Object.keys(course).forEach(k => {
        renamed["updated_" + k] = course[k];
    });
    return renamed;
}

function formatDiff(prev, update) {
    const ignoreFields = [
        "updated_by_username",
        "updated_by_role",
        "updated_by_department",
        "updated_by_email",
        "updated_by_phone",
        "updated_by_user_id",
        "updated_by_college_name",
        "updatedAt"
    ];

    let html = `<div class="row g-2" style="background-color: #f4f4f4ff !important;">`;
    for (const key in update) {
        if (key.startsWith("updated_") && !ignoreFields.includes(key)) {
            const field = key.replace("updated_", "");
            const oldVal = prev[key] ?? "N/A";
            const newVal = update[key];

            if (oldVal !== newVal) {
                html += `
                  <div class="col-12 col-md-6 col-lg-4">                  
                    <div class="p-2 border rounded-0 bg-white shadow-sm small h-100 border-0">
                      <b class="text-muted">${field}:</b><br>
                      <span class="text-danger text-decoration-line-through">${oldVal}</span>
                      <span class="mx-1">→</span>
                      <span class="text-success fw-semibold">${newVal}</span>
                    </div>
                  </div>
                `;
            }
        }
    }
    html += "</div>";
    return html || "<i class='text-muted'>No changes</i>";
}


function formatUpdateDetails(update) {
    const ignoreFields = [
        "updated_by_username","updated_by_role","updated_by_department",
        "updated_by_email","updated_by_phone","updatedAt"
    ];

    let html = `<div class="d-flex flex-wrap gap-2">`;
    for (const key in update) {
        if (!ignoreFields.includes(key)) {
            html += `
              <div class="p-2 border rounded bg-light small" style="min-width:200px;">
                <b>${key.replace("updated_", "")}:</b> ${update[key]}
              </div>
            `;
        }
    }
    html += "</div>";
    return html;
}