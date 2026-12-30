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
function getStatusClass(status) {
    switch (status) {
        case "PENDING":
            return "status-pending";
        case "APPROVED":
            return "status-approved";
        case "REJECTED":
            return "status-rejected";
        default:
            return "";
    }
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
                        <span class="status-badge ${getStatusClass(booking.status)}">
                            ${escapeHTML(getStatusLabel(booking.status))}
                        </span>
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
        bookingDetail.innerHTML =
            '<p class="loading">Đang tải chi tiết booking...</p>';

        const response = await fetch(
            `${API_BASE}/bookings/${encodeURIComponent(bookingId)}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || `HTTP ${response.status}`);
        }

        const booking = data.booking || data;

        const statusClass = getStatusClass(booking.status);
        const statusLabel = getStatusLabel(booking.status);

        const decisionSection = booking.status === "PENDING"
            ? `
                <div class="booking-decision">
                    <h4>Xử lý yêu cầu</h4>
                    <p class="decision-description">
                        Nhập mã người duyệt và lựa chọn xử lý yêu cầu đặt lịch.
                    </p>

                    <label for="approverId">Mã người duyệt</label>
                    <input
                        type="text"
                        id="approverId"
                        placeholder="Ví dụ: LECTURER001"
                        required
                    >

                    <label for="decisionReason">Lý do</label>
                    <textarea
                        id="decisionReason"
                        maxlength="500"
                        placeholder="Nhập lý do nếu cần..."
                    ></textarea>

                    <div class="decision-actions">
                        <button
                            type="button"
                            class="booking-decision-btn"
                            data-action="APPROVE"
                            data-booking-id="${escapeHTML(booking.bookingId)}"
                        >
                            Approve
                        </button>

                        <button
                            type="button"
                            class="booking-decision-btn"
                            data-action="REJECT"
                            data-booking-id="${escapeHTML(booking.bookingId)}"
                        >
                            Reject
                        </button>
                    </div>
                </div>
            `
            : `
                <div class="booking-processed">
                    <p>Booking này đã được xử lý.</p>
                </div>
            `;
        const qrSection = booking.status === "APPROVED"
            ? `
                <div class="booking-qr-section">
                    <h4>Mã QR booking</h4>

                    <button
                        type="button"
                        class="booking-qr-btn"
                        data-booking-id="${escapeHTML(booking.bookingId)}"
                    >
                        Tạo mã QR
                    </button>

                    <div class="booking-qr-result"></div>
                </div>
            `
            : "";
        bookingDetail.innerHTML = `
            <div class="detail-card">
                <div class="booking-detail-header">
                    <div>
                        <h4>Thông tin booking</h4>
                        <p class="booking-detail-id">
                            ${escapeHTML(booking.bookingId)}
                        </p>
                    </div>

                    <span class="status-badge ${statusClass}">
                        ${escapeHTML(statusLabel)}
                    </span>
                </div>

                <div class="booking-detail-group">
                    <h5>Thông tin người đặt</h5>

                    <p>
                        <strong>Mã sinh viên:</strong>
                        ${escapeHTML(booking.studentId)}
                    </p>

                    <p>
                        <strong>Ngày tạo:</strong>
                        ${escapeHTML(formatBookingDate(booking.createdAt))}
                    </p>
                </div>

                <div class="booking-detail-group">
                    <h5>Thông tin tài nguyên</h5>

                    <p>
                        <strong>Mã tài nguyên:</strong>
                        ${escapeHTML(booking.resourceId)}
                    </p>

                    <p>
                        <strong>Loại tài nguyên:</strong>
                        ${escapeHTML(booking.resourceType)}
                    </p>
                </div>

                <div class="booking-detail-group">
                    <h5>Thời gian sử dụng</h5>

                    <p>
                        <strong>Bắt đầu:</strong>
                        ${escapeHTML(formatBookingDate(booking.startTime))}
                    </p>

                    <p>
                        <strong>Kết thúc:</strong>
                        ${escapeHTML(formatBookingDate(booking.endTime))}
                    </p>
                </div>

                ${decisionSection}
                ${qrSection}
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

    viewBooking(button.dataset.bookingId);
});

// Xử lý tạo mã QR và duyệt/từ chối booking.
bookingDetail.addEventListener("click", async event => {
    const qrButton = event.target.closest(".booking-qr-btn");

    if (qrButton) {
        const bookingId = qrButton.dataset.bookingId;
        const qrResult = bookingDetail.querySelector(
            ".booking-qr-result"
        );

        qrButton.disabled = true;
        qrButton.textContent = "Đang tạo mã QR...";

        try {
            const response = await fetch(
                `${API_BASE}/bookings/${encodeURIComponent(bookingId)}/qr`,
                { method: "POST" }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || `HTTP ${response.status}`);
            }

            if (!data.imageBase64) {
                throw new Error("API không trả về dữ liệu ảnh QR.");
            }

            qrResult.innerHTML = `
                <p>Tạo mã QR thành công!</p>
                <img
                    src="data:image/png;base64,${data.imageBase64}"
                    alt="QR code booking"
                    class="booking-qr-image"
                >
            `;

            qrButton.textContent = "Tạo lại mã QR";
        } catch (error) {
            qrResult.textContent = `Lỗi tạo QR: ${error.message}`;
            qrButton.disabled = false;
            qrButton.textContent = "Thử lại";
        }

        return;
    }

    const button = event.target.closest(".booking-decision-btn");

    if (!button) return;

    // Phần xử lý Approve/Reject cũ giữ nguyên bên dưới.

    const bookingId = button.dataset.bookingId;
    const action = button.dataset.action;

    const approverId = document
        .getElementById("approverId").value.trim();

    const reason = document
        .getElementById("decisionReason").value.trim();

    if (!approverId) {
        alert("Vui lòng nhập mã người duyệt.");
        return;
    }

    if (!confirm(
        action === "APPROVE"
            ? "Bạn có chắc muốn duyệt booking này?"
            : "Bạn có chắc muốn từ chối booking này?"
    )) {
        return;
    }

    const decisionButtons = bookingDetail.querySelectorAll(
        ".booking-decision-btn"
    );

    decisionButtons.forEach(item => item.disabled = true);

    try {
        const response = await fetch(
            `${API_BASE}/bookings/${encodeURIComponent(bookingId)}/approval`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    action,
                    approverId,
                    reason
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || `HTTP ${response.status}`);
        }

        alert(
            `Đã gửi yêu cầu ${action === "APPROVE" ? "duyệt" : "từ chối"} booking.`
        );

        await loadBookings();

    } catch (error) {
        alert(`Không thể xử lý booking: ${error.message}`);

        decisionButtons.forEach(item => item.disabled = false);
        console.error("Booking decision error:", error);
    }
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



// QR Code Verification
const verifyQrBtn = document.getElementById("verifyQrBtn");
const qrVerifyInput = document.getElementById("qrVerifyInput");
const qrVerifyResult = document.getElementById("qrVerifyResult");

verifyQrBtn.addEventListener("click", async () => {
    const qrContent = qrVerifyInput.value.trim();

    qrVerifyResult.replaceChildren();

    if (!qrContent) {
        qrVerifyResult.textContent = "Vui lòng nhập nội dung mã QR.";
        return;
    }

    verifyQrBtn.disabled = true;
    verifyQrBtn.textContent = "Đang xác thực...";

    try {
        const response = await fetch(`${API_BASE}/qr/verify`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ qrContent })
        });

        const data = await response.json();

        const resultBox = document.createElement("div");
        resultBox.className = data.valid
            ? "qr-verify-success"
            : "qr-verify-error";

        const heading = document.createElement("h4");
        heading.textContent = data.valid
            ? "✓ QR HỢP LỆ"
            : "✕ QR KHÔNG HỢP LỆ";

        const message = document.createElement("p");
        message.textContent = data.message || "Không thể xác thực QR.";

        resultBox.append(heading, message);

        if (data.valid && data.booking) {
            const booking = data.booking;

            const details = [
                ["Booking ID", booking.bookingId],
                ["Sinh viên", booking.studentId],
                ["Tài nguyên", booking.resourceId],
                ["Loại tài nguyên", booking.resourceType],
                ["Thời gian bắt đầu", booking.startTime],
                ["Thời gian kết thúc", booking.endTime],
                ["Trạng thái", booking.status]
            ];

            const detailGrid = document.createElement("div");
            detailGrid.className = "qr-verify-details";

            details.forEach(([label, value]) => {
                const item = document.createElement("div");
                item.className = "qr-verify-detail-item";

                const title = document.createElement("span");
                title.textContent = label;

                const content = document.createElement("strong");
                content.textContent = value || "Không có dữ liệu";

                item.append(title, content);
                detailGrid.appendChild(item);
            });

            resultBox.appendChild(detailGrid);
        }

        qrVerifyResult.appendChild(resultBox);

    } catch (error) {
        console.error("QR verification error:", error);

        const errorBox = document.createElement("div");
        errorBox.className = "qr-verify-error";
        errorBox.textContent =
            "Không thể kết nối đến máy chủ xác thực QR.";

        qrVerifyResult.appendChild(errorBox);

    } finally {
        verifyQrBtn.disabled = false;
        verifyQrBtn.textContent = "Xác thực QR";
    }
});
