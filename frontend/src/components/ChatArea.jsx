import React, { useState, useRef, useEffect } from 'react';
import MessageItem from './MessageItem.jsx';
import { ArrowRightIcon } from './Icons.jsx';

const SAMPLE_QUESTIONS = [
  "Motor matic brebet pas ditarik gas",
  "Motor tiba-tiba mogok setelah lewat genangan air hujan",
  "Tarikan berat dan gredek saat RPM rendah",
  "Mesin overheating dan lampu indikator nyala"
];

export default function ChatArea({
  messages,
  isProcessing,
  onSendMessage,
  onSelectOption,
  onToggleWhy,
  onNewSession,
  onRetry,
  inputPrefill,
}) {
  const [inputText, setInputText] = useState('');
  const messagesEndRef = useRef(null);
  const scrollContainerRef = useRef(null);
  const [userHasScrolledUp, setUserHasScrolledUp] = useState(false);

  // Efek prefill (misal dari tombol koreksi fakta)
  useEffect(() => {
    if (inputPrefill) {
      setInputText(inputPrefill);
    }
  }, [inputPrefill]);

  // Pantau scroll pengguna
  const handleScroll = () => {
    if (!scrollContainerRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = scrollContainerRef.current;
    const isAtBottom = scrollHeight - scrollTop - clientHeight < 50;
    setUserHasScrolledUp(!isAtBottom);
  };

  // Auto-scroll ke bawah saat ada pesan baru
  useEffect(() => {
    if (!userHasScrolledUp && messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isProcessing, userHasScrolledUp]);

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!inputText.trim() || isProcessing) return;
    onSendMessage(inputText.trim());
    setInputText('');
    setUserHasScrolledUp(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleChipClick = (question) => {
    if (isProcessing) return;
    onSendMessage(question);
    setUserHasScrolledUp(false);
  };

  const charCount = inputText.length;
  const isNearLimit = charCount >= 400;

  return (
    <div className="chat-column">
      {/* Daftar Pesan */}
      <div
        className="messages-list"
        ref={scrollContainerRef}
        onScroll={handleScroll}
        role="log"
        aria-live="polite"
        aria-label="Riwayat percakapan konsultasi"
      >
        {messages.map((msg) => (
          <MessageItem
            key={msg.id}
            message={msg}
            onSelectOption={onSelectOption}
            onToggleWhy={onToggleWhy}
            onNewSession={onNewSession}
            onRetry={onRetry}
          />
        ))}

        {/* Indikator Sedang Memproses */}
        {isProcessing && (
          <div className="message-bubble-wrapper system">
            <div className="message-bubble system" style={{ color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span className="status-dot" style={{ backgroundColor: 'var(--accent)' }} />
              <span>Menganalisis keluhan berdasarkan basis pengetahuan...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Bar */}
      <div className="chat-input-bar">
        {/* Quick Suggestion Chips */}
        {messages.length <= 2 && (
          <div className="quick-chips-wrapper">
            <span className="quick-chips-label">Contoh keluhan:</span>
            {SAMPLE_QUESTIONS.map((q, idx) => (
              <button
                key={idx}
                type="button"
                className="chip-item"
                onClick={() => handleChipClick(q)}
                disabled={isProcessing}
              >
                {q}
              </button>
            ))}
          </div>
        )}

        <form onSubmit={handleSubmit} className="input-wrapper">
          <textarea
            className="chat-textarea"
            placeholder={isProcessing ? 'Menunggu respons diagnosis...' : 'Ketik keluhan motor Anda (misal: Honda Beat brebet saat hujan)...'}
            value={inputText}
            onChange={(e) => setInputText(e.target.value.slice(0, 500))}
            onKeyDown={handleKeyDown}
            disabled={isProcessing}
            rows={1}
            aria-label="Pesan keluhan mesin motor"
          />
          <button
            type="submit"
            className="btn-send"
            disabled={!inputText.trim() || isProcessing}
            title="Kirim pesan (Enter)"
          >
            <span>Kirim</span>
            <ArrowRightIcon />
          </button>
        </form>

        <div className="input-footer">
          <span>Tekan <strong>Enter</strong> untuk mengirim, <strong>Shift+Enter</strong> untuk baris baru</span>
          {isNearLimit && (
            <span style={{ color: charCount >= 490 ? 'var(--danger)' : 'var(--warning)', fontWeight: 600 }}>
              {charCount} / 500 karakter
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
