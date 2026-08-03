function initPredictForm(action, initialRecent) {
  const form = document.getElementById("predict-form");
  const errorBox = document.getElementById("form-error");
  const emptyState = document.getElementById("result-empty");
  const filledState = document.getElementById("result-filled");

  // Discount toggle buttons
  const toggleBtns = document.querySelectorAll(".toggle-btn");
  const discountInput = form.querySelector('input[name="discount"]');
  toggleBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      toggleBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      discountInput.value = btn.dataset.value;
    });
  });

  renderRecent(initialRecent || []);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorBox.textContent = "";

    const submitBtn = form.querySelector("button[type=submit]");
    const originalText = submitBtn.textContent;
    submitBtn.textContent = "Predicting...";
    submitBtn.disabled = true;

    try {
      const formData = new FormData(form);
      const res = await fetch(action, { method: "POST", body: formData });
      const data = await res.json();

      if (!data.success) {
        errorBox.textContent = data.message || "Something went wrong.";
        return;
      }
      showResult(data);
    } catch (err) {
      errorBox.textContent = "Network error — please try again.";
    } finally {
      submitBtn.textContent = originalText;
      submitBtn.disabled = false;
    }
  });

  function showResult(data) {
    emptyState.style.display = "none";
    filledState.style.display = "block";

    animateValue("clv-value", data.clv);

    const badge = document.getElementById("tier-badge");
    badge.textContent = data.tier;
    badge.className = "tier-badge " + data.tier;

    const pct = Math.min((data.clv / 2500) * 100, 100);
    document.getElementById("scale-fill").style.width = pct + "%";

    document.getElementById("stat-tier").textContent = data.tier;
    const fd = new FormData(form);
    document.getElementById("stat-items").textContent = fd.get("items");
    document.getElementById("stat-rating").textContent = parseFloat(fd.get("rating")).toFixed(1) + "★";
    document.getElementById("stat-days").textContent = fd.get("days") + "d";

    document.getElementById("result-msg").textContent = data.message;

    renderRecent(data.recent || []);
  }

  function animateValue(id, target) {
    const el = document.getElementById(id);
    const start = 0;
    const duration = 600;
    const startTime = performance.now();

    function tick(now) {
      const progress = Math.min((now - startTime) / duration, 1);
      const value = start + (target - start) * progress;
      el.textContent = value.toFixed(2);
      if (progress < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  function renderRecent(list) {
    const ul = document.getElementById("recent-list");
    ul.innerHTML = "";
    if (!list.length) {
      ul.innerHTML = '<li style="border:none;color:#5b6478">No predictions yet</li>';
      return;
    }
    list.forEach((r) => {
      const li = document.createElement("li");
      li.innerHTML = `<span>${r.time} · ${r.tier}</span><span>$${r.clv.toFixed(2)}</span>`;
      ul.appendChild(li);
    });
  }
}
