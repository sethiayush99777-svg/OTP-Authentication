// Base URL of the Flask backend
const API_BASE = (window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost")
  ? "http://127.0.0.1:5000"
  : "/api";

const msgEl = document.getElementById("msg");

function showMessage(text, type) {
  if (!msgEl) return;
  msgEl.textContent = text;
  msgEl.className = "message " + (type || "");
}

// ---------- SIGNUP PAGE ----------
const signupForm = document.getElementById("signupForm");
if (signupForm) {
  signupForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = document.getElementById("name").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value.trim();
    const confirmPassword = document.getElementById("confirmPassword").value.trim();
    const btn = document.getElementById("signupBtn");

    showMessage("", "");

    if (password !== confirmPassword) {
      showMessage("Passwords do not match", "error");
      return;
    }

    btn.disabled = true;
    btn.textContent = "Creating...";

    try {
      const res = await fetch(`${API_BASE}/signup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, password }),
      });
      const data = await res.json();

      if (data.success) {
        showMessage("Account created! Redirecting to login...", "success");
        setTimeout(() => (window.location.href = "index.html"), 900);
      } else {
        showMessage(data.message || "Could not create account", "error");
      }
    } catch (err) {
      showMessage("Could not reach the server. Is the Flask backend running?", "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Create account";
    }
  });
}

// ---------- LOGIN PAGE ----------
const loginForm = document.getElementById("loginForm");
if (loginForm) {
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value.trim();
    const btn = document.getElementById("loginBtn");

    btn.disabled = true;
    btn.textContent = "Sending...";
    showMessage("", "");

    try {
      const res = await fetch(`${API_BASE}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json();

      if (data.success) {
        sessionStorage.setItem("otp_email", email);
        window.location.href = "otp.html";
      } else {
        showMessage(data.message || "Login failed", "error");
      }
    } catch (err) {
      showMessage("Could not reach the server. Is the Flask backend running?", "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Send OTP";
    }
  });
}

// ---------- OTP PAGE ----------
const otpForm = document.getElementById("otpForm");
if (otpForm) {
  const email = sessionStorage.getItem("otp_email");
  const emailDisplay = document.getElementById("emailDisplay");
  if (emailDisplay) emailDisplay.textContent = email || "your email";

  if (!email) {
    window.location.href = "index.html";
  }

  otpForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const otp = document.getElementById("otp").value.trim();
    const btn = document.getElementById("verifyBtn");

    btn.disabled = true;
    btn.textContent = "Verifying...";
    showMessage("", "");

    try {
      const res = await fetch(`${API_BASE}/verify-otp`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, otp }),
      });
      const data = await res.json();

      if (data.success) {
        if (data.name) sessionStorage.setItem("otp_name", data.name);
        showMessage("Success! Redirecting...", "success");
        setTimeout(() => (window.location.href = "success.html"), 700);
      } else {
        showMessage(data.message || "Invalid OTP", "error");
      }
    } catch (err) {
      showMessage("Could not reach the server. Is the Flask backend running?", "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Verify & Login";
    }
  });

  const resendBtn = document.getElementById("resendBtn");
  if (resendBtn) {
    resendBtn.addEventListener("click", async () => {
      resendBtn.disabled = true;
      resendBtn.textContent = "Sending...";
      try {
        const res = await fetch(`${API_BASE}/resend-otp`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email }),
        });
        const data = await res.json();
        showMessage(data.message || "", data.success ? "success" : "error");
      } catch (err) {
        showMessage("Could not reach the server.", "error");
      } finally {
        resendBtn.disabled = false;
        resendBtn.textContent = "Resend code";
      }
    });
  }
}
