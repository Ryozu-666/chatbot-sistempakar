import React from 'react';
import { SearchIcon, RefreshIcon } from './Icons.jsx';

export default function MessageItem({
  message,
  onSelectOption,
  onToggleWhy,
  onNewSession,
  onRetry,
}) {
  const isUser = message.sender === 'user';
  const status = message.status || 'normal';

  let statusClass = '';
  if (status === 'greeting') statusClass = 'greeting';
  else if (status === 'no_knowledge') statusClass = 'no-knowledge';
  else if (status === 'error') statusClass = 'error';

  // Deteksi tingkat urgensi dari fakta atau teks
  const urgensiFact = message.facts?.find(
    (f) => f.object === 'saran' && f.attribute === 'urgensi'
  );
  let urgensiVal = urgensiFact?.value?.toLowerCase();
  if (!urgensiVal && message.text) {
    if (message.text.includes('BERHENTI SEKARANG') || message.text.includes('berhenti_sekarang')) {
      urgensiVal = 'berhenti_sekarang';
    } else if (message.text.includes('SEGERA PERIKSA') || message.text.includes('segera_periksa')) {
      urgensiVal = 'segera_periksa';
    } else if (message.text.includes('AMAN LANJUT') || message.text.includes('aman_lanjut')) {
      urgensiVal = 'aman_lanjut';
    }
  }

  // Format teks untuk menghilangkan underscore (_) agar mudah dibaca manusia
  const formatFriendlyText = (str) => {
    if (!str || typeof str !== 'string') return str;
    return str.replace(/_/g, ' ');
  };

  // Bersihkan teks pesan dari pola pilihan underscore
  const renderMessageText = (text) => {
    if (!text || typeof text !== 'string') return text;
    return text.replace(/([a-zA-Z0-9]+)_([a-zA-Z0-9]+)/g, '$1 $2');
  };

  const urgensiDotColor =
    urgensiVal === 'berhenti_sekarang'
      ? 'var(--danger)'
      : urgensiVal === 'segera_periksa'
      ? 'var(--warning)'
      : 'var(--success)';

  return (
    <div className={`message-bubble-wrapper ${isUser ? 'user' : 'system'}`}>
      <div className={`message-bubble ${isUser ? 'user' : 'system'} ${statusClass}`}>
        {/* Badge Urgensi Keselamatan Khusus Status Final */}
        {status === 'final' && urgensiVal && (
          <div className={`urgensi-badge ${urgensiVal}`}>
            <span className="status-dot" style={{ backgroundColor: urgensiDotColor }} />
            <span>
              {urgensiVal === 'berhenti_sekarang' && 'URGENSI: BERHENTI SEKARANG & MATIKAN MESIN'}
              {urgensiVal === 'segera_periksa' && 'URGENSI: SEGERA PERIKSA KE BENGKEL'}
              {urgensiVal === 'aman_lanjut' && 'URGENSI: AMAN LANJUT BERKENDARA'}
            </span>
          </div>
        )}

        {/* Teks pesan dirender dengan aman */}
        <div>{renderMessageText(message.text)}</div>

        {/* Pilihan Cepat (Quick Options) saat butuh klarifikasi */}
        {message.options && message.options.length > 0 && (
          <div className="quick-options-container">
            {message.options.map((opt) => (
              <button
                key={opt}
                className="btn-quick-option"
                onClick={() => onSelectOption(opt)}
                title={`Pilih ${formatFriendlyText(opt)}`}
              >
                {formatFriendlyText(opt)}
              </button>
            ))}
          </div>
        )}

        {/* Aksi Tambahan untuk Jawaban Final */}
        {status === 'final' && (
          <div className="final-actions">
            <button
              className="btn-action primary"
              onClick={onToggleWhy}
              title="Buka rincian aturan dan alasan sistem pakar"
            >
              <SearchIcon />
              <span>Mengapa jawaban ini?</span>
            </button>
            <button
              className="btn-action"
              onClick={onNewSession}
              title="Mulai konsultasi motor baru"
            >
              <RefreshIcon />
              <span>Konsultasi baru</span>
            </button>
          </div>
        )}

        {/* Tombol Coba Lagi untuk Pesan Error Jaringan */}
        {status === 'error' && onRetry && (
          <div style={{ marginTop: '8px' }}>
            <button className="btn-action primary" onClick={onRetry}>
              <RefreshIcon />
              <span>Coba lagi</span>
            </button>
          </div>
        )}
      </div>

      <span className="message-time">{message.time || ''}</span>
    </div>
  );
}
