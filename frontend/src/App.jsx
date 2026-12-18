import React, { useState } from 'react';
import Header from './components/Header.jsx';
import ChatArea from './components/ChatArea.jsx';
import WhyPanel from './components/WhyPanel.jsx';
import MemoryPanel from './components/MemoryPanel.jsx';
import { MessageIcon, ClipboardIcon } from './components/Icons.jsx';
import { MOCK_GREETING } from './mock/mockData.js';
import { sendMessage, createNewSessionId } from './services/api.js';

export default function App() {
  const [messages, setMessages] = useState([MOCK_GREETING]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [activeTab, setActiveTab] = useState('memory'); // 'memory' | 'why'
  const [mobileView, setMobileView] = useState('chat'); // 'chat' | 'info'
  const [facts, setFacts] = useState([]);
  const [recentFacts, setRecentFacts] = useState([]);
  const [explanation, setExplanation] = useState([]);
  const [meta, setMeta] = useState(MOCK_GREETING.meta);
  const [lastUserMessage, setLastUserMessage] = useState(null);
  const [inputPrefill, setInputPrefill] = useState('');
  const [isMockMode, setIsMockMode] = useState(false);

  // Kirim pesan pengguna ke sistem
  const handleSendMessage = async (text) => {
    if (!text || isProcessing) return;

    setLastUserMessage(text);
    setInputPrefill('');

    const userMsg = {
      id: 'msg_' + Date.now(),
      sender: 'user',
      text,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsProcessing(true);

    try {
      const data = await sendMessage(text, isMockMode);

      // Tangani data secara aman (fallback jika ada field yang hilang)
      const replyText = data?.reply || 'Respon diterima tanpa teks.';
      const status = data?.status || 'normal';
      const newFacts = Array.isArray(data?.facts) ? data.facts : [];
      const newExplanation = Array.isArray(data?.explanation) ? data.explanation : [];
      const newMeta = data?.meta || meta;
      const options = Array.isArray(data?.options) ? data.options : null;
      const asking = data?.asking || null;

      // Deteksi fakta baru/berubah untuk efek highlight
      setRecentFacts(newFacts);
      setFacts(newFacts);
      setExplanation(newExplanation);
      setMeta(newMeta);

      // Jika ada kesimpulan baru (status final), buka tab penjelasan otomatis
      if (status === 'final' && newExplanation.length > 0) {
        setActiveTab('why');
      }

      const systemMsg = {
        id: 'msg_' + (Date.now() + 1),
        sender: 'system',
        text: replyText,
        status,
        options,
        asking,
        facts: newFacts,
        explanation: newExplanation,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      setMessages((prev) => [...prev, systemMsg]);
    } catch (err) {
      console.error('Error pengiriman pesan:', err);
      const errorMsg = {
        id: 'err_' + Date.now(),
        sender: 'system',
        status: 'error',
        text: 'Maaf, terjadi kendala saat menghubungi server. Silakan coba kirim ulang pesan Anda.',
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsProcessing(false);
    }
  };

  // Klik tombol pilihan cepat
  const handleSelectOption = (optionValue) => {
    handleSendMessage(optionValue);
  };

  // Koreksi fakta dari tabel memori kerja
  const handleCorrectFact = (attribute) => {
    setInputPrefill(`Koreksi ${attribute} menjadi `);
    if (mobileView === 'info') {
      setMobileView('chat');
    }
  };

  // Tombol konsultasi baru
  const handleNewSession = () => {
    createNewSessionId();
    setMessages([
      {
        ...MOCK_GREETING,
        id: 'greeting_' + Date.now(),
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ]);
    setFacts([]);
    setRecentFacts([]);
    setExplanation([]);
    setInputPrefill('');
    setLastUserMessage(null);
    setActiveTab('memory');
  };

  // Tombol coba lagi jika ada error
  const handleRetry = () => {
    if (lastUserMessage) {
      handleSendMessage(lastUserMessage);
    }
  };

  // Toggle buka panel penjelasan dari tombol "Mengapa jawaban ini?"
  const handleToggleWhy = () => {
    setActiveTab('why');
    setMobileView('info');
  };

  return (
    <div className="app-container">
      <Header
        meta={meta}
        onNewSession={handleNewSession}
        isMockMode={isMockMode}
        onToggleMock={() => setIsMockMode(!isMockMode)}
      />

      {/* Navigasi Mobile Tab Switcher */}
      <div className="mobile-nav-bar">
        <button
          className={`tab-btn ${mobileView === 'chat' ? 'active' : ''}`}
          onClick={() => setMobileView('chat')}
        >
          <MessageIcon />
          <span>Chat</span>
        </button>
        <button
          className={`tab-btn ${mobileView === 'info' ? 'active' : ''}`}
          onClick={() => setMobileView('info')}
        >
          <ClipboardIcon />
          <span>Info &amp; Penjelasan {explanation.length > 0 ? `(${explanation.length})` : ''}</span>
        </button>
      </div>

      <div className="main-content">
        {/* Kolom Kiri: Chat Area */}
        <div className={`chat-column ${mobileView === 'info' ? 'mobile-hidden' : ''}`}>
          <ChatArea
            messages={messages}
            isProcessing={isProcessing}
            onSendMessage={handleSendMessage}
            onSelectOption={handleSelectOption}
            onToggleWhy={handleToggleWhy}
            onNewSession={handleNewSession}
            onRetry={handleRetry}
            inputPrefill={inputPrefill}
          />
        </div>

        {/* Kolom Kanan: Panel Info (Memori Kerja & Penjelasan) */}
        <div className={`side-column ${mobileView === 'info' ? 'mobile-active' : ''}`}>
          <div className="side-tabs">
            <button
              className={`tab-btn ${activeTab === 'memory' ? 'active' : ''}`}
              onClick={() => setActiveTab('memory')}
            >
              Memori Kerja ({facts.length})
            </button>
            <button
              className={`tab-btn ${activeTab === 'why' ? 'active' : ''}`}
              onClick={() => setActiveTab('why')}
            >
              Mengapa Jawaban Ini? {explanation.length > 0 ? `(${explanation.length})` : ''}
            </button>
          </div>

          <div className="side-panel-content">
            {activeTab === 'memory' ? (
              <MemoryPanel
                facts={facts}
                recentFacts={recentFacts}
                onCorrectFact={handleCorrectFact}
              />
            ) : (
              <WhyPanel
                explanation={explanation}
                onClose={() => setActiveTab('memory')}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

