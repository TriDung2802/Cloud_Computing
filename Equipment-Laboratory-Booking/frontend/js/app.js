const API_BASE = "https://cqf03ogl67.execute-api.us-east-1.amazonaws.com/dev";

const resourceList = document.getElementById("resourceList");
const resourceMessage = document.getElementById("resourceMessage");
const resourceDetail = document.getElementById("resourceDetail");
const bookingForm = document.getElementById("bookingForm");
const bookingMessage = document.getElementById("bookingMessage");
const refreshBtn = document.getElementById("refreshBtn");

const startDateInput = document.getElementById("startDate");
const startHourSelect = document.getElementById("startHour");
const durationSelect = document.getElementById("duration");
const endTimeDisplay = document.getElementById("endTimeDisplay");

let resources = [];

function showMessage(element, message, type) {
    element.textContent = message;
    element.className = `message ${type}`;
}

// Chỉ cho phép chọn giờ bắt đầu từ 07:00 đến 16:00.
function populateHourOptions() {
    for (let hour = 7; hour <= 16; hour++) {
        const value = `${String(hour).padStart(2, "0")}:00`;

        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;

        startHourSelect.appendChild(option);
    }
}

// Chuyển dd/mm/yyyy và HH:00 thành Date theo giờ địa phương.
function parseLocalDateTime(dateValue, hourValue) {
    const match = dateValue.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);

    if (!match || !hourValue) return null;

    const day = Number(match[1]);
    const month = Number(match[2]);
    const year = Number(match[3]);
    const hour = Number(hourValue.split(":")[0]);

    const date = new Date(year, month - 1, day, hour, 0, 0);

    if (
        date.getFullYear() !== year ||
        date.getMonth() !== month - 1 ||
        date.getDate() !== day
    ) {
        return null;
    }

    return date;
}

// Tính giờ kết thúc và cập nhật các lựa chọn thời lượng.
function updateBookingTimeOptions() {
    const startHourValue = startHourSelect.value;

    if (!startHourValue) {
        endTimeDisplay.value = "";
        return;
    }

    const startHour = Number(startHourValue.split(":")[0]);
    let selectedDuration = Number(durationSelect.value);

    // Khóa lựa chọn nếu giờ kết thúc vượt quá 17:00.
    Array.from(durationSelect.options).forEach(option => {
        const duration = Number(option.value);
        option.disabled = startHour + duration > 17;
    });

    // Nếu lựa chọn hiện tại không hợp lệ, chuyển về lựa chọn hợp lệ đầu tiên.
    if (
        !durationSelect.selectedOptions.length ||
        durationSelect.selectedOptions[0].disabled
    ) {
        const firstAvailable = Array.from(durationSelect.options)
            .find(option => !option.disabled);

        if (firstAvailable) {
            durationSelect.value = firstAvailable.value;
            selectedDuration = Number(firstAvailable.value);
        }
    }

    const startTime = parseLocalDateTime(
        startDateInput.value.trim(),
        startHourValue
    );

    if (!startTime) {
        endTimeDisplay.value = "";
        return;
    }

    const endTime = new Date(
        startTime.getTime() + selectedDuration * 60 * 60 * 1000
    );

    const day = String(endTime.getDate()).padStart(2, "0");
    const month = String(endTime.getMonth() + 1).padStart(2, "0");
    const year = endTime.getFullYear();
    const hour = String(endTime.getHours()).padStart(2, "0");

    endTimeDisplay.value = `${day}/${month}/${year} ${hour}:00`;
}

populateHourOptions();

startHourSelect.addEventListener("change", updateBookingTimeOptions);
durationSelect.addEventListener("change", updateBookingTimeOptions);
startDateInput.addEventListener("input", updateBookingTimeOptions);
startDateInput.addEventListener("change", updateBookingTimeOptions);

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
    const startDateValue = startDateInput.value.trim();
    const startHourValue = startHourSelect.value;
    const durationHours = Number(durationSelect.value);

    if (!resourceId || !resourceType) {
        showMessage(
            bookingMessage,
            "Vui lòng chọn tài nguyên trước khi đặt lịch.",
            "error"
        );
        return;
    }

    const startTime = parseLocalDateTime(
        startDateValue,
        startHourValue
    );

    if (!startTime) {
        showMessage(
            bookingMessage,
            "Vui lòng nhập ngày hợp lệ theo định dạng dd/mm/yyyy và chọn giờ bắt đầu.",
            "error"
        );
        return;
    }

    if (startTime <= new Date()) {
        showMessage(
            bookingMessage,
            "Thời gian bắt đầu phải ở trong tương lai.",
            "error"
        );
        return;
    }

    if (
        ![1, 2, 3].includes(durationHours) ||
        startTime.getHours() + durationHours > 17
    ) {
        showMessage(
            bookingMessage,
            "Thời lượng mượn không hợp lệ. Thời gian sử dụng phải kết thúc trước hoặc đúng 17:00.",
            "error"
        );
        return;
    }

    const endTime = new Date(
        startTime.getTime() + durationHours * 60 * 60 * 1000
    );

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

        updateBookingTimeOptions();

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


// ==================== BOOKING MANAGEMENT ====================
const bookingList = document.getElementById("bookingList");
const bookingDetail = document.getElementById("bookingDetail");
const bookingStatusFilter = document.getElementById("bookingStatusFilter");
const refreshBookingsBtn = document.getElementById("refreshBookingsBtn");
const bookingManagementMessage = document.getElementById("bookingManagementMessage");

function getStatusLabel(status) {
    const labels = {
        PENDING: "Chờ duyệt",
        APPROVED: "Đã duyệt",
        REJECTED: "Đã từ chối"
    };

    return labels[status] || status;
}

function formatBookingDate(value) {
    if (!value) return "Không có dữ liệu";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Không có dữ liệu";
    }

    return date.toLocaleString("vi-VN", {
        timeZone: "Asia/Ho_Chi_Minh"
    });
}

// Tải danh sách booking và lọc theo trạng thái.
async function loadBookings() {
    bookingList.innerHTML =
        '<p class="loading">Đang tải danh sách yêu cầu...</p>';

    bookingManagementMessage.textContent = "";

    const status = bookingStatusFilter.value;
    const query = status
        ? `?status=${encodeURIComponent(status)}`
        : "";

    try {
        const response = await fetch(`${API_BASE}/bookings${query}`);

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || `HTTP ${response.status}`);
        }

        const bookings = data.bookings || [];

        if (bookings.length === 0) {
            bookingList.innerHTML =
                '<p class="empty-state">Không có yêu cầu đặt lịch nào.</p>';
            return;
        }

        bookingList.innerHTML = bookings.map(booking => `
            <div class="booking-card">
                <div class="booking-card-info">
                    <h4>Booking: ${escapeHTML(booking.bookingId)}</h4>

                    <p>
                        <strong>Mã sinh viên:</strong>
                        ${escapeHTML(booking.studentId)}
                    </p>

                    <p>
                        <strong>Tài nguyên:</strong>
                        ${escapeHTML(booking.resourceId)}
                    </p>

                    <p>
                        <strong>Trạng thái:</strong>
                        ${escapeHTML(getStatusLabel(booking.status))}
                    </p>
                </div>

                <button
                    type="button"
                    class="btn btn-primary view-booking-btn"
                    data-booking-id="${escapeHTML(booking.bookingId)}">
                    Xem chi tiết
                </button>
            </div>
        `).join("");

    } catch (error) {
        bookingList.innerHTML =
            '<p class="empty-state">Không thể tải danh sách booking.</p>';

        showMessage(
            bookingManagementMessage,
            `Lỗi: ${error.message}`,
            "error"
        );

        console.error("Load bookings error:", error);
    }
}

// Tải chi tiết một booking.
async function viewBooking(bookingId) {
    try {
        const response = await fetch(
            `${API_BASE}/bookings/${encodeURIComponent(bookingId)}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || `HTTP ${response.status}`);
        }

        const booking = data.booking || data;

        bookingDetail.innerHTML = `
            <div class="detail-card">
                <h4>Thông tin booking</h4>

                <p>
                    <strong>Mã booking:</strong>
                    ${escapeHTML(booking.bookingId)}
                </p>

                <p>
                    <strong>Mã sinh viên:</strong>
                    ${escapeHTML(booking.studentId)}
                </p>

                <p>
                    <strong>Mã tài nguyên:</strong>
                    ${escapeHTML(booking.resourceId)}
                </p>

                <p>
                    <strong>Loại tài nguyên:</strong>
                    ${escapeHTML(booking.resourceType)}
                </p>

                <p>
                    <strong>Thời gian bắt đầu:</strong>
                    ${escapeHTML(formatBookingDate(booking.startTime))}
                </p>

                <p>
                    <strong>Thời gian kết thúc:</strong>
                    ${escapeHTML(formatBookingDate(booking.endTime))}
                </p>

                <p>
                    <strong>Ngày tạo:</strong>
                    ${escapeHTML(formatBookingDate(booking.createdAt))}
                </p>

                <p>
                    <strong>Trạng thái:</strong>
                    ${escapeHTML(getStatusLabel(booking.status))}
                </p>
            </div>
        `;

    } catch (error) {
        bookingDetail.innerHTML =
            '<p class="empty-state">Không thể tải chi tiết booking.</p>';

        console.error("Booking detail error:", error);
    }
}

// Xử lý nút xem chi tiết.
bookingList.addEventListener("click", event => {
    const button = event.target.closest(".view-booking-btn");

    if (!button) return;

    const bookingId = button.dataset.bookingId;
    viewBooking(bookingId);
});

// Lọc theo trạng thái.
bookingStatusFilter.addEventListener("change", () => {
    bookingDetail.innerHTML = `
        <p class="empty-state">
            Chọn một yêu cầu để xem thông tin chi tiết.
        </p>
    `;

    loadBookings();
});

// Làm mới danh sách.
refreshBookingsBtn.addEventListener("click", loadBookings);

// Tải booking khi mở trang.
loadBookings();