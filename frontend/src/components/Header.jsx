import React, { useState } from 'react';

export default function Header({ meta, onNewSession }) {
  const [showTooltip, setShowTooltip] = useState(false);

  const isLLM = meta?.modeLLM === 'llm';
  const modeText = isLLM ? 'Mode: AI / LLM' : 'Mode: Rule Engine';
  const modeDesc = isLLM
    ? 'LLM mengekstrak keluhan dan menyusun teks penjelasan. Keputusan diagnosis ditentukan mesin Forward Chaining.'
    : 'Mode fallback memakai pencocokan kata kunci dan templat. Mesin diagnosis aturan tetap aktif.';

  return (
    <header className="app-header">
      <div className="brand-section">
        <div className="brand-info">
          <h1 className="brand-title">MotoDoctor AI</h1>
          <span className="brand-subtitle">Diagnosis kerusakan motor 4-tak</span>
        </div>
      </div>

      <div className="header-meta">
        <span className="meta-pill" title="Sumber pengetahuan dan tanggal pembaruan">
          {meta?.sumber ? `${meta.sumber} (${meta?.tanggalData || '2026-10-30'})` : `Buku Manual Pabrikan (${meta?.tanggalData || '2026-10-30'})`}
        </span>

        <div
          className="meta-pill"
          style={{ position: 'relative', cursor: 'pointer' }}
          onClick={() => setShowTooltip(!showTooltip)}
          onMouseEnter={() => setShowTooltip(true)}
          onMouseLeave={() => setShowTooltip(false)}
          tabIndex={0}
          role="button"
          aria-label={modeText}
        >
          <span
            className="status-dot"
            style={{ backgroundColor: isLLM ? 'var(--success)' : 'var(--warning)' }}
          />
          <span style={{ fontWeight: 600 }}>{modeText}</span>

          {showTooltip && (
            <div
              style={{
                position: 'absolute',
                top: '125%',
                right: 0,
                backgroundColor: 'var(--bg-card)',
                color: 'var(--text-main)',
                border: '1px solid var(--border-subtle)',
                borderRadius: 'var(--radius-md)',
                padding: '10px 12px',
                width: '280px',
                fontSize: '12px',
                zIndex: 100,
                boxShadow: '0 8px 24px rgba(0, 0, 0, 0.5)',
                lineHeight: 1.5,
              }}
            >
              {modeDesc}
            </div>
          )}
        </div>

        <button
          className="btn-new-session"
          onClick={onNewSession}
          title="Mulai konsultasi diagnosis baru"
        >
          Konsultasi baru
        </button>
      </div>
    </header>
  );
}
