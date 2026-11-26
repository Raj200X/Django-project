(() => {
  const updateCountdown = (element) => {
    const target = new Date(element.dataset.target).getTime();
    if (!Number.isFinite(target)) return;
    const distance = Math.max(0, target - Date.now());
    const days = Math.floor(distance / 86400000);
    const hours = Math.floor((distance % 86400000) / 3600000);
    const minutes = Math.floor((distance % 3600000) / 60000);
    element.querySelector("[data-days]").textContent = days;
    element.querySelector("[data-hours]").textContent = String(hours).padStart(2, "0");
    element.querySelector("[data-minutes]").textContent = String(minutes).padStart(2, "0");
    if (distance === 0) {
      const refresh = document.createElement("p");
      refresh.className = "field-help";
      refresh.textContent = "The reveal is ready. Refresh this page to open it.";
      if (!element.nextElementSibling?.matches(".field-help")) element.after(refresh);
    }
  };
  document.querySelectorAll("[data-countdown]").forEach((element) => {
    updateCountdown(element);
    window.setInterval(() => updateCountdown(element), 60000);
  });

  document.querySelectorAll("[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  const revealList = document.querySelector("[data-reveal-list]");
  const skipReveal = document.querySelector("[data-skip-reveal]");
  if (revealList) {
    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      revealList.classList.add("reveal-pending");
      window.setTimeout(() => revealList.classList.remove("reveal-pending"), 900);
    }
    skipReveal?.addEventListener("click", () => revealList.classList.remove("reveal-pending"));
  }
})();
