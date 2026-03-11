"use client";

import React, { useState, useEffect } from 'react';
import {
    Shield,
    Cpu,
    HardDrive,
    Terminal,
    AlertCircle,
    Activity,
    CheckCircle2,
    RotateCcw,
    Trash,
    ChevronRight,
    Database
} from 'lucide-react';

interface SystemMetrics {
    score: number;
    cpu: number;
    ram: number;
    rag?: { total_chunks: number };
}

interface LogEntry {
    time: string;
    sender: string;
    content: string;
}

interface SystemStatus {
    state: string;
    metrics: SystemMetrics;
    agents: Record<string, string>;
    logs: LogEntry[];
    web_search_count: number;
}

export default function SystemDashboard() {
    const [status, setStatus] = useState<SystemStatus | null>(null);

    useEffect(() => {
        fetchStatus();
        const interval = setInterval(fetchStatus, 5000);
        return () => clearInterval(interval);
    }, []);

    const fetchStatus = async () => {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();
            setStatus(data);
        } catch (e) {
            console.error('Failed to load status', e);
        }
    };

    const handleControl = async (action: string) => {
        if (!confirm(`Are you sure you want to ${action}?`)) return;
        try {
            await fetch('/api/control', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ action })
            });
        } catch (e) {
            console.error('Action failed', e);
        }
    };

    if (!status) return null;

    return (
        <div className="flex-1 bg-[#0a0a0f] overflow-y-auto custom-scrollbar p-8">
            <div className="max-w-6xl mx-auto space-y-8">

                {/* Top bar */}
                <div className="flex justify-between items-end">
                    <div>
                        <div className="flex items-center gap-2 mb-2">
                            <Shield size={16} className="text-indigo-400" />
                            <span className="text-[10px] font-black tracking-[0.2em] text-indigo-500 uppercase">Mission Critical Status</span>
                        </div>
                        <h1 className="text-3xl font-black text-white">System Reliability Governor</h1>
                    </div>
                    <div className="flex gap-3">
                        <button
                            onClick={() => handleControl('restart')}
                            className="px-4 py-2 bg-white/5 border border-white/10 rounded-xl text-xs font-bold text-slate-300 hover:bg-white/10 transition-all flex items-center gap-2"
                        >
                            <RotateCcw size={14} />
                            Reboot Node
                        </button>
                        <button
                            onClick={() => handleControl('terminate')}
                            className="px-4 py-2 bg-red-500/10 border border-red-500/20 rounded-xl text-xs font-bold text-red-500 hover:bg-red-500 hover:text-white transition-all flex items-center gap-2"
                        >
                            <Activity size={14} />
                            Force Stop
                        </button>
                    </div>
                </div>

                {/* Telemetry Cards */}
                <div className="grid grid-cols-4 gap-6">
                    {[
                        { label: 'HEALTH SCORE', value: `${status.metrics.score}%`, icon: <Shield size={18} />, color: 'text-emerald-400', bg: 'bg-emerald-500/10' },
                        { label: 'CPU LOAD', value: `${status.metrics.cpu}%`, icon: <Cpu size={18} />, color: 'text-indigo-400', bg: 'bg-indigo-500/10' },
                        { label: 'MEMORY USAGE', value: `${status.metrics.ram}%`, icon: <HardDrive size={18} />, color: 'text-amber-400', bg: 'bg-amber-500/10' },
                        { label: 'RAG CHUNKS', value: status.metrics.rag?.total_chunks || 0, icon: <Database size={18} />, color: 'text-rose-400', bg: 'bg-rose-500/10' }
                    ].map((item, i) => (
                        <div key={i} className="bg-[#111118] border border-white/5 rounded-2xl p-6 shadow-xl">
                            <div className="flex items-center justify-between mb-4">
                                <div className={`w-10 h-10 rounded-xl ${item.bg} flex items-center justify-center ${item.color}`}>
                                    {item.icon}
                                </div>
                                {i === 0 && <span className="text-[9px] font-black text-emerald-500 px-2 py-0.5 bg-emerald-500/10 rounded-full border border-emerald-500/20">NOMINAL</span>}
                            </div>
                            <p className="text-[10px] font-black text-slate-500 tracking-widest uppercase mb-1">{item.label}</p>
                            <h3 className="text-2xl font-black text-white font-mono">{item.value}</h3>
                        </div>
                    ))}
                </div>

                {/* Central Content */}
                <div className="grid grid-cols-3 gap-8">

                    {/* Active Agents */}
                    <div className="col-span-1 space-y-4">
                        <h2 className="text-xs font-black text-slate-400 tracking-widest uppercase flex items-center gap-2">
                            <Activity size={14} className="text-indigo-400" />
                            Intelligence Sub-Systems
                        </h2>
                        <div className="space-y-2">
                            {Object.entries(status.agents).map(([agent, state], i) => (
                                <div key={i} className="bg-[#111118] border border-white/5 rounded-xl p-4 flex items-center justify-between hover:border-white/10 transition-colors">
                                    <div className="flex items-center gap-3">
                                        <div className={`w-2 h-2 rounded-full ${state.toLowerCase() === 'idle' ? 'bg-slate-600' : 'bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]'}`}></div>
                                        <span className="text-xs font-bold text-slate-300 capitalize">{agent.replace('_', ' ')}</span>
                                    </div>
                                    <span className={`text-[10px] font-black tracking-tighter uppercase ${state.toLowerCase() === 'idle' ? 'text-slate-600' : 'text-emerald-500'}`}>
                                        {state}
                                    </span>
                                </div>
                            ))}
                        </div>

                        <div className="bg-indigo-500/5 border border-indigo-500/10 rounded-xl p-4">
                            <div className="flex items-center justify-between mb-4">
                                <h4 className="text-[10px] font-black text-indigo-400 uppercase tracking-widest">Web Research Quota</h4>
                                <span className="text-xs font-mono font-bold text-white">{status.web_search_count}/5</span>
                            </div>
                            <div className="h-2 bg-indigo-500/10 rounded-full overflow-hidden">
                                <div
                                    className="h-full bg-gradient-to-r from-indigo-500 to-indigo-300"
                                    style={{ width: `${(status.web_search_count / 5) * 100}%` }}
                                ></div>
                            </div>
                        </div>
                    </div>

                    {/* Terminal / Logs */}
                    <div className="col-span-2 space-y-4">
                        <h2 className="text-xs font-black text-slate-400 tracking-widest uppercase flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <Terminal size={14} className="text-indigo-400" />
                                Live Node Telemetry
                            </div>
                            <span className="text-[10px] text-slate-600 font-mono">STDOUT: TTY/0</span>
                        </h2>
                        <div className="bg-black border border-white/5 rounded-2xl h-[450px] flex flex-col overflow-hidden shadow-2xl">
                            <div className="bg-[#1a1b26] px-4 py-2 border-b border-white/5 flex items-center gap-2">
                                <div className="flex gap-1.5">
                                    <div className="w-2.5 h-2.5 rounded-full bg-rose-500"></div>
                                    <div className="w-2.5 h-2.5 rounded-full bg-amber-500"></div>
                                    <div className="w-2.5 h-2.5 rounded-full bg-emerald-500"></div>
                                </div>
                                <span className="ml-4 text-[10px] font-mono font-bold text-slate-600">relay-v5-pro ~ logs --tail 50</span>
                            </div>
                            <div className="flex-1 p-4 font-mono text-[11px] overflow-y-auto custom-scrollbar space-y-1 select-text">
                                {status.logs.map((log, i) => (
                                    <div key={i} className="flex gap-4 group">
                                        <span className="text-slate-700 shrink-0">[{log.time}]</span>
                                        <span className="text-indigo-400 font-bold shrink-0">{log.sender}:</span>
                                        <span className="text-slate-300 break-all">{log.content}</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>

                </div>
            </div>
        </div>
    );
}
