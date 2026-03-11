"use client";

import React, { useState, useEffect } from 'react';
import Sidebar from '@/components/Sidebar';
import ChatInterface from '@/components/ChatInterface';
import SystemDashboard from '@/components/SystemDashboard';
import Login from '@/components/Login';

export default function Home() {
  const [token, setToken] = useState<string | null>(null);
  const [currentChatId, setCurrentChatId] = useState<string | null>(null);
  const [currentView, setCurrentView] = useState<'chat' | 'system'>('chat');
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    // Check localStorage for existing session
    const savedToken = localStorage.getItem('relay_session');
    if (savedToken) {
      setToken(savedToken);
    }
    setIsReady(true);
  }, []);

  const handleLogin = (newToken: string) => {
    setToken(newToken);
    localStorage.setItem('relay_session', newToken);
  };

  const authenticatedFetch = async (url: string, options: any = {}) => {
    const headers = {
      ...options.headers,
      'Authorization': `Bearer ${token}`
    };
    const res = await fetch(url, { ...options, headers });
    if (res.status === 401) {
      setToken(null);
      localStorage.removeItem('relay_session');
    }
    return res;
  };

  // Override global fetch to always include token
  useEffect(() => {
    if (!token) return;

    const originalFetch = window.fetch;
    window.fetch = async (url, options: any = {}) => {
      // Don't intercept login or non-api calls
      if (typeof url === 'string' && url.includes('/api/') && !url.includes('/api/login')) {
        const headers = {
          ...(options.headers || {}),
          'Authorization': `Bearer ${token}`
        };
        const res = await originalFetch(url, { ...options, headers });
        if (res.status === 401) {
          setToken(null);
          localStorage.removeItem('relay_session');
        }
        return res;
      }
      return originalFetch(url, options);
    };

    return () => { window.fetch = originalFetch; };
  }, [token]);

  if (!isReady) return null;

  if (!token) {
    return <Login onLogin={handleLogin} />;
  }

  const handleNewChat = async () => {
    try {
      const res = await fetch('/api/chat/new', { method: 'POST' });
      const data = await res.json();
      if (data.chat_id) {
        setCurrentChatId(data.chat_id);
        setCurrentView('chat');
      }
    } catch (e) {
      console.error('Failed to create chat', e);
    }
  };

  const handleDeleteChat = async (id: string) => {
    if (!confirm('Delete this conversation?')) return;
    try {
      await fetch('/api/chat/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ chat_id: id })
      });
      if (currentChatId === id) {
        setCurrentChatId(null);
      }
    } catch (e) {
      console.error('Failed to delete chat', e);
    }
  };

  return (
    <main className="flex h-screen w-screen overflow-hidden bg-[#0a0a0f]">
      <Sidebar
        currentChatId={currentChatId}
        currentView={currentView}
        onChatSelect={(id) => {
          setCurrentChatId(id);
          setCurrentView('chat');
        }}
        onNewChat={handleNewChat}
        onDeleteChat={handleDeleteChat}
        onToggleView={setCurrentView}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {currentView === 'chat' ? (
          <ChatInterface
            chatId={currentChatId}
            onNewChat={handleNewChat}
          />
        ) : (
          <SystemDashboard />
        )}
      </div>
    </main>
  );
}
