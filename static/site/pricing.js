(() => {
  const count = document.querySelector("#vessel-count");
  if (!count) return;
  const boxes = [...document.querySelectorAll(".price-option input")];
  const money = value => new Intl.NumberFormat("en-US", {style:"currency", currency:"USD", maximumFractionDigits:0}).format(value);
  function update() {
    const raw = count.value.trim();
    const vessels = /^\d+$/.test(raw) ? Number(raw) : NaN;
    const perVessel = boxes.filter(box => box.checked).reduce((total, box) => total + Number(box.dataset.rate), 0);
    const validVessels = Number.isInteger(vessels) && vessels >= 1 && vessels <= 500;
    const validation = document.querySelector("#price-validation");
    count.setAttribute("aria-invalid",String(!validVessels));
    validation.textContent = validVessels ? "" : "Enter a whole number from 1 to 500 vessels.";
    document.querySelector("#per-vessel").textContent = perVessel ? money(perVessel) : "Select a module";
    document.querySelector("#vessel-total").textContent = validVessels ? String(vessels) : "Review input";
    document.querySelector("#fleet-total").textContent = !validVessels ? "Review vessel count" : perVessel ? money(perVessel * vessels) : "Select a module";
    document.querySelector("#annual-total").textContent = !validVessels ? "Correct the vessel count to see the estimate." : perVessel ? "Estimated annual subscription " + money(perVessel * vessels * 12) : "Select at least one module to see an estimate.";
  }
  count.setAttribute("aria-describedby","price-validation");
  count.addEventListener("input", update);
  boxes.forEach(box => box.addEventListener("change", update));
  update();
})();
