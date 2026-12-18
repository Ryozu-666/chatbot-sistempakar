import React from 'react';

const REQUIRED_ATTRS = ['tipe_motor', 'gejala_utama', 'kondisi_muncul'];

const formatAttrLabel = (str) =>
  (str || '')
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase());

const formatValueLabel = (str) =>
  typeof str === 'string' ? str.replace(/_/g, ' ') : str;

export default function MemoryPanel({ facts = [], recentFacts = [], onCorrectFact }) {
  // Pisahkan fakta ronde (input konteks motor) dan saran (diagnosis/rekomendasi)
  const rondeFacts = facts.filter((f) => f.object === 'ronde');
  const saranFacts = facts.filter((f) => f.object === 'saran');

  // Cari atribut wajib yang belum ada
  const knownRondeAttrs = new Set(rondeFacts.map((f) => f.attribute));
  const missingAttrs = REQUIRED_ATTRS.filter((attr) => !knownRondeAttrs.has(attr));

  return (
    <div>
      <div style={{ marginBottom: '14px' }}>
        <h2 style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-main)' }}>
          Memori Kerja Sesi (Working Memory)
        </h2>
        <p style={{ fontSize: '11px', color: 'var(--text-dim)', marginTop: '2px' }}>
          Fakta aktif OAV (Object-Attribute-Value) yang terdeteksi dalam konsultasi ini.
        </p>
      </div>

      {/* Tabel Fakta Konteks Motor */}
      <div style={{ marginBottom: '20px' }}>
        <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '6px' }}>
          Kondisi Motor &amp; Gejala
        </div>
        <table className="memory-table">
          <thead>
            <tr>
              <th>Atribut</th>
              <th>Nilai</th>
              <th>CF</th>
              <th>Aksi</th>
            </tr>
          </thead>
          <tbody>
            {rondeFacts.map((f, idx) => {
              const isRecent = recentFacts.some((rf) => rf.attribute === f.attribute && rf.value === f.value);
              return (
                <tr key={idx} className={`fact-row ${isRecent ? 'recent' : ''}`}>
                  <td style={{ fontWeight: 600 }}>{formatAttrLabel(f.attribute)}</td>
                  <td>{formatValueLabel(f.value)}</td>
                  <td>{f.cf?.toFixed(2) || '1.00'}</td>
                  <td>
                    <button
                      className="btn-correct-fact"
                      onClick={() => onCorrectFact(f.attribute)}
                      title={`Koreksi atribut ${formatAttrLabel(f.attribute)}`}
                    >
                      Koreksi
                    </button>
                  </td>
                </tr>
              );
            })}

            {/* Tampilkan atribut wajib yang belum diketahui */}
            {missingAttrs.map((attr) => (
              <tr key={attr} className="fact-row missing">
                <td style={{ fontWeight: 600 }}>{formatAttrLabel(attr)}</td>
                <td>belum diketahui</td>
                <td>-</td>
                <td>
                  <span style={{ fontSize: '11px', color: 'var(--warning)' }}>Wajib</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Tabel Fakta Saran (Hasil Inferensi) */}
      {saranFacts.length > 0 && (
        <div>
          <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '6px' }}>
            Kesimpulan Terinferensi
          </div>
          <table className="memory-table">
            <thead>
              <tr>
                <th>Aspek</th>
                <th>Saran</th>
                <th>CF</th>
                <th>Aturan</th>
              </tr>
            </thead>
            <tbody>
              {saranFacts.map((f, idx) => (
                <tr key={idx} className="fact-row">
                  <td style={{ fontWeight: 600 }}>{formatAttrLabel(f.attribute)}</td>
                  <td style={{ color: 'var(--text-main)' }}>{formatValueLabel(f.value)}</td>
                  <td>{f.cf?.toFixed(2)}</td>
                  <td style={{ color: 'var(--accent)', fontWeight: 600 }}>{f.source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

