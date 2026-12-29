const cards = [...document.querySelectorAll("article")];
const filters = document.querySelectorAll("[data-filter]");
const caption = document.querySelector("#caption");
const defaultCaption = caption?.textContent;

function revealSection(element, distance, duration) {
  if (!window.Motion || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  window.Motion.animate(element, { opacity: [0.65, 1], y: [distance, 0] },
    { duration, ease: [0.22, 1, 0.36, 1] });
}

revealSection(document.querySelector(".surface"), 12, 0.36);

function filterCards(category) {
  for (const button of filters) {
    button.setAttribute("aria-pressed", button.dataset.filter === category);
  }
  const favorites = new Set(cards.filter(card => saved[card.dataset.id]).map(card => card.dataset.category));
  const picks = [...cards].sort((a, b) =>
    Number(favorites.has(b.dataset.category)) - Number(favorites.has(a.dataset.category))
  );
  picks.forEach((card, index) => {
    card.hidden = category ? card.dataset.category !== category : index >= 6;
    card.parentElement.append(card);
  });
  document.querySelector("#selection").textContent = category || "Featured finds";
  const count = cards.filter(card => !card.hidden).length;
  caption.textContent = category ? count + (count === 1 ? " listing" : " listings")
    : favorites.size ? "Based on your saved items" : defaultCaption;
}

filters.forEach(button => {
  button.onclick = () => {
    if (button.getAttribute("aria-pressed") === "true") return;
    filterCards(button.dataset.filter);
    revealSection(document.querySelector(".grid"), 6, 0.22);
  };
});
if (caption) filterCards("");

const bell = document.querySelector('[data-panel="updates"]');
bell.classList.toggle("unread", !localStorage.getItem("campus.seenOffer"));
for (const button of document.querySelectorAll("[data-panel]")) {
  const panel = document.getElementById(button.dataset.panel);
  button.onclick = () => {
    panel.showModal();
    if (button === bell) {
      localStorage.setItem("campus.seenOffer", "1");
      bell.classList.remove("unread");
    }
  };
  panel.querySelector(".close").onclick = () => panel.close();
}

const inventory = JSON.parse(document.querySelector("#cart-data").textContent) || [];
function renderCart() {
  const cart = readCart();
  const list = document.querySelector("#items");
  list.replaceChildren();
  let total = 0;
  let count = 0;
  for (const { id, price, name, image } of inventory) {
    if (!cart[id]) continue;
    count += cart[id];
    total += cart[id] * price;
    const row = document.createElement("div");
    row.className = "row";
    const remove = document.createElement("button");
    remove.textContent = "Remove";
    remove.onclick = () => {
      delete cart[id];
      localStorage.setItem("campus.cart", JSON.stringify(cart));
      renderCart();
    };
    const photo = new Image();
    if (image) photo.src = image;
    photo.alt = "";
    row.append(photo, name + " × " + cart[id], remove);
    list.append(row);
  }
  const badge = document.querySelector("nav sup");
  if (!badge) return;
  badge.hidden = !count;
  badge.textContent = count;
  document.querySelector("#total").textContent = count ? "Total ₹" + total : "Your cart is empty.";
}
document.addEventListener("cartchange", renderCart);
window.addEventListener("pageshow", renderCart);
if (location.hash === "#cart") {
  document.querySelector("#cart").showModal();
  history.replaceState(null, "", location.pathname);
}
