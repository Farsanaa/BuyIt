const saved = JSON.parse(localStorage.getItem("campus.saved") || "{}");

function syncWishlistUI() {
  const count = Object.keys(saved).length;
  const badge = document.getElementById("saved-count");
  if (badge) {
    badge.textContent = String(count);
    badge.dataset.count = String(count);
  }
  const kpiSaved = document.getElementById("kpi-saved-count");
  if (kpiSaved) kpiSaved.textContent = String(count);

  for (const button of document.querySelectorAll(".heart")) {
    const active = Boolean(saved[button.dataset.id]);
    button.setAttribute("aria-pressed", String(active));
    const label = button.querySelector("span");
    if (label) {
      label.textContent = label.textContent.includes("wishlist")
        ? (active ? "Saved to wishlist" : "Save to wishlist")
        : (active ? "Saved" : "Save");
    }
  }
}

function syncProfileChip() {
  const profile = JSON.parse(localStorage.getItem("campus.profile") || "{}");
  const name = (profile.display || "").trim();
  const nameEl = document.getElementById("sidebar-user-name");
  const avatarEl = document.getElementById("sidebar-avatar");
  if (name && nameEl) nameEl.textContent = name;
  if (name && avatarEl) {
    const initials = name
      .split(/\s+/)
      .slice(0, 2)
      .map(part => part[0] || "")
      .join("")
      .toUpperCase();
    avatarEl.textContent = initials || "CM";
  }
}

for (const button of document.querySelectorAll(".heart")) {
  button.addEventListener("click", event => {
    event.preventDefault();
    event.stopPropagation();
    const id = button.dataset.id;
    if (saved[id]) {
      delete saved[id];
    } else {
      const container = button.closest("article, section, .catalog-row");
      const titleEl = container && container.querySelector("h1, .product-title, .row-main strong");
      saved[id] = button.dataset.name || (titleEl ? titleEl.textContent.trim() : "Product " + id);
    }
    localStorage.setItem("campus.saved", JSON.stringify(saved));
    syncWishlistUI();
  });
}

syncWishlistUI();
syncProfileChip();

// Keyboard shortcut: Ctrl+K / Cmd+K focuses global search bar
document.addEventListener("keydown", event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    const search = document.getElementById("global-search");
    if (search) {
      event.preventDefault();
      search.focus();
      search.select();
    }
  }
});

// Mobile Sidebar Drawer
const menuBtn = document.getElementById("mobile-menu-btn");
const backdrop = document.getElementById("sidebar-backdrop");
if (menuBtn && backdrop) {
  menuBtn.addEventListener("click", () => document.body.classList.toggle("nav-open"));
  backdrop.addEventListener("click", () => document.body.classList.remove("nav-open"));
}

// Modals (Sell draft & Profile/Wishlist)
for (const opener of document.querySelectorAll("[data-open]")) {
  const dialog = document.getElementById(opener.dataset.open);
  if (!dialog) continue;
  const form = dialog.querySelector("form");
  const status = form.querySelector("output");
  const key = "campus." + dialog.id;

  opener.addEventListener("click", () => {
    document.body.classList.remove("nav-open");
    const values = JSON.parse(localStorage.getItem(key) || "{}");
    for (const input of form.querySelectorAll("input")) input.value = values[input.name] || "";
    if (status) status.textContent = "";
    if (dialog.id === "profile") {
      const list = document.getElementById("saved");
      if (list) {
        const entries = Object.entries(saved);
        list.textContent = entries.length ? "" : "Tap a heart icon on any product to save it here.";
        for (const [id, name] of entries) {
          const link = document.createElement("a");
          link.href = "/products/" + Number(id) + "/";
          const text = document.createElement("span");
          text.textContent = name;
          const arrow = document.createElement("span");
          arrow.textContent = "→";
          arrow.setAttribute("aria-hidden", "true");
          link.append(text, arrow);
          list.append(link);
        }
      }
    }
    dialog.showModal();
  });

  if (!dialog.dataset.bound) {
    dialog.dataset.bound = "1";
    const closeBtn = dialog.querySelector(".close");
    if (closeBtn) closeBtn.addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", event => {
      if (event.target === dialog) dialog.close();
    });
    form.addEventListener("submit", event => {
      event.preventDefault();
      localStorage.setItem(key, JSON.stringify(Object.fromEntries(new FormData(form))));
      if (dialog.id === "profile") syncProfileChip();
      if (status) status.textContent = "Saved on this device.";
    });
  }
}

// Spotlight Carousel on Overview Dashboard
const slides = document.querySelector(".slides");
if (slides && slides.childElementCount) {
  const cards = Array.from(slides.children);
  const dots = document.querySelectorAll(".dots button");
  const play = document.querySelector("#play");
  const position = document.querySelector("#position");
  const prev = document.querySelector("#prev");
  const next = document.querySelector("#next");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let playing = !motion.matches;
  let current = 0;
  let timer;

  function show(index, animate = true) {
    current = (index + cards.length) % cards.length;
    if (position) position.textContent = String(current + 1).padStart(2, "0");
    cards.forEach((card, i) => {
      card.hidden = i !== current;
      if (dots[i]) dots[i].setAttribute("aria-current", String(i === current));
    });
    if (animate && !motion.matches) {
      slides.animate([{ opacity: 0.45, transform: "translateY(4px)" }, { opacity: 1, transform: "translateY(0)" }], {
        duration: 280,
        easing: "ease-out",
      });
    }
  }

  function setPlaying(value) {
    playing = value;
    clearInterval(timer);
    if (play) {
      play.setAttribute("aria-label", playing ? "Pause slideshow" : "Play slideshow");
      const path = play.querySelector("path");
      if (path) path.setAttribute("d", playing ? "M9 6v12m6-12v12" : "M7 5l11 7-11 7Z");
    }
    if (playing) {
      timer = setInterval(() => {
        if (
          !document.hidden &&
          !document.querySelector("dialog[open]") &&
          !slides.matches(":focus-within") &&
          !slides.querySelector(".spotlight-actions:hover, .spotlight-photo:hover")
        ) {
          show(current + 1);
        }
      }, 7000);
    }
  }

  function select(index) {
    setPlaying(false);
    show(index);
  }

  if (play) play.addEventListener("click", () => setPlaying(!playing));
  if (next) next.addEventListener("click", () => select(current + 1));
  if (prev) prev.addEventListener("click", () => select(current - 1));
  dots.forEach((dot, i) => dot.addEventListener("click", () => select(i)));

  let start;
  slides.addEventListener("touchstart", event => { start = event.touches[0].clientX; }, { passive: true });
  slides.addEventListener("touchend", event => {
    if (start === undefined) return;
    const dx = event.changedTouches[0].clientX - start;
    if (Math.abs(dx) > 45) select(current - Math.sign(dx));
    start = undefined;
  });

  show(0, false);
  setPlaying(playing);
}

function readCart() {
  return JSON.parse(localStorage.getItem("campus.cart") || "{}");
}

for (const button of document.querySelectorAll("[data-add]")) {
  button.addEventListener("click", () => {
    const cart = readCart();
    const id = button.dataset.add;
    cart[id] = (cart[id] || 0) + 1;
    localStorage.setItem("campus.cart", JSON.stringify(cart));
    if (!button.querySelector("svg")) button.textContent = "Added (" + cart[id] + ")";
    document.dispatchEvent(new Event("cartchange"));
  });
}
