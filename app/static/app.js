let currentJobId = null;
let currentFeatureTree = [];
let chatSocket = null;
let pollTimer = null;
let reconnectTimer = null;
let renderedLogCount = 0;
let previewUrl = null;

const supportedExtensions = new Set(["png", "jpg", "jpeg"]);

function logToTerminal(message, type = "info") {
    const terminal = document.getElementById("terminal-logs");
    if (!terminal) return;

    const line = document.createElement("span");
    line.className = `log-line ${type}`;
    line.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
    terminal.appendChild(line);
    terminal.scrollTop = terminal.scrollHeight;
}

function appendChatMessage(sender, text) {
    const container = document.getElementById("chat-messages");
    if (!container) return;

    const message = document.createElement("div");
    message.className = `chat-msg ${sender}`;
    message.textContent = text;
    container.appendChild(message);
    container.scrollTop = container.scrollHeight;
}

function initChatSocket() {
    if (chatSocket && [WebSocket.OPEN, WebSocket.CONNECTING].includes(chatSocket.readyState)) return;

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    chatSocket = new WebSocket(`${protocol}//${window.location.host}/ws/chat`);
    chatSocket.onopen = () => logToTerminal("Chat connection established.", "system");
    chatSocket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === "chat") appendChatMessage("assistant", data.message);
    };
    chatSocket.onclose = () => {
        logToTerminal("Chat connection closed. Retrying...", "warning");
        clearTimeout(reconnectTimer);
        reconnectTimer = setTimeout(initChatSocket, 3000);
    };
    chatSocket.onerror = () => logToTerminal("Chat connection error.", "error");
}

function sendChatMessage() {
    const input = document.getElementById("chat-input");
    const text = input?.value.trim();
    if (!text) return;

    appendChatMessage("user", text);
    if (chatSocket?.readyState === WebSocket.OPEN) {
        chatSocket.send(JSON.stringify({ message: text, job_id: currentJobId || "" }));
    } else {
        logToTerminal("Chat is reconnecting. Please retry in a moment.", "warning");
    }
    input.value = "";
}

function initUpload() {
    const dropzone = document.getElementById("blueprint-viewer");
    const fileInput = document.getElementById("file-upload");
    if (!dropzone || !fileInput) return;

    dropzone.addEventListener("click", () => fileInput.click());
    dropzone.addEventListener("dragover", (event) => {
        event.preventDefault();
        dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (event) => {
        event.preventDefault();
        dropzone.classList.remove("dragover");
        if (event.dataTransfer.files.length) handleFileUpload(event.dataTransfer.files[0]);
    });
    fileInput.addEventListener("change", () => {
        if (fileInput.files.length) handleFileUpload(fileInput.files[0]);
        fileInput.value = "";
    });
}

function showBlueprintPreview(file) {
    const image = document.getElementById("blueprint-img");
    const placeholder = document.getElementById("upload-prompt");
    if (!image || !placeholder) return;

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(file);
    image.src = previewUrl;
    image.style.display = "block";
    placeholder.style.display = "none";
}

async function handleFileUpload(file) {
    const extension = file.name.split(".").pop().toLowerCase();
    if (!supportedExtensions.has(extension)) {
        logToTerminal("Use a PNG or JPEG blueprint image.", "error");
        return;
    }

    clearInterval(pollTimer);
    renderedLogCount = 0;
    currentFeatureTree = [];
    renderFeatureTree([]);
    logToTerminal(`Uploading ${file.name}...`, "info");

    const formData = new FormData();
    formData.append("file", file);
    try {
        const response = await fetch("/api/upload", { method: "POST", body: formData });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Upload failed");

        currentJobId = data.job_id;
        showBlueprintPreview(file);
        logToTerminal(`Upload complete. Job ${currentJobId.slice(0, 8)} created.`, "info");
        await triggerPipeline(currentJobId);
    } catch (error) {
        logToTerminal(`Upload failed: ${error.message}`, "error");
    }
}

async function triggerPipeline(jobId) {
    const enableVlm = document.getElementById("enable-vlm")?.checked || false;
    logToTerminal(enableVlm ? "Starting reconstruction with one VLM pass." : "Starting local-first reconstruction.", "info");
    try {
        const response = await fetch(`/api/generate/${jobId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ enable_vlm: enableVlm })
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Pipeline start failed");
        pollJobStatus(jobId);
    } catch (error) {
        logToTerminal(`Pipeline start failed: ${error.message}`, "error");
    }
}

function syncLogs(job) {
    const newLogs = job.logs.slice(renderedLogCount);
    newLogs.forEach((message) => logToTerminal(message, job.status === "failed" ? "error" : "info"));
    renderedLogCount = job.logs.length;
}

function pollJobStatus(jobId) {
    clearInterval(pollTimer);
    const poll = async () => {
        try {
            const response = await fetch(`/api/jobs/${jobId}`);
            const job = await response.json();
            if (!response.ok) throw new Error(job.detail || "Status request failed");
            syncLogs(job);

            if (job.status === "completed") {
                clearInterval(pollTimer);
                currentFeatureTree = job.features || [];
                renderFeatureTree(currentFeatureTree);
                updateExportOptions(job.outputs || {});
                if (job.outputs?.stl) {
                    loadSTLModel(`/api/export/${jobId}/stl`);
                } else {
                    logToTerminal("Editable CadQuery script is ready. STL is available when CadQuery is installed.", "warning");
                }
                logToTerminal("CAD reconstruction complete.", "success");
            } else if (job.status === "failed") {
                clearInterval(pollTimer);
                logToTerminal(job.error || "CAD reconstruction failed.", "error");
            }
        } catch (error) {
            clearInterval(pollTimer);
            logToTerminal(`Status polling failed: ${error.message}`, "error");
        }
    };
    poll();
    pollTimer = setInterval(poll, 1000);
}

function renderFeatureTree(features) {
    const tree = document.getElementById("feature-tree");
    if (!tree) return;
    tree.replaceChildren();

    if (!features.length) {
        const empty = document.createElement("div");
        empty.className = "tree-item disabled";
        empty.textContent = "No model generated.";
        tree.appendChild(empty);
        return;
    }

    features.forEach((feature) => {
        const node = document.createElement("button");
        node.type = "button";
        node.className = "tree-node";
        node.textContent = feature.type;
        node.addEventListener("click", () => selectFeatureNode(feature, node));
        tree.appendChild(node);
    });
}

function selectFeatureNode(feature, element) {
    document.querySelectorAll(".tree-node").forEach((node) => node.classList.remove("selected"));
    element.classList.add("selected");
    const panel = document.getElementById("properties-panel");
    if (!panel) return;
    panel.replaceChildren();

    Object.entries(feature.parameters).forEach(([key, value]) => {
        const row = document.createElement("div");
        row.className = "prop-row";
        const label = document.createElement("span");
        const detail = document.createElement("span");
        label.textContent = key;
        detail.textContent = Array.isArray(value) ? value.join(", ") : value;
        row.append(label, detail);
        panel.appendChild(row);
    });
}

function updateExportOptions(outputs) {
    const select = document.getElementById("export-format");
    if (!select) return;
    select.replaceChildren();
    Object.keys(outputs).sort().forEach((format) => {
        const option = document.createElement("option");
        option.value = format;
        option.textContent = `${format.toUpperCase()} (.${format})`;
        select.appendChild(option);
    });
}

document.getElementById("btn-export")?.addEventListener("click", () => {
    if (!currentJobId) {
        logToTerminal("No completed CAD model is available to export.", "warning");
        return;
    }
    const format = document.getElementById("export-format").value;
    window.location.href = `/api/export/${currentJobId}/${format}`;
});

document.getElementById("btn-connect-autocad")?.addEventListener("click", async () => {
    logToTerminal("Connecting to AutoCAD...", "info");
    const indicator = document.getElementById("autocad-indicator");
    const statusText = document.getElementById("autocad-status-text");
    const syncButton = document.getElementById("btn-sync-autocad");
    try {
        const response = await fetch("/api/plugins/autocad/connect", { method: "POST" });
        const data = await response.json();
        if (!response.ok || data.status !== "success") throw new Error(data.message || "Connection failed");
        indicator.style.backgroundColor = "var(--success)";
        statusText.textContent = "Connected";
        statusText.style.color = "var(--success)";
        syncButton.disabled = false;
        logToTerminal(data.message, "success");
    } catch (error) {
        indicator.style.backgroundColor = "var(--error)";
        statusText.textContent = "Error";
        statusText.style.color = "var(--error)";
        syncButton.disabled = true;
        logToTerminal(`AutoCAD connection failed: ${error.message}`, "error");
    }
});

document.getElementById("btn-sync-autocad")?.addEventListener("click", async () => {
    try {
        const response = await fetch("/api/plugins/autocad/sync", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ features: currentFeatureTree })
        });
        const data = await response.json();
        if (!response.ok || data.status !== "success") throw new Error(data.message || "Sync failed");
        logToTerminal(data.message, "success");
    } catch (error) {
        logToTerminal(`AutoCAD sync failed: ${error.message}`, "error");
    }
});

document.getElementById("btn-send")?.addEventListener("click", sendChatMessage);
document.getElementById("chat-input")?.addEventListener("keydown", (event) => {
    if (event.key === "Enter") sendChatMessage();
});

window.addEventListener("DOMContentLoaded", () => {
    initChatSocket();
    initUpload();
});
