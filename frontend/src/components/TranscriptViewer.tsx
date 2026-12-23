import React from 'react';
import { Transcript } from '../types';
import { Bot, User, ShieldCheck, Volume2 } from 'lucide-react';

interface Props {
  transcripts: Transcript[];
  language?: string;
}

export const TranscriptViewer: React.FC<Props> = ({ transcripts, language = 'English' }) => {
  if (!transcripts || transcripts.length === 0) {
    return (
      <div className="p-8 text-center border border-dashed border-slate-800 rounded-xl bg-slate-900/30">
        <Bot className="w-8 h-8 text-slate-600 mx-auto mb-2" />
        <p className="text-xs text-slate-400">No conversational transcript recorded for this call yet.</p>
      </div>
    );
  }

  const handleSimulateAudioPlayback = (text: string) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      if (language.toLowerCase() === 'marathi') {
        utterance.lang = 'mr-IN';
      } else if (language.toLowerCase() === 'hindi') {
        utterance.lang = 'hi-IN';
      } else {
        utterance.lang = 'en-IN';
      }
      window.speechSynthesis.speak(utterance);
    }
  };

  return (
    <div className="space-y-4 p-4 rounded-xl bg-slate-950/60 border border-slate-800/80 max-h-[450px] overflow-y-auto">
      {transcripts.map((t, idx) => {
        const isAI = t.speaker === 'AI';
        const isParent = t.speaker === 'Parent';
        const isSystem = t.speaker === 'System';

        if (isSystem) {
          return (
            <div key={idx} className="flex justify-center my-2">
              <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-purple-950/50 border border-purple-800/60 text-purple-300 text-[11px] font-medium">
                <ShieldCheck className="w-3.5 h-3.5 text-purple-400" />
                <span>{t.text}</span>
              </div>
            </div>
          );
        }

        return (
          <div
            key={idx}
            className={`flex items-start gap-2.5 ${isParent ? 'flex-row-reverse' : 'flex-row'}`}
          >
            {/* Avatar */}
            <div
              className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 text-xs font-bold ${
                isAI
                  ? 'bg-blue-600/30 text-blue-400 border border-blue-500/40'
                  : 'bg-emerald-600/30 text-emerald-400 border border-emerald-500/40'
              }`}
            >
              {isAI ? <Bot className="w-4 h-4" /> : <User className="w-4 h-4" />}
            </div>

            {/* Bubble */}
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-xs shadow-md ${
                isParent
                  ? 'bg-emerald-950/60 text-emerald-100 border border-emerald-800/60 rounded-tr-none'
                  : 'bg-slate-900 text-slate-200 border border-slate-800 rounded-tl-none'
              }`}
            >
              <div className="flex items-center justify-between gap-4 mb-1">
                <span className="font-bold text-[10px] uppercase tracking-wider text-slate-400">
                  {t.speaker}
                </span>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] text-slate-500">
                    {new Date(t.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                  <button
                    onClick={() => handleSimulateAudioPlayback(t.text)}
                    title="Play Audio Speech"
                    className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition"
                  >
                    <Volume2 className="w-3 h-3" />
                  </button>
                </div>
              </div>
              <p className="text-sm leading-relaxed whitespace-pre-wrap font-sans">{t.text}</p>
            </div>
          </div>
        );
      })}
    </div>
  );
};
