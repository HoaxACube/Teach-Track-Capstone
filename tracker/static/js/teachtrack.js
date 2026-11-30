document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("sidebar");
  const dateEl = document.getElementById("todayDate");
  if (dateEl) {
    dateEl.textContent = new Intl.DateTimeFormat("en-US", {
      weekday: "long", month: "long", day: "numeric"
    }).format(new Date()).toUpperCase();
  }
  document.getElementById("menuToggle")?.addEventListener("click", () => {
    sidebar.classList.toggle("open");
  });
});