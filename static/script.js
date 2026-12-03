document.addEventListener("DOMContentLoaded", () => {
  const dateEl = document.getElementById("todayDate");
  if (dateEl) dateEl.textContent = new Date().toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });

  const checkIn = document.getElementById("checkIn");
  const checkOut = document.getElementById("checkOut");
  const roomSelect = document.getElementById("roomSelect");
  const estimate = document.getElementById("bookingEstimate");
  const guests = document.getElementById("guestCount");

  function updateEstimate() {
    if (!estimate || !roomSelect) return;
    const option = roomSelect.options[roomSelect.selectedIndex];
    const price = Number(option?.dataset.price || 0);
    const capacity = Number(option?.dataset.capacity || 0);
    const start = checkIn?.value ? new Date(checkIn.value + "T00:00:00") : null;
    const end = checkOut?.value ? new Date(checkOut.value + "T00:00:00") : null;
    const nights = start && end ? Math.round((end - start) / 86400000) : 0;
    estimate.textContent = "₹" + (nights > 0 ? price * nights : 0).toFixed(2);
    if (guests && capacity && Number(guests.value) > capacity) {
      guests.setCustomValidity("This room can hold up to " + capacity + " guests.");
    } else if (guests) {
      guests.setCustomValidity("");
    }
  }
  [checkIn, checkOut, roomSelect, guests].forEach(el => el?.addEventListener("change", updateEstimate));
  guests?.addEventListener("input", updateEstimate);
  checkIn?.addEventListener("change", () => {
    if (checkOut && checkIn.value) {
      checkOut.min = checkIn.value;
      if (checkOut.value && checkOut.value <= checkIn.value) checkOut.value = "";
    }
    updateEstimate();
  });
  document.querySelectorAll("form[data-validate]").forEach(form => {
    form.addEventListener("submit", event => {
      if (!form.checkValidity()) {
        event.preventDefault();
        form.reportValidity();
      }
    });
  });
  const paymentBooking = document.getElementById("paymentBooking");
  const paymentAmount = document.getElementById("paymentAmount");
  paymentBooking?.addEventListener("change", () => {
    const opt = paymentBooking.options[paymentBooking.selectedIndex];
    const balance = Number(opt?.dataset.balance || 0);
    if (paymentAmount) {
      paymentAmount.max = balance;
      paymentAmount.placeholder = balance > 0 ? "Maximum ₹" + balance.toFixed(2) : "No balance due";
    }
  });
});
function confirmDelete(message) {
  return window.confirm(message || "Are you sure?");
}
