import React from 'react';

export default function WhyPanel({ explanation, onClose }) {
  if (!explanation || explanation.length === 0) {
    return (
      <div style={{ color: 'var(--text-muted)', fontSize: '13px', padding: '24px 16px' }}>
        <p style={{ fontWeight: 600, color: 'var(--text-main)', fontSize: '13px' }}>
          Belum ada aturan yang terpicu.
        </p>
        <p style={{ marginTop: '6px', fontSize: '12px', color: 'var(--text-dim)' }}>
          Sebutkan tipe motor, gejala utama, dan kondisi kemunculannya untuk melihat jejak inferensi.
        </p>
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
        <div>
          <h2 style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-main)' }}>
            Jejak Inferensi Forward Chaining
          </h2>
          <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 500 }}>
            {explanation.length} aturan terpicu
          </span>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            style={{ fontSize: '12px', color: 'var(--text-muted)', padding: '4px 8px', borderRadius: '4px' }}
            aria-label="Tutup panel penjelasan"
          >
            Tutup
          </button>
        )}
      </div>

      {explanation.map((item, index) => {
        const cfPercent = Math.min(100, Math.max(0, (item.cfFinal || 0) * 100));
        const labelLower = (item.confidenceLabel || 'rendah').toLowerCase();

        return (
          <div
            key={item.ruleId || index}
            className={`explanation-card ${item.needsReview ? 'unverified' : ''}`}
          >
            <div className="card-header">
              <span className="rule-title">
                {index + 1}. [{item.ruleId}] {item.ruleName}
              </span>
              <span className={`cf-badge ${labelLower}`}>
                {item.confidenceLabel} ({(item.cfFinal || 0).toFixed(2)})
              </span>
            </div>

            {/* Visual Bar CF */}
            <div className="cf-bar-bg" title={`Certainty Factor: ${(item.cfFinal || 0).toFixed(4)}`}>
              <div
                className="cf-bar-fill"
                style={{
                  width: `${cfPercent}%`,
                  backgroundColor:
                    labelLower === 'tinggi'
                      ? 'var(--success)'
                      : labelLower === 'sedang'
                      ? 'var(--warning)'
                      : 'var(--danger)',
                }}
              />
            </div>

            {/* Fakta Pemicu */}
            <div className="card-section-label">Fakta pemicu</div>
            <div>
              {item.triggerFacts && item.triggerFacts.length > 0 ? (
                item.triggerFacts.map((f, fIdx) => (
                  <span key={fIdx} className="trigger-tag">
                    {(f.attribute || '').replace(/_/g, ' ')}: <strong>{typeof f.value === 'string' ? f.value.replace(/_/g, ' ') : f.value}</strong>
                  </span>
                ))
              ) : (
                <span className="card-text">-</span>
              )}
            </div>

            {/* Kesimpulan */}
            <div className="card-section-label">Kesimpulan</div>
            <div className="card-text" style={{ color: 'var(--text-main)', fontWeight: 600, padding: '2px 0' }}>
              {(item.conclusion?.attribute || '').replace(/_/g, ' ').toUpperCase()}: {typeof item.conclusion?.value === 'string' ? item.conclusion.value.replace(/_/g, ' ') : item.conclusion?.value}
            </div>

            {/* Alasan */}
            <div className="card-section-label">Alasan mekanik</div>
            <div className="card-text">{item.reason}</div>

            {/* Penanda Perlu Verifikasi */}
            {item.needsReview && (
              <div className="review-warning-box">
                Aturan ini berstatus <strong>perlu verifikasi pakar</strong>. Rekomendasi belum divalidasi mekanik resmi.
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
