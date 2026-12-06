document.addEventListener("DOMContentLoaded", function () {
    const capInput = document.getElementById("id_capacity");
    const extraRow = document.querySelector(".field-extra_guest");

    if (!capInput || !extraRow) return;

    // Grab the value element inside Django Admin's existing extra_guest row
    const extraText = extraRow.querySelector(".readonly") || extraRow.querySelector("div > div") || extraRow.lastElementChild;
    

    function updateExtraGuest() {
        const cap = parseInt(capInput.value, 10);
        if (isNaN(cap) || cap < 1) {
            extraText.textContent = "Enter capacity (min 1) to calculate";
        } else {
            const extra = Math.max(1, Math.floor(cap / 3));
            extraText.textContent = `${extra} extra guest(s) allowed (Max total: ${cap + extra})`;
        }
    }

    capInput.addEventListener("input", updateExtraGuest);
    updateExtraGuest();
});
