import React, { useState } from 'react';
import { WrenchIcon, BookIcon, RefreshIcon } from './Icons.jsx';

export default function Header({ meta, onNewSession }) {
  const [showTooltip, setShowTooltip] = useState(false);

  const isLLM = meta?.modeLLM === 'llm';
  const modeText = isLLM ? 'Mode: AI / LLM' : 'Mode: Rule Engine';
  const modeDesc = isLLM
    ? 'LLM aktif untuk ekstraksi keluhan bahasa alami dan penyusunan teks penjelasan. Keputusan diagnosis tetap 100% ditentukan oleh mesin inferensi Forward Chaining.'
    : 'Mode fallback aktif menggunakan pencocokan kata kunci dan templat. Mesin diagnosis aturan tetap berjalan normal.';

  return (
    <header className="app-header">
      <div className="brand-section">
        <div className="brand-icon-wrapper">
          <WrenchIcon />
        </div>
        <div className="brand-info">
          <div className="brand-title-row">
            <h1 className="brand-title">MotoDoctor AI</h1>
            <span className="brand-badge">Sistem Pakar</span>
          </div>
          <span className="brand-subtitle">Diagnosis Kerusakan Motor Matic &amp; Bebek 4-Tak</span>
        </div>
      </div>

      <div className="header-meta">
        <span className="meta-pill" title="Sumber pengetahuan &amp; tanggal pembaruan">
          <BookIcon />
          <span>{meta?.sumber ? `${meta.sumber} (${meta?.tanggalData || '2026-10-30'})` : `Buku Manual Pabrikan & Jurnal (${meta?.tanggalData || '2026-10-30'})`}</span>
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
          title="Mulai konsultasi diagnosis baru dari awal"
        >
          <RefreshIcon />
          <span>Konsultasi Baru</span>
        </button>
      </div>
    </header>
  );
}
