
const API_BASE = "https://cqf03ogl67.execute-api.us-east-1.amazonaws.com/dev";
const resourceList = document.getElementById("resourceList");
const resourceMessage = document.getElementById("resourceMessage");
const resourceDetail = document.getElementById("resourceDetail");
const bookingForm = document.getElementById("bookingForm");
const bookingMessage = document.getElementById("bookingMessage");
const refreshBtn = document.getElementById("refreshBtn");

let resources = [];

function showMessage(element, message, type) {
    element.textContent = message;
    element.className = `message ${type}`;
}

async function loadResources() {
    resourceList.innerHTML = '<p class="loading">Đang tải dữ liệu</p>';
    resourceMessage.textContent = "";

    try {
        const response = await fetch(`${API_BASE}/resources`);

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();
        resources = data.resources || [];
        if (resources.length === 0) {
            resourceList.innerHTML =
                '<p class="empty-state">Chưa có tài nguyên nào.</p>';
            return;
        }

        resourceList.innerHTML = resources.map(resource => `
            <div class="resource-card">
                <h4>${escapeHTML(resource.name)}</h4>
                <p><strong>Mã:</strong> ${escapeHTML(resource.resourceId)}</p>
                <p><strong>Loại:</strong> ${escapeHTML(resource.resourceType)}</p>
                <p><strong>Vị trí:</strong> ${escapeHTML(resource.location)}</p>
                <p><strong>Trạng thái:</strong> ${escapeHTML(resource.status)}</p>
                <button class="btn btn-primary"
                    onclick="viewResource('${encodeURIComponent(resource.resourceId)}')">
                    Xem chi tiết
                </button>
            </div>
        `).join("");

        showMessage(
            resourceMessage
        );

    } catch (error) {
        resourceList.innerHTML =
            '<p class="empty-state">Không thể tải dữ liệu tài nguyên.</p>';

        showMessage(
            resourceMessage,
            `Lỗi: ${error.message}`,
            "error"
        );

        console.error("Load resources error:", error);
    }
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

async function viewResource(encodedId) {
    const resourceId = decodeURIComponent(encodedId);
    resourceDetail.innerHTML = '<p class="loading">Đang tải chi tiết</p>';
    try {
        const response = await fetch(
            `${API_BASE}/resources/${encodeURIComponent(resourceId)}`
        );

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();
        const resource = data.resource || data;
        resourceDetail.innerHTML = `
            <div class="detail-card">
                <h4>${escapeHTML(resource.name)}</h4>
                <p><strong>Mã tài nguyên:</strong> ${escapeHTML(resource.resourceId)}</p>
                <p><strong>Loại:</strong> ${escapeHTML(resource.resourceType)}</p>
                <p><strong>Mô tả:</strong> ${escapeHTML(resource.description)}</p>
                <p><strong>Vị trí:</strong> ${escapeHTML(resource.location)}</p>
                <p><strong>Trạng thái:</strong> ${escapeHTML(resource.status)}</p>
                <p><strong>Số lượt sử dụng:</strong> ${escapeHTML(resource.usageCount)}</p>
            </div>
        `;

        document.getElementById("resourceId").value =
            resource.resourceId;

        document.getElementById("resourceType").value =
            resource.resourceType;

        showMessage(
            bookingMessage,
            `Đã chọn ${resource.name} để đăng ký.`,
            "success"
        );

    } catch (error) {
        resourceDetail.textContent =
            `Không thể tải chi tiết: ${error.message}`;

        console.error("Resource detail error:", error);
    }
}

bookingForm.addEventListener("submit", async event => {
    event.preventDefault();
    bookingMessage.textContent = "";
    const studentId = document.getElementById("studentId").value.trim();
    const resourceId = document.getElementById("resourceId").value;
    const resourceType = document.getElementById("resourceType").value;
    const startValue = document.getElementById("startTime").value;
    const endValue = document.getElementById("endTime").value;

    if (!resourceId || !resourceType) {
        showMessage(
            bookingMessage,
            "Vui lòng chọn tài nguyên trước khi đặt lịch.",
            "error"
        );
        return;
    }
    const startTime = new Date(startValue);
    const endTime = new Date(endValue);
    if (!startValue || !endValue ||
        Number.isNaN(startTime.getTime()) ||
        Number.isNaN(endTime.getTime()) ||
        endTime <= startTime) {
        showMessage(
            bookingMessage,
            "Thời gian kết thúc phải sau thời gian bắt đầu.",
            "error"
        );
        return;
    }

    const booking = {
        studentId,
        resourceId,
        resourceType,
        startTime: startTime.toISOString(),
        endTime: endTime.toISOString()
    };

    const submitButton = document.getElementById("submitBooking");
    submitButton.disabled = true;
    submitButton.textContent = "Đang gửi";

    try {
        const response = await fetch(`${API_BASE}/bookings`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(booking)
        });

        const result = await response.json();
        if (!response.ok) {
            throw new Error(
                result.message || `HTTP ${response.status}`
            );
        }

        showMessage(
            bookingMessage,
            result.message || "Đặt lịch thành công!",
            "success"
        );

        bookingForm.reset();
        document.getElementById("resourceId").value = "";
        document.getElementById("resourceType").value = "";

    } catch (error) {
        showMessage(
            bookingMessage,
            `Đặt lịch thất bại: ${error.message}`,
            "error"
        );

        console.error("Booking error:", error);
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Gửi yêu cầu đặt lịch";
    }
});

refreshBtn.addEventListener("click", loadResources);
loadResources();
