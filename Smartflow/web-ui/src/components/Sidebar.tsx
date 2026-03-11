"use client";

import React, { useState, useEffect } from 'react';
import { Plus, MessageSquare, Trash2, Search, Activity, Settings, ExternalLink } from 'lucide-react';

interface Chat {
    id: string;
    title: string;
    preview: string;
    last_modified: string;
    message_count: number;
}

interface SidebarProps {
    currentChatId: string | null;
    onChatSelect: (id: string) => void;
    onNewChat: () => void;
    onDeleteChat: (id: string) => void;
    onToggleView: (view: 'chat' | 'system') => void;
    currentView: string;
}

export default function Sidebar({
    currentChatId,
    onChatSelect,
    onNewChat,
    onDeleteChat,
    onToggleView,
    currentView
}: SidebarProps) {
    const [chats, setChats] = useState<Chat[]>([]);
    const [search, setSearch] = useState('');

    useEffect(() => {
        fetchChats();
        const interval = setInterval(fetchChats, 15000);
        return () => clearInterval(interval);
    }, []);

    const fetchChats = async () => {
        try {
            const res = await fetch('/api/chats');
            const data = await res.json();
            setChats(data.chats || []);
        } catch (e) {
            console.error('Failed to load chats', e);
        }
    };

    const filteredChats = chats.filter(c =>
        c.title.toLowerCase().includes(search.toLowerCase()) ||
        c.preview.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <div className="w-[280px] bg-[#0d0d14] border-r border-white/5 flex flex-col h-screen">
            <div className="p-4 flex items-center justify-between border-b border-white/5">
                <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded bg-gradient-to-br from-indigo-500 to-emerald-400 flex items-center justify-center text-white font-bold">
                        R
                    </div>
                    <div>
                        <h1 className="text-sm font-bold tracking-tight text-white">RELAY AI</h1>
                        <span className="text-[10px] text-slate-500 font-bold uppercase tracking-widest">v5.0 Pro</span>
                    </div>
                </div>
                <button
                    onClick={onNewChat}
                    className="w-9 h-9 rounded-lg bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 hover:bg-indigo-500 hover:text-white transition-all flex items-center justify-center shadow-lg shadow-indigo-500/10"
                >
                    <Plus size={18} />
                </button>
            </div>

            <div className="px-4 py-3">
                <div className="relative group">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-indigo-400 transition-colors" size={14} />
                    <input
                        type="text"
                        placeholder="Search history..."
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        className="w-full bg-slate-900/50 border border-white/5 rounded-lg py-2 pl-9 pr-4 text-xs text-white placeholder:text-slate-600 outline-none focus:border-indigo-500/50 focus:ring-1 focus:ring-indigo-500/20 transition-all"
                    />
                </div>
            </div>

            <div className="flex-1 overflow-y-auto px-2 space-y-0.5 custom-scrollbar">
                {filteredChats.map((chat) => (
                    <div
                        key={chat.id}
                        onClick={() => onChatSelect(chat.id)}
                        className={`group relative p-3 rounded-lg cursor-pointer transition-all flex items-start gap-3 ${chat.id === currentChatId
                                ? 'bg-indigo-500/10 border-l-2 border-l-indigo-500'
                                : 'hover:bg-white/[0.03] border-l-2 border-l-transparent'
                            }`}
                    >
                        <div className="mt-1">
                            <MessageSquare size={14} className={chat.id === currentChatId ? 'text-indigo-400' : 'text-slate-500'} />
                        </div>
                        <div className="flex-1 overflow-hidden">
                            <div className="flex justify-between items-center">
                                <h3 className={`text-xs font-semibold truncate ${chat.id === currentChatId ? 'text-white' : 'text-slate-300'}`}>
                                    {chat.title}
                                </h3>
                            </div>
                            <p className="text-[10px] text-slate-500 truncate mt-0.5">
                                {chat.preview}
                            </p>
                            <div className="flex items-center gap-2 mt-2">
                                <span className="text-[9px] text-slate-600 font-medium">{chat.message_count} msgs</span>
                                <span className="text-[9px] text-slate-600">•</span>
                                <span className="text-[9px] text-slate-600">{chat.last_modified}</span>
                            </div>
                        </div>
                        <button
                            onClick={(e) => {
                                e.stopPropagation();
                                onDeleteChat(chat.id);
                            }}
                            className="absolute right-2 top-1/2 -translate-y-1/2 opacity-0 group-hover:opacity-100 p-1.5 hover:bg-red-500/20 text-red-400 rounded-md transition-all"
                        >
                            <Trash2 size={12} />
                        </button>
                    </div>
                ))}

                {filteredChats.length === 0 && (
                    <div className="py-12 text-center">
                        <p className="text-xs text-slate-600">No conversations found</p>
                    </div>
                )}
            </div>

            <div className="p-4 border-t border-white/5 bg-[#0a0a0f]/50 backdrop-blur-xl">
                <div className="flex flex-col gap-2">
                    <button
                        onClick={() => onToggleView('chat')}
                        className={`flex items-center gap-3 px-3 py-2 rounded-lg text-xs font-semibold transition-all ${currentView === 'chat' ? 'bg-indigo-500/10 text-indigo-400' : 'text-slate-400 hover:text-white hover:bg-white/5'
                            }`}
                    >
                        <MessageSquare size={16} />
                        AI Chat
                    </button>
                    <button
                        onClick={() => onToggleView('system')}
                        className={`flex items-center gap-3 px-3 py-2 rounded-lg text-xs font-semibold transition-all ${currentView === 'system' ? 'bg-indigo-500/10 text-indigo-400' : 'text-slate-400 hover:text-white hover:bg-white/5'
                            }`}
                    >
                        <Activity size={16} />
                        System Dashboard
                    </button>

                    <div className="mt-4 pt-4 border-t border-white/5 flex items-center justify-between px-1">
                        <div className="flex items-center gap-2">
                            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse shadow-[0_0_8px_rgba(16,185,129,0.5)]"></div>
                            <span className="text-[10px] font-bold text-slate-400 tracking-wide uppercase">System Node Online</span>
                        </div>
                        <button className="text-slate-500 hover:text-white transition-colors">
                            <Settings size={14} />
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}
