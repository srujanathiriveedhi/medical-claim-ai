// frontend/app.js

const API = "http://127.0.0.1:8000";
let token = localStorage.getItem("token") || null;
let currentUser = localStorage.getItem("username") || null;

// ── ON LOAD ──────────────────────────────────
window.onload = () => {
  if (token) {
    showDashboard();
  }
};

// ── TAB SWITCHING ─────────────────────────────
function showTab(tab) {
  document.getElementById("login-tab").style.display    = tab === "login" ? "block" : "none";
  document.getElementById("register-tab").style.display = tab === "register" ? "block" : "none";
  document.querySelectorAll(".tab-btn").forEach((b, i) => {
    b.classList.toggle("active", (tab === "login" && i === 0) || (tab === "register" && i === 1));
  });
}

function showPage(page) {
  document.getElementById("page-submit").style.display  = page === "submit"  ? "block" : "none";
  document.getElementById("page-history").style.display = page === "history" ? "block" : "none";
  document.querySelectorAll(".page-tab").forEach((b, i) => {
    b.classList.toggle("active", (page === "submit" && i === 0) || (page === "history" && i === 1));
  });
  if (page === "history") loadHistory();
}

// ── AUTH ─────────────────────────────────────
async function register() {
  const username = document.getElementById("reg-username").value.trim();
  const email    = document.getElementById("reg-email").value.trim();
  const password = document.getElementById("reg-password").value.trim();
  const role     = document.getElementById("reg-role").value;

  document.getElementById("register-error").textContent = "";
  document.getElementById("register-msg").textContent   = "";

  if (!username || !email || !password) {
    document.getElementById("register-error").textContent = "All fields are required.";
    return;
  }

  try {
    const res = await fetch(`${API}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, email, password, role })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Registration failed");
    document.getElementById("register-msg").textContent = "Registered successfully! Please login.";
    setTimeout(() => showTab("login"), 1500);
  } catch (e) {
    document.getElementById("register-error").textContent = e.message;
  }
}

async function login() {
  const username = document.getElementById("login-username").value.trim();
  const password = document.getElementById("login-password").value.trim();
  document.getElementById("login-error").textContent = "";

  if (!username || !password) {
    document.getElementById("login-error").textContent = "Username and password required.";
    return;
  }

  try {
    const res = await fetch(`${API}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Login failed");

    token = data.access_token;
    currentUser = username;
    localStorage.setItem("token", token);
    localStorage.setItem("username", username);
    showDashboard();
  } catch (e) {
    document.getElementById("login-error").textContent = e.message;
  }
}

function logout() {
  token = null;
  currentUser = null;
  localStorage.removeItem("token");
  localStorage.removeItem("username");
  document.getElementById("auth-section").style.display = "block";
  document.getElementById("main-section").style.display = "none";
  document.getElementById("btn-logout").style.display   = "none";
  document.getElementById("nav-username").textContent   = "";
}

function showDashboard() {
  document.getElementById("auth-section").style.display = "none";
  document.getElementById("main-section").style.display = "block";
  document.getElementById("btn-logout").style.display   = "inline-block";
  document.getElementById("nav-username").textContent   = `👤 ${currentUser}`;
}

// ── SUBMIT CLAIM ─────────────────────────────
async function submitClaim() {
  document.getElementById("submit-error").textContent = "";
  document.getElementById("result-card").style.display = "none";

  const payload = {
    age:                  parseInt(document.getElementById("age").value),
    gender:               document.getElementById("gender").value,
    diagnosis_code:       document.getElementById("diagnosis_code").value,
    procedure_code:       document.getElementById("procedure_code").value,
    claim_amount:         parseFloat(document.getElementById("claim_amount").value),
    policy_coverage:      parseFloat(document.getElementById("policy_coverage").value),
    hospital_type:        document.getElementById("hospital_type").value,
    admission_type:       document.getElementById("admission_type").value,
    previous_claim_count: parseInt(document.getElementById("previous_claim_count").value)
  };

  // Client-side validation
  for (const [key, val] of Object.entries(payload)) {
    if (val === "" || val === null || val === undefined) {
      document.getElementById("submit-error").textContent =
        "Insufficient data to evaluate this claim. Please fill all fields.";
      return;
    }
    if (typeof val === "number" && isNaN(val)) {
      document.getElementById("submit-error").textContent =
        "Insufficient data to evaluate this claim. Please fill all fields.";
      return;
    }
    if (typeof val === "string" && val.trim() === "") {
      document.getElementById("submit-error").textContent =
        "Insufficient data to evaluate this claim. Please fill all fields.";
      return;
    }
  }

  try {
    const res = await fetch(`${API}/claims/submit`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
      },
      body: JSON.stringify(payload)
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Submission failed");

    displayResult(data);
  } catch (e) {
    document.getElementById("submit-error").textContent = e.message;
  }
}

function displayResult(data) {
  const card = document.getElementById("result-card");
  card.style.display = "block";

  // Status badge
  const statusEl = document.getElementById("res-status");
  statusEl.textContent = data.claim_status;
  statusEl.className = "badge";
  if (data.claim_status === "Approved")       statusEl.classList.add("badge-approved");
  else if (data.claim_status === "Rejected")  statusEl.classList.add("badge-rejected");
  else                                         statusEl.classList.add("badge-manual");

  // Fraud badge
  const fraudEl = document.getElementById("res-fraud");
  fraudEl.textContent = data.fraud_risk;
  fraudEl.className = "badge";
  if (data.fraud_risk === "High")        fraudEl.classList.add("badge-high");
  else if (data.fraud_risk === "Medium") fraudEl.classList.add("badge-medium");
  else                                    fraudEl.classList.add("badge-low");

  // Confidence
  const pct = Math.round(data.confidence_score * 100);
  document.getElementById("res-conf-bar").style.width  = pct + "%";
  document.getElementById("res-confidence").textContent = pct + "%";

  // Explanation & Claim ID
  document.getElementById("res-explanation").textContent = data.explanation;
  document.getElementById("res-claim-id").textContent    = data.claim_id;

  card.scrollIntoView({ behavior: "smooth" });
}

// ── CLAIM HISTORY ────────────────────────────
async function loadHistory() {
  const wrap = document.getElementById("history-table-wrap");
  wrap.innerHTML = '<p class="loading-text">Loading claims...</p>';

  try {
    const res = await fetch(`${API}/claims/history`, {
      headers: { "Authorization": `Bearer ${token}` }
    });
    const claims = await res.json();
    if (!res.ok) throw new Error("Failed to load history");

    if (claims.length === 0) {
      wrap.innerHTML = '<p class="no-claims">No claims submitted yet.</p>';
      return;
    }

    let html = `
      <table class="history-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Date</th>
            <th>Claim Amount</th>
            <th>Coverage</th>
            <th>Status</th>
            <th>Fraud Risk</th>
            <th>Confidence</th>
          </tr>
        </thead>
        <tbody>
    `;

    claims.forEach(c => {
      const date = new Date(c.submitted_at).toLocaleDateString("en-IN");
      const statusClass = c.claim_status === "Approved" ? "badge-approved"
                        : c.claim_status === "Rejected" ? "badge-rejected"
                        : "badge-manual";
      const fraudClass  = c.fraud_risk === "High"   ? "badge-high"
                        : c.fraud_risk === "Medium" ? "badge-medium"
                        : "badge-low";
      const conf = c.confidence_score
        ? Math.round(c.confidence_score * 100) + "%" : "N/A";

      html += `
        <tr>
          <td>#${c.id}</td>
          <td>${date}</td>
          <td>₹${c.claim_amount.toLocaleString("en-IN")}</td>
          <td>₹${c.policy_coverage.toLocaleString("en-IN")}</td>
          <td><span class="badge ${statusClass}">${c.claim_status}</span></td>
          <td><span class="badge ${fraudClass}">${c.fraud_risk}</span></td>
          <td>${conf}</td>
        </tr>
      `;
    });

    html += "</tbody></table>";
    wrap.innerHTML = html;

  } catch (e) {
    wrap.innerHTML = `<p class="error-msg">${e.message}</p>`;
  }
}