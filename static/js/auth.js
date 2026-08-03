function initAuthForm(formId, action) {
  const form = document.getElementById(formId);
  const errorBox = document.getElementById("form-error");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorBox.textContent = "";

    const submitBtn = form.querySelector("button[type=submit]");
    const originalText = submitBtn.textContent;
    submitBtn.textContent = "Please wait...";
    submitBtn.disabled = true;

    try {
      const formData = new FormData(form);
      const res = await fetch(action, { method: "POST", body: formData });
      const data = await res.json();

      if (data.success) {
        window.location.href = data.redirect;
      } else {
        errorBox.textContent = data.message || "Something went wrong.";
      }
    } catch (err) {
      errorBox.textContent = "Network error — please try again.";
    } finally {
      submitBtn.textContent = originalText;
      submitBtn.disabled = false;
    }
  });
}
