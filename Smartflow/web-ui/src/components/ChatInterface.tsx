"use client";

import React, { useState, useEffect, useRef } from 'react';
import { Send, ArrowUp, Cpu, Hash, Info, Zap, Search, LayoutDashboard } from 'lucide-react';

interface Message {
    role: 'user' | 'assistant' | 'system';
    content: string;
    timestamp?: string;
}

interface ChatInterfaceProps {
    chatId: string | null;
    onNewChat: () => void;
}

export default function ChatInterface({ chatId, onNewChat }: ChatInterfaceProps) {
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState('');
    const [isTyping, setIsTyping] = useState(false);
    const scrollRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        if (chatId) {
            loadMessages();
        } else {
            setMessages([]);
        }
    }, [chatId]);

    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [messages, isTyping]);

    const loadMessages = async () => {
        try {
            const res = await fetch(`/api/chat?id=${chatId}`);
            const data = await res.json();
            setMessages(data.messages || []);
        } catch (e) {
            console.error('Failed to load messages', e);
        }
    };

    const handleSend = async () => {
        if (!input.trim()) return;

        const userMsg = input;
        setInput('');

        // Optimistic update
        setMessages(prev => [...prev, { role: 'user', content: userMsg, timestamp: new Date().toISOString() }]);
        setIsTyping(true);

        try {
            await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ chat_id: chatId, message: userMsg })
            });

            // Simple polling for the response since the backend is async
            pollForResponse();
        } catch (e) {
            setIsTyping(false);
            console.error('Failed to send msg', e);
        }
    };

    const pollForResponse = async () => {
        let attempts = 0;
        const interval = setInterval(async () => {
            attempts++;
            try {
                const res = await fetch(`/api/chat?id=${chatId}`);
                const data = await res.json();
                const lastMsg = data.messages[data.messages.length - 1];

                if (lastMsg && lastMsg.role === 'assistant') {
                    setMessages(data.messages);
                    setIsTyping(false);
                    clearInterval(interval);
                }
            } catch (e) {
                console.error('Polling error', e);
            }

            if (attempts > 30) {
                setIsTyping(false);
                clearInterval(interval);
            }
        }, 2000);
    };

    if (!chatId) {
        return (
            <div className="flex-1 flex flex-col items-center justify-center p-8 bg-[#0a0a0f]">
                <div className="w-20 h-20 rounded-3xl bg-indigo-500/5 border border-white/5 flex items-center justify-center mb-8 shadow-2xl shadow-indigo-500/10">
                    <Zap size={32} className="text-indigo-400" />
                </div>
                <h2 className="text-3xl font-black text-transparent bg-clip-text bg-gradient-to-r from-white via-white to-indigo-500 mb-2">Relay System Pro</h2>
                <p className="text-slate-500 text-sm mb-12">Next-generation autonomous agent interface</p>

                <div className="grid grid-cols-2 gap-4 max-w-2xl w-full">
                    {[
                        { icon: <Search size={18} className="text-indigo-400" />, title: "Market Research", desc: "Analyze latest crypto trends & news" },
                        { icon: <Cpu size={18} className="text-emerald-400" />, title: "Code Generation", desc: "Build enterprise automation modules" },
                        { icon: <LayoutDashboard size={18} className="text-amber-400" />, title: "System Status", desc: "Audit logs & reliability metrics" },
                        { icon: <Hash size={18} className="text-rose-400" />, title: "Custom Flows", desc: "Orchestrate multi-step task chains" }
                    ].map((item, i) => (
                        <div
                            key={i}
                            onClick={onNewChat}
                            className="group p-5 bg-[#111118] border border-white/5 rounded-2xl hover:border-indigo-500/50 hover:bg-indigo-500/[0.03] transition-all cursor-pointer shadow-xl"
                        >
                            <div className="w-10 h-10 rounded-xl bg-white/5 flex items-center justify-center mb-4 group-hover:bg-indigo-500/10 transition-colors">
                                {item.icon}
                            </div>
                            <h3 className="text-white text-sm font-bold mb-1">{item.title}</h3>
                            <p className="text-slate-500 text-[11px] leading-relaxed">{item.desc}</p>
                        </div>
                    ))}
                </div>
            </div>
        );
    }

    return (
        <div className="flex-1 flex flex-col bg-[#0a0a0f] relative overflow-hidden">
            {/* Glossy Header */}
            <div className="h-16 border-b border-white/5 flex items-center justify-between px-6 bg-[#0a0a0f]/80 backdrop-blur-xl z-20">
                <div className="flex items-center gap-4">
                    <div className="flex flex-col">
                        <h2 className="text-sm font-black text-white">ACTIVE TERMINAL</h2>
                        <div className="flex items-center gap-2">
                            <span className="text-[10px] text-indigo-400 font-mono tracking-wider">CH-{chatId.slice(0, 8)}</span>
                            <span className="w-1 h-1 rounded-full bg-indigo-500/30"></span>
                            <span className="text-[10px] text-slate-500">Live Connection Stable</span>
                        </div>
                    </div>
                </div>

                <div className="flex items-center gap-3">
                    <div className="px-3 py-1.5 bg-emerald-500/5 border border-emerald-500/20 rounded-full flex items-center gap-2 group cursor-pointer hover:bg-emerald-500/10 transition-colors">
                        <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 pulse-dot"></div>
                        <span className="text-[10px] font-bold text-emerald-500">98% STABILITY</span>
                    </div>
                    <button className="flex items-center gap-2 px-3 py-1.5 bg-white/5 border border-white/10 rounded-lg text-[10px] font-bold text-slate-300 hover:bg-white/10 transition-colors">
                        <Zap size={12} className="text-amber-400" />
                        OLLAMA V3.2
                    </button>
                </div>
            </div>

            {/* Messages */}
            <div
                ref={scrollRef}
                className="flex-1 overflow-y-auto p-4 space-y-8 scroll-smooth"
            >
                {messages.map((msg, i) => (
                    <div key={i} className={`flex gap-6 max-w-4xl mx-auto w-full animate-fade-in ${msg.role === 'user' ? 'opacity-90' : ''}`}>
                        <div className={`w-8 h-8 rounded-lg flex items-center justify-center font-bold text-xs shrink-0 shadow-lg ${msg.role === 'user'
                                ? 'bg-gradient-to-br from-indigo-500 to-indigo-600 text-white'
                                : 'bg-gradient-to-br from-emerald-500 to-teal-600 text-white'
                            }`}>
                            {msg.role === 'user' ? 'Y' : 'R'}
                        </div>
                        <div className="flex-1 space-y-2 pt-1">
                            <div className="flex items-center gap-3">
                                <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest">
                                    {msg.role === 'user' ? 'authorized operator' : 'relay intelligence'}
                                </span>
                                {msg.timestamp && (
                                    <span className="text-[10px] text-slate-700">{new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                                )}
                            </div>
                            <div className="text-slate-200 text-sm leading-relaxed whitespace-pre-wrap selection:bg-indigo-500/30">
                                {msg.content}
                            </div>
                        </div>
                    </div>
                ))}

                {isTyping && (
                    <div className="flex gap-6 max-w-4xl mx-auto w-full">
                        <div className="w-8 h-8 rounded-lg bg-emerald-500 flex items-center justify-center text-white font-bold text-xs shrink-0 shadow-lg">R</div>
                        <div className="flex gap-1.5 items-center pt-2">
                            <span className="w-1.5 h-1.5 bg-indigo-500 rounded-full animate-bounce"></span>
                            <span className="w-1.5 h-1.5 bg-indigo-500 rounded-full animate-bounce [animation-delay:0.2s]"></span>
                            <span className="w-1.5 h-1.5 bg-indigo-500 rounded-full animate-bounce [animation-delay:0.4s]"></span>
                        </div>
                    </div>
                )}
            </div>

            {/* Input Area */}
            <div className="p-6 bg-gradient-to-t from-[#0a0a0f] via-[#0a0a0f] to-transparent">
                <div className="max-w-4xl mx-auto w-full">
                    <div className="bg-[#111118] border border-white/5 rounded-2xl p-2 flex items-end gap-2 focus-within:border-indigo-500/50 focus-within:ring-4 focus-within:ring-indigo-500/5 transition-all shadow-2xl">
                        <textarea
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === 'Enter' && !e.shiftKey) {
                                    e.preventDefault();
                                    handleSend();
                                }
                            }}
                            placeholder="Command relay intelligence..."
                            className="flex-1 bg-transparent border-none outline-none text-slate-200 text-sm p-3 min-h-[50px] max-h-48 resize-none placeholder:text-slate-600"
                            rows={1}
                        />
                        <button
                            onClick={handleSend}
                            disabled={!input.trim()}
                            className="w-10 h-10 rounded-xl bg-indigo-500 text-white flex items-center justify-center hover:bg-indigo-600 disabled:opacity-30 disabled:hover:bg-indigo-500 transition-all shadow-lg shadow-indigo-500/20 hover:scale-105 active:scale-95"
                        >
                            <ArrowUp size={20} strokeWidth={3} />
                        </button>
                    </div>
                    <div className="mt-3 flex justify-center gap-6 px-1">
                        <div className="flex items-center gap-1.5 text-[9px] font-bold text-slate-600">
                            <Zap size={10} />
                            WEB SEARCH ENABLED
                        </div>
                        <div className="flex items-center gap-1.5 text-[9px] font-bold text-slate-600">
                            <Cpu size={10} />
                            RAG OPTIMIZED
                        </div>
                        <div className="flex items-center gap-1.5 text-[9px] font-bold text-slate-600">
                            <Info size={10} />
                            ENTER TO SEND
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
