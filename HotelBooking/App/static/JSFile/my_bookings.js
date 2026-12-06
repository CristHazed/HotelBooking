document.addEventListener("DOMContentLoaded", () => {
  const tabs = Array.from(document.querySelectorAll(".tab-btn[data-filter]"));
  const cards = Array.from(document.querySelectorAll(".room-card[data-status]"));
  const filteredEmpty = document.getElementById("filtered-empty");
  const statusKeys = ["upcoming", "confirmed", "completed", "cancelled"];

  const counts = cards.reduce((result, card) => {
    const status = (card.dataset.status || "").toLowerCase();
    result[status] = (result[status] || 0) + 1;
    return result;
  }, {});

  statusKeys.forEach((status) => {
    const count = document.getElementById("count-" + status);
    if (count) count.textContent = counts[status] || 0;
  });

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const filter = tab.dataset.filter.toLowerCase();
      let shown = 0;

      tabs.forEach((item) => {
        const active = item === tab;
        item.classList.toggle("active", active);
        item.setAttribute("aria-pressed", active ? "true" : "false");
      });

      cards.forEach((card) => {
        const matches = filter === "all" || card.dataset.status.toLowerCase() === filter;
        card.hidden = !matches;
        if (matches) shown += 1;
      });

      if (filteredEmpty) filteredEmpty.hidden = shown > 0 || filter === "all";
    });
  });

  tabs.forEach((tab) => {
    tab.setAttribute("aria-pressed", tab.classList.contains("active") ? "true" : "false");
  });
});
