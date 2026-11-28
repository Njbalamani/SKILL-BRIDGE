/* SkillBridge interactions: navigation, charts, timers, animations and widgets. */
(function () {
  "use strict";

  const ready = (fn) => document.readyState !== "loading" ? fn() : document.addEventListener("DOMContentLoaded", fn);

  ready(() => {
    const sidebar = document.querySelector(".sidebar");
    const toggle = document.querySelector(".menu-toggle");
    if (toggle && sidebar) {
      toggle.addEventListener("click", () => {
        const open = sidebar.classList.toggle("open");
        toggle.setAttribute("aria-expanded", String(open));
      });
      document.addEventListener("click", (event) => {
        if (window.innerWidth <= 900 && sidebar.classList.contains("open") &&
            !sidebar.contains(event.target) && !toggle.contains(event.target)) {
          sidebar.classList.remove("open");
          toggle.setAttribute("aria-expanded", "false");
        }
      });
    }

    document.querySelectorAll("[data-confirm]").forEach((element) => {
      element.addEventListener("click", (event) => {
        if (!window.confirm(element.dataset.confirm || "Are you sure?")) event.preventDefault();
      });
    });

    document.querySelectorAll("[data-autosubmit]").forEach((element) => {
      element.addEventListener("change", () => element.closest("form")?.submit());
    });

    document.querySelectorAll(".tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        const group = tab.closest(".tabs");
        group?.querySelectorAll(".tab").forEach((item) => {
          item.classList.remove("active");
          item.setAttribute("aria-selected", "false");
        });
        tab.classList.add("active");
        tab.setAttribute("aria-selected", "true");
        const target = document.querySelector(tab.dataset.target);
        if (target) {
          document.querySelectorAll("[data-tab-panel]").forEach((panel) => panel.style.display = "none");
          target.style.display = "block";
        }
      });
    });

    document.querySelectorAll(".toast").forEach((toast) => {
      setTimeout(() => {
        toast.style.opacity = "0";
        setTimeout(() => toast.remove(), 300);
      }, 5000);
    });

    initCharts();
    initTimer();
    initAnimations();
  });

  function palette() {
    return { purple: "#7c5cff", blue: "#3b82f6", cyan: "#22d3ee", green: "#34d399", amber: "#fbbf24", red: "#fb7185" };
  }

  function initCharts() {
    if (typeof Chart === "undefined") return;
    Chart.defaults.color = "#9aa5c8";
    Chart.defaults.font.family = "Inter, Segoe UI, sans-serif";
    Chart.defaults.borderColor = "rgba(151,163,214,0.12)";

    document.querySelectorAll("[data-chart]").forEach((canvas) => {
      let data;
      try { data = JSON.parse(canvas.dataset.chart); } catch (error) { return; }
      const type = canvas.dataset.type || "bar";
      const colors = palette();
      const datasets = Array.isArray(data.datasets) ? data.datasets : [{
        label: data.label || "Score",
        data: data.values || [],
        backgroundColor: (canvas.dataset.gradient === "true")
          ? Object.values(colors).slice(0, Math.max(1, (data.values || []).length))
          : (type === "line" ? colors.purple : [colors.purple, colors.blue, colors.cyan, colors.green, colors.amber, colors.red]),
        borderColor: colors.purple,
        borderWidth: 2,
        borderRadius: 8,
        tension: 0.35,
        fill: type === "line",
      }];
      new Chart(canvas, {
        type,
        data: { labels: data.labels || [], datasets },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: datasets.length > 1, position: "bottom" } },
          scales: type === "doughnut" || type === "pie" ? {} : {
            y: { beginAtZero: true, grid: { color: "rgba(151,163,214,0.08)" } },
            x: { grid: { display: false } },
          },
        },
      });
    });
  }

  function initTimer() {
    const timer = document.querySelector("[data-deadline]");
    if (!timer) return;
    const deadline = new Date(Number(timer.dataset.deadline));
    const form = timer.closest("form");
    const update = () => {
      const seconds = Math.max(0, Math.floor((deadline - new Date()) / 1000));
      const minutes = String(Math.floor(seconds / 60)).padStart(2, "0");
      const remainder = String(seconds % 60).padStart(2, "0");
      timer.textContent = `${minutes}:${remainder}`;
      if (seconds === 0 && form) form.submit();
    };
    update();
    setInterval(update, 1000);
  }

  function initAnimations() {
    if (typeof gsap === "undefined" || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    gsap.from(".stat-card", { y: 18, opacity: 0, duration: .55, stagger: .07, ease: "power2.out" });
    gsap.from(".page-head", { y: -10, opacity: 0, duration: .4 });
    gsap.from(".hero h1, .hero p.lead, .hero-actions", { y: 24, opacity: 0, duration: .7, stagger: .12, ease: "power3.out" });
  }
})();
