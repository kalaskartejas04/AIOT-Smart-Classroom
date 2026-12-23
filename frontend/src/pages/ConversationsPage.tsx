import React, { useState, useEffect } from 'react';
import { CallRecord } from '../types';
import { getCalls } from '../services/api';
import { TranscriptViewer } from '../components/TranscriptViewer';
import { StatusBadge } from '../components/StatusBadge';
import { MessageSquareCode, Globe, Sparkles, User } from 'lucide-react';

interface Props {
  refreshTrigger: number;
}

export const ConversationsPage: React.FC<Props> = ({ refreshTrigger }) => {
  const [calls, setCalls] = useState<CallRecord[]>([]);
  const [selectedCallId, setSelectedCallId] = useState<string | null>(null);
  const [langFilter, setLangFilter] = useState('ALL');

  useEffect(() => {
    getCalls().then((data) => {
      const withTranscripts = data.filter((c) => c.transcripts && c.transcripts.length > 0);
      setCalls(withTranscripts);
      if (withTranscripts.length > 0 && !selectedCallId) {
        setSelectedCallId(withTranscripts[0].call_id);
      }
    });
  }, [refreshTrigger]);

  const filtered = calls.filter((c) => langFilter === 'ALL' || c.language === langFilter);
  const activeCall = calls.find((c) => c.call_id === selectedCallId);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-white tracking-wide">AI Conversational Intelligence Hub</h2>
            <span className="px-2 py-0.5 text-xs font-mono rounded bg-purple-500/20 text-purple-300 font-bold">
              3 Languages Supported
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Multilingual dialogue logs between Parents and AI Voice Assistant in Marathi, Hindi, and English.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Globe className="w-4 h-4 text-slate-400" />
          <select
            value={langFilter}
            onChange={(e) => setLangFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
          >
            <option value="ALL">All Languages</option>
            <option value="Marathi">Marathi</option>
            <option value="Hindi">Hindi</option>
            <option value="English">English</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left List of Conversations */}
        <div className="lg:col-span-4 p-4 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-3">
          <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">
            Recent Transcripts ({filtered.length})
          </span>

          <div className="space-y-2 max-h-[600px] overflow-y-auto">
            {filtered.length === 0 ? (
              <p className="text-slate-500 text-xs text-center py-8">No transcripts found.</p>
            ) : (
              filtered.map((c) => {
                const isSelected = c.call_id === selectedCallId;
                return (
                  <div
                    key={c.call_id}
                    onClick={() => setSelectedCallId(c.call_id)}
                    className={`p-3.5 rounded-xl border cursor-pointer transition ${
                      isSelected
                        ? 'bg-blue-950/40 border-blue-500/80 shadow-md'
                        : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-bold text-xs text-white">
                        Roll {c.roll_number}: {c.student_name}
                      </span>
                      <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-300">
                        {c.language}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-slate-400">
                      <span>Parent: {c.parent_name}</span>
                      <StatusBadge status={c.call_status} size="sm" />
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Transcript View */}
        <div className="lg:col-span-8 p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
          {activeCall ? (
            <>
              <div className="flex flex-col sm:flex-row justify-between sm:items-center pb-4 border-b border-slate-800 gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-base font-bold text-white">
                      Conversation with {activeCall.parent_name} (Parent of {activeCall.student_name})
                    </h3>
                    <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-800 text-emerald-400 font-bold">
                      {activeCall.language}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Roll Number: {activeCall.roll_number} • Phone: {activeCall.parent_phone}
                  </p>
                </div>
                <StatusBadge status={activeCall.call_status} size="md" />
              </div>

              {/* Reason Intelligence Highlights */}
              {activeCall.reason && (
                <div className="p-3.5 rounded-xl bg-slate-900 border border-slate-800/80 text-xs space-y-1.5">
                  <div className="flex items-center gap-2 font-bold text-slate-300">
                    <Sparkles className="w-4 h-4 text-emerald-400" />
                    <span>Extracted Absence Reason:</span>
                    <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-mono">
                      {activeCall.reason.category || 'Not Provided'}
                    </span>
                  </div>
                  <p className="text-slate-300 italic font-sans">
                    Original Response: "{activeCall.reason.original_parent_response || '—'}"
                  </p>
                  <p className="text-slate-400">
                    AI English Summary: {activeCall.reason.AI_summary || '—'}
                  </p>
                </div>
              )}

              {/* Full Interactive Transcript */}
              <TranscriptViewer transcripts={activeCall.transcripts} language={activeCall.language} />
            </>
          ) : (
            <div className="py-20 text-center text-slate-500 text-sm">
              Select a conversation on the left to view the interactive transcript.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
