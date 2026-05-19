
let BUSINESS_ID = 1;
let CURRENT_SLUG = window.location.pathname.split('/').filter(Boolean).pop();
if (CURRENT_SLUG === 'dashboard') CURRENT_SLUG = 'demo';


function showToast(text) {
  const toast = document.getElementById("toast");
  toast.textContent = text;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2600);
}

async function loadDashboard() {
  const response = await fetch(`/api/public/businesses/${CURRENT_SLUG}`);
  const data = await response.json();
  if (data.business) {
    BUSINESS_ID = data.business.id;
    const title = document.querySelector(".page-header h1");
    if (title) title.textContent = data.business.name;
    const publicLink = document.querySelector(".date-button");
    if (publicLink) publicLink.href = "/l/" + data.business.slug;
  }

  const select = document.getElementById("productCategory");
  select.innerHTML = "";

  data.categories.forEach(category => {
    const option = document.createElement("option");
    option.value = category.id;
    option.textContent = category.name;
    select.appendChild(option);
  });

  loadOrders();
  loadRequests();
}

async function loadOrders() {
  const response = await fetch(`/api/businesses/${BUSINESS_ID}/orders`);
  const orders = await response.json();

  const el = document.getElementById("ordersList");
  el.innerHTML = "";

  if (orders.length === 0) {
    const demo = [
      ["#105", "María López", "En preparación", "$2500", "2:30 p.m."],
      ["#104", "Juan Pérez", "Entregado", "$4000", "1:15 p.m."],
      ["#103", "Lucía Gómez", "Pendiente", "$2500", "12:40 p.m."],
      ["#102", "Pedro Ruiz", "Cancelado", "$2000", "11:20 a.m."]
    ];

    demo.forEach(row => {
      const div = document.createElement("div");
      div.className = "order-row";
      div.innerHTML = `
        <span>${row[0]}</span>
        <span>${row[1]}</span>
        <span><b class="status ${row[2] === 'Entregado' ? 'ok' : row[2] === 'Cancelado' ? 'bad' : 'wait'}">${row[2]}</b></span>
        <span>${row[3]}</span>
        <span>${row[4]}</span>
      `;
      el.appendChild(div);
    });
    return;
  }

  orders.forEach(order => {
    const div = document.createElement("div");
    div.className = "order-row";
    div.innerHTML = `
      <span>#${order.id}</span>
      <span>${order.items?.[0]?.product_name || "Cliente"}</span>
      <span><b class="status ok">${order.status || "Nuevo"}</b></span>
      <span>$${Number(order.total_amount || 0).toLocaleString("es-AR")}</span>
      <span>${(order.created_at || "").slice(11,16) || "Ahora"}</span>
    `;
    el.appendChild(div);
  });
}

async function loadRequests() {
  const response = await fetch(`/api/businesses/${BUSINESS_ID}/assistance-requests`);
  const requests = await response.json();

  const el = document.getElementById("requestsList");
  el.innerHTML = "";

  if (requests.length === 0) {
    el.innerHTML = "<p class='empty-text'>No hay solicitudes todavía.</p>";
    return;
  }

  requests.forEach(req => {
    const card = document.createElement("div");
    card.className = "request-card";
    card.innerHTML = `
      <strong>${req.request_type}</strong>
      <p>${req.message}</p>
    `;
    el.appendChild(card);
  });
}

document.getElementById("categoryForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target).entries());

  const response = await fetch("/api/categories", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      business_id: BUSINESS_ID,
      name: data.name,
      description: data.description,
      color: data.color
    })
  });

  if (response.ok) {
    event.target.reset();
    showToast("Categoría guardada");
    loadDashboard();
  }
});

document.getElementById("productForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target).entries());

  const response = await fetch("/api/products", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      business_id: BUSINESS_ID,
      category_id: Number(data.category_id),
      name: data.name,
      short_description: data.short_description,
      full_description: data.short_description,
      price: Number(data.price),
      image_url: data.image_url,
      is_available: true
    })
  });

  if (response.ok) {
    event.target.reset();
    showToast("Producto guardado");
  }
});

document.getElementById("phraseForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target).entries());

  const response = await fetch("/api/quick-phrases", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      business_id: BUSINESS_ID,
      category: data.category,
      phrase: data.phrase,
      spoken_text: data.spoken_text,
      color: data.color
    })
  });

  if (response.ok) {
    event.target.reset();
    showToast("Frase guardada");
  }
});

setInterval(() => {
  loadOrders();
  loadRequests();
}, 5000);

loadDashboard();
