// interfaces/whatsapp/index.js
// ============================================
// WHATSAPP BRIDGE — Connects WhatsApp to your agent
// ============================================
//
// HOW IT WORKS:
// 1. Connects to WhatsApp (you scan a QR code once)
// 2. When you message your own number, this catches it
// 3. Sends the message to your Python API server
// 4. Returns the response back to WhatsApp
//
// HOW TO RUN:
//   node index.js
//
// FIRST TIME: A QR code appears in terminal.
//   - Open WhatsApp on your phone
//   - Settings → Linked Devices → Link a Device
//   - Scan the QR code
//   - Done! You're connected.
//
// AFTER THAT: No QR code needed, auto-connects.
//
// ============================================

const {
    default: makeWASocket,
    useMultiFileAuthState,
    DisconnectReason,
    fetchLatestBaileysVersion
} = require('@whiskeysockets/baileys')

const axios = require('axios')
const qrcode = require('qrcode-terminal')
const pino = require('pino')
require('dotenv').config({ path: '../../.env' })

// ============================================
// CONFIGURATION
// ============================================
const AGENT_API_URL = process.env.AGENT_API_URL || 'http://localhost:8000'
const API_KEY = process.env.INTERNAL_API_KEY || 'my-secret-weekend-key'

// Your WhatsApp number (with country code, no +)
// Example: India +91 9876543210 → '919876543210@s.whatsapp.net'
// Example: US +1 5551234567 → '15551234567@s.whatsapp.net'
const YOUR_NUMBER = process.env.WHATSAPP_YOUR_NUMBER || ''

// ============================================
// Store pending confirmations
// Format: { phoneNumber: originalMessage }
// ============================================
const pendingConfirmations = {}

// ============================================
// CONNECT TO WHATSAPP
// ============================================
async function startWhatsAppBot() {
    // Load or create auth state (saves QR login)
    const { state, saveCreds } = await useMultiFileAuthState('./auth')
    const { version } = await fetchLatestBaileysVersion()

    console.log('🔄 Connecting to WhatsApp...')

    const sock = makeWASocket({
        version,
        auth: state,
        // Suppress excessive logging
        logger: pino({ level: 'silent' }),
        printQRInTerminal: false  // We handle QR ourselves
    })

    // Save credentials when they update
    sock.ev.on('creds.update', saveCreds)

    // ---- CONNECTION EVENTS ----
    sock.ev.on('connection.update', ({ connection, lastDisconnect, qr }) => {

        // QR code appeared — show it in terminal
        if (qr) {
            console.log('\n📱 Scan this QR code with WhatsApp:')
            console.log('   (WhatsApp → Settings → Linked Devices → Link a Device)\n')
            qrcode.generate(qr, { small: true })
        }

        if (connection === 'open') {
            console.log('\n✅ WhatsApp connected!')
            console.log(`   Watching for messages from: ${YOUR_NUMBER || 'ALL numbers (⚠️ set WHATSAPP_YOUR_NUMBER)'}`)
            console.log('   Send yourself a WhatsApp message to test it!\n')
        }

        if (connection === 'close') {
            const shouldReconnect =
                lastDisconnect?.error?.output?.statusCode !== DisconnectReason.loggedOut

            console.log('⚠️  WhatsApp disconnected.')

            if (shouldReconnect) {
                console.log('🔄 Reconnecting...')
                setTimeout(startWhatsAppBot, 3000)
            } else {
                console.log('❌ Logged out. Delete the ./auth folder and restart.')
            }
        }
    })

    // ---- MESSAGE HANDLER ----
    sock.ev.on('messages.upsert', async ({ messages, type }) => {
        // Only handle new incoming messages
        if (type !== 'notify') return

        for (const msg of messages) {
            // Skip messages sent by the bot itself
            if (msg.key.fromMe) continue
            console.log(`DEBUG all messages - from: ${msg.key.remoteJid}, fromMe: ${msg.key.fromMe}`)

            // Skip if no message content
            if (!msg.message) continue

            const from = msg.key.remoteJid  // sender's ID
            // Allow both @s.whatsapp.net and @lid formats
            const allowedFormats = [
                YOUR_NUMBER + '@s.whatsapp.net',
                YOUR_NUMBER + '@lid'
            ]
            const isGroup = from.endsWith('@g.us')

            if (YOUR_NUMBER && !allowedFormats.includes(from) && !isGroup) {
                console.log(`🚫 Blocked: ${from}`)
                continue
            }
            console.log(`✅ Allowed: ${from}`)

            // console.log(`📨 Allowed message from: ${from}`)
            // ---- SECURITY: Only respond to your number ----
            // if (YOUR_NUMBER) {
            //     const expectedId = YOUR_NUMBER + '@s.whatsapp.net'
            //     const isGroup = from.endsWith('@g.us')

            //     if (from !== expectedId && !isGroup) {
            //         console.log(`🚫 Ignored message from unauthorized number: ${from}`)
            //         continue
            //     }
            // } else {
            //     console.log(`⚠️  WARNING: No WHATSAPP_YOUR_NUMBER set. Responding to everyone!`)
            // }

            // Extract text from message
            const text = extractText(msg)
            if (!text) continue

            console.log(`📨 Message from ${from}: "${text}"`)

            // ---- Handle confirmation responses ----
            if (pendingConfirmations[from]) {
                const normalized = text.toLowerCase().trim()

                if (normalized === 'yes' || normalized === '1' ||
                    normalized === 'yes, do it' || normalized === 'confirm') {

                    const originalMessage = pendingConfirmations[from]
                    delete pendingConfirmations[from]

                    await sendWhatsAppMessage(sock, from, '⚙️ Got it! Working on it...')

                    const response = await callAgentAPI(
                        originalMessage,
                        from,
                        true  // confirmed = true
                    )
                    await sendWhatsAppMessage(sock, from, response.reply)

                } else {
                    delete pendingConfirmations[from]
                    await sendWhatsAppMessage(sock, from, '❌ Cancelled. No action taken.')
                }

                continue
            }

            // ---- Normal message ----
            await sendWhatsAppMessage(sock, from, '🤔 Thinking...')

            const response = await callAgentAPI(text, from, false)

            if (response.needs_confirmation) {
                pendingConfirmations[from] = text
                await sendWhatsAppMessage(
                    sock,
                    from,
                    `⚠️ I need your approval:\n\n${response.action_description}\n\nReply *yes* to confirm or *no* to cancel.`
                )
            } else {
                await sendWhatsAppMessage(sock, from, response.reply)
            }
        }
    })
}

// ============================================
// HELPER: Extract text from any message type
// ============================================
function extractText(msg) {
    return (
        msg.message?.conversation ||
        msg.message?.extendedTextMessage?.text ||
        msg.message?.imageMessage?.caption ||
        ''
    ).trim()
}

// ============================================
// HELPER: Send a WhatsApp message
// ============================================
async function sendWhatsAppMessage(sock, to, text) {
    try {
        await sock.sendMessage(to, { text })
    } catch (error) {
        console.error('Failed to send message:', error.message)
    }
}

// ============================================
// HELPER: Call the Python API
// ============================================
async function callAgentAPI(message, userId, confirmed = false) {
    try {
        const response = await axios.post(
            `${AGENT_API_URL}/agent/run`,
            {
                message: message,
                user_id: userId,
                interface: 'whatsapp',
                confirmed: confirmed
            },
            {
                headers: {
                    'Content-Type': 'application/json',
                    'x-api-key': API_KEY
                },
                timeout: 30000  // 30 second timeout
            }
        )
        return response.data
    } catch (error) {
        console.error('API error:', error.message)
        return {
            reply: '❌ Sorry, I had a technical issue. Please try again.',
            needs_confirmation: false
        }
    }
}

// ============================================
// START
// ============================================
console.log('🤖 Starting WhatsApp Bridge...')
console.log(`   API URL: ${AGENT_API_URL}`)
console.log('   Make sure your Python API server is running first!\n')

startWhatsAppBot().catch(console.error)
