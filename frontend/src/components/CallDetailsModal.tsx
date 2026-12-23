import React, { useState } from 'react';
import { CallRecord } from '../types';
import { StatusBadge } from './StatusBadge';
import { TranscriptViewer } from './TranscriptViewer';
import { EditCallModal } from './EditCallModal';
import {
  X,
  User,
  Phone,
  Clock,
  MessageSquare,
  Sparkles,
  GraduationCap,
  RotateCcw,
  Globe2,
  Edit3
} from 'lucide-react';

interface Props {
  call: CallRecord | null;
  isOpen: boolean;
  onClose: () => void;
  onUpdated?: () => void;
}

export const CallDetailsModal: React.FC<Props> = ({ call, isOpen, onClose, onUpdated }) => {
  if (!isOpen || !call) return null;

  const [isEditing, setIsEditing] = useState(false);

  const durationStr = `${Math.floor(call.duration / 60)
    .toString()
    .padStart(2, '0')}:${(call.duration % 60).toString().padStart(2, '0')}`;

  const reasonStatus = call.reason?.reason_status || 'NOT_PROVIDED';
  const category = call.reason?.category || '—';
  const origResponse = call.reason?.original_parent_response || '—';
  const aiSummary = call.reason?.AI_summary || '—';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
      <div className="w-full max-w-3xl rounded-2xl bg-[#0f172a] border border-slate-700 shadow-2xl overflow-hidden max-h-[90vh] flex flex-col animate-in fade-in zoom-in-95 duration-200">
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/80 shrink-0">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-blue-500/20 text-blue-400 border border-blue-500/30">
              <Phone className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-bold text-white">Call Audit & Reason Intelligence</h3>
                <StatusBadge status={call.call_status} size="sm" />
              </div>
              <p className="text-xs text-slate-400 font-mono">Call SID: {call.call_id}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setIsEditing(true)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-600/30 hover:bg-blue-600/50 text-blue-300 hover:text-white border border-blue-500/40 text-xs font-semibold transition"
            >
              <Edit3 className="w-3.5 h-3.5" />
              <span>Edit Call</span>
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Modal Body - Scrollable */}
        <div className="p-6 space-y-6 overflow-y-auto flex-1">
          {/* Top Info Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
                <User className="w-3 h-3 text-slate-400" /> Student Info
              </span>
              <div className="mt-1 font-bold text-white text-sm truncate">{call.student_name}</div>
              <div className="text-[11px] text-slate-400 font-mono">Roll: {call.roll_number} • TE AIML Div-A</div>
            </div>

            <div className="p-3 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
                <Phone className="w-3 h-3 text-slate-400" /> Parent Contact
              </span>
              <div className="mt-1 font-bold text-white text-sm truncate">{call.parent_name}</div>
              <div className="text-[11px] font-mono text-emerald-400">{call.parent_phone}</div>
            </div>

            <div className="p-3 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
                <Globe2 className="w-3 h-3 text-slate-400" /> Attendance & Language
              </span>
              <div className="mt-1 flex items-center gap-1.5">
                <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-950 text-red-400 border border-red-800">ABSENT</span>
                <span className="font-bold text-white text-xs">{call.language}</span>
              </div>
              <div className="text-[11px] text-slate-400">Duration: {durationStr}</div>
            </div>

            <div className="p-3 rounded-xl bg-slate-900 border border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
                <RotateCcw className="w-3 h-3 text-slate-400" /> Call Attempts
              </span>
              <div className="mt-1 font-bold text-white text-sm">Attempt {call.retry_count + 1} of 3</div>
              <div className="text-[11px] text-slate-400">{new Date(call.created_at).toLocaleDateString()}</div>
            </div>
          </div>

          {/* Absence Reason Intelligence Block */}
          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-emerald-400" />
                <span className="text-xs font-bold text-white uppercase tracking-wider">
                  Absence Reason Classification
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                    reasonStatus === 'GIVEN'
                      ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                      : 'bg-amber-950 text-amber-400 border-amber-800'
                  }`}
                >
                  Status: {reasonStatus}
                </span>
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-950 text-blue-300 border border-blue-800">
                  Category: {category}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800/80">
                <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider block mb-1">
                  Original Parent Response (Verbatim)
                </span>
                <p className="text-slate-200 italic font-sans leading-relaxed text-sm">
                  "{origResponse}"
                </p>
              </div>

              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800/80">
                <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider block mb-1">
                  AI Summary & Extraction (English)
                </span>
                <p className="text-slate-200 font-sans leading-relaxed text-sm">
                  {aiSummary}
                </p>
              </div>
            </div>
          </div>

          {/* Teacher Escalation Status */}
          {call.transfer || call.teacher_requested ? (
            <div className="p-3.5 rounded-xl bg-purple-950/30 border border-purple-800/60 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <GraduationCap className="w-5 h-5 text-purple-400" />
                <div>
                  <div className="text-xs font-bold text-white">
                    Teacher Escalation: {call.transfer?.teacher_name || "Prof. Madhuri V. Desai"}
                  </div>
                  <div className="text-[11px] text-purple-300">
                    Requested: YES • Status: {call.teacher_transfer_status?.toUpperCase() || call.transfer?.transfer_status || "INITIATED"}
                  </div>
                </div>
              </div>
              <div className="text-right">
                <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-purple-900/60 text-purple-300 border border-purple-700">
                  Transfer: {call.teacher_transfer_status?.toUpperCase() || call.transfer?.transfer_status || "INITIATED"}
                </span>
              </div>
            </div>
          ) : (
            <div className="p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-400 flex items-center justify-between">
              <span>Teacher Escalation to Madhuri Desai Mam:</span>
              <span className="font-semibold text-slate-400 bg-slate-800/80 px-2.5 py-0.5 rounded-md text-[11px]">Disabled for Demo</span>
            </div>
          )}

          {/* Event Timeline (Section 15: Real Stored Events) */}
          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-amber-400" />
                <span className="text-xs font-bold text-white uppercase tracking-wider">
                  Call Log Event Timeline
                </span>
              </div>
              <span className="text-[10px] text-slate-400 font-mono">
                {call.timeline?.length || 0} Audit Events
              </span>
            </div>

            {call.timeline && call.timeline.length > 0 ? (
              <div className="relative pl-6 space-y-3.5 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-700">
                {call.timeline.map((evt, idx) => (
                  <div key={idx} className="relative flex items-start gap-3 text-xs">
                    <div
                      className={`absolute -left-6 top-1 w-2.5 h-2.5 rounded-full ring-4 ring-[#0f172a] ${
                        evt.type === 'attendance'
                          ? 'bg-rose-500'
                          : evt.type === 'call'
                          ? 'bg-blue-500'
                          : evt.type === 'speech'
                          ? 'bg-emerald-500'
                          : evt.type === 'reason'
                          ? 'bg-amber-500'
                          : evt.type === 'teacher'
                          ? 'bg-purple-500'
                          : 'bg-teal-500'
                      }`}
                    />
                    <span className="font-mono font-bold text-slate-400 shrink-0 w-12">
                      {evt.time}
                    </span>
                    <div className="flex-1">
                      <div className="font-semibold text-slate-200">{evt.title}</div>
                      <div className="text-[11px] text-slate-400 leading-relaxed">
                        {evt.description}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-xs text-slate-500 italic py-2">
                Event audit milestones are recorded in real-time as the telephony workflow progresses.
              </div>
            )}
          </div>

          {/* Conversational Speech Transcript */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <MessageSquare className="w-4 h-4 text-blue-400" />
              <span className="text-xs font-bold text-white uppercase tracking-wider">
                Full AI Voice Assistant Transcript
              </span>
            </div>
            <TranscriptViewer transcripts={call.transcripts} language={call.language} />
          </div>
        </div>
      </div>

      {/* Embedded Edit Modal */}
      <EditCallModal
        call={call}
        isOpen={isEditing}
        onClose={() => setIsEditing(false)}
        onUpdated={() => {
          setIsEditing(false);
          if (onUpdated) onUpdated();
        }}
      />
    </div>
  );
};
