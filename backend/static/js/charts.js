// Fetches /api/dashboard/chart-data and renders the four analytics charts.
document.addEventListener("DOMContentLoaded", async () => {
  const res = await fetch("/api/dashboard/chart-data");
  if (!res.ok) return;
  const data = await res.json();

  const gridColor = "rgba(255,255,255,0.08)";
  const textColor = "#9a9db0";
  Chart.defaults.color = textColor;
  Chart.defaults.borderColor = gridColor;

  new Chart(document.getElementById("scoreChart"), {
    type: "bar",
    data: {
      labels: data.resume_score_distribution.labels,
      datasets: [{
        label: "Candidates",
        data: data.resume_score_distribution.values,
        backgroundColor: "#7c5cff",
      }],
    },
    options: { plugins: { legend: { display: false } } },
  });

  new Chart(document.getElementById("skillsChart"), {
    type: "bar",
    data: {
      labels: data.top_skills.labels,
      datasets: [{
        label: "Mentions",
        data: data.top_skills.values,
        backgroundColor: "#22d3ee",
      }],
    },
    options: { indexAxis: "y", plugins: { legend: { display: false } } },
  });

  new Chart(document.getElementById("expChart"), {
    type: "doughnut",
    data: {
      labels: data.experience_distribution.labels,
      datasets: [{
        data: data.experience_distribution.values,
        backgroundColor: ["#7c5cff", "#22d3ee", "#34d399", "#fbbf24", "#f87171"],
      }],
    },
  });

  new Chart(document.getElementById("statusChart"), {
    type: "pie",
    data: {
      labels: data.status_breakdown.labels,
      datasets: [{
        data: data.status_breakdown.values,
        backgroundColor: ["#fbbf24", "#34d399", "#f87171"],
      }],
    },
  });
});
