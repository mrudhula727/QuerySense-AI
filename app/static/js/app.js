// QuerySense AI Frontend API Client Helper (SRS IR-2)
async function apiRequest(path, options = {}) {
    const response = await fetch(path, {
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        ...options,
    });
    return response.json();
}
