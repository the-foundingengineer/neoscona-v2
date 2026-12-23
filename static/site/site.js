const siteHeader = document.querySelector(".site-header");
if (siteHeader) {
  const updateHeader = () => siteHeader.classList.toggle("is-scrolled", window.scrollY > 24);
  updateHeader();
  window.addEventListener("scroll", updateHeader, {passive: true});
}

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    document.querySelectorAll("header details[open]").forEach((menu) => {
      menu.removeAttribute("open");
      menu.querySelector("summary").focus();
    });
  }
});

function closeOtherMenus(event) {
  document.querySelectorAll("header details[open]").forEach(menu => {
    if (!menu.contains(event.target)) menu.removeAttribute("open");
  });
}
document.addEventListener("click", closeOtherMenus);
document.addEventListener("focusin", closeOtherMenus);

document.querySelectorAll("header details a").forEach((link) => {
  link.addEventListener("click", () => link.closest("details").removeAttribute("open"));
});

const contactOptions = document.querySelectorAll(".contact-option");
if (contactOptions.length) {
  const allowed = new Set(["trial", "maritime", "pms", "automation", "technical", "general"]);
  const requested = new URLSearchParams(window.location.search).get("topic");
  const topic = allowed.has(requested) ? requested : "general";
  contactOptions.forEach((option) => {
    const selected = option.querySelector(".topic-choice").href.includes(`topic=${topic}`);
    option.classList.toggle("selected", selected);
    if (selected) option.setAttribute("aria-current", "true");
    else option.removeAttribute("aria-current");
  });
}

// Plain anchors navigate to the relevant section when scripts are unavailable.
const hero = document.querySelector("[data-hero]");
if (hero) {
  const switches = Array.from(hero.querySelectorAll(".divisions a"), link => {
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("aria-controls", link.getAttribute("aria-controls"));
    button.append(...link.childNodes);
    link.replaceWith(button);
    return button;
  });
  function showDivision(index) {
    const featured = document.getElementById(index ? "automation" : "maritime");
    if (hero.nextElementSibling !== featured) hero.after(featured);
    hero.classList.toggle("show-automation", index === 1);
    hero.dispatchEvent(new CustomEvent("divisionchange", {detail: index}));
    switches.forEach((button, position) => {
      button.setAttribute("aria-pressed", String(position === index));
      const panel = document.getElementById(button.getAttribute("aria-controls"));
      panel.hidden = position !== index;
    });
  }
  switches.forEach((button, index) => button.addEventListener("click", () => showDivision(index)));
  showDivision(0);
}

const walkthrough = document.querySelector(".walkthrough");
if (walkthrough) {
  const stages = JSON.parse(document.querySelector("#step-content").textContent);
  const steps = walkthrough.querySelectorAll("details");
  const example = walkthrough.querySelector(".example");
  const fields = example.querySelectorAll("[data-field]");
  const segments = example.querySelectorAll(".track i");
  function displayStep(index) {
    const data = stages[index];
    fields.forEach((field, column) => field.textContent = data[column + 2]);
    segments.forEach((segment, part) => segment.classList.toggle("filled", part <= index));
    steps.forEach((step, position) => step.open = position === index);
  }
  steps.forEach((step, index) => {
    step.querySelector("summary").addEventListener("click", event => {
      event.preventDefault();
      displayStep(index);
    });
  });
  displayStep(0);
  example.hidden = false;
}
