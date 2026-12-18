/**
 * api.js — Layanan komunikasi ke endpoint backend /api/chat
 * MotoDoctorAI — Sistem Pakar Diagnosis Kerusakan Motor
 */
import {
  MOCK_CLARIFICATION_RESPONSE,
  MOCK_FINAL_RESPONSE,
  MOCK_NO_KNOWLEDGE_RESPONSE
} from '../mock/mockData.js';

const API_BASE_URL = import.meta.env.VITE_API_URL || '';

/**
 * Mendapatkan atau membuat session ID yang persisten selama tab terbuka.
 */
export function getOrCreateSessionId() {
  let sessionId = sessionStorage.getItem('motodoctor_session_id');
  if (!sessionId) {
    sessionId = 'sess_' + Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
    sessionStorage.setItem('motodoctor_session_id', sessionId);
  }
  return sessionId;
}

/**
 * Reset session ID untuk konsultasi motor baru.
 */
export function createNewSessionId() {
  const newSessionId = 'sess_' + Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
  sessionStorage.setItem('motodoctor_session_id', newSessionId);
  return newSessionId;
}

/**
 * Kirim pesan ke backend /api/chat.
 */
export async function sendMessage(message, isMockMode = false) {
  const sessionId = getOrCreateSessionId();

  // Mode mock offline untuk demonstrasi atau pengujian tanpa backend
  if (isMockMode) {
    await new Promise((resolve) => setTimeout(resolve, 600)); // Simulasi jeda jaringan
    const lower = message.toLowerCase();
    if (lower.includes('tidak tahu') || lower.includes('diluar konteks')) {
      return MOCK_NO_KNOWLEDGE_RESPONSE;
    } else if (lower.includes('brebet') || lower.includes('mogok') || lower.includes('bunyi')) {
      return MOCK_FINAL_RESPONSE;
    } else {
      return MOCK_CLARIFICATION_RESPONSE;
    }
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        sessionId,
        message,
      }),
    });

    if (!response.ok) {
      throw new Error(`Server merespons dengan status ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (err) {
    console.error('API Error:', err);
    throw new Error('Gagal terhubung ke server sistem pakar. Pastikan backend aktif.');
  }
}

