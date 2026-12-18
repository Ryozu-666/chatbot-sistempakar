import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import MessageItem from '../components/MessageItem.jsx';
import WhyPanel from '../components/WhyPanel.jsx';
import MemoryPanel from '../components/MemoryPanel.jsx';
import { MOCK_CLARIFICATION_RESPONSE, MOCK_FINAL_RESPONSE } from '../mock/mockData.js';

describe('MessageItem Component', () => {
  it('renders greeting status message properly', () => {
    const msg = {
      id: '1',
      sender: 'system',
      status: 'greeting',
      text: 'Halo! Saya adalah Pakar Diagnosis Mesin Motor.',
    };
    render(<MessageItem message={msg} />);
    expect(screen.getByText(/Halo! Saya adalah Pakar Diagnosis Mesin Motor/i)).toBeDefined();
  });

  it('renders quick options for needs_clarification and calls onSelectOption when clicked', () => {
    const onSelectOption = vi.fn();
    const msg = {
      id: '2',
      sender: 'system',
      status: 'needs_clarification',
      text: 'Kapan gejala tersebut muncul?',
      options: ['mesin_dingin', 'saat_akselerasi'],
    };

    render(<MessageItem message={msg} onSelectOption={onSelectOption} />);

    expect(screen.getByText('Kapan gejala tersebut muncul?')).toBeDefined();
    const optAkselerasi = screen.getByRole('button', { name: /saat akselerasi/i });
    expect(optAkselerasi).toBeDefined();

    fireEvent.click(optAkselerasi);
    expect(onSelectOption).toHaveBeenCalledWith('saat_akselerasi');
  });

  it('renders final status with urgency badge, Mengapa and Konsultasi Baru buttons', () => {
    const onToggleWhy = vi.fn();
    const onNewSession = vi.fn();
    const msg = {
      id: '3',
      sender: 'system',
      status: 'final',
      text: 'Rekomendasi tindakan: periksa injektor.',
      facts: [
        { object: 'saran', attribute: 'urgensi', value: 'segera_periksa', cf: 0.85 }
      ]
    };

    render(
      <MessageItem
        message={msg}
        onToggleWhy={onToggleWhy}
        onNewSession={onNewSession}
      />
    );

    // Verifikasi label urgensi muncul
    expect(screen.getByText(/URGENSI: SEGERA PERIKSA KE BENGKEL/i)).toBeDefined();

    const btnWhy = screen.getByRole('button', { name: /mengapa jawaban ini/i });
    const btnNew = screen.getByRole('button', { name: /konsultasi baru/i });

    expect(btnWhy).toBeDefined();
    expect(btnNew).toBeDefined();

    fireEvent.click(btnWhy);
    expect(onToggleWhy).toHaveBeenCalledTimes(1);

    fireEvent.click(btnNew);
    expect(onNewSession).toHaveBeenCalledTimes(1);
  });

  it('renders error status with Coba Lagi button that triggers onRetry', () => {
    const onRetry = vi.fn();
    const msg = {
      id: '4',
      sender: 'system',
      status: 'error',
      text: 'Gagal terhubung ke server.',
    };

    render(<MessageItem message={msg} onRetry={onRetry} />);

    const retryBtn = screen.getByRole('button', { name: /coba lagi/i });
    expect(retryBtn).toBeDefined();

    fireEvent.click(retryBtn);
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('renders no_knowledge status with neutral message', () => {
    const msg = {
      id: '5',
      sender: 'system',
      status: 'no_knowledge',
      text: 'Sistem belum memiliki basis pengetahuan untuk kasus ini.',
    };
    render(<MessageItem message={msg} />);
    expect(screen.getByText(/Sistem belum memiliki basis pengetahuan/i)).toBeDefined();
  });
});

describe('WhyPanel Component', () => {
  it('renders all fired rules in forward chaining order with CF and reasons', () => {
    render(<WhyPanel explanation={MOCK_FINAL_RESPONSE.explanation} />);

    expect(screen.getByText(/Jejak Inferensi Forward Chaining/i)).toBeDefined();
    expect(screen.getByText(/1\. \[R01\]/i)).toBeDefined();
    expect(screen.getAllByText(/Penyumbatan lubang injektor/i).length).toBeGreaterThanOrEqual(1);
  });

  it('displays needsReview warning for unverified rules', () => {
    const unverifiedExplanation = [
      {
        ruleId: 'R18',
        ruleName: 'Sensor Suhu Mesin Lambat Merespons',
        triggerFacts: [{ attribute: 'gejala_utama', value: 'brebet' }],
        conclusion: { attribute: 'diagnosis', value: 'Sensor ECT kotor' },
        cfFinal: 0.77,
        confidenceLabel: 'Sedang',
        reason: 'Sensor ECT memberi sinyal suhu tidak akurat.',
        status: 'perlu_verifikasi_pakar',
        needsReview: true,
      },
    ];

    render(<WhyPanel explanation={unverifiedExplanation} />);

    expect(screen.getByText(/perlu verifikasi pakar/i)).toBeDefined();
  });
});

describe('MemoryPanel Component', () => {
  it('displays active facts and marks missing required attributes as belum diketahui', () => {
    const facts = [
      { object: 'ronde', attribute: 'tipe_motor', value: 'matic', cf: 1.0 },
    ];
    const onCorrectFact = vi.fn();

    render(<MemoryPanel facts={facts} onCorrectFact={onCorrectFact} />);

    expect(screen.getByText('matic')).toBeDefined();

    // gejala_utama dan kondisi_muncul belum diketahui
    const missingElements = screen.getAllByText('belum diketahui');
    expect(missingElements.length).toBe(2);

    const correctBtns = screen.getAllByRole('button', { name: /koreksi/i });
    fireEvent.click(correctBtns[0]);
    expect(onCorrectFact).toHaveBeenCalledWith('tipe_motor');
  });
});
