// Shared front-end behavior across all pages.
document.addEventListener("DOMContentLoaded", () => {
  // Highlight the active sidebar link based on current path
  const links = document.querySelectorAll(".sidebar a.nav-link");
  links.forEach((link) => {
    if (link.getAttribute("href") === window.location.pathname) {
      link.classList.add("active");
    }
  });

  // Auto-dismiss alerts after 5 seconds
  document.querySelectorAll(".alert").forEach((alert) => {
    setTimeout(() => {
      alert.classList.remove("show");
    }, 5000);
  });
});
