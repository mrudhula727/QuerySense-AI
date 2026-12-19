// QuerySense AI shared frontend utilities (SRS IR-2, NFR-4 XSS protection)

function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function showAlert(message, type = "ok") {
    const el = document.getElementById("global-alert");
    if (!el) return;
    el.className = `alert ${type === "err" ? "err" : "ok"}`;
    el.textContent = message;
    el.classList.remove("hidden");
    setTimeout(() => el.classList.add("hidden"), 6000);
}

async function apiRequest(path, options = {}) {
    const headers = options.body instanceof FormData
        ? (options.headers || {})
        : { "Content-Type": "application/json", ...(options.headers || {}) };
    const response = await fetch(path, { ...options, headers });
    let data = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
        data = await response.json();
    } else {
        const text = await response.text();
        if (!response.ok) {
            throw new Error(`Request failed (${response.status}): ${text.slice(0, 120) || response.statusText}`);
        }
        throw new Error("Unexpected non-JSON response from server.");
    }
    if (!response.ok || !data || !data.success) {
        const msg = data?.error?.message || `Request failed (${response.status})`;
        throw new Error(msg);
    }
    return data.data;
}

function statusBadge(status) {
    const s = String(status || "");
    if (s === "Resolved" || s === "Closed" || s === "active" || s === "sent") return `<span class="badge ok">${escapeHtml(s)}</span>`;
    if (s === "Escalated" || s === "Critical" || s === "suspended" || s === "failed") return `<span class="badge danger">${escapeHtml(s)}</span>`;
    if (s === "Waiting for Customer" || s === "High" || s === "pending") return `<span class="badge warn">${escapeHtml(s)}</span>`;
    return `<span class="badge info">${escapeHtml(s)}</span>`;
}

async function loadSessionHeader() {
    const pill = document.getElementById("session-pill");
    const loginLink = document.getElementById("nav-login-link");
    try {
        const user = await apiRequest("/api/v1/auth/me");
        window.CURRENT_USER = user;
        if (user && pill) {
            pill.innerHTML = `<span>${escapeHtml(user.full_name)} (${escapeHtml(user.role)} · ${escapeHtml(user.tenant_code || "PLATFORM")})</span>
                <button type="button" class="small secondary" id="logout-btn">Logout</button>`;
            pill.classList.remove("hidden");
            if (loginLink) loginLink.classList.add("hidden");
            document.getElementById("logout-btn").addEventListener("click", async () => {
                try {
                    await apiRequest("/api/v1/auth/logout", { method: "POST" });
                    window.location.href = "/login";
                } catch (err) {
                    showAlert(err.message || "Logout failed. Please try again.", "err");
                }
            });
        } else {
            if (pill) pill.classList.add("hidden");
            if (loginLink) loginLink.classList.remove("hidden");
        }
        return user;
    } catch {
        window.CURRENT_USER = null;
        return null;
    }
}

document.addEventListener("DOMContentLoaded", loadSessionHeader);
