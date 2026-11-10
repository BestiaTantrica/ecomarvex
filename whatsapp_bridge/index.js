const { default: makeWASocket, useMultiFileAuthState, DisconnectReason } = require('@whiskeysockets/baileys');
const QRCode = require('qrcode');
const http = require('http');
const path = require('path');
const fs = require('fs');
const pino = require('pino');

const PORT = 3001;
const AUTH_DIR = path.join(__dirname, 'auth_info');
const API_URL = 'http://127.0.0.1:8000/api/admin/ai/whatsapp-reply';

let sock = null;
let lastQr = null;
let isConnected = false;
let connectedPhone = null;

async function startWhatsApp() {
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);

  sock = makeWASocket({
    auth: state,
    printQRInTerminal: true,
    logger: pino({ level: 'silent' }),
    browser: ['EcoMarvex Tienda', 'Chrome', '120.0.0']
  });

  sock.ev.on('creds.update', saveCreds);

  sock.ev.on('connection.update', async (update) => {
    const { connection, lastDisconnect, qr } = update;

    if (qr) {
      try {
        lastQr = await QRCode.toDataURL(qr, { width: 300, margin: 2 });
        isConnected = false;
        console.log('[WhatsApp] Nuevo código QR generado.');
      } catch (err) {
        console.error('[WhatsApp] Error convirtiendo QR a data URL:', err);
      }
    }

    if (connection === 'close') {
      const statusCode = lastDisconnect?.error?.output?.statusCode;
      const shouldReconnect = statusCode !== DisconnectReason.loggedOut;
      isConnected = false;
      connectedPhone = null;
      console.log(`[WhatsApp] Conexión cerrada. Razón/Código: ${statusCode}. Reconectando: ${shouldReconnect}`);

      if (shouldReconnect) {
        setTimeout(startWhatsApp, 3000);
      } else {
        console.log('[WhatsApp] Sesión cerrada permanentemente. Limpiando credenciales...');
        fs.rmSync(AUTH_DIR, { recursive: true, force: true });
        lastQr = null;
        setTimeout(startWhatsApp, 3000);
      }
    } else if (connection === 'open') {
      isConnected = true;
      lastQr = null;
      connectedPhone = sock.user?.id ? sock.user.id.split(':')[0] : 'Conectado';
      console.log(`[WhatsApp] ¡Conexión establecida con éxito! Número: ${connectedPhone}`);
    }
  });

  // Caché de deduplicación de IDs de mensaje para evitar doble respuesta
  const processedMsgIds = new Map();
  // Buffer de acumulación de mensajes por contacto (debounce de 3 segundos)
  const messageBuffers = new Map();

  // Limpieza periódica de IDs viejos cada 5 minutos
  setInterval(() => {
    const now = Date.now();
    for (const [id, ts] of processedMsgIds.entries()) {
      if (now - ts > 10 * 60 * 1000) processedMsgIds.delete(id);
    }
  }, 5 * 60 * 1000);

  // Escuchar mensajes entrantes para responder automáticamente 24/7
  sock.ev.on('messages.upsert', async (m) => {
    if (m.type !== 'notify') return;

    for (const msg of m.messages) {
      const remoteJid = msg.key.remoteJid;
      if (!remoteJid || remoteJid.includes('@g.us') || remoteJid.includes('status@broadcast')) {
        continue; // Ignorar grupos y estados de WhatsApp
      }

      // Si Tomás responde manualmente desde su teléfono, pausar auto-respuesta por 12 horas
      if (msg.key.fromMe) {
        console.log(`[WhatsApp] Tomás envió un mensaje manual a ${remoteJid}. Pausando auto-respuesta 12h.`);
        try {
          fetch('http://127.0.0.1:8000/api/admin/ai/whatsapp-human-takeover', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sender_jid: remoteJid, hours: 12 })
          }).catch(() => {});
        } catch (_) {}
        continue;
      }

      const msgId = msg.key.id;
      if (msgId) {
        if (processedMsgIds.has(msgId)) {
          console.log(`[WhatsApp] Mensaje duplicado omitido (${msgId})`);
          continue;
        }
        processedMsgIds.set(msgId, Date.now());
      }

      const text = msg.message?.conversation ||
                   msg.message?.extendedTextMessage?.text ||
                   msg.message?.imageMessage?.caption;

      if (!text || text.trim().length === 0) continue;

      console.log(`[WhatsApp] Mensaje recibido de ${remoteJid}: "${text}"`);

      // Acumular en buffer con debounce de 3 segundos para que si el cliente manda 2 mensajes seguidos,
      // se responda a todo junto de manera coherente y humana.
      let buf = messageBuffers.get(remoteJid);
      if (!buf) {
        buf = { texts: [], timer: null, lastMsg: msg };
        messageBuffers.set(remoteJid, buf);
      }
      buf.texts.push(text.trim());
      buf.lastMsg = msg;

      if (buf.timer) clearTimeout(buf.timer);

      // Mostrar presencia de "escribiendo..." tras 1 segundo
      setTimeout(() => {
        sock.sendPresenceUpdate('composing', remoteJid).catch(() => {});
      }, 1000);

      buf.timer = setTimeout(async () => {
        const fullCustomerMessage = buf.texts.join('\n');
        const lastQuotedMsg = buf.lastMsg;
        messageBuffers.delete(remoteJid);

        try {
          console.log(`[WhatsApp] Procesando consulta consolidada para ${remoteJid}: "${fullCustomerMessage}"`);
          const response = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ customer_message: fullCustomerMessage, sender_jid: remoteJid })
          });

          if (!response.ok) {
            console.error('[WhatsApp] Error desde FastAPI /api/admin/ai/whatsapp-reply');
            await sock.sendPresenceUpdate('paused', remoteJid).catch(() => {});
            return;
          }

          const data = await response.json();
          const replyText = data.reply;

          if (data.ignored || !replyText || replyText.trim() === 'IGNORAR' || replyText.trim().startsWith('IGNORAR')) {
            console.log(`[WhatsApp] Mensaje de ${remoteJid} IGNORADO (Razón: ${data.reason || 'personal'}). No se responde.`);
            await sock.sendPresenceUpdate('paused', remoteJid).catch(() => {});
            return;
          }

          // Delay natural de tipeo (2.5 a 4 segundos)
          const delayMs = Math.floor(Math.random() * 1500) + 2500;
          await new Promise((resolve) => setTimeout(resolve, delayMs));

          await sock.sendMessage(remoteJid, { text: replyText }, { quoted: lastQuotedMsg });
          console.log(`[WhatsApp] ¡Respuesta enviada con éxito a ${remoteJid}!`);
          await sock.sendPresenceUpdate('paused', remoteJid).catch(() => {});
        } catch (err) {
          console.error('[WhatsApp] Error procesando mensaje consolidado:', err);
          await sock.sendPresenceUpdate('paused', remoteJid).catch(() => {});
        }
      }, 3000);
    }
  });
}

// Servidor HTTP interno para el Panel de Control
const server = http.createServer((req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    res.writeHead(200);
    res.end();
    return;
  }

  if (req.url === '/status' && req.method === 'GET') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      connected: isConnected,
      phone: connectedPhone,
      has_qr: !!lastQr
    }));
  } else if (req.url === '/qr' && req.method === 'GET') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      connected: isConnected,
      qr: lastQr
    }));
  } else if (req.url === '/disconnect' && req.method === 'POST') {
    try {
      isConnected = false;
      connectedPhone = null;
      lastQr = null;
      if (sock) {
        sock.logout();
      }
      fs.rmSync(AUTH_DIR, { recursive: true, force: true });
      setTimeout(startWhatsApp, 2000);
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ success: true }));
    } catch (err) {
      res.writeHead(500, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ success: false, error: err.message }));
    }
  } else {
    res.writeHead(404);
    res.end('Not Found');
  }
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`[WhatsApp Bridge] Servidor interno escuchando en http://127.0.0.1:${PORT}`);
  startWhatsApp();
});
