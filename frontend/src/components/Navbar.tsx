import React from 'react';
import {
  Bot,
  Radio,
  Sparkles,
  Wifi,
  Mic,
  GraduationCap
} from 'lucide-react';

interface NavbarProps {
  wsConnected: boolean;
  onOpenVoiceModal: () => void;
  onOpenDemoPanel: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  wsConnected,
  onOpenVoiceModal,
  onOpenDemoPanel,
}) => {
  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#0b0f19]/90 backdrop-blur-md px-6 py-3">
      <div className="flex items-center justify-between">
        {/* Brand & Tagline */}
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 text-white shadow-lg shadow-emerald-500/20">
            <Bot className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold text-white tracking-wide">Navsahyadri AIoT Smart Classroom</h1>
              <span className="text-[10px] uppercase font-bold tracking-widest px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                TE AIML DIV-A
              </span>
            </div>
            <p className="text-xs text-slate-400 font-medium">
              Navsahyadri Group of Institutions • “One Attendance. One Call. Complete Communication.”
            </p>
          </div>
        </div>

        {/* Center: Class & Teacher Info + Mock Mode Notice */}
        <div className="hidden lg:flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs text-slate-300">
            <GraduationCap className="w-4 h-4 text-emerald-400" />
            <span>Class: <strong className="text-white">TE AIML Div-A</strong></span>
            <span className="text-slate-600">|</span>
            <span>GFM: <strong className="text-white">Prof. Madhuri Desai (T1) & Prof. Sadhana Bobade (T2)</strong></span>
          </div>

          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-amber-950/40 border border-amber-800/60 text-amber-300 text-xs font-medium">
            <Sparkles className="w-3.5 h-3.5 text-amber-400" />
            <span>MOCK MODE</span>
            <span className="text-[11px] text-amber-400/80 hidden xl:inline">
              (Full demo simulation without external API credentials)
            </span>
          </div>
        </div>

        {/* Action Controls & Hardware Status */}
        <div className="flex items-center gap-2.5">
          {/* WebSocket indicator */}
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800 text-xs text-slate-300">
            <div
              className={`w-2 h-2 rounded-full ${
                wsConnected ? 'bg-emerald-400 glow-green animate-pulse' : 'bg-red-400'
              }`}
            />
            <span className="text-[11px] font-mono text-slate-400">
              {wsConnected ? 'LIVE SYNC' : 'OFFLINE'}
            </span>
          </div>

          {/* Voice Command Button */}
          <button
            onClick={onOpenVoiceModal}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-300 text-xs font-semibold transition shadow-sm hover:scale-105"
          >
            <Mic className="w-3.5 h-3.5 text-emerald-400" />
            <span>Voice Attendance</span>
          </button>

          {/* Demo Control Panel Launcher */}
          <button
            onClick={onOpenDemoPanel}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-semibold transition shadow-md shadow-indigo-600/20 hover:scale-105"
          >
            <Radio className="w-3.5 h-3.5 animate-pulse" />
            <span>Demo Panel</span>
          </button>
        </div>
      </div>
    </header>
  );
};
