(() => {
  const tabs = [...document.querySelectorAll(".tab-btn[data-filter]")];
  const cards = [...document.querySelectorAll(".room-card[data-status]")];
  const emptyState = document.getElementById("bookingFilterEmpty");
  if (!tabs.length) return;

  const countByStatus = {
    all: cards.length,
    upcoming: cards.filter((card) => card.dataset.status === "upcoming").length,
    confirmed: cards.filter((card) => card.dataset.status === "confirmed").length,
    completed: cards.filter((card) => card.dataset.status === "completed").length,
    cancelled: cards.filter((card) => card.dataset.status === "cancelled").length,
  };

  Object.entries(countByStatus).forEach(([status, count]) => {
    const countElement = document.getElementById(`count-${status}`);
    if (countElement) countElement.textContent = count;
  });

  function showBookings(filter) {
    let visibleCount = 0;

    cards.forEach((card) => {
      const visible = filter === "all" || card.dataset.status === filter;
      card.hidden = !visible;
      if (visible) visibleCount += 1;
    });

    tabs.forEach((tab) => {
      const active = tab.dataset.filter === filter;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-pressed", String(active));
    });

    if (emptyState) {
      const labels = {
        upcoming: "upcoming",
        confirmed: "confirmed",
        completed: "completed",
        cancelled: "cancelled",
      };
      emptyState.textContent = labels[filter]
        ? `No ${labels[filter]} bookings found for your account.`
        : "No bookings found for your account.";
      emptyState.hidden = visibleCount > 0 || cards.length === 0;
    }
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => showBookings(tab.dataset.filter));
  });

  showBookings("all");
})();
