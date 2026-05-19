let state = {
  business: null,
  categories: [],
  products: [],
  quickPhrases: [],
  selectedCategoryId: null,
  cart: []
};

const slug = window.location.pathname.split("/").pop();

function money(value) {
  return Number(value || 0).toLocaleString("es-AR", { maximumFractionDigits: 0 });
}

function speak(text) {
  if (!("speechSynthesis" in window)) {
    showToast("Tu navegador no soporta voz.");
    return;
  }
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "es-AR";
  utterance.rate = 0.9;
  window.speechSynthesis.speak(utterance);
}

function showToast(text) {
  const toast = document.getElementById("toast");
  toast.textContent = text;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2600);
}

function scrollToSection(id) {
  document.getElementById(id).scrollIntoView({ behavior: "smooth", block: "start" });
}

function toggleContrast() {
  document.body.classList.toggle("high-contrast");
}

async function loadApp() {
  const response = await fetch(`/api/public/businesses/${slug}`);
  const data = await response.json();

  state.business = data.business;
  state.categories = data.categories;
  state.products = data.products;
  state.quickPhrases = data.quick_phrases;
  state.selectedCategoryId = state.categories[0]?.id || null;

  document.getElementById("businessName").textContent = state.business.name;
  document.getElementById("businessDescription").textContent = state.business.description || "";

  renderCategories();
  renderProducts();
  renderQuickPhrases();
  renderCart();
}

function renderCategories() {
  const el = document.getElementById("categories");
  el.innerHTML = "";

  state.categories.forEach(category => {
    const btn = document.createElement("button");
    btn.className = "category-chip";
    if (category.id === state.selectedCategoryId) btn.classList.add("active");
    btn.textContent = category.name;
    btn.onclick = () => {
      state.selectedCategoryId = category.id;
      renderCategories();
      renderProducts();
    };
    el.appendChild(btn);
  });
}

function renderProducts() {
  const el = document.getElementById("products");
  el.innerHTML = "";

  const filtered = state.products.filter(p => p.category_id === state.selectedCategoryId);

  filtered.forEach(product => {
    const card = document.createElement("article");
    card.className = "product-card";

    card.innerHTML = `
      <img src="${product.image_url || 'https://images.unsplash.com/photo-1498837167922-ddd27525d352?w=900'}" alt="${product.name}">
      <h3>${product.name}</h3>
      <p>${product.short_description || ""}</p>
      <div class="product-bottom">
        <strong>$${money(product.price)}</strong>
        <div>
          <button class="listen">Escuchar</button>
          <button class="add">+</button>
        </div>
      </div>
    `;

    card.querySelector(".listen").onclick = () => {
      speak(`${product.name}. ${product.short_description || ""}. Precio ${money(product.price)} pesos.`);
    };

    card.querySelector(".add").onclick = () => addToCart(product);

    el.appendChild(card);
  });
}

function addToCart(product) {
  const existing = state.cart.find(item => item.id === product.id);
  if (existing) {
    existing.quantity += 1;
  } else {
    state.cart.push({ ...product, quantity: 1 });
  }
  renderCart();
  showToast(`${product.name} agregado`);
}

function renderCart() {
  const el = document.getElementById("cartItems");
  const totalEl = document.getElementById("cartTotal");

  el.innerHTML = "";

  if (state.cart.length === 0) {
    el.innerHTML = "<p class='empty-text'>Todavía no agregaste productos.</p>";
  }

  let total = 0;

  state.cart.forEach(item => {
    total += Number(item.price) * item.quantity;

    const row = document.createElement("div");
    row.className = "cart-item";
    row.innerHTML = `
      <span class="cart-emoji">🍽️</span>
      <div>
        <strong>${item.name}</strong>
        <small>${item.quantity} x $${money(item.price)}</small>
      </div>
      <div class="qty">
        <button>-</button>
        <button>+</button>
      </div>
    `;

    row.querySelectorAll("button")[0].onclick = () => {
      item.quantity -= 1;
      if (item.quantity <= 0) state.cart = state.cart.filter(i => i.id !== item.id);
      renderCart();
    };

    row.querySelectorAll("button")[1].onclick = () => {
      item.quantity += 1;
      renderCart();
    };

    el.appendChild(row);
  });

  totalEl.textContent = money(total);
}

function buildOrderMessage() {
  if (state.cart.length === 0) return "Todavía no elegiste productos.";

  const items = state.cart.map(item => {
    if (item.quantity === 1) return `un ${item.name}`;
    return `${item.quantity} ${item.name}`;
  });

  return `Hola, te pido ${items.join(", ")}. Muchas gracias.`;
}

function speakCart() {
  speak(buildOrderMessage());
}

function clearCart() {
  state.cart = [];
  renderCart();
  showToast("Pedido borrado");
}

async function sendOrder() {
  if (state.cart.length === 0) {
    showToast("Agregá productos antes de enviar.");
    return;
  }

  const total = state.cart.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0);

  const payload = {
    business_id: state.business.id,
    table_code: "QR general",
    total_amount: total,
    spoken_message: buildOrderMessage(),
    notes: "",
    items: state.cart.map(item => ({
      product_id: item.id,
      product_name: item.name,
      quantity: item.quantity,
      unit_price: item.price,
      notes: ""
    }))
  };

  const response = await fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });

  if (response.ok) {
    speak("Tu pedido fue enviado. Muchas gracias.");
    showToast("Pedido enviado");
    clearCart();
  } else {
    showToast("No se pudo enviar el pedido.");
  }
}

async function createAssistance(type, message) {
  await fetch("/api/assistance-requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      business_id: state.business.id,
      table_code: "QR general",
      request_type: type,
      message
    })
  });
  speak(message);
  showToast("Solicitud enviada");
}

function askBill() {
  createAssistance("ask_bill", "Hola, te pido la cuenta, por favor. Muchas gracias.");
}

function callStaff() {
  createAssistance("need_help", "Necesito ayuda, por favor.");
}

function renderQuickPhrases() {
  const el = document.getElementById("quickPhrases");
  el.innerHTML = "";

  state.quickPhrases.slice(0, 8).forEach(phrase => {
    const btn = document.createElement("button");
    btn.className = "phrase-card";
    btn.innerHTML = `<strong>${phrase.phrase}</strong><small>${phrase.category}</small>`;
    btn.onclick = () => speak(phrase.spoken_text);
    el.appendChild(btn);
  });
}

loadApp();
