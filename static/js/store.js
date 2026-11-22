// Estado del Carrito y Catálogo
let cart = JSON.parse(localStorage.getItem('dropship_cart') || '[]');
let catalogProducts = [];
let currentModalProduct = null;

document.addEventListener('DOMContentLoaded', () => {
  initProductsCache();
  updateCartBadge();
  setupSearch();
  checkUrlParams();
});

function initProductsCache() {
  const el = document.getElementById('productsCatalogData');
  if (el) {
    try {
      catalogProducts = JSON.parse(el.textContent);
    } catch (e) {
      console.error('Error parsing products data', e);
    }
  }
}

function saveCart() {
  localStorage.setItem('dropship_cart', JSON.stringify(cart));
  updateCartBadge();
  renderCartDrawer();
}

function updateCartBadge() {
  const count = cart.reduce((acc, item) => acc + item.quantity, 0);
  const badge = document.getElementById('cartCount');
  if (badge) badge.innerText = count;

  const mobileBar = document.getElementById('mobileCartBar');
  const mobileCount = document.getElementById('mobileCartCount');
  const mobileTotal = document.getElementById('mobileCartTotal');
  if (mobileBar) {
    if (count > 0) {
      const subtotal = cart.reduce((acc, i) => acc + (i.price * i.quantity), 0);
      if (mobileCount) mobileCount.innerText = count;
      if (mobileTotal) mobileTotal.innerText = `$${subtotal.toLocaleString('es-AR')}`;
      mobileBar.classList.add('visible');
    } else {
      mobileBar.classList.remove('visible');
    }
  }
}

function addToCart(id, title, price, image, origin = 'CABA / GBA', supplier = 'Dropsheable Mayorista') {
  const existing = cart.find(item => item.id === id);
  if (existing) {
    existing.quantity += 1;
    if (!existing.origin) existing.origin = origin;
    if (!existing.supplier) existing.supplier = supplier;
  } else {
    cart.push({ id, title, price, image, origin, supplier, quantity: 1 });
  }
  saveCart();
  
  // Abrir carrito y dar feedback
  const drawer = document.getElementById('cartDrawer');
  const overlay = document.getElementById('cartOverlay');
  if (drawer && !drawer.classList.contains('open')) {
    drawer.classList.add('open');
    overlay.classList.add('open');
  }
}

function updateQuantity(id, delta) {
  const item = cart.find(i => i.id === id);
  if (!item) return;
  
  item.quantity += delta;
  if (item.quantity <= 0) {
    cart = cart.filter(i => i.id !== id);
  }
  saveCart();
}

function removeFromCart(id) {
  cart = cart.filter(i => i.id !== id);
  saveCart();
}

function toggleCart() {
  const drawer = document.getElementById('cartDrawer');
  const overlay = document.getElementById('cartOverlay');
  drawer.classList.toggle('open');
  overlay.classList.toggle('open');
  if (drawer.classList.contains('open')) {
    renderCartDrawer();
  }
}

function renderCartDrawer() {
  const list = document.getElementById('cartItemsList');
  const alertEl = document.getElementById('cartLogisticsAlert');
  const subtotalEl = document.getElementById('cartSubtotal');
  const shippingEl = document.getElementById('cartShipping');
  const totalEl = document.getElementById('cartTotal');
  const checkoutBtn = document.getElementById('checkoutBtn');
  
  if (!list) return;

  if (cart.length === 0) {
    if (alertEl) alertEl.innerHTML = '';
    list.innerHTML = `
      <div class="cart-empty">
        <i class="fa-solid fa-basket-shopping"></i>
        <p>Tu carrito está vacío</p>
      </div>
    `;
    subtotalEl.innerText = '$0';
    if (shippingEl) shippingEl.innerText = '$0';
    totalEl.innerText = '$0';
    checkoutBtn.disabled = true;
    return;
  }

  let subtotal = 0;
  list.innerHTML = cart.map(item => {
    const lineTotal = item.price * item.quantity;
    subtotal += lineTotal;
    const itemOrigin = item.origin || 'CABA / GBA';
    return `
      <div class="cart-item">
        <img src="${item.image || 'https://via.placeholder.com/60'}" class="cart-item-img" alt="${item.title}">
        <div class="cart-item-info">
          <div class="cart-item-title">${item.title}</div>
          <div class="cart-item-price">$${item.price.toLocaleString('es-AR')}</div>
          <small style="font-size:0.72rem; color:#64748b;"><i class="fa-solid fa-location-dot"></i> ${itemOrigin}</small>
        </div>
        <div class="cart-item-qty">
          <button class="qty-btn" onclick="updateQuantity(${item.id}, -1)">-</button>
          <span>${item.quantity}</span>
          <button class="qty-btn" onclick="updateQuantity(${item.id}, 1)">+</button>
        </div>
        <button class="cart-item-remove" onclick="removeFromCart(${item.id})"><i class="fa-solid fa-trash-can"></i></button>
      </div>
    `;
  }).join('');

  // Análisis Logístico de Orígenes de Envío
  // Lógica de Envío Gratis (3 perfumes o compra >= $70.000) y Juntadas
  const totalItems = cart.reduce((acc, it) => acc + it.quantity, 0);
  const cfg = window.STORE_CONFIG || { shippingFlatRate: 0, freeShippingMin: 70000 };
  const freeThreshold = cfg.freeShippingMin || 70000;
  const isFreeShipping = totalItems >= 3 || subtotal >= freeThreshold;

  if (alertEl) {
    if (isFreeShipping) {
      alertEl.innerHTML = `
        <div class="logistics-box unified" style="background:#ecfdf5; border:1px solid #6ee7b7; color:#065f46; display:flex; align-items:center; gap:10px; padding:10px 14px; border-radius:8px;">
          <i class="fa-solid fa-gift" style="color:#10b981; font-size:1.5rem;"></i>
          <div>
            <strong style="color:#065f46; font-size:0.95rem;">🎉 ¡Tenés Envío 100% GRATIS!</strong>
            <p style="margin:2px 0 0; font-size:0.8rem; color:#047857;">Alcanzaste la promo de 3 o más perfumes (o compra mayor a $70.000).</p>
          </div>
        </div>
      `;
    } else {
      const needed = 3 - totalItems;
      alertEl.innerHTML = `
        <div class="logistics-box unified" style="background:#eff6ff; border:1px solid #bfdbfe; color:#1e40af; display:flex; align-items:center; gap:10px; padding:10px 14px; border-radius:8px;">
          <i class="fa-solid fa-truck-fast" style="color:#3b82f6; font-size:1.4rem;"></i>
          <div>
            <strong style="color:#1e40af; font-size:0.95rem;">Retiro en mano $0 / Envío a convenir</strong>
            <p style="margin:2px 0 0; font-size:0.8rem; color:#1d4ed8;">¡Sumá <strong>${needed} perfume${needed > 1 ? 's' : ''} más</strong> y llevate el <strong>Envío 100% GRATIS</strong>!</p>
          </div>
        </div>
      `;
    }
  }

  // Costo de envío
  let shippingCost = 0;
  if (!isFreeShipping && cfg.shippingFlatRate > 0) {
    shippingCost = cfg.shippingFlatRate;
  }

  subtotalEl.innerText = `$${subtotal.toLocaleString('es-AR')}`;
  
  if (shippingEl) {
    if (isFreeShipping) {
      shippingEl.innerHTML = `<span style="color:#10b981; font-weight:700;"><i class="fa-solid fa-gift"></i> ¡GRATIS!</span>`;
    } else {
      shippingEl.innerHTML = `<span style="color:#0284c7; font-weight:600; font-size:0.85rem;">A convenir según zona (o Retiro $0)</span>`;
    }
  }

  const finalTotal = subtotal + shippingCost;
  totalEl.innerText = `$${finalTotal.toLocaleString('es-AR')}`;
  checkoutBtn.disabled = false;
}

// Filtro de categorías
function filterCategory(category) {
  document.querySelectorAll('.cat-pill').forEach(btn => {
    btn.classList.toggle('active', btn.innerText === category || (category === 'Todos' && btn.innerText.includes('Todos')));
  });

  document.querySelectorAll('.product-card').forEach(card => {
    const cardCat = card.getAttribute('data-category');
    if (category === 'Todos' || cardCat === category) {
      card.style.display = 'flex';
    } else {
      card.style.display = 'none';
    }
  });
}

// Búsqueda en vivo
function setupSearch() {
  const input = document.getElementById('searchInput');
  if (!input) return;
  input.addEventListener('input', (e) => {
    const q = e.target.value.toLowerCase().trim();
    document.querySelectorAll('.product-card').forEach(card => {
      const title = card.getAttribute('data-title');
      if (title.includes(q)) {
        card.style.display = 'flex';
      } else {
        card.style.display = 'none';
      }
    });
  });
}

function openCheckoutModal() {
  if (cart.length === 0) return;
  toggleCart(); // Cierra el drawer
  updateCheckoutPaymentSummary();
  document.getElementById('checkoutModal').classList.add('open');
}

function toggleShippingMode(mode) {
  const fields = document.getElementById('shippingAddressFields');
  const custAddress = document.getElementById('custAddress');
  const custCity = document.getElementById('custCity');
  const custProvince = document.getElementById('custProvince');

  if (mode === 'correo') {
    if (fields) fields.style.display = 'block';
    if (custAddress) custAddress.required = true;
    if (custCity) custCity.required = true;
    if (custProvince) custProvince.required = true;
  } else {
    if (fields) fields.style.display = 'none';
    if (custAddress) { custAddress.required = false; custAddress.value = ''; }
    if (custCity) { custCity.required = false; custCity.value = ''; }
    if (custProvince) { custProvince.required = false; custProvince.value = ''; }
  }
  updateCheckoutPaymentSummary();
}

function updateCheckoutPaymentSummary() {
  if (cart.length === 0) return;
  const subtotal = cart.reduce((acc, it) => acc + (it.price * it.quantity), 0);
  const totalItems = cart.reduce((acc, it) => acc + it.quantity, 0);
  const cfg = window.STORE_CONFIG || { shippingFlatRate: 0, freeShippingMin: 70000, bankTransferDiscountPct: 10 };
  const freeThreshold = cfg.freeShippingMin || 70000;
  const isFreeShipping = totalItems >= 3 || subtotal >= freeThreshold;

  const shippingModeInput = document.querySelector('input[name="shippingMode"]:checked');
  const shippingMode = shippingModeInput ? shippingModeInput.value : 'juntada';

  let shippingCost = 0;
  if (shippingMode === 'correo' && !isFreeShipping && cfg.shippingFlatRate > 0) {
    shippingCost = cfg.shippingFlatRate;
  }

  const payMethodInput = document.querySelector('input[name="payMethod"]:checked');
  const payMethod = payMethodInput ? payMethodInput.value : 'mercadopago';

  let discountAmount = 0;
  if (payMethod === 'transferencia') {
    const discountPct = cfg.bankTransferDiscountPct || 10;
    discountAmount = Math.round(subtotal * (discountPct / 100));
  }

  const finalTotal = Math.max(0, subtotal - discountAmount + shippingCost);

  const subtotalEl = document.getElementById('checkoutSubtotal');
  const discountRowEl = document.getElementById('checkoutDiscountRow');
  const discountEl = document.getElementById('checkoutDiscount');
  const shippingEl = document.getElementById('checkoutShipping');
  const totalEl = document.getElementById('checkoutTotal');
  const modalTotalEl = document.getElementById('modalTotal');

  if (subtotalEl) subtotalEl.innerText = `$${subtotal.toLocaleString('es-AR')}`;
  
  if (discountRowEl && discountEl) {
    if (discountAmount > 0) {
      discountRowEl.style.display = 'flex';
      discountEl.innerText = `-$${discountAmount.toLocaleString('es-AR')}`;
    } else {
      discountRowEl.style.display = 'none';
    }
  }

  if (shippingEl) {
    if (shippingMode === 'juntada') {
      shippingEl.innerHTML = `<span style="color:#10b981; font-weight:700;">🤝 Retiro en Mano ($0)</span>`;
    } else if (isFreeShipping || shippingCost === 0) {
      shippingEl.innerHTML = `<span style="color:#10b981; font-weight:700;"><i class="fa-solid fa-gift"></i> ¡Bonificado ($0)!</span>`;
    } else {
      shippingEl.innerHTML = `$${shippingCost.toLocaleString('es-AR')} <small style="color:#64748b">(A convenir)</small>`;
    }
  }

  if (totalEl) totalEl.innerText = `$${finalTotal.toLocaleString('es-AR')}`;
  if (modalTotalEl) modalTotalEl.innerText = `$${finalTotal.toLocaleString('es-AR')}`;
}

function closeCheckoutModal() {
  document.getElementById('checkoutModal').classList.remove('open');
}

async function submitOrder(e) {
  e.preventDefault();
  const btn = document.getElementById('submitOrderBtn');
  btn.disabled = true;
  btn.innerText = 'Procesando pedido...';

  const shippingModeInput = document.querySelector('input[name="shippingMode"]:checked');
  const shippingMode = shippingModeInput ? shippingModeInput.value : 'juntada';

  let address = (document.getElementById('custAddress').value || '').trim();
  let city = (document.getElementById('custCity').value || '').trim();
  let province = (document.getElementById('custProvince').value || '').trim();
  let zip = (document.getElementById('custZip').value || '').trim();

  if (shippingMode === 'juntada') {
    address = "Retiro en Mano / Juntada entre amigos (A coordinar por WhatsApp)";
    city = city || "Luján / Zona Cercana";
    province = province || "Buenos Aires";
  }

  const referralCode = localStorage.getItem('ecomarvex_ref') || sessionStorage.getItem('ecomarvex_ref') || '';

  const payload = {
    customer_name: document.getElementById('custName').value.trim(),
    customer_phone: document.getElementById('custPhone').value.trim(),
    customer_email: document.getElementById('custEmail').value.trim(),
    shipping_address: address,
    shipping_city: city,
    shipping_province: province,
    shipping_postal_code: zip,
    payment_method: document.querySelector('input[name="payMethod"]:checked').value,
    notes: (document.getElementById('orderNotes') ? document.getElementById('orderNotes').value.trim() : '') + (shippingMode === 'juntada' ? ' [Modalidad: Juntada entre amigos / Retiro en mano]' : ' [Modalidad: Envío por Correo / Andreani]'),
    items: cart.map(it => ({ product_id: it.id, quantity: it.quantity })),
    referral_code: referralCode
  };

  try {
    const res = await fetch('/api/checkout', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();

    if (!res.ok) {
      alert(data.detail || 'Error procesando la orden.');
      btn.disabled = false;
      btn.innerText = 'Confirmar y Pagar';
      return;
    }

    // Vaciar carrito
    cart = [];
    saveCart();
    closeCheckoutModal();

    // Mostrar modal de éxito según medio de pago
    showSuccessModal(data);
  } catch (err) {
    alert('Error de conexión con el servidor.');
    btn.disabled = false;
    btn.innerText = 'Confirmar y Pagar';
  }
}

function showSuccessModal(data) {
  const modal = document.getElementById('successModal');
  const codeEl = document.getElementById('successCode');
  const titleEl = document.getElementById('successTitle');
  const msgEl = document.getElementById('successMessage');
  const actionEl = document.getElementById('successAction');

  codeEl.innerText = data.order_code;

  if (data.payment_method === 'mercadopago' && data.mp_init_point) {
    const qrUrl = `https://api.qrserver.com/v1/create-qr-code/?size=200x200&margin=1&data=${encodeURIComponent(data.mp_init_point)}`;
    titleEl.innerText = '¡Pedido Registrado con Éxito!';
    msgEl.innerText = 'Podés abonar al instante mediante Mercado Pago (Tarjetas, Débito, Cuotas o Dinero en Cuenta):';
    actionEl.innerHTML = `
      <div class="payment-qr-wrap mp-qr">
        <img src="${qrUrl}" alt="QR Mercado Pago" class="payment-qr-img" loading="lazy">
        <div class="payment-qr-title" style="color:#0284c7;"><i class="fa-solid fa-qrcode"></i> QR Mercado Pago</div>
        <p class="payment-qr-hint">Escaneá con tu celular o con la app de Mercado Pago para pagar con tarjeta, cuotas o saldo.</p>
      </div>
      <a href="${data.mp_init_point}" class="btn-primary-link" target="_blank" style="margin-top:8px;">
        <i class="fa-solid fa-credit-card"></i> Pagar con Mercado Pago en esta pantalla
      </a>
    `;
  } else if (data.payment_method === 'whatsapp' && data.whatsapp_url) {
    titleEl.innerText = '¡Pedido Casi Listo!';
    msgEl.innerText = 'Haz clic para enviar el detalle de tu orden por WhatsApp y coordinar el despacho:';
    actionEl.innerHTML = `
      <a href="${data.whatsapp_url}" class="btn-whatsapp-link" target="_blank">
        <i class="fa-brands fa-whatsapp"></i> Enviar Pedido a WhatsApp
      </a>
    `;
  } else if (data.payment_method === 'transferencia' && data.bank_info) {
    const finalAmount = data.bank_info.final_amount || data.total;
    const alias = data.bank_info.bank_alias || 'vida.rucula';
    const cbu = data.bank_info.bank_cbu || '0000003100017567089887';
    const holder = data.bank_info.bank_holder || 'Tomas Reis';
    const bank = data.bank_info.bank_name || 'Mercado Pago';
    const phone = (window.STORE_CONFIG && window.STORE_CONFIG.whatsappPhone) || '5491100000000';
    const waText = encodeURIComponent(`¡Hola! Ya realicé la transferencia de mi orden ${data.order_code} por un total de $${finalAmount.toLocaleString('es-AR')}. Adjunto el comprobante.`);
    const transferQrData = `0000003100017567089887`;
    const qrUrl = `https://api.qrserver.com/v1/create-qr-code/?size=200x200&margin=1&data=${encodeURIComponent(transferQrData)}`;

    titleEl.innerText = '¡Pedido Registrado con Éxito!';
    msgEl.innerHTML = `Tenés un <strong>10% OFF bonificado</strong> por abonar con Transferencia Directa.`;
    
    actionEl.innerHTML = `
      <div class="transfer-payment-details">
        <div class="transfer-amount-highlight">
          <span>Total con 10% OFF aplicado:</span>
          <h3>$${finalAmount.toLocaleString('es-AR')}</h3>
        </div>
        <div class="bank-card-data">
          <div class="bank-row">
            <span>Banco / Entidad:</span>
            <strong>${bank}</strong>
          </div>
          <div class="bank-row">
            <span>Titular:</span>
            <strong>${holder}</strong>
          </div>
          <div class="bank-row alias-row">
            <div>
              <span style="font-size:0.75rem; color:#64748b; display:block;">ALIAS DE PAGO:</span>
              <span class="alias-pill">${alias}</span>
            </div>
            <button type="button" class="btn-copy-alias" onclick="copyAlias('${alias}', this)">
              <i class="fa-solid fa-copy"></i> Copiar Alias
            </button>
          </div>
          <div class="bank-row" style="margin-top:6px; font-size:0.82rem;">
            <span>CBU / CVU:</span>
            <code>${cbu}</code>
          </div>
        </div>

        <!-- QR de Transferencia Bancaria Directa -->
        <div class="payment-qr-wrap transfer-qr">
          <img src="${qrUrl}" alt="QR Transferencia Directa" class="payment-qr-img" loading="lazy">
          <div class="payment-qr-title" style="color:#15803d;"><i class="fa-solid fa-qrcode"></i> QR Transferencia Directa</div>
          <p class="payment-qr-hint">Escaneá desde tu celular con cualquier app bancaria o billetera virtual (Mercado Pago, Cuenta DNI, BNA+, Ualá, etc.).</p>
        </div>

        <p class="transfer-notice">
          <i class="fa-solid fa-circle-info"></i> Realizá la transferencia desde tu homebanking o app favorita y envianos el comprobante por WhatsApp para despachar tu pedido.
        </p>
        <a href="https://wa.me/${phone}?text=${waText}" class="btn-whatsapp-comprobante" target="_blank">
          <i class="fa-brands fa-whatsapp"></i> Enviar Comprobante por WhatsApp
        </a>
      </div>
    `;
  } else {
    titleEl.innerText = '¡Pedido Recibido!';
    msgEl.innerText = 'Nos pondremos en contacto contigo a la brevedad para coordinar la entrega.';
    actionEl.innerHTML = '';
  }

  modal.classList.add('open');
}

function closeSuccessModal() {
  document.getElementById('successModal').classList.remove('open');
}

function checkUrlParams() {
  const params = new URLSearchParams(window.location.search);
  const tiendaParam = params.get('tienda') || params.get('ref');
  if (tiendaParam && tiendaParam.trim()) {
    const cleanStore = tiendaParam.trim().toLowerCase();
    localStorage.setItem('ecomarvex_ref', cleanStore);
    sessionStorage.setItem('ecomarvex_ref', cleanStore);
    // Activar vidriera de la tienda si coincide con una píldora de emprendimiento
    const pillBtn = document.querySelector(`.store-pill[data-store-pill="${cleanStore}"]`);
    if (pillBtn) {
      pillBtn.click();
    } else {
      const banner = document.getElementById('referredBanner');
      const nameEl = document.getElementById('referredCodeName');
      if (banner && nameEl) {
        nameEl.innerText = cleanStore;
        banner.style.display = 'block';
      }
    }
  }

  const successOrder = params.get('order_success');
  if (successOrder) {
    alert(`¡Gracias por tu pago! Tu orden ${successOrder} fue aprobada con éxito.`);
    window.history.replaceState({}, document.title, "/");
  }
  const prodId = params.get('producto') || params.get('p');
  if (prodId) {
    openProductModal(parseInt(prodId));
  }
}

let currentActiveStoreSlug = 'all';

function filterStore(storeSlug, storeName = '', storeDesc = '', categoryFocus = '') {
  currentActiveStoreSlug = storeSlug;

  // Actualizar estado visual de los botones de tiendas
  document.querySelectorAll('.store-pill').forEach(btn => {
    const isTarget = btn.getAttribute('data-store-pill') === storeSlug;
    btn.classList.toggle('active', isTarget);
    if (isTarget) {
      btn.style.background = '#0284c7';
      btn.style.color = '#fff';
      btn.style.borderColor = '#0284c7';
    } else {
      btn.style.background = '#f8fafc';
      btn.style.color = '#1e293b';
      btn.style.borderColor = '#cbd5e1';
    }
  });

  const header = document.getElementById('activeStoreHeader');
  const titleEl = document.getElementById('activeStoreTitle');
  const descEl = document.getElementById('activeStoreDesc');

  if (storeSlug === 'all') {
    if (header) header.style.display = 'none';
    document.querySelectorAll('.product-card').forEach(card => {
      card.style.display = 'flex';
    });
    return;
  }

  if (header && titleEl && descEl) {
    titleEl.innerText = storeName || storeSlug.toUpperCase();
    descEl.innerText = storeDesc || 'Vidriera de productos propios en EcoMarvex Marketplace.';
    header.style.display = 'flex';
  }

  let visibleCount = 0;
  document.querySelectorAll('.product-card').forEach(card => {
    const cardStore = (card.getAttribute('data-store') || 'ecomarvex').toLowerCase();
    const cardCat = (card.getAttribute('data-category') || '').toLowerCase();
    const matchStore = (cardStore === storeSlug.toLowerCase()) ||
      (categoryFocus && cardCat.includes(categoryFocus.toLowerCase())) ||
      (storeSlug === 'ecomarvex' && (cardStore === 'ecomarvex' || cardCat.includes('perfume') || cardCat.includes('inmediato') || cardCat.includes('árabe')));

    if (matchStore) {
      card.style.display = 'flex';
      visibleCount++;
    } else {
      card.style.display = 'none';
    }
  });
}

function copyCurrentStoreLink() {
  const url = currentActiveStoreSlug && currentActiveStoreSlug !== 'all'
    ? `${window.location.origin}/?tienda=${currentActiveStoreSlug}`
    : window.location.origin;
  navigator.clipboard.writeText(url).then(() => {
    alert(`¡Enlace de la tienda copiado!\n${url}\n\nYa podés pegarlo en tu WhatsApp, estados o Instagram.`);
  });
}

function openEntrepreneurAiModal() {
  const modal = document.getElementById('entrepreneurAiModal');
  if (!modal) return;
  if (currentActiveStoreSlug && currentActiveStoreSlug !== 'all' && currentActiveStoreSlug !== 'ecomarvex') {
    const sel = document.getElementById('entStoreSelect');
    if (sel) sel.value = currentActiveStoreSlug;
  }
  modal.classList.add('open');
}

function closeEntrepreneurAiModal() {
  const modal = document.getElementById('entrepreneurAiModal');
  if (modal) modal.classList.remove('open');
}

async function handleEntrepreneurPhotoUpload(e) {
  const file = e.target.files[0];
  if (!file) return;
  const statusEl = document.getElementById('entPhotoStatus');
  if (statusEl) {
    statusEl.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Subiendo imagen...';
    statusEl.style.color = '#0284c7';
  }
  const formData = new FormData();
  formData.append('file', file);
  try {
    const res = await fetch('/api/admin/upload', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    if (res.ok && data.image_url) {
      document.getElementById('entUploadedImageUrl').value = data.image_url;
      if (statusEl) {
        statusEl.innerHTML = '<i class="fa-solid fa-circle-check"></i> ¡Foto cargada y lista para la IA!';
        statusEl.style.color = '#16a34a';
      }
    } else {
      throw new Error(data.detail || 'Error al subir foto');
    }
  } catch (err) {
    if (statusEl) {
      statusEl.innerText = 'No se pudo subir la foto: ' + err.message;
      statusEl.style.color = '#dc2626';
    }
  }
}

async function submitEntrepreneurAiProduct(e) {
  e.preventDefault();
  const btn = document.getElementById('entSubmitBtn');
  const storeCode = document.getElementById('entStoreSelect').value;
  const rawText = document.getElementById('entRawText').value.trim();
  const imageUrl = document.getElementById('entUploadedImageUrl').value.trim();
  const customPrice = document.getElementById('entCustomPrice').value;
  const customStock = document.getElementById('entCustomStock').value;

  btn.disabled = true;
  btn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> La IA está armando y publicando tu aviso...';

  try {
    const res = await fetch('/api/associates/publish-ai', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        store_code: storeCode,
        raw_text: rawText,
        image_url: imageUrl,
        sale_price: customPrice ? parseFloat(customPrice) : null,
        stock: customStock ? parseInt(customStock) : 5
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Error al publicar con IA');

    alert(`¡Producto publicado con éxito en ${data.store_name}!\n\nTítulo creado por IA: ${data.title}\nPrecio: $${data.sale_price.toLocaleString('es-AR')}`);
    window.location.href = `/?tienda=${storeCode}`;
  } catch (err) {
    alert('Error: ' + err.message);
    btn.disabled = false;
    btn.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> Procesar con IA y Publicar en mi Tienda';
  }
}

// ==========================================
// CONTROLADOR DEL MODAL DE DETALLE DE PRODUCTO
// ==========================================
async function openProductModal(productId) {
  let p = catalogProducts.find(item => item.id === productId);
  if (!p) {
    try {
      const res = await fetch(`/api/products/${productId}`);
      if (res.ok) {
        p = await res.json();
      }
    } catch (e) {
      console.error(e);
    }
  }
  if (!p) return;

  currentModalProduct = p;

  const modal = document.getElementById('productModal');
  const mainImg = document.getElementById('modalMainImg');
  const catBadge = document.getElementById('modalCatBadge');
  const thumbsBar = document.getElementById('modalThumbnails');
  const originTag = document.getElementById('modalOriginTag');
  const dispatchTag = document.getElementById('modalDispatchTag');
  const titleEl = document.getElementById('modalTitle');
  const supplierEl = document.getElementById('modalSupplierName');
  const skuEl = document.getElementById('modalSku');
  const oldPriceEl = document.getElementById('modalOldPrice');
  const salePriceEl = document.getElementById('modalSalePrice');
  const discountBadge = document.getElementById('modalDiscountBadge');
  const qtyInput = document.getElementById('modalQtyInput');
  const fullDescEl = document.getElementById('modalFullDescription');
  const waBtn = document.getElementById('modalWhatsAppBtn');

  // Resetear cantidad a 1
  if (qtyInput) qtyInput.value = 1;

  // Galería de Imágenes
  let images = p.images || [];
  if ((!images || images.length === 0) && p.image_url) {
    images = [p.image_url];
  }
  if (mainImg) {
    mainImg.src = images.length > 0 ? images[0] : (p.image_url || '');
    mainImg.alt = p.title;
  }
  // Textos y Logística
  const isOnDemand = (p.stock === 0) || (p.dispatch_time && p.dispatch_time.includes('7 a 15')) || (p.shipping_origin && p.shipping_origin.includes('Rosario'));

  if (catBadge) {
    if (isOnDemand && p.category && (p.category.includes('Inmediato') || p.category.includes('En Mano'))) {
      if (p.title.includes('Femme') || p.title.includes('Mujer')) {
        catBadge.innerText = '🌸 Perfumes Mujer (A Pedido)';
      } else if (p.title.includes('Homme') || p.title.includes('Hombre')) {
        catBadge.innerText = '👑 Perfumes Hombre (A Pedido)';
      } else {
        catBadge.innerText = '⏳ Por Encargo (Rosario)';
      }
    } else {
      catBadge.innerText = p.category || 'General';
    }
  }

  // Renderizar Miniaturas si hay más de 1 imagen
  if (originTag) originTag.innerHTML = `<i class="fa-solid fa-location-dot"></i> ${isOnDemand ? 'Despacho desde Rosario (Por Encargo)' : (p.shipping_origin || 'Buenos Aires (Stock Inmediato)')}`;
  if (dispatchTag) dispatchTag.innerHTML = `<i class="fa-solid fa-clock"></i> ${isOnDemand ? 'A Pedido (7 a 15 días)' : (p.dispatch_time || 'Despacho en 24 hs')}`;
  if (titleEl) titleEl.innerText = p.title;
  if (supplierEl) supplierEl.innerText = (p.store_name && p.store_name !== 'EcoMarvex Perfumería') ? p.store_name : ((p.supplier_name && !p.supplier_name.includes('Dropsheable')) ? p.supplier_name : 'EcoMarvex (Stock Propio)');
  if (skuEl) skuEl.innerText = p.supplier_sku ? `SKU: ${p.supplier_sku}` : (p.store_slug && p.store_slug !== 'ecomarvex' ? `Emprendimiento: ${p.store_name || p.store_slug}` : `Presentación: 50ml Eau de Parfum`);

  // Precios y Descuento
  const salePrice = p.sale_price || 0;
  const oldPrice = p.discount_price && p.discount_price > salePrice ? p.discount_price : Math.round(salePrice * 1.2);
  if (salePriceEl) salePriceEl.innerText = `$${salePrice.toLocaleString('es-AR')}`;

  const transferPrice = Math.round(salePrice * 0.90);
  const modalTransferPriceEl = document.getElementById('modalTransferPrice');
  if (modalTransferPriceEl) {
    modalTransferPriceEl.innerText = transferPrice.toLocaleString('es-AR');
  }

  if (oldPrice > salePrice) {
    if (oldPriceEl) {
      oldPriceEl.innerText = `$${Math.round(oldPrice).toLocaleString('es-AR')}`;
      oldPriceEl.style.display = 'inline';
    }
    if (discountBadge) {
      const discountPct = Math.round(((oldPrice - salePrice) / oldPrice) * 100);
      discountBadge.innerText = `${discountPct}% OFF`;
      discountBadge.style.display = 'inline-block';
    }
  } else {
    if (oldPriceEl) oldPriceEl.style.display = 'none';
    if (discountBadge) discountBadge.style.display = 'none';
  }

  // Descripción Completa preservando saltos de línea y estructura
  if (fullDescEl) {
    const rawDesc = p.description || 'Este producto cuenta con garantía de fábrica y despacho directo.';
    const formattedDesc = escapeHtml(rawDesc).replace(/\r\n|\r|\n/g, '<br>');
    fullDescEl.innerHTML = formattedDesc;
  }

  // Botón directo a WhatsApp para consultar
  if (waBtn) {
    const rawSellerPhone = (p.seller_whatsapp || '').replace(/\D/g, '');
    const phone = rawSellerPhone || (window.STORE_CONFIG && window.STORE_CONFIG.whatsappPhone) || '5491100000000';
    let msg = `¡Hola! Quería consultar por el producto "${p.title}" ($${salePrice.toLocaleString('es-AR')}) que vi en EcoMarvex.`;
    if (isOnDemand) {
      msg = `¡Hola EcoMarvex! Quiero encargar a pedido el perfume "${p.title}" (50ml EDP) con plazo estimado de 7 a 15 días (envío desde Rosario).`;
    }
    const refCode = localStorage.getItem('ecomarvex_ref') || sessionStorage.getItem('ecomarvex_ref');
    if (refCode) {
      msg += ` (Tienda: ${refCode})`;
    }
    waBtn.href = `https://wa.me/${phone}?text=${encodeURIComponent(msg)}`;
  }

  // Abrir Modal
  if (modal) modal.classList.add('open');
  document.body.style.overflow = 'hidden';
}

function setModalMainImage(url, thumbEl) {
  const mainImg = document.getElementById('modalMainImg');
  if (mainImg) mainImg.src = url;
  document.querySelectorAll('.thumb-item').forEach(el => el.classList.remove('active'));
  if (thumbEl) thumbEl.classList.add('active');
}

function closeProductModal(event) {
  if (event && event.target && !event.target.classList.contains('product-modal-overlay') && !event.target.closest('.close-product-modal-btn')) {
    return;
  }
  const modal = document.getElementById('productModal');
  if (modal) modal.classList.remove('open');
  document.body.style.overflow = '';
}

function changeModalQty(delta) {
  const input = document.getElementById('modalQtyInput');
  if (!input) return;
  let val = parseInt(input.value) || 1;
  val = Math.max(1, Math.min(99, val + delta));
  input.value = val;
}

function addModalProductToCart() {
  if (!currentModalProduct) return;
  const qtyInput = document.getElementById('modalQtyInput');
  const qty = parseInt(qtyInput ? qtyInput.value : 1) || 1;
  
  for (let i = 0; i < qty; i++) {
    addToCart(
      currentModalProduct.id,
      currentModalProduct.title,
      currentModalProduct.sale_price,
      currentModalProduct.image_url,
      currentModalProduct.shipping_origin || 'CABA / GBA',
      currentModalProduct.supplier_name || 'Dropsheable Mayorista'
    );
  }
  
  closeProductModal();
}

function escapeHtml(text) {
  if (!text) return '';
  const map = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#039;'
  };
  return String(text).replace(/[&<>"']/g, function(m) { return map[m]; });
}

// ==========================================
// UTILIDADES PARA COPIAR ALIAS
// ==========================================
function copyAlias(alias, btn) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(alias).then(() => {
      btnFeedback(btn);
    }).catch(() => {
      fallbackCopy(alias, btn);
    });
  } else {
    fallbackCopy(alias, btn);
  }
}

function fallbackCopy(text, btn) {
  const ta = document.createElement('textarea');
  ta.value = text;
  document.body.appendChild(ta);
  ta.select();
  try {
    document.execCommand('copy');
    btnFeedback(btn);
  } catch (err) {
    alert('Alias: ' + text);
  }
  document.body.removeChild(ta);
}

function btnFeedback(btn) {
  if (!btn) return;
  const original = btn.innerHTML;
  btn.innerHTML = `<i class="fa-solid fa-check"></i> ¡Copiado!`;
  btn.style.background = '#059669';
  setTimeout(() => {
    btn.innerHTML = original;
    btn.style.background = '';
  }, 2500);
}

// ==========================================
// ASESOR VIRTUAL IA (CHATBOT EN LA WEB)
// ==========================================
let assistantHistory = [];
let isAssistantSending = false;

function toggleStoreAssistant() {
  const drawer = document.getElementById('storeAssistantDrawer');
  if (!drawer) return;
  const isHidden = drawer.style.display === 'none' || !drawer.style.display;
  if (isHidden) {
    drawer.style.display = 'flex';
    setTimeout(() => {
      const input = document.getElementById('assistantInput');
      if (input && window.innerWidth > 600) input.focus();
    }, 150);
  } else {
    drawer.style.display = 'none';
  }
}

function askQuickPrompt(text) {
  const input = document.getElementById('assistantInput');
  if (input) input.value = text;
  sendAssistantMessage(text);
}

function handleAssistantSubmit(e) {
  e.preventDefault();
  const input = document.getElementById('assistantInput');
  if (!input) return;
  const text = input.value.trim();
  if (!text) return;
  input.value = '';
  sendAssistantMessage(text);
}

function formatAssistantText(text) {
  if (!text) return '';
  let formatted = text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
  
  // Convertir **negrita**
  formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  // Convertir *cursiva*
  formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');
  // Convertir saltos de línea
  formatted = formatted.replace(/\n\n/g, '<br><br>').replace(/\n/g, '<br>');
  return formatted;
}

async function sendAssistantMessage(text) {
  if (isAssistantSending) return;
  isAssistantSending = true;

  const msgsContainer = document.getElementById('assistantMessages');
  const typingIndicator = document.getElementById('assistantTyping');
  const chips = document.getElementById('assistantQuickChips');
  if (chips) chips.style.display = 'none';

  // 1. Renderizar mensaje del usuario
  const userDiv = document.createElement('div');
  userDiv.className = 'assistant-msg user';
  userDiv.innerHTML = `<div class="msg-bubble">${formatAssistantText(text)}</div>`;
  msgsContainer.appendChild(userDiv);
  msgsContainer.scrollTop = msgsContainer.scrollHeight;

  // 2. Mostrar indicador de tipeo
  if (typingIndicator) typingIndicator.style.display = 'flex';

  try {
    const res = await fetch('/api/assistant/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: text,
        history: assistantHistory
      })
    });

    const data = await res.json();
    if (typingIndicator) typingIndicator.style.display = 'none';

    // 3. Renderizar respuesta del bot
    const botDiv = document.createElement('div');
    botDiv.className = 'assistant-msg bot';

    let prodsHtml = '';
    if (data.recommended_products && data.recommended_products.length > 0) {
      prodsHtml = `
        <div class="assistant-products-grid">
          ${data.recommended_products.map(p => `
            <div class="assistant-prod-card">
              <img src="${p.image_url || '/static/images/ecomarvex_logo_500x500.png'}" alt="${p.title}" loading="lazy">
              <div class="assistant-prod-card-info">
                <strong>${p.title}</strong>
                <span>$${(p.sale_price || 24900).toLocaleString('es-AR')}</span>
              </div>
              <button type="button" class="assistant-prod-card-btn" onclick="openProductModal(${p.id})">
                <i class="fa-solid fa-eye"></i> Ver
              </button>
            </div>
          `).join('')}
        </div>
      `;
    }

    const waBtnHtml = data.whatsapp_url ? `
      <div>
        <a href="${data.whatsapp_url}" target="_blank" class="assistant-wa-card-btn">
          <i class="fa-brands fa-whatsapp"></i> Hablar con Tomás por WhatsApp
        </a>
      </div>
    ` : '';

    botDiv.innerHTML = `
      <div class="msg-bubble">
        ${formatAssistantText(data.reply || '')}
        ${prodsHtml}
        ${waBtnHtml}
      </div>
    `;
    msgsContainer.appendChild(botDiv);
    msgsContainer.scrollTop = msgsContainer.scrollHeight;

    // Actualizar historial local
    assistantHistory.push({ role: 'user', content: text });
    if (data.reply) {
      assistantHistory.push({ role: 'assistant', content: data.reply });
    }
  } catch (err) {
    console.error("Error en Asesor IA:", err);
    if (typingIndicator) typingIndicator.style.display = 'none';

    const errDiv = document.createElement('div');
    errDiv.className = 'assistant-msg bot';
    const waPhone = window.STORE_CONFIG?.whatsappPhone ? window.STORE_CONFIG.whatsappPhone.replace(/\D/g, '') : '5492323331513';
    const waFallback = `https://wa.me/${waPhone}?text=${encodeURIComponent('Hola Tomás! Estaba consultando en la web por: ' + text)}`;
    errDiv.innerHTML = `
      <div class="msg-bubble">
        Disculpame, hubo un inconveniente de conexión momentáneo. Podés consultarle directamente a Tomás por WhatsApp para coordinar al instante:
        <br><br>
        <a href="${waFallback}" target="_blank" class="assistant-wa-card-btn">
          <i class="fa-brands fa-whatsapp"></i> Escribir a Tomás por WhatsApp
        </a>
      </div>
    `;
    msgsContainer.appendChild(errDiv);
    msgsContainer.scrollTop = msgsContainer.scrollHeight;
  } finally {
    isAssistantSending = false;
  }
}

