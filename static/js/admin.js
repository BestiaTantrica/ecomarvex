let currentTab = 'dashboard';

document.addEventListener('DOMContentLoaded', () => {
  if (sessionStorage.getItem('admin_auth') === 'true') {
    showAdmin();
  } else {
    document.getElementById('loginModal').style.display = 'flex';
  }
});

async function handleLogin(e) {
  e.preventDefault();
  const pin = document.getElementById('adminPinInput').value;
  const errEl = document.getElementById('loginError');

  const formData = new FormData();
  formData.append('pin', pin);

  try {
    const res = await fetch('/api/admin/login', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    if (res.ok && data.success) {
      sessionStorage.setItem('admin_auth', 'true');
      showAdmin();
    } else {
      errEl.innerText = data.detail || 'PIN incorrecto.';
    }
  } catch (err) {
    errEl.innerText = 'Error de conexión con el servidor.';
  }
}

function showAdmin() {
  document.getElementById('loginModal').style.display = 'none';
  document.getElementById('adminApp').style.display = 'flex';
  loadDashboardStats();
}

function toggleAdminSidebar(forceClose = false) {
  const sidebar = document.getElementById('adminSidebar');
  const overlay = document.getElementById('adminSidebarOverlay');
  if (!sidebar) return;

  if (forceClose === true) {
    sidebar.classList.remove('open');
    if (overlay) overlay.classList.remove('active');
  } else {
    const isOpen = sidebar.classList.contains('open');
    if (isOpen) {
      sidebar.classList.remove('open');
      if (overlay) overlay.classList.remove('active');
    } else {
      sidebar.classList.add('open');
      if (overlay) overlay.classList.add('active');
    }
  }
}

function logout() {
  sessionStorage.removeItem('admin_auth');
  window.location.reload();
}

function switchTab(tab) {
  currentTab = tab;
  document.querySelectorAll('.tab-pane').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));

  // Sincronizar botones de navegación móvil inferior
  document.querySelectorAll('.mob-nav-btn').forEach(btn => btn.classList.remove('active'));
  const mobActiveBtn = document.querySelector(`.mob-nav-btn[data-mob-tab="${tab}"]`);
  if (mobActiveBtn) mobActiveBtn.classList.add('active');

  // Cerrar sidebar off-canvas si estaba abierto
  toggleAdminSidebar(true);

  if (tab === 'dashboard') {
    document.getElementById('tabDashboard').classList.add('active');
    document.getElementById('pageTitle').innerText = 'Resumen General';
    loadDashboardStats();
  } else if (tab === 'orders') {
    document.getElementById('tabOrders').classList.add('active');
    document.getElementById('pageTitle').innerText = 'Gestión de Pedidos';
    loadOrders();
  } else if (tab === 'products') {
    document.getElementById('tabProducts').classList.add('active');
    document.getElementById('pageTitle').innerText = 'Catálogo de Productos';
    loadProducts();
  } else if (tab === 'ai_assistant') {
    document.getElementById('tabAiAssistant').classList.add('active');
    document.getElementById('pageTitle').innerText = 'Asistente & Marketing IA';
    loadAiProductsDropdown();
  } else if (tab === 'associates') {
    document.getElementById('tabAssociates').classList.add('active');
    document.getElementById('pageTitle').innerText = 'Emprendimientos Asociados (Marketplace)';
    loadAssociates();
  } else if (tab === 'settings') {
    document.getElementById('tabSettings').classList.add('active');
    document.getElementById('pageTitle').innerText = 'Configuración del Negocio';
    loadSettings();
  }

  // Marcar botón activo en barra lateral
  const activeBtn = Array.from(document.querySelectorAll('.nav-item')).find(b => b.getAttribute('onclick')?.includes(tab));
  if (activeBtn) activeBtn.classList.add('active');
}

// DASHBOARD STATS
async function loadDashboardStats() {
  try {
    const res = await fetch('/api/admin/stats');
    const data = await res.json();
    document.getElementById('statRevenue').innerText = `$${data.total_revenue.toLocaleString('es-AR')}`;
    document.getElementById('statProfit').innerText = `$${data.total_profit.toLocaleString('es-AR')}`;
    document.getElementById('statPending').innerText = data.pending_orders;
    document.getElementById('statTotalOrders').innerText = data.total_orders;
    
    const badge = document.getElementById('badgePendingOrders');
    if (badge) {
      badge.innerText = data.pending_orders;
      badge.style.display = data.pending_orders > 0 ? 'inline-block' : 'none';
    }

    const mobBadge = document.getElementById('mobBadgePendingOrders');
    if (mobBadge) {
      mobBadge.innerText = data.pending_orders;
      mobBadge.style.display = data.pending_orders > 0 ? 'inline-block' : 'none';
    }
  } catch (e) {
    console.error("Error cargando stats:", e);
  }
}

// PEDIDOS (ORDERS)
let allAdminOrders = [];
let currentOrdersFilter = 'all';

function setOrdersFilter(filterType) {
  currentOrdersFilter = filterType;
  document.querySelectorAll('.btn-filter-pill').forEach(btn => btn.classList.remove('active'));
  if (filterType === 'all') document.getElementById('filterBtnAll')?.classList.add('active');
  if (filterType === 'paid') document.getElementById('filterBtnPaid')?.classList.add('active');
  if (filterType === 'abandoned') document.getElementById('filterBtnAbandoned')?.classList.add('active');
  renderOrdersTable();
}

async function loadOrders() {
  const tbody = document.getElementById('ordersTableBody');
  tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; padding: 20px;">Cargando pedidos...</td></tr>';

  try {
    const res = await fetch('/api/admin/orders');
    allAdminOrders = await res.json();
    renderOrdersTable();
  } catch (e) {
    tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; color:red;">Error cargando pedidos.</td></tr>';
  }
}

function renderOrdersTable() {
  const tbody = document.getElementById('ordersTableBody');
  if (!tbody) return;

  const totalOrders = allAdminOrders.length;
  const paidOrders = allAdminOrders.filter(o => o.payment_status === 'approved' || o.order_status === 'pagado');
  const abandonedOrders = allAdminOrders.filter(o => !(o.payment_status === 'approved' || o.order_status === 'pagado'));

  // Actualizar contadores en los botones de filtro
  const countAll = document.getElementById('countAllOrders');
  const countPaid = document.getElementById('countPaidOrders');
  const countAbandoned = document.getElementById('countAbandonedOrders');
  if (countAll) countAll.innerText = totalOrders;
  if (countPaid) countPaid.innerText = paidOrders.length;
  if (countAbandoned) countAbandoned.innerText = abandonedOrders.length;

  let filtered = allAdminOrders;
  if (currentOrdersFilter === 'paid') filtered = paidOrders;
  if (currentOrdersFilter === 'abandoned') filtered = abandonedOrders;

  if (filtered.length === 0) {
    let msg = 'No hay pedidos registrados aún.';
    if (currentOrdersFilter === 'paid') msg = 'No hay pedidos pagados confirmados en este momento.';
    if (currentOrdersFilter === 'abandoned') msg = 'No hay carritos abandonados pendientes.';
    tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; padding: 30px; color: #64748b;">${msg}</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map(ord => {
    const isPaid = (ord.payment_status === 'approved' || ord.order_status === 'pagado');
    const itemsList = ord.items.map(it => `• ${it.quantity}x ${it.title}`).join('<br>');
    const phoneClean = ord.customer_phone ? ord.customer_phone.replace(/\D/g, '') : '';
    
    // Botón WhatsApp y Mensaje de Recuperación
    const firstTitle = ord.items && ord.items[0] ? ord.items[0].title : 'tu pedido';
    const recoverMsg = encodeURIComponent(`Hola ${ord.customer_name}! Te escribo de EcoMarvex por tu pedido de ${firstTitle}. Vimos que no pudiste completar el pago en la web, ¿tuviste algún inconveniente o querés que te pasemos los datos para pagar por transferencia directa con 10% de descuento?`);
    const waRecoverUrl = phoneClean ? `https://wa.me/${phoneClean}?text=${recoverMsg}` : '#';
    const waChatUrl = phoneClean ? `https://wa.me/${phoneClean}` : '#';

    // Badge de Estado de Pago
    const payBadge = isPaid 
      ? `<span style="background:#dcfce7; color:#166534; padding:3px 8px; border-radius:6px; font-weight:700; font-size:0.75rem; display:inline-flex; align-items:center; gap:4px;"><i class="fa-solid fa-circle-check"></i> PAGADO (${(ord.payment_method || 'mp').toUpperCase()})</span>`
      : `<span style="background:#fef3c7; color:#92400e; padding:3px 8px; border-radius:6px; font-weight:700; font-size:0.75rem; display:inline-flex; align-items:center; gap:4px;"><i class="fa-solid fa-clock"></i> PENDIENTE (${(ord.payment_method || 'mp').toUpperCase()})</span>`;

    // Acción sugerida y eliminación
    const mainActionBtn = isPaid
      ? `<button class="btn-recuperar-sm" style="background:#0f172a; border-color:#334155; color:#38bdf8;" onclick="copyDispatchSheet(${ord.id})" title="Copiar ficha lista para despachar en proveedor o Dropsheable">
           <i class="fa-solid fa-copy"></i> Despacho
         </button>`
      : (phoneClean ? `
          <a href="${waRecoverUrl}" target="_blank" class="btn-recuperar-sm" title="Contactar por WhatsApp para recuperar venta">
            <i class="fa-brands fa-whatsapp"></i> Recuperar
          </a>
        ` : '<span style="color:#64748b; font-size:0.75rem;">Sin teléfono</span>');

    const actionCell = `
      <div style="display:flex; align-items:center; gap:6px;">
        ${mainActionBtn}
        <button class="btn-recuperar-sm" style="background:#fff1f2; border-color:#fecdd3; color:#e11d48; padding:5px 8px;" onclick="deleteOrder(${ord.id})" title="Eliminar pedido">
          <i class="fa-solid fa-trash-can"></i>
        </button>
      </div>
    `;

    const refBadge = ord.referral_code ? `<br><span style="background:#ecfdf5; color:#065f46; border:1px solid #a7f3d0; padding:1px 5px; border-radius:4px; font-size:0.72rem; font-weight:700;"><i class="fa-solid fa-users"></i> Ref: ${ord.referral_code}</span>` : '';

    return `
      <tr style="${!isPaid ? 'background-color: #fffdfa;' : ''}">
        <td><strong>${ord.order_code}</strong></td>
        <td style="font-size:0.8rem; color:#64748b;">${ord.created_at || '-'}</td>
        <td>
          <strong>${ord.customer_name}</strong>${refBadge}<br>
          <span style="font-size:0.8rem; color:#64748b;">${ord.customer_phone || ''}</span>
          ${phoneClean ? `<a href="${waChatUrl}" target="_blank" style="margin-left:4px; font-size:0.8rem; color:#25d366;"><i class="fa-brands fa-whatsapp"></i></a>` : ''}
        </td>
        <td style="font-size:0.82rem;">${itemsList}</td>
        <td><strong>$${ord.total.toLocaleString('es-AR')}</strong></td>
        <td>${payBadge}</td>
        <td>
          <select class="form-group" style="padding:4px 8px; font-size:0.8rem; margin:0;" onchange="updateOrderStatus(${ord.id}, this.value)">
            <option value="nuevo" ${ord.order_status === 'nuevo' ? 'selected' : ''}>Nuevo</option>
            <option value="pagado" ${ord.order_status === 'pagado' ? 'selected' : ''}>Pagado</option>
            <option value="en_proveedor" ${ord.order_status === 'en_proveedor' ? 'selected' : ''}>En Preparación / Depósito</option>
            <option value="enviado" ${ord.order_status === 'enviado' ? 'selected' : ''}>Enviado</option>
            <option value="entregado" ${ord.order_status === 'entregado' ? 'selected' : ''}>Entregado</option>
            <option value="cancelado" ${ord.order_status === 'cancelado' ? 'selected' : ''}>Cancelado</option>
          </select>
        </td>
        <td>
          <input type="text" value="${ord.tracking_code || ''}" placeholder="Guía Andreani" style="width:120px; font-size:0.8rem; padding:4px;" onchange="updateOrderTracking(${ord.id}, this.value)">
        </td>
        <td>${actionCell}</td>
      </tr>
    `;
  }).join('');
}

async function updateOrderStatus(orderId, newStatus) {
  try {
    const payload = { order_status: newStatus };
    if (newStatus === 'pagado') {
      payload.payment_status = 'approved';
    }
    await fetch(`/api/admin/orders/${orderId}/status`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const ord = allAdminOrders.find(o => o.id === orderId);
    if (ord) {
      ord.order_status = newStatus;
      if (payload.payment_status) ord.payment_status = payload.payment_status;
    }
    renderOrdersTable();
    loadDashboardStats();
  } catch (e) {
    alert("Error actualizando estado del pedido");
  }
}

async function updateOrderTracking(orderId, tracking) {
  try {
    await fetch(`/api/admin/orders/${orderId}/status`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tracking_code: tracking })
    });
  } catch (e) {
    alert("Error guardando guía de seguimiento");
  }
}

async function deleteOrder(orderId) {
  if (!confirm("¿Seguro que deseas eliminar este pedido permanentemente?")) return;
  try {
    const res = await fetch(`/api/admin/orders/${orderId}`, { method: 'DELETE' });
    if (res.ok) {
      allAdminOrders = allAdminOrders.filter(o => o.id !== orderId);
      renderOrdersTable();
      loadDashboardStats();
    } else {
      alert("Error eliminando pedido");
    }
  } catch (e) {
    alert("Error de conexión al eliminar pedido");
  }
}

function copyDispatchSheet(orderId) {
  const ord = allAdminOrders.find(o => o.id === orderId);
  if (!ord) return;
  const itemsText = (ord.items || []).map(it => `• ${it.quantity}x ${it.title} (SKU: ${it.supplier_sku || 'N/A'})\n  Origen: ${it.shipping_origin || 'Genérico'}`).join('\n');
  const text = `📦 ORDEN DE DESPACHO ECOMARVEX: ${ord.order_code}
Cliente: ${ord.customer_name} (Tel: ${ord.customer_phone || 'N/A'})
Email: ${ord.customer_email || 'N/A'}
Dirección: ${ord.shipping_address || 'A convenir'}, ${ord.shipping_city || ''} (${ord.shipping_province || ''}) - CP: ${ord.shipping_postal_code || ''}

PRODUCTOS A DESPACHAR:
${itemsText}

Total Abonado: $${ord.total.toLocaleString('es-AR')} (${(ord.payment_method || 'Mercado Pago').toUpperCase()})`;

  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => {
      alert(`✅ ¡Ficha de despacho ${ord.order_code} copiada al portapapeles!\n\nLista para pegar en Dropsheable o WhatsApp del proveedor.`);
    }).catch(() => {
      prompt("Copiá la ficha de despacho:", text);
    });
  } else {
    prompt("Copiá la ficha de despacho:", text);
  }
}

// SUBIDA DE FOTOS DESDE EL CELULAR O PC
async function handleImageFileUpload(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) return;

  const statusEl = document.getElementById('uploadStatusText');
  const inputUrl = document.getElementById('prodImageUrl');

  if (statusEl) {
    statusEl.style.display = 'block';
    statusEl.style.color = '#4f46e5';
    statusEl.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Subiendo foto...';
  }

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/api/admin/upload-image', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    if (res.ok && data.success) {
      inputUrl.value = data.url;
      updateImagePreview(data.url);
      if (statusEl) {
        statusEl.style.display = 'block';
        statusEl.style.color = '#10b981';
        statusEl.innerHTML = '<i class="fa-solid fa-circle-check"></i> ¡Foto subida exitosamente!';
      }
    } else {
      alert("Error al subir foto: " + (data.detail || "Archivo no admitido o muy pesado"));
      if (statusEl) statusEl.style.display = 'none';
    }
  } catch (err) {
    console.error("Error subiendo foto:", err);
    alert("Error de conexión al subir la foto.");
    if (statusEl) statusEl.style.display = 'none';
  }
}

// PRODUCTOS
async function loadProducts() {
  const tbody = document.getElementById('productsTableBody');
  tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px;">Cargando catálogo...</td></tr>';

  try {
    const res = await fetch('/api/admin/products');
    const prods = await res.json();
    allProductsCache = prods;

    if (!prods || prods.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:25px; color:#64748b;">No hay productos cargados aún. Tocá en <strong>+ Cargar Producto</strong> para empezar.</td></tr>';
      return;
    }

    tbody.innerHTML = prods.map(p => {
      const transferPrice = Math.round(p.sale_price * 0.90);
      const stockBadge = p.stock === 1 
        ? `<span class="status-pill" style="background:#fef3c7; color:#b45309; font-weight:700;"><i class="fa-solid fa-fire"></i> ¡1 ud (Única)!</span>`
        : (p.stock > 1 
          ? `<span class="status-pill" style="background:#dcfce7; color:#15803d;">${p.stock} disponibles</span>` 
          : `<span class="status-pill" style="background:#fee2e2; color:#b91c1c;">Agotado</span>`);

      return `
        <tr>
          <td>
            <img src="${p.image_url || '/static/images/ecomarvex_logo_500x500.png'}" alt="${p.title}" style="width:50px; height:50px; object-fit:cover; border-radius:8px; border:1px solid #cbd5e1;">
          </td>
          <td>
            <div style="font-weight:700; color:#1e293b; font-size:0.95rem;">${p.title}</div>
            <div style="display:flex; gap:6px; margin-top:3px; flex-wrap:wrap; align-items:center;">
              <span class="status-pill" style="background:#e0e7ff; color:#3730a3; font-size:0.75rem;">${p.category || 'General'}</span>
              <span style="font-size:0.75rem; color:#64748b;"><i class="fa-solid fa-location-dot"></i> ${p.shipping_origin || 'Stock Propio'}</span>
              ${p.active === 1 ? '<span style="color:#10b981; font-size:0.75rem;"><i class="fa-solid fa-check"></i> Activo</span>' : '<span style="color:#94a3b8; font-size:0.75rem;">Pausado</span>'}
            </div>
          </td>
          <td>
            <strong style="font-size:1.05rem; color:#0f172a;">$${p.sale_price.toLocaleString('es-AR')}</strong>
            ${p.discount_price > p.sale_price ? `<div style="text-decoration:line-through; font-size:0.8rem; color:#94a3b8;">$${p.discount_price.toLocaleString('es-AR')}</div>` : ''}
          </td>
          <td>
            <div style="color:#15803d; font-weight:700; font-size:0.95rem;">
              <i class="fa-solid fa-bolt"></i> $${transferPrice.toLocaleString('es-AR')}
            </div>
            <div style="font-size:0.75rem; color:#166534;">(10% OFF directo)</div>
          </td>
          <td>${stockBadge}</td>
          <td>
            <div style="display:flex; gap:6px; align-items:center;">
              <button class="btn-sm-action" onclick="openAiGenerator(${p.id}, '${p.title.replace(/'/g, "\\'")}')" style="background:#ede9fe; color:#6d28d9; border:1px solid #c4b5fd; padding:6px 10px; border-radius:6px;" title="Generar Comercial de 15s con IA">
                <i class="fa-solid fa-wand-magic-sparkles"></i> 15s Anuncio
              </button>
              <button class="btn-sm-action" onclick='editProduct(${JSON.stringify(p).replace(/'/g, "&apos;")})' title="Editar" style="padding:6px 10px; border-radius:6px; background:#f1f5f9; border:1px solid #cbd5e1;">
                <i class="fa-solid fa-pen"></i>
              </button>
              <button class="btn-sm-action" onclick="deleteProduct(${p.id})" style="color:#dc2626; padding:6px 10px; border-radius:6px; background:#fee2e2; border:1px solid #fca5a5;" title="Eliminar">
                <i class="fa-solid fa-trash"></i>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  } catch (e) {
    console.error("Error al cargar productos:", e);
    tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:red; padding:20px;">Error cargando catálogo.</td></tr>';
  }
}

function calcProfit() {
  const cost = parseFloat(document.getElementById('prodCostPrice').value) || 0;
  const sale = parseFloat(document.getElementById('prodSalePrice').value) || 0;
  const profit = sale - cost;
  const margin = cost > 0 ? Math.round((profit / cost) * 100) : (sale > 0 ? 100 : 0);

  const amountEl = document.getElementById('calcProfitAmount');
  const marginEl = document.getElementById('calcProfitMargin');
  if (amountEl) amountEl.innerText = `$${profit.toLocaleString('es-AR')}`;
  if (marginEl) marginEl.innerText = `${margin}%`;
}

function openProductModal() {
  document.getElementById('prodEditId').value = '';
  document.getElementById('productForm').reset();
  document.getElementById('prodStock').value = '1';
  document.getElementById('prodCategory').value = 'Perfumería Masculina';
  document.getElementById('prodSupplierName').value = 'EcoMarvex (Stock Propio)';
  document.getElementById('prodShippingOrigin').value = 'Buenos Aires (Stock Inmediato)';
  document.getElementById('prodDispatchTime').value = 'Despacho en 24 hs';
  document.getElementById('prodImageUrl').value = '';
  const uploadStatus = document.getElementById('uploadStatusText');
  if (uploadStatus) uploadStatus.style.display = 'none';
  document.getElementById('productModalTitle').innerText = 'Cargar Producto';
  updateImagePreview('');
  calcProfit();
  document.getElementById('productModal').classList.add('open');
}

function editProduct(p) {
  document.getElementById('prodEditId').value = p.id;
  document.getElementById('prodTitle').value = p.title;
  document.getElementById('prodCategory').value = p.category || 'General';
  document.getElementById('prodStock').value = p.stock !== undefined ? p.stock : 1;
  document.getElementById('prodImageUrl').value = p.image_url || '';
  document.getElementById('prodDescription').value = p.description || '';
  document.getElementById('prodCostPrice').value = p.cost_price || 0;
  document.getElementById('prodSalePrice').value = p.sale_price || 0;
  document.getElementById('prodDiscountPrice').value = p.discount_price || 0;
  document.getElementById('prodSupplierSku').value = p.supplier_sku || '';
  document.getElementById('prodSupplierUrl').value = p.supplier_url || '';
  document.getElementById('prodSupplierName').value = p.supplier_name || 'EcoMarvex (Stock Propio)';
  document.getElementById('prodShippingOrigin').value = p.shipping_origin || 'Buenos Aires (Stock Inmediato)';
  document.getElementById('prodDispatchTime').value = p.dispatch_time || 'Despacho en 24 hs';
  
  const uploadStatus = document.getElementById('uploadStatusText');
  if (uploadStatus) uploadStatus.style.display = 'none';

  document.getElementById('productModalTitle').innerText = 'Editar Producto';
  calcProfit();
  updateImagePreview(p.image_url);
  document.getElementById('productModal').classList.add('open');
}

function updateImagePreview(url) {
  const thumb = document.getElementById('imgPreviewThumb');
  const txt = document.getElementById('imgPreviewText');
  if (!thumb || !txt) return;
  const cleanUrl = (url || '').trim();
  if (cleanUrl.startsWith('http') || cleanUrl.startsWith('/')) {
    thumb.src = cleanUrl;
    thumb.style.display = 'block';
    thumb.onerror = () => {
      thumb.style.display = 'none';
      txt.innerHTML = '<span style="color:#ef4444; font-weight:600;"><i class="fa-solid fa-triangle-exclamation"></i> No se pudo cargar la vista previa.</span>';
    };
    thumb.onload = () => {
      txt.innerHTML = `<span style="color:#10b981; font-weight:600;"><i class="fa-solid fa-circle-check"></i> Foto lista</span><br><span style="color:#64748b; font-size:0.8rem;">Se verá perfecta en la tienda.</span>`;
    };
  } else {
    thumb.style.display = 'none';
    txt.innerHTML = 'Tocá el botón de arriba para sacar una foto con el celular o elegir de tu galería.';
  }
}

function closeProductModal() {
  document.getElementById('productModal').classList.remove('open');
}

async function saveProduct(e) {
  e.preventDefault();
  const id = document.getElementById('prodEditId').value;
  const salePrice = parseFloat(document.getElementById('prodSalePrice').value) || 0;
  
  if (salePrice <= 0) {
    alert("Por favor ingresá un precio de venta mayor a 0.");
    return;
  }

  const payload = {
    title: document.getElementById('prodTitle').value.trim(),
    category: document.getElementById('prodCategory').value.trim() || 'General',
    stock: parseInt(document.getElementById('prodStock').value) || 1,
    image_url: document.getElementById('prodImageUrl').value.trim(),
    description: document.getElementById('prodDescription').value.trim(),
    cost_price: parseFloat(document.getElementById('prodCostPrice').value) || 0.0,
    sale_price: salePrice,
    discount_price: parseFloat(document.getElementById('prodDiscountPrice').value) || 0.0,
    supplier_sku: document.getElementById('prodSupplierSku').value.trim(),
    supplier_url: document.getElementById('prodSupplierUrl').value.trim(),
    supplier_name: document.getElementById('prodSupplierName').value.trim() || 'EcoMarvex (Stock Propio)',
    shipping_origin: document.getElementById('prodShippingOrigin').value.trim() || 'Buenos Aires (Stock Inmediato)',
    dispatch_time: document.getElementById('prodDispatchTime').value.trim() || 'Despacho en 24 hs',
    featured: 0,
    active: 1
  };

  const url = id ? `/api/admin/products/${id}` : '/api/admin/products';
  const method = id ? 'PUT' : 'POST';

  try {
    const res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      closeProductModal();
      await loadProducts();
      alert("✅ Producto guardado correctamente.");
    } else {
      const err = await res.json().catch(() => ({}));
      alert("Error al guardar: " + (err.detail || "Verificá los datos ingresados."));
    }
  } catch (err) {
    console.error("Error guardando producto:", err);
    alert("Error de conexión al guardar el producto.");
  }
}

async function deleteProduct(id) {
  if (!confirm("¿Seguro que deseas eliminar este producto?")) return;
  try {
    await fetch(`/api/admin/products/${id}`, { method: 'DELETE' });
    loadProducts();
  } catch (e) {
    alert("Error eliminando producto");
  }
}

// CONFIGURACIÓN (SETTINGS)
async function loadSettings() {
  try {
    const res = await fetch('/api/admin/settings');
    const s = await res.json();
    document.getElementById('cfgStoreName').value = s.store_name || '';
    document.getElementById('cfgStoreDesc').value = s.store_description || '';
    document.getElementById('cfgWhatsapp').value = s.whatsapp_phone || '';
    document.getElementById('cfgAdminPin').value = s.admin_pin || '1234';
    document.getElementById('cfgMpToken').value = s.mp_access_token || '';
    document.getElementById('cfgMpKey').value = s.mp_public_key || '';
    document.getElementById('cfgBankName').value = s.bank_name || '';
    document.getElementById('cfgBankHolder').value = s.bank_holder || '';
    document.getElementById('cfgBankAlias').value = s.bank_alias || '';
    document.getElementById('cfgBankCbu').value = s.bank_cbu || '';
    document.getElementById('cfgShippingFlat').value = s.shipping_flat_rate || 0;
    document.getElementById('cfgShippingFreeMin').value = s.free_shipping_min || 0;
    document.getElementById('cfgShippingPolicy').value = s.shipping_policy_text || '';
    document.getElementById('cfgGeminiKey').value = s.gemini_api_key || '';
    if (document.getElementById('cfgGeminiKeyBackup')) {
      document.getElementById('cfgGeminiKeyBackup').value = s.gemini_api_key_backup || '';
    }
    if (document.getElementById('cfgDropsheableKey')) {
      document.getElementById('cfgDropsheableKey').value = s.dropsheable_api_key || s.dropsheable_api_token || '';
    }
    if (document.getElementById('cfgDropsheableSecret')) {
      document.getElementById('cfgDropsheableSecret').value = s.dropsheable_api_secret || '';
    }
    if (document.getElementById('waAutoReplyToggle')) {
      document.getElementById('waAutoReplyToggle').checked = s.whatsapp_auto_reply !== '0';
    }
    if (document.getElementById('cfgWaIgnoredNumbers')) {
      document.getElementById('cfgWaIgnoredNumbers').value = s.whatsapp_ignored_numbers || '';
    }
    checkWhatsAppStatus();
  } catch (e) {
    console.error("Error cargando configuración:", e);
  }
}

async function saveSettings() {
  const payload = {
    store_name: document.getElementById('cfgStoreName').value,
    store_description: document.getElementById('cfgStoreDesc').value,
    whatsapp_phone: document.getElementById('cfgWhatsapp').value,
    admin_pin: document.getElementById('cfgAdminPin').value,
    mp_access_token: document.getElementById('cfgMpToken').value,
    mp_public_key: document.getElementById('cfgMpKey').value,
    bank_name: document.getElementById('cfgBankName').value,
    bank_holder: document.getElementById('cfgBankHolder').value,
    bank_alias: document.getElementById('cfgBankAlias').value,
    bank_cbu: document.getElementById('cfgBankCbu').value,
    shipping_flat_rate: document.getElementById('cfgShippingFlat').value,
    free_shipping_min: document.getElementById('cfgShippingFreeMin').value,
    shipping_policy_text: document.getElementById('cfgShippingPolicy').value,
    gemini_api_key: document.getElementById('cfgGeminiKey').value,
    gemini_api_key_backup: document.getElementById('cfgGeminiKeyBackup') ? document.getElementById('cfgGeminiKeyBackup').value : '',
    dropsheable_api_key: document.getElementById('cfgDropsheableKey') ? document.getElementById('cfgDropsheableKey').value : '',
    dropsheable_api_secret: document.getElementById('cfgDropsheableSecret') ? document.getElementById('cfgDropsheableSecret').value : '',
    dropsheable_api_token: document.getElementById('cfgDropsheableKey') ? document.getElementById('cfgDropsheableKey').value : '',
    whatsapp_ignored_numbers: document.getElementById('cfgWaIgnoredNumbers') ? document.getElementById('cfgWaIgnoredNumbers').value : ''
  };

  try {
    const res = await fetch('/api/admin/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      alert("✅ Configuración guardada correctamente.");
    } else {
      alert("Error guardando cambios.");
    }
  } catch (e) {
    alert("Error de conexión");
  }
}

// GENERADOR DE CONTENIDO VIRAL CON IA (GEMINI)
let currentAiCaption = '';

async function openAiGenerator(productId, productTitle) {
  document.getElementById('aiModalTitle').innerHTML = `<i class="fa-solid fa-wand-magic-sparkles" style="color:#8b5cf6;"></i> Publicación IA: ${productTitle}`;
  document.getElementById('aiLoading').style.display = 'block';
  document.getElementById('aiResults').style.display = 'none';
  document.getElementById('aiModal').classList.add('open');

  try {
    const res = await fetch('/api/admin/generate-content', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: productId })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error generando contenido');

    document.getElementById('aiHook').innerText = data.tiktok_hook || '-';
    document.getElementById('aiScript').innerText = data.tiktok_script || '-';
    document.getElementById('aiCaption').innerText = data.instagram_caption || '-';
    document.getElementById('aiHashtags').innerText = data.hashtags || '-';
    currentAiCaption = (data.instagram_caption || '') + '\n\n' + (data.hashtags || '');

    document.getElementById('aiLoading').style.display = 'none';
    document.getElementById('aiResults').style.display = 'flex';
  } catch (err) {
    document.getElementById('aiLoading').innerHTML = `<div style="text-align:center; padding:20px; color:#ef4444;"><i class="fa-solid fa-triangle-exclamation" style="font-size:2rem; margin-bottom:10px;"></i><p><strong>Error al generar contenido:</strong> ${err.message}</p></div>`;
  }
}

function closeAiModal() {
  document.getElementById('aiModal').classList.remove('open');
}

function copyInstagramCopy() {
  if (!currentAiCaption) return;
  navigator.clipboard.writeText(currentAiCaption).then(() => {
    alert("¡Texto copiado al portapapeles! Listo para pegar en Instagram / TikTok.");
  }).catch(() => {
    alert("Copia manualmente el texto seleccionado.");
  });
}

// ASISTENTE & MARKETING IA (TAB DEDICADA)
let allProductsCache = [];
let currentAssistantText = '';

async function loadAiProductsDropdown() {
  const select = document.getElementById('aiSocialProductSelect');
  if (!select) return;
  select.innerHTML = '<option value="">Cargando productos...</option>';

  try {
    const res = await fetch('/api/admin/products');
    allProductsCache = await res.json();

    if (allProductsCache.length === 0) {
      select.innerHTML = '<option value="">No hay productos cargados aún</option>';
      return;
    }

    select.innerHTML = allProductsCache.map(p => 
      `<option value="${p.id}">${p.title} - $${p.sale_price.toLocaleString('es-AR')}</option>`
    ).join('');
  } catch (e) {
    select.innerHTML = '<option value="">Error cargando productos</option>';
  }
}

function triggerAiSocialFromTab() {
  const select = document.getElementById('aiSocialProductSelect');
  const prodId = select ? select.value : '';
  if (!prodId) {
    alert("Selecciona un producto del menú desplegable.");
    return;
  }
  const prod = allProductsCache.find(p => p.id == prodId);
  const title = prod ? prod.title : 'Producto';
  openAiGenerator(prodId, title);
}

async function triggerAiWhatsAppReply() {
  const msg = document.getElementById('aiWaCustomerMessage').value.trim();
  const prodTitle = document.getElementById('aiWaProductTitle').value.trim();
  if (!msg) {
    alert("Por favor ingresa la pregunta que te hizo el cliente.");
    return;
  }

  showAssistantResult("Generando respuesta para WhatsApp con IA...", "Cargando...", true);

  try {
    const res = await fetch('/api/admin/ai/whatsapp-reply', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ customer_message: msg, product_title: prodTitle })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error generando respuesta');

    showAssistantResult(data.reply, `Modelo utilizado: ${data.model_used}`);
  } catch (err) {
    showAssistantResult(`Error: ${err.message}`, "Error", false);
  }
}

async function triggerAiAdvisor() {
  const q = document.getElementById('aiAdvisorQuestion').value.trim();
  if (!q) {
    alert("Por favor escribe tu consulta para el asesor de Dropshipping.");
    return;
  }

  showAssistantResult("Consultando al Asesor Estratégico...", "Pensando...", true);

  try {
    const res = await fetch('/api/admin/ai/advisor', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: q })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error en la consulta');

    showAssistantResult(data.advice, `Modelo utilizado: ${data.model_used}`);
  } catch (err) {
    showAssistantResult(`Error: ${err.message}`, "Error", false);
  }
}

function showAssistantResult(text, badgeText, isLoading = false) {
  const card = document.getElementById('aiAssistantResultCard');
  const body = document.getElementById('aiAssistantResultBody');
  const badge = document.getElementById('aiModelBadge');
  if (!card || !body) return;

  currentAssistantText = text;
  badge.innerText = badgeText;
  
  if (isLoading) {
    body.innerHTML = `<div style="text-align:center; padding:20px; color:#6366f1;"><i class="fa-solid fa-circle-notch fa-spin" style="font-size:2rem; margin-bottom:10px;"></i><p>${text}</p></div>`;
  } else {
    body.innerText = text;
  }

  card.style.display = 'block';
  card.scrollIntoView({ behavior: 'smooth' });
}

function copyAssistantResult() {
  if (!currentAssistantText) return;
  navigator.clipboard.writeText(currentAssistantText).then(() => {
    alert("¡Copiado al portapapeles con éxito!");
  }).catch(() => {
    alert("Copia manualmente el texto.");
  });
}

// ANALIZADOR INTELIGENTE DROPSHEABLE
let currentDropsheableAnalysisText = '';

async function triggerDropsheableAnalysis() {
  const query = document.getElementById('dropsheableQueryInput').value.trim();
  const mode = document.querySelector('input[name="dropsheableMode"]:checked')?.value || 'producto';

  if (!query) {
    alert("Por favor ingresa un producto o proveedor para analizar.");
    return;
  }

  const resultCard = document.getElementById('dropsheableResultCard');
  const resultBody = document.getElementById('dropsheableResultBody');
  resultCard.style.display = 'block';
  resultBody.innerHTML = '<div style="text-align:center; padding:15px; color:#0284c7;"><i class="fa-solid fa-circle-notch fa-spin" style="font-size:1.8rem; margin-bottom:8px;"></i><p>Analizando catálogo de Dropsheable, fletes y márgenes...</p></div>';

  try {
    const res = await fetch('/api/admin/dropsheable/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode, query })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error en el análisis');

    currentDropsheableAnalysisText = data.analysis;
    resultBody.innerText = data.analysis;
  } catch (err) {
    resultBody.innerHTML = `<p style="color:red;"><i class="fa-solid fa-triangle-exclamation"></i> ${err.message}</p>`;
  }
}

function copyDropsheableAnalysis() {
  if (!currentDropsheableAnalysisText) return;
  navigator.clipboard.writeText(currentDropsheableAnalysisText).then(() => {
    alert("¡Análisis copiado al portapapeles!");
  }).catch(() => {
    alert("Copia manualmente el texto.");
  });
}

// GUARDAR CREDENCIALES DROPSHEABLE
async function saveDropsheableCredentials() {
  const apiKey = document.getElementById('cfgDropsheableKey') ? document.getElementById('cfgDropsheableKey').value.trim() : '';
  const apiSecret = document.getElementById('cfgDropsheableSecret') ? document.getElementById('cfgDropsheableSecret').value.trim() : '';

  if (!apiKey || !apiSecret) {
    alert("Por favor completa tanto la API Key como el API Secret de Dropsheable.");
    return;
  }

  const payload = {
    dropsheable_api_key: apiKey,
    dropsheable_api_secret: apiSecret,
    dropsheable_api_token: apiKey
  };

  try {
    const res = await fetch('/api/admin/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      const fb = document.getElementById('dropsheableSaveFeedback');
      if (fb) {
        fb.style.display = 'block';
        setTimeout(() => fb.style.display = 'none', 6000);
      }
      const badge = document.getElementById('dropsheableStatusBadge');
      if (badge) {
        badge.style.background = '#dcfce7';
        badge.style.color = '#15803d';
        badge.innerHTML = '<i class="fa-solid fa-circle-check"></i> Credenciales Guardadas';
      }
      alert("✅ ¡Credenciales de Dropsheable guardadas y activadas con éxito!");
      checkDropsheableLiveConnection();
      loadDropsheableCatalog();
    } else {
      alert("Error al guardar credenciales en el servidor.");
    }
  } catch (err) {
    alert("Error de conexión al guardar credenciales de Dropsheable.");
  }
}

// ==========================================
// DROPSHEABLE LIVE HUB & 1-CLICK IMPORT
// ==========================================
let currentDshCatalog = [];
let dshSearchTimeout = null;

async function checkDropsheableLiveConnection() {
  const badge = document.getElementById('dshLiveConnectionBadge');
  if (!badge) return;

  badge.innerHTML = '<span class="dsh-pulse" style="background:#eab308;"></span><span>Verificando...</span>';

  try {
    const res = await fetch('/api/admin/dropsheable/status');
    const data = await res.json();
    if (data.connected) {
      badge.innerHTML = '<span class="dsh-pulse"></span><span>API Conectada (v1)</span>';
      badge.style.background = 'rgba(34, 197, 94, 0.25)';
      badge.style.borderColor = 'rgba(34, 197, 94, 0.5)';
      const sBadge = document.getElementById('dropsheableStatusBadge');
      if (sBadge) {
        sBadge.style.background = '#dcfce7';
        sBadge.style.color = '#15803d';
        sBadge.innerHTML = `<i class="fa-solid fa-circle-check"></i> Activa (MinSeller #${data.min_seller_id || 4754})`;
      }
    } else {
      badge.innerHTML = '<span class="dsh-pulse" style="background:#ef4444; animation:none;"></span><span>Desconectada</span>';
      badge.style.background = 'rgba(239, 68, 68, 0.25)';
      badge.style.borderColor = 'rgba(239, 68, 68, 0.5)';
    }
  } catch (err) {
    console.error("Error verificando Dropsheable:", err);
    badge.innerHTML = '<span class="dsh-pulse" style="background:#ef4444; animation:none;"></span><span>Error Red</span>';
  }
}

function debounceDshCatalogSearch() {
  clearTimeout(dshSearchTimeout);
  dshSearchTimeout = setTimeout(() => {
    loadDropsheableCatalog();
  }, 350);
}

async function loadDropsheableCatalog() {
  const grid = document.getElementById('dshCatalogGrid');
  const countBadge = document.getElementById('dshCatalogCountBadge');
  if (!grid) return;

  const search = document.getElementById('dshSearchInput')?.value.trim() || '';
  const category = document.getElementById('dshCategoryFilter')?.value || '';
  const supplierId = document.getElementById('dshSupplierFilter')?.value || '';

  grid.innerHTML = `
    <div style="grid-column: 1/-1; text-align:center; padding:40px; color:#64748b;">
      <i class="fa-solid fa-circle-notch fa-spin" style="font-size:2rem; color:#0284c7; margin-bottom:12px;"></i>
      <p>Cargando catálogo en tiempo real con la API de Dropsheable...</p>
    </div>
  `;

  try {
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    if (category) params.append('category', category);
    if (supplierId) params.append('supplier_id', supplierId);

    const res = await fetch(`/api/admin/dropsheable/catalog?${params.toString()}`);
    const data = await res.json();
    currentDshCatalog = data.products || [];

    if (countBadge) {
      countBadge.innerText = `${currentDshCatalog.length} productos disponibles`;
    }

    if (currentDshCatalog.length === 0) {
      if (search || category || supplierId) {
        grid.innerHTML = `
          <div style="grid-column: 1/-1; text-align:center; padding:40px; background:white; border-radius:12px; border:1px dashed #cbd5e1;">
            <i class="fa-solid fa-box-open" style="font-size:2.5rem; color:#94a3b8; margin-bottom:10px;"></i>
            <h4 style="color:#334155;">No se encontraron productos con esos filtros</h4>
            <p style="color:#64748b; font-size:0.9rem;">Probá buscando con otro término o limpiando los filtros de categoría y proveedor.</p>
          </div>
        `;
      } else {
        grid.innerHTML = `
          <div style="grid-column: 1/-1; text-align:center; padding:35px 20px; background:white; border-radius:12px; border:2px dashed #93c5fd;">
            <i class="fa-solid fa-boxes-packing" style="font-size:2.8rem; color:#0284c7; margin-bottom:14px;"></i>
            <h3 style="color:#0f172a; margin-bottom:8px;">Conexión API en Vivo: 0 productos en tu cuenta #4754</h3>
            <p style="color:#64748b; font-size:0.95rem; max-width:620px; margin:0 auto 20px auto;">
              Tu cuenta de Dropsheable está 100% conectada y autenticada. La API de Dropsheable solo muestra los productos que vincules a tu catálogo personal desde su plataforma.
            </p>
            <div style="text-align:left; max-width:580px; margin:0 auto 24px auto; background:#f8fafc; border-radius:10px; padding:18px; border:1px solid #e2e8f0; font-size:0.92rem; color:#334155; line-height:1.65;">
              <strong style="color:#0284c7; font-size:1rem;"><i class="fa-solid fa-list-check"></i> Pasos para ver tus productos acá y en Mercado Libre:</strong><br>
              1. Entrá a tu cuenta en <a href="https://dropsheable.com.ar/frontv2/" target="_blank" style="color:#0284c7; font-weight:700; text-decoration:underline;">dropsheable.com.ar</a>.<br>
              2. Andá a <strong>Proveedores</strong> y tocá <em>"Vincularme" / "Solicitar Vinculación"</em> con los proveedores mayoristas de tu interés.<br>
              3. En el catálogo del proveedor, tocá <strong>"Agregar a Mi Catálogo"</strong> en los artículos que quieras vender.<br>
              4. Volvé acá y tocá el botón de abajo: ¡aparecerán al instante con fotos, precios reales y costos de fábrica!
            </div>
            <button class="btn-primary" onclick="loadDropsheableCatalog()" style="padding:10px 24px; font-weight:700;">
              <i class="fa-solid fa-arrows-rotate"></i> Actualizar Catálogo en Vivo
            </button>
          </div>
        `;
      }
      return;
    }

    // Get current local products to see if already imported
    const localRes = await fetch('/api/admin/products');
    const localProducts = await localRes.json();
    const importedSkus = new Set(localProducts.map(p => p.supplier_sku).filter(Boolean));

    grid.innerHTML = currentDshCatalog.map((prod, index) => {
      const isImported = importedSkus.has(prod.sku);
      const margin = (prod.suggested_price - prod.cost_price).toFixed(0);
      const marginPct = ((margin / prod.suggested_price) * 100).toFixed(0);
      const encodedProd = encodeURIComponent(JSON.stringify(prod));

      return `
        <div class="dsh-card">
          <div class="dsh-card-img-wrap" style="${!prod.image_url ? 'background:#fff1f2;' : ''}">
            ${prod.image_url ? `
              <img src="${prod.image_url}" alt="${prod.title}" loading="lazy">
              <span class="dsh-card-origin-tag"><i class="fa-solid fa-location-dot"></i> ${prod.shipping_origin}</span>
              <span class="dsh-card-stock-tag"><i class="fa-solid fa-boxes-stacked"></i> ${prod.stock} u.</span>
              <span style="position:absolute; bottom:6px; right:6px; background:#10b981; color:#fff; font-size:0.68rem; font-weight:700; padding:2px 6px; border-radius:4px; box-shadow:0 2px 4px rgba(0,0,0,0.15);"><i class="fa-solid fa-certificate"></i> Foto Real</span>
            ` : `
              <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; text-align:center; padding:12px; color:#e11d48;">
                <i class="fa-solid fa-triangle-exclamation" style="font-size:1.8rem; margin-bottom:6px;"></i>
                <strong style="font-size:0.82rem; color:#9f1239;">Sin Foto del Proveedor</strong>
                <span style="font-size:0.72rem; color:#64748b; margin-top:2px;">El mayorista no subió imagen a Dropsheable</span>
              </div>
              <span class="dsh-card-origin-tag"><i class="fa-solid fa-location-dot"></i> ${prod.shipping_origin}</span>
              <span class="dsh-card-stock-tag" style="background:#be123c;"><i class="fa-solid fa-boxes-stacked"></i> ${prod.stock} u.</span>
            `}
          </div>
          <div class="dsh-card-body">
            <span class="dsh-category-tag">${prod.category}</span>
            <h4 class="dsh-title" title="${prod.title}">${prod.title}</h4>
            <div class="dsh-supplier-info">
              <i class="fa-solid fa-building" style="color:#0284c7;"></i>
              <span>${prod.supplier_name}</span>
              <span style="color:#cbd5e1;">•</span>
              <span style="font-family:monospace; font-size:0.75rem; color:#64748b;">${prod.sku}</span>
            </div>

            <div class="dsh-pricing-box">
              <div class="dsh-price-row">
                <span style="color:#64748b;">Costo Mayorista:</span>
                <strong style="color:#0f172a;">$${Number(prod.cost_price).toLocaleString('es-AR')}</strong>
              </div>
              <div class="dsh-price-row">
                <span style="color:#64748b;">PVP Sugerido:</span>
                <strong style="color:#0284c7; font-size:1.05rem;">$${Number(prod.suggested_price).toLocaleString('es-AR')}</strong>
              </div>
              <div class="dsh-price-row" style="margin-top:6px; padding-top:6px; border-top:1px dashed #e2e8f0;">
                <span style="color:#166534; font-weight:600;">Tu Ganancia Neta:</span>
                <span class="dsh-margin-badge">+$${Number(margin).toLocaleString('es-AR')} (${marginPct}%)</span>
              </div>
            </div>

            <div style="margin-top:auto;">
              ${isImported ? `
                <button class="dsh-import-btn imported" disabled>
                  <i class="fa-solid fa-circle-check"></i> Ya en tu Tienda
                </button>
              ` : `
                <button class="dsh-import-btn" ${!prod.image_url ? 'style="background:#f59e0b;"' : ''} id="btnImport_${index}" onclick="importDropsheableProduct(this, '${encodedProd}')">
                  ${!prod.image_url ? '<i class="fa-solid fa-triangle-exclamation"></i> Importar (Sin Foto Mayorista)' : '<i class="fa-solid fa-bolt"></i> Importar a mi Tienda (1 Clic)'}
                </button>
              `}
            </div>
          </div>
        </div>
      `;
    }).join('');

  } catch (err) {
    console.error("Error cargando catálogo Dropsheable:", err);
    grid.innerHTML = `
      <div style="grid-column: 1/-1; text-align:center; padding:30px; color:#ef4444;">
        <i class="fa-solid fa-triangle-exclamation" style="font-size:2rem; margin-bottom:10px;"></i>
        <p>No se pudo conectar con el catálogo de Dropsheable. Verificá tus credenciales.</p>
      </div>
    `;
  }
}

async function importDropsheableProduct(btn, encodedProd) {
  try {
    const product = JSON.parse(decodeURIComponent(encodedProd));
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Importando...';

    const res = await fetch('/api/admin/dropsheable/import', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product: product })
    });
    const data = await res.json();

    if (data.success) {
      btn.className = 'dsh-import-btn imported';
      btn.innerHTML = '<i class="fa-solid fa-circle-check"></i> ¡Importado a la Tienda!';
      if (typeof loadProducts === 'function') loadProducts();
      alert(`🎉 ¡"${product.title}" fue importado con éxito a tu tienda EcoMarvex!\n\nPrecio de venta: $${Number(data.sale_price).toLocaleString('es-AR')}\nTu ganancia estimada: $${Number(data.margin).toLocaleString('es-AR')}`);
    } else {
      btn.disabled = false;
      btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Reintentar Importación';
      alert(`Error al importar: ${data.error || 'No se pudo guardar el producto'}`);
    }
  } catch (err) {
    console.error("Error al importar producto:", err);
    btn.disabled = false;
    btn.innerHTML = '<i class="fa-solid fa-bolt"></i> Reintentar Importación';
    alert("Ocurrió un error de conexión al importar el producto.");
  }
}

async function syncDropsheableStock() {
  try {
    const res = await fetch('/api/admin/dropsheable/sync-stock', { method: 'POST' });
    const data = await res.json();
    if (data.success) {
      alert(`✅ Sincronización exitosa con Dropsheable:\n\nProductos verificados: ${data.local_products_checked}\nProductos con stock actualizado: ${data.updated_count}`);
      loadDropsheableCatalog();
    } else {
      alert(`Error al sincronizar stock: ${data.error}`);
    }
  } catch (e) {
    alert("Error de conexión al sincronizar stock.");
  }
}


// GESTIÓN WHATSAPP BOT 24/7 (BAILEYS QR)
let waPollInterval = null;

async function checkWhatsAppStatus() {
  const badge = document.getElementById('waConnectionBadge');
  if (!badge) return;

  try {
    const res = await fetch('/api/admin/whatsapp/status');
    const data = await res.json();

    if (data.connected) {
      badge.style.background = '#dcfce7';
      badge.style.color = '#15803d';
      badge.innerHTML = `<i class="fa-solid fa-circle-check"></i> Conectado: ${data.phone || 'Activo'}`;
      if (waPollInterval) {
        clearInterval(waPollInterval);
        waPollInterval = null;
      }
    } else if (data.has_qr) {
      badge.style.background = '#fef3c7';
      badge.style.color = '#b45309';
      badge.innerHTML = '<i class="fa-solid fa-qrcode"></i> Esperando Escaneo QR';
    } else {
      badge.style.background = '#fee2e2';
      badge.style.color = '#b91c1c';
      badge.innerHTML = '<i class="fa-solid fa-circle-xmark"></i> Desconectado';
    }
  } catch (e) {
    badge.style.background = '#f1f5f9';
    badge.style.color = '#64748b';
    badge.innerHTML = '<i class="fa-solid fa-signal"></i> Servicio en espera';
  }
}

async function openWhatsAppQrModal() {
  document.getElementById('whatsappQrModal').classList.add('open');
  await requestNewQrCode();
  
  // Polling para detectar cuando el usuario escanea el QR
  if (waPollInterval) clearInterval(waPollInterval);
  waPollInterval = setInterval(async () => {
    try {
      const res = await fetch('/api/admin/whatsapp/status');
      const data = await res.json();
      if (data.connected) {
        clearInterval(waPollInterval);
        waPollInterval = null;
        closeWhatsAppQrModal();
        checkWhatsAppStatus();
        alert("🎉 ¡WhatsApp vinculado con éxito! Tu bot responderá automáticamente 24/7.");
      }
    } catch (e) {}
  }, 3000);
}

function closeWhatsAppQrModal() {
  document.getElementById('whatsappQrModal').classList.remove('open');
  if (waPollInterval) {
    clearInterval(waPollInterval);
    waPollInterval = null;
  }
}

async function requestNewQrCode() {
  const loading = document.getElementById('waQrLoading');
  const img = document.getElementById('waQrImage');
  loading.style.display = 'block';
  img.style.display = 'none';

  try {
    const res = await fetch('/api/admin/whatsapp/qr');
    const data = await res.json();
    if (data.qr) {
      img.src = data.qr;
      loading.style.display = 'none';
      img.style.display = 'block';
    } else if (data.connected) {
      loading.innerHTML = '<p style="color:#15803d; font-weight:700;"><i class="fa-solid fa-circle-check"></i> ¡Tu WhatsApp ya está conectado!</p>';
    } else {
      loading.innerHTML = `<p style="color:#b91c1c;">${data.detail || 'Iniciando servicio de WhatsApp... reintenta en unos segundos.'}</p>`;
    }
  } catch (err) {
    loading.innerHTML = '<p style="color:#b91c1c;">Error conectando con el servicio de WhatsApp.</p>';
  }
}

async function toggleWaAutoReply(active) {
  try {
    await fetch('/api/admin/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ whatsapp_auto_reply: active ? '1' : '0' })
    });
  } catch (e) {
    console.error("Error toggling auto-reply", e);
  }
}

// ==========================================
// REGISTRO DE VENTA MANUAL (MANO A MANO)
// ==========================================
let allCachedProducts = [];

async function openManualSaleModal() {
  const modal = document.getElementById('manualSaleModal');
  const select = document.getElementById('manualSaleProduct');
  const assocSelect = document.getElementById('manualSaleAssociate');
  if (!modal || !select) return;
  modal.classList.add('open');
  modal.style.display = 'flex';
  
  try {
    const res = await fetch('/api/admin/products');
    const prods = await res.json();
    allCachedProducts = prods;
    select.innerHTML = '<option value="">-- Seleccionar perfume vendido --</option>';
    prods.forEach(p => {
      const stockBadge = p.stock > 0 ? `(Stock: ${p.stock})` : `(Sin stock)`;
      select.innerHTML += `<option value="${p.id}" data-price="${p.sale_price}">${p.title} ${stockBadge} - $${p.sale_price.toLocaleString('es-AR')}</option>`;
    });

    if (assocSelect) {
      try {
        const aRes = await fetch('/api/admin/associates');
        const assocs = await aRes.json();
        assocSelect.innerHTML = '<option value="">Venta directa propia (Sin asociado)</option>';
        assocs.forEach(a => {
          if (a.status === 'activo') {
            assocSelect.innerHTML += `<option value="${a.code}">${a.name} (Ref: ${a.code})</option>`;
          }
        });
      } catch (err) {
        console.warn("No se pudieron cargar asociados para venta manual:", err);
      }
    }
  } catch (err) {
    console.error("Error cargando productos para venta manual:", err);
  }
}

function closeManualSaleModal() {
  const modal = document.getElementById('manualSaleModal');
  if (!modal) return;
  modal.classList.remove('open');
  modal.style.display = 'none';
  document.getElementById('manualSaleForm').reset();
}

function onManualProductSelect(selectEl) {
  const selectedOpt = selectEl.options[selectEl.selectedIndex];
  const price = selectedOpt.getAttribute('data-price');
  if (price) {
    document.getElementById('manualSaleAmount').value = price;
  }
}

async function saveManualSale(e) {
  e.preventDefault();
  const productId = document.getElementById('manualSaleProduct').value;
  const amount = document.getElementById('manualSaleAmount').value;
  const paymentMethod = document.getElementById('manualSalePaymentMethod').value;
  const customerName = document.getElementById('manualSaleCustomer').value.trim() || 'Venta Directa / Mano a Mano';
  const notes = document.getElementById('manualSaleNotes').value.trim();
  const referralCode = document.getElementById('manualSaleAssociate') ? document.getElementById('manualSaleAssociate').value : '';

  try {
    const res = await fetch('/api/admin/orders/manual', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        product_id: parseInt(productId) || null,
        amount: parseFloat(amount) || 24900.0,
        payment_method: paymentMethod,
        customer_name: customerName,
        notes: notes,
        referral_code: referralCode
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error al registrar venta');

    alert("¡Venta manual registrada con éxito! El stock se ha actualizado y el ingreso fue sumado a la contabilidad.");
    closeManualSaleModal();
    if (typeof loadDashboardStats === 'function') loadDashboardStats();
    if (typeof loadOrders === 'function') loadOrders();
    if (typeof loadProducts === 'function') loadProducts();
    if (typeof loadAssociates === 'function') loadAssociates();
  } catch (err) {
    alert("Error: " + err.message);
  }
}

// ==========================================
// EMPRENDIMIENTOS ASOCIADOS (MARKETPLACE ECOMARVEX)
// ==========================================
let allCachedAssociates = [];

async function loadAssociates() {
  const tbody = document.getElementById('associatesTableBody');
  if (tbody) tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; padding:30px; color:#64748b;"><i class="fa-solid fa-circle-notch fa-spin"></i> Cargando emprendimientos asociados...</td></tr>';

  try {
    const res = await fetch('/api/admin/associates');
    allCachedAssociates = await res.json();
    renderAssociatesTable(allCachedAssociates);
    updateAssociatesKpi(allCachedAssociates);
    populateAdminAiStoreDropdown(allCachedAssociates);
  } catch (e) {
    console.error("Error cargando emprendimientos:", e);
    if (tbody) tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; color:#ef4444; padding:20px;">Error al cargar los emprendimientos asociados.</td></tr>';
  }
}

function populateAdminAiStoreDropdown(list) {
  const sel = document.getElementById('adminAiStoreSelect');
  if (!sel || !list || !list.length) return;
  sel.innerHTML = list.map(a => `<option value="${a.code}">${a.category_focus || a.name} (${a.owner_name || a.code})</option>`).join('');
}

function updateAssociatesKpi(associates) {
  const activeCount = associates.filter(a => a.status === 'activo').length;
  const totalSales = associates.reduce((acc, a) => acc + (a.total_sales || 0), 0);
  const totalOrders = associates.reduce((acc, a) => acc + (a.approved_orders_count || 0), 0);
  const totalEarned = associates.reduce((acc, a) => acc + (a.total_earned || 0), 0);
  const pendingPayout = associates.reduce((acc, a) => acc + (a.pending_balance || 0), 0);

  const elCount = document.getElementById('assocCount');
  const elSales = document.getElementById('assocTotalSales');
  const elOrders = document.getElementById('assocTotalOrdersCount');
  const elEarned = document.getElementById('assocTotalEarned');
  const elPending = document.getElementById('assocPendingPayout');

  if (elCount) elCount.innerText = activeCount;
  if (elSales) elSales.innerText = `$${totalSales.toLocaleString('es-AR')}`;
  if (elOrders) elOrders.innerText = `${totalOrders} pedidos confirmados`;
  if (elEarned) elEarned.innerText = `$${totalEarned.toLocaleString('es-AR')}`;
  if (elPending) {
    elPending.innerText = `$${pendingPayout.toLocaleString('es-AR')}`;
    elPending.style.color = pendingPayout > 0 ? '#dc2626' : '#16a34a';
  }
}

function renderAssociatesTable(list) {
  const tbody = document.getElementById('associatesTableBody');
  if (!tbody) return;

  if (!list || list.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="9" style="text-align:center; padding:40px 20px; color:#64748b;">
          <div style="font-size:1.8rem; margin-bottom:8px; color:#94a3b8;"><i class="fa-solid fa-store"></i></div>
          <p style="font-size:0.95rem; font-weight:600; margin:0 0 4px 0; color:#334155;">No hay emprendimientos asociados todavía</p>
          <p style="font-size:0.85rem; margin:0 0 16px 0;">Sumá emprendimientos familiares o amigos para que tengan su propia vidriera en la web.</p>
          <button class="btn-primary" onclick="openAssociateModal()" style="background:#10b981; margin:0 auto;">
            <i class="fa-solid fa-plus"></i> Asociar Primer Emprendimiento
          </button>
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = list.map(a => {
    const phoneClean = (a.phone || '').replace(/\D/g, '');
    const waUrl = phoneClean ? `https://wa.me/${phoneClean}` : '#';
    const storeLink = a.store_url || `https://ecomarvex.com/?tienda=${a.code}`;
    const commRate = a.commission_rate !== undefined && a.commission_rate !== null ? a.commission_rate : 7;
    const commText = a.commission_type === 'fixed'
      ? `$${(a.fixed_amount || 1500).toLocaleString('es-AR')} fijo / pedido`
      : (commRate === 0 ? '0% (Propio)' : `${commRate}% s/ venta`);

    const pendingStyle = (a.pending_balance > 0)
      ? 'color:#dc2626; font-weight:800; background:#fee2e2; padding:3px 8px; border-radius:6px; display:inline-block;'
      : 'color:#16a34a; font-weight:700; background:#dcfce7; padding:3px 8px; border-radius:6px; display:inline-block;';

    const payoutBtn = (a.pending_balance > 0)
      ? `<button class="btn-sm-action" style="background:#059669; color:white; padding:5px 8px;" onclick="openPayoutModal(${a.id})" title="Registrar liquidación de comisión">
           <i class="fa-solid fa-money-bill-transfer"></i> Liquidar
         </button>`
      : '';

    return `
      <tr>
        <td>
          <div style="font-weight:800; color:#0f172a;">${a.category_focus || a.name}</div>
          <div style="font-size:0.8rem; color:#475569; font-weight:600;">Titular: ${a.owner_name || '-'}</div>
          <div style="font-size:0.78rem; color:#64748b; display:flex; align-items:center; gap:6px;">
            <span>${a.phone || '-'}</span>
            ${phoneClean ? `<a href="${waUrl}" target="_blank" style="color:#22c55e;" title="Chatear por WhatsApp"><i class="fa-brands fa-whatsapp"></i></a>` : ''}
          </div>
        </td>
        <td>
          <div style="display:flex; align-items:center; gap:6px;">
            <a href="/?tienda=${a.code}" target="_blank" style="background:#eff6ff; color:#1d4ed8; font-weight:800; padding:3px 8px; border-radius:6px; font-size:0.82rem; border:1px solid #bfdbfe; text-decoration:none;">
              <i class="fa-solid fa-up-right-from-square"></i> ?tienda=${a.code}
            </a>
            <button class="btn-sm-action" style="padding:4px 7px; background:#f1f5f9; color:#475569;" onclick="copyAssociateLink('${storeLink}', this)" title="Copiar link de su tienda">
              <i class="fa-solid fa-copy"></i>
            </button>
          </div>
          <small style="font-size:0.74rem; color:#64748b;">ecomarvex.com/tienda/${a.code}</small>
        </td>
        <td>
          <span style="background:#f1f5f9; color:#334155; padding:3px 9px; border-radius:12px; font-size:0.82rem; font-weight:700;">
            ${a.products_count || 0} publicados
          </span>
        </td>
        <td><strong style="color:#0f766e;">${commText}</strong></td>
        <td>
          <div style="font-size:0.84rem; color:#334155; font-family:monospace; font-weight:600;">${a.payment_info || '<span style="color:#94a3b8; font-family:inherit;">A definir</span>'}</div>
        </td>
        <td>
          <strong>${a.approved_orders_count || 0} ventas</strong> (${a.total_items_sold || 0} unid.)<br>
          <span style="font-size:0.8rem; color:#64748b;">$${(a.total_sales || 0).toLocaleString('es-AR')}</span>
        </td>
        <td>
          <strong style="color:#047857;">$${(a.total_earned || 0).toLocaleString('es-AR')}</strong><br>
          <small style="color:#64748b;">Neto empr: $${(a.entrepreneur_net || 0).toLocaleString('es-AR')}</small>
        </td>
        <td>
          <div style="${pendingStyle}">$${(a.pending_balance || 0).toLocaleString('es-AR')}</div>
        </td>
        <td>
          <div style="display:flex; align-items:center; gap:6px;">
            ${payoutBtn}
            <button class="btn-sm-action" style="background:#f8fafc; border:1px solid #cbd5e1; color:#334155; padding:5px 8px;" onclick="openAssociateModal(${a.id})" title="Editar emprendimiento">
              <i class="fa-solid fa-pen-to-square"></i>
            </button>
            <button class="btn-sm-action" style="background:#fff1f2; border:1px solid #fecdd3; color:#e11d48; padding:5px 8px;" onclick="deleteAssociate(${a.id}, '${a.name.replace(/'/g, "\\'")}')" title="Eliminar emprendimiento">
              <i class="fa-solid fa-trash-can"></i>
            </button>
          </div>
        </td>
      </tr>
    `;
  }).join('');
}

function filterAssociatesTable() {
  const q = (document.getElementById('assocSearchInput')?.value || '').toLowerCase().trim();
  if (!q) {
    renderAssociatesTable(allCachedAssociates);
    return;
  }
  const filtered = allCachedAssociates.filter(a => 
    (a.name || '').toLowerCase().includes(q) || 
    (a.owner_name || '').toLowerCase().includes(q) || 
    (a.code || '').toLowerCase().includes(q) || 
    (a.category_focus || '').toLowerCase().includes(q)
  );
  renderAssociatesTable(filtered);
}

function openAssociateModal(assocId = null) {
  const modal = document.getElementById('associateModal');
  const title = document.getElementById('assocModalTitle');
  const form = document.getElementById('associateForm');
  if (!modal || !form) return;

  form.reset();
  document.getElementById('assocId').value = '';

  if (assocId) {
    const a = allCachedAssociates.find(x => x.id === assocId);
    if (a) {
      title.innerHTML = '<i class="fa-solid fa-store"></i> Editar Emprendimiento Asociado';
      document.getElementById('assocId').value = a.id;
      document.getElementById('assocName').value = a.name;
      if (document.getElementById('assocOwnerName')) document.getElementById('assocOwnerName').value = a.owner_name || '';
      if (document.getElementById('assocCategoryFocus')) document.getElementById('assocCategoryFocus').value = a.category_focus || a.name;
      if (document.getElementById('assocDescription')) document.getElementById('assocDescription').value = a.description || '';
      document.getElementById('assocPhone').value = a.phone;
      document.getElementById('assocCode').value = a.code;
      document.getElementById('assocCommType').value = a.commission_type || 'percentage';
      document.getElementById('assocCommValue').value = a.commission_type === 'fixed' ? (a.fixed_amount || 1500) : (a.commission_rate !== undefined ? a.commission_rate : 7);
      document.getElementById('assocPaymentInfo').value = a.payment_info || '';
      document.getElementById('assocNotes').value = a.notes || '';
      onAssocCommTypeChange();
    }
  } else {
    title.innerHTML = '<i class="fa-solid fa-store"></i> Asociar Nuevo Emprendimiento / Tienda';
    document.getElementById('assocCommType').value = 'percentage';
    document.getElementById('assocCommValue').value = '7';
    onAssocCommTypeChange();
  }

  modal.classList.add('open');
  modal.style.display = 'flex';
}

function closeAssociateModal() {
  const modal = document.getElementById('associateModal');
  if (modal) {
    modal.classList.remove('open');
    modal.style.display = 'none';
  }
}

function autoGenerateAssocCode() {
  const id = document.getElementById('assocId').value;
  if (id) return;
  const name = document.getElementById('assocName').value;
  const slug = name.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]/g, '');
  document.getElementById('assocCode').value = slug.slice(0, 15);
}

function onAssocCommTypeChange() {
  const type = document.getElementById('assocCommType').value;
  const label = document.getElementById('assocCommValLabel');
  const valInput = document.getElementById('assocCommValue');
  if (type === 'fixed') {
    if (label) label.innerText = 'Aporte Fijo por Pedido ($)';
    if (valInput && (!valInput.value || valInput.value === '7')) valInput.value = '1500';
  } else {
    if (label) label.innerText = 'Comisión Plataforma (%)';
    if (valInput && valInput.value === '1500') valInput.value = '7';
  }
}

async function saveAssociate(e) {
  e.preventDefault();
  const assocId = document.getElementById('assocId').value;
  const name = document.getElementById('assocName').value.trim();
  const ownerName = document.getElementById('assocOwnerName') ? document.getElementById('assocOwnerName').value.trim() : '';
  const categoryFocus = document.getElementById('assocCategoryFocus') ? document.getElementById('assocCategoryFocus').value.trim() : name;
  const description = document.getElementById('assocDescription') ? document.getElementById('assocDescription').value.trim() : '';
  const phone = document.getElementById('assocPhone').value.trim();
  const code = document.getElementById('assocCode').value.trim().toLowerCase();
  const commType = document.getElementById('assocCommType').value;
  const commVal = parseFloat(document.getElementById('assocCommValue').value) || 0;
  const paymentInfo = document.getElementById('assocPaymentInfo').value.trim();
  const notes = document.getElementById('assocNotes').value.trim();

  const payload = {
    id: assocId ? parseInt(assocId) : null,
    name: name,
    owner_name: ownerName,
    category_focus: categoryFocus,
    description: description,
    phone: phone,
    code: code,
    commission_type: commType,
    commission_rate: commType === 'percentage' ? commVal : 7.0,
    fixed_amount: commType === 'fixed' ? commVal : 1500.0,
    payment_info: paymentInfo,
    notes: notes,
    status: 'activo'
  };

  try {
    const res = await fetch('/api/admin/associates', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error al guardar emprendimiento');

    closeAssociateModal();
    loadAssociates();
    alert(`¡Emprendimiento "${name}" guardado con éxito!\nSu vidriera propia es: https://ecomarvex.com/?tienda=${data.code}`);
  } catch (err) {
    alert("Error: " + err.message);
  }
}

async function handleAdminAiPhotoUpload(e) {
  const file = e.target.files[0];
  if (!file) return;
  const fb = document.getElementById('adminAiPhotoFeedback');
  if (fb) {
    fb.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Subiendo imagen...';
    fb.style.color = '#0284c7';
  }
  const formData = new FormData();
  formData.append('file', file);
  try {
    const res = await fetch('/api/admin/upload', { method: 'POST', body: formData });
    const data = await res.json();
    if (res.ok && data.image_url) {
      document.getElementById('adminAiPhotoUrl').value = data.image_url;
      if (fb) {
        fb.innerHTML = '<i class="fa-solid fa-circle-check"></i> ¡Foto subida con éxito!';
        fb.style.color = '#16a34a';
      }
    } else {
      throw new Error(data.detail || 'Error subiendo imagen');
    }
  } catch (err) {
    if (fb) {
      fb.innerText = 'Error: ' + err.message;
      fb.style.color = '#dc2626';
    }
  }
}

async function adminPublishAssociateProductAi(e) {
  e.preventDefault();
  const btn = document.getElementById('adminAiPublishBtn');
  const storeCode = document.getElementById('adminAiStoreSelect').value;
  const rawText = document.getElementById('adminAiRawText').value.trim();
  const imageUrl = document.getElementById('adminAiPhotoUrl').value.trim();

  btn.disabled = true;
  btn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> La IA está redactando y publicando...';

  try {
    const res = await fetch('/api/associates/publish-ai', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        store_code: storeCode,
        raw_text: rawText,
        image_url: imageUrl
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error al publicar con IA');

    document.getElementById('adminAiRawText').value = '';
    document.getElementById('adminAiPhotoUrl').value = '';
    if (document.getElementById('adminAiPhotoFile')) document.getElementById('adminAiPhotoFile').value = '';
    if (document.getElementById('adminAiPhotoFeedback')) document.getElementById('adminAiPhotoFeedback').innerText = 'Producto publicado.';

    loadAssociates();
    if (typeof loadProducts === 'function') loadProducts();
    alert(`¡Publicado con éxito en la tienda "${data.store_name}"!\n\n• Título IA: ${data.title}\n• Precio: $${data.sale_price.toLocaleString('es-AR')}\n• Vidriera: ${data.store_url}`);
  } catch (err) {
    alert('Error: ' + err.message);
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> Procesar con IA y Publicar en su Tienda';
  }
}

async function deleteAssociate(id, name) {
  if (!confirm(`¿Estás seguro de que querés eliminar al asociado "${name}"?`)) return;

  try {
    const res = await fetch(`/api/admin/associates/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Error al eliminar asociado');
    loadAssociates();
  } catch (err) {
    alert("Error: " + err.message);
  }
}

function openPayoutModal(assocId) {
  const modal = document.getElementById('associatePayoutModal');
  const a = allCachedAssociates.find(x => x.id === assocId);
  if (!modal || !a) return;

  document.getElementById('payoutAssocId').value = a.id;
  document.getElementById('payoutAssocName').innerText = a.name;
  document.getElementById('payoutAssocBank').innerText = a.payment_info || 'No cargó alias/cbu';
  document.getElementById('payoutPendingDisplay').innerText = `$${(a.pending_balance || 0).toLocaleString('es-AR')}`;
  document.getElementById('payoutAmount').value = a.pending_balance || 0;
  document.getElementById('payoutNotes').value = `Liquidación comisiones venta ${a.name}`;

  modal.classList.add('open');
  modal.style.display = 'flex';
}

function closePayoutModal() {
  const modal = document.getElementById('associatePayoutModal');
  if (modal) {
    modal.classList.remove('open');
    modal.style.display = 'none';
  }
}

async function savePayout(e) {
  e.preventDefault();
  const assocId = document.getElementById('payoutAssocId').value;
  const amount = parseFloat(document.getElementById('payoutAmount').value);
  const notes = document.getElementById('payoutNotes').value.trim();

  try {
    const res = await fetch(`/api/admin/associates/${assocId}/payout`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ amount: amount, notes: notes })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error al registrar liquidación');

    closePayoutModal();
    loadAssociates();
    alert(`¡Liquidación de $${amount.toLocaleString('es-AR')} registrada con éxito para ${data.associate_name}!`);
  } catch (err) {
    alert("Error: " + err.message);
  }
}

function copyKitText(elementId, btnEl) {
  const textEl = document.getElementById(elementId);
  if (!textEl) return;
  const text = textEl.innerText;
  navigator.clipboard.writeText(text).then(() => {
    const originalHtml = btnEl.innerHTML;
    btnEl.innerHTML = '<i class="fa-solid fa-check"></i> ¡Copiado!';
    btnEl.style.opacity = '0.85';
    setTimeout(() => {
      btnEl.innerHTML = originalHtml;
      btnEl.style.opacity = '1';
    }, 2000);
  });
}

function copyAssociateLink(link, btnEl) {
  navigator.clipboard.writeText(link).then(() => {
    const originalHtml = btnEl.innerHTML;
    btnEl.innerHTML = '<i class="fa-solid fa-check" style="color:#10b981;"></i>';
    setTimeout(() => {
      btnEl.innerHTML = originalHtml;
    }, 2000);
  });
}




