const emailInput = document.getElementById("emailInput");
const replyInput = document.getElementById("replyInput");
const submitBtn = document.getElementById("submitBtn");
const replyBtn = document.getElementById("replyBtn");
const refreshBtn = document.getElementById("refreshBtn");
const statusFilter = document.getElementById("statusFilter");

const alertArea = document.getElementById("alertArea");
const emptyState = document.getElementById("emptyState");
const tableWrap = document.getElementById("tableWrap");
const ticketTableBody = document.getElementById("ticketTableBody");

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function showAlert(msg, type = "success") {
  alertArea.innerHTML = `<div class="alert alert-${type} mb-0">${escapeHtml(msg)}</div>`;
}

async function fetchTickets(statusValue = "all") {
  const q = statusValue && statusValue !== "all" ? `?status=${encodeURIComponent(statusValue)}` : "";
  const res = await fetch(`/api/tickets${q}`);
  if (!res.ok) throw new Error("Failed to load tickets");
  return await res.json();
}

async function postJson(url, payload) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || "Request failed");
  }

  return await res.json().catch(() => ({}));
}

function statusBadge(status) {
  const s = String(status || "").toLowerCase();
  if (s === "ready") return `<span class="badge text-bg-success">ready</span>`;
  if (s === "waiting_on_customer") return `<span class="badge text-bg-warning text-dark">waiting</span>`;
  if (s === "new") return `<span class="badge text-bg-secondary">new</span>`;
  return `<span class="badge text-bg-secondary">${escapeHtml(status)}</span>`;
}

function renderTickets(tickets) {
  ticketTableBody.innerHTML = "";

  if (!tickets.length) {
    emptyState.style.display = "block";
    tableWrap.classList.add("d-none");
    return;
  }

  emptyState.style.display = "none";
  tableWrap.classList.remove("d-none");

  tickets.forEach((t) => {
    const missing = (t.missing || "").trim() ? t.missing : "-";
    const hasFollowup = (t.follow_up_message || "").trim().length > 0;

    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="fw-semibold">${escapeHtml(t.id)}</td>
      <td class="small text-muted">${escapeHtml(t.created_at)}</td>
      <td>${statusBadge(t.status)}</td>
      <td style="min-width: 180px;">${escapeHtml(missing)}</td>
      <td>${escapeHtml(t.customer_name)}</td>
      <td>${escapeHtml(t.customer_email)}</td>
      <td style="min-width: 240px;">${escapeHtml(t.product)}</td>
      <td>${escapeHtml(t.quantity)}</td>
      <td style="min-width: 220px; white-space: pre-wrap;">${escapeHtml(t.delivery_location)}</td>
      <td style="min-width: 160px;">${escapeHtml(t.delivery_timeline)}</td>
      <td>${escapeHtml(t.budget)}</td>
      <td>
        ${hasFollowup ? `<button class="btn btn-sm btn-outline-secondary" data-ticket-id="${t.id}">View</button>` : "-"}
      </td>
    `;
    ticketTableBody.appendChild(tr);

    if (hasFollowup) {
      const tr2 = document.createElement("tr");
      tr2.className = "d-none";
      tr2.setAttribute("data-followup-for", t.id);
      tr2.innerHTML = `
        <td colspan="12">
          <div class="border rounded p-3 bg-white">
            <div class="fw-semibold mb-2">Follow-up Email Template</div>
            <pre class="mb-0" style="white-space: pre-wrap; word-break: break-word;">${escapeHtml(t.follow_up_message)}</pre>
          </div>
        </td>
      `;
      ticketTableBody.appendChild(tr2);
    }
  });

  ticketTableBody.querySelectorAll("button[data-ticket-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.getAttribute("data-ticket-id");
      const followRow = ticketTableBody.querySelector(`tr[data-followup-for="${id}"]`);
      if (!followRow) return;

      followRow.classList.toggle("d-none");
      btn.textContent = followRow.classList.contains("d-none") ? "View" : "Hide";
    });
  });
}

async function refresh() {
  const status = statusFilter.value;
  const tickets = await fetchTickets(status);
  renderTickets(tickets);
}

// --- Events ---
submitBtn.addEventListener("click", async () => {
  const email = emailInput.value.trim();
  if (!email) return showAlert("Paste an email first", "warning");

  submitBtn.disabled = true;
  try {
    await postJson("/api/tickets", { raw_email: email });
    emailInput.value = "";
    await refresh();
    showAlert("Ticket created and processed.", "success");
  } catch (e) {
    showAlert(e.message || "Error", "danger");
  } finally {
    submitBtn.disabled = false;
  }
});

replyBtn.addEventListener("click", async () => {
  const reply = replyInput.value.trim();
  if (!reply) return showAlert("Paste a reply email first", "warning");

  replyBtn.disabled = true;
  try {
    await postJson("/api/tickets/reply", { raw_email: reply });
    replyInput.value = "";
    await refresh();
    showAlert("Reply processed. Ticket updated.", "success");
  } catch (e) {
    showAlert(e.message || "Error", "danger");
  } finally {
    replyBtn.disabled = false;
  }
});

refreshBtn.addEventListener("click", async () => {
  try {
    await refresh();
  } catch (e) {
    showAlert(e.message || "Could not refresh", "danger");
  }
});

statusFilter.addEventListener("change", async () => {
  try {
    await refresh();
  } catch (e) {
    showAlert(e.message || "Could not apply filter", "danger");
  }
});

// Initial load
(async () => {
  try {
    await refresh();
  } catch {
    showAlert("Backend not reachable", "warning");
  }
})();
