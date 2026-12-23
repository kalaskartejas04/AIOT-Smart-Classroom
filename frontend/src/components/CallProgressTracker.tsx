import React from 'react';
import { CallRecord, InitiatedStudentInfo } from '../types';
import { StatusBadge } from './StatusBadge';
import {
  PhoneCall,
  PhoneForwarded,
  CheckCircle2,
  Clock,
  AlertCircle,
  PhoneMissed,
  PhoneOff,
  User,
  Hash,
  Phone,
  Volume2,
  GraduationCap,
  Sparkles,
  ArrowRight,
  X
} from 'lucide-react';

interface Props {
  initiatedInfo?: InitiatedStudentInfo | null;
  activeCall?: CallRecord | null;
  onDismiss?: () => void;
  onViewDetails?: (callId: string) => void;
}

export const CallProgressTracker: React.FC<Props> = ({
  initiatedInfo,
  activeCall,
  onDismiss,
  onViewDetails,
}) => {
  if (!initiatedInfo && !activeCall) return null;

  const studentName = activeCall?.student_name || initiatedInfo?.student_name || 'Student';
  const rollNumber = activeCall?.roll_number ?? initiatedInfo?.roll_number ?? '—';
  const parentPhone = activeCall?.parent_phone || initiatedInfo?.parent_phone || '—';
  const callStatus = (activeCall?.call_status || initiatedInfo?.call_status || 'initiated').toLowerCase();
  const callId = activeCall?.call_id;
  const reason = activeCall?.absence_reason || activeCall?.reason?.category;
  const teacherReq = activeCall?.teacher_requested;
  const transferStatus = (activeCall?.teacher_transfer_status || '').toLowerCase();

  // Determine current active step index (0 to 7)
  let activeStep = 0;
  let isFailed = false;
  let isBusyOrNoAnswer = false;

  if (callStatus === 'queued' || callStatus === 'not_called') {
    activeStep = 1; // Queued
  } else if (callStatus === 'initiated') {
    activeStep = 1; // Initiated / Calling
  } else if (callStatus === 'ringing') {
    activeStep = 2; // Ringing
  } else if (callStatus === 'in-progress' || callStatus === 'calling') {
    if (teacherReq) {
      activeStep = 6; // Teacher Transfer
    } else if (reason && reason !== '—' && reason !== 'Not Provided') {
      activeStep = 5; // Teacher Requested?
    } else {
      activeStep = 3; // Parent Answered / AI Conversation
    }
  } else if (callStatus === 'completed' || callStatus === 'call_completed') {
    activeStep = 7; // Completed
  } else if (callStatus === 'busy' || callStatus === 'no-answer') {
    activeStep = 2;
    isBusyOrNoAnswer = true;
  } else if (callStatus === 'failed' || callStatus === 'canceled') {
    isFailed = true;
  }

  const steps = [
    { id: 0, label: 'Calling Parent', sub: 'Dispatched' },
    { id: 1, label: 'Queued', sub: 'Carrier Queue' },
    { id: 2, label: 'Ringing', sub: 'Handset Ringing' },
    { id: 3, label: 'Parent Answered', sub: 'Audio Connected' },
    { id: 4, label: 'AI Conversation', sub: 'Polly.Aditi Speaking' },
    { id: 5, label: 'Reason Recorded', sub: reason ? reason : 'Awaiting speech' },
    { id: 6, label: 'Teacher Transfer', sub: teacherReq ? 'Connecting...' : 'Disabled for Demo' },
    { id: 7, label: 'Completed', sub: 'Audit Stored' },
  ];

  // Dynamic explanatory status message
  let dynamicStatusNote = 'The system will update the status when the parent answers.';
  if (callStatus === 'initiated' || callStatus === 'queued') {
    dynamicStatusNote = 'Twilio outbound call created. Queued for carrier dispatch. The system will update the status when the parent answers.';
  } else if (callStatus === 'ringing') {
    dynamicStatusNote = 'Phone is ringing on parent handset. Waiting for parent to answer...';
  } else if (callStatus === 'in-progress' && !reason) {
    dynamicStatusNote = 'Parent answered! Natural multilingual AI announcement is speaking and requesting absence reason.';
  } else if (callStatus === 'in-progress' && reason) {
    dynamicStatusNote = teacherReq
      ? `Absence reason captured: "${reason}". Asking parent if they wish to speak with their class teacher.`
      : `Absence reason captured: "${reason}". Playing closing message and completing call.`;
  } else if (teacherReq && (transferStatus === 'initiated' || transferStatus === 'connecting')) {
    dynamicStatusNote = 'Parent requested teacher transfer. Bridging call to Class Teacher (Prof. Madhuri V. Desai)...';
  } else if (callStatus === 'completed') {
    dynamicStatusNote = 'Call completed successfully. Speech transcripts and communication audit saved to database.';
  } else if (callStatus === 'no-answer') {
    dynamicStatusNote = 'No answer from parent handset. System logged event and incremented retry counter.';
  } else if (callStatus === 'busy') {
    dynamicStatusNote = 'Parent handset is busy. System logged event and scheduled retry.';
  } else if (isFailed) {
    dynamicStatusNote = 'Call could not be completed. Please check Twilio balance or verify parent phone format.';
  }

  return (
    <div className="p-5 rounded-2xl bg-[#0b1329] border border-blue-800/60 shadow-2xl space-y-4 animate-in fade-in slide-in-from-top-3">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
        <div className="flex items-center gap-3">
          <div className="relative">
            <div className={`w-3.5 h-3.5 rounded-full ${isFailed ? 'bg-red-500' : callStatus === 'completed' ? 'bg-emerald-500' : 'bg-blue-500'} ${callStatus !== 'completed' && !isFailed ? 'animate-ping' : ''}`} />
            <div className={`absolute inset-0 w-3.5 h-3.5 rounded-full ${isFailed ? 'bg-red-500' : callStatus === 'completed' ? 'bg-emerald-500' : 'bg-blue-500'}`} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-base font-extrabold text-white tracking-wide">
                {callStatus === 'completed' ? 'Parent Contact Completed' : 'Parent Contact Initiated'}
              </h3>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-500/30">
                1 parent call {callStatus === 'completed' ? 'recorded' : 'initiated'}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Live progression tracking via Twilio Voice API & Multilingual AI Agent
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <StatusBadge status={callStatus} size="md" />
          {callId && onViewDetails && (
            <button
              onClick={() => onViewDetails(callId)}
              className="px-3 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs shadow transition"
            >
              View Details
            </button>
          )}
          {onDismiss && (
            <button
              onClick={onDismiss}
              title="Dismiss banner"
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Student Details Card */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 bg-slate-900/80 p-3.5 rounded-xl border border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-blue-500/10 text-blue-400">
            <User className="w-4 h-4" />
          </div>
          <div>
            <div className="text-[10px] uppercase font-bold text-slate-400">Student</div>
            <div className="text-xs font-bold text-white truncate max-w-[160px]">{studentName}</div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-purple-500/10 text-purple-400">
            <Hash className="w-4 h-4" />
          </div>
          <div>
            <div className="text-[10px] uppercase font-bold text-slate-400">Roll Number</div>
            <div className="text-xs font-bold text-purple-300">Roll #{rollNumber}</div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400">
            <Phone className="w-4 h-4" />
          </div>
          <div>
            <div className="text-[10px] uppercase font-bold text-slate-400">Parent Phone</div>
            <div className="text-xs font-mono font-bold text-emerald-300">{parentPhone}</div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-amber-500/10 text-amber-400">
            <Clock className="w-4 h-4" />
          </div>
          <div>
            <div className="text-[10px] uppercase font-bold text-slate-400">Call Status</div>
            <div className="text-xs font-bold capitalize text-amber-300">{callStatus}</div>
          </div>
        </div>
      </div>

      {/* 8-Stage Visual Stepper */}
      <div className="space-y-2 pt-1">
        <div className="flex items-center justify-between text-[11px] font-bold text-slate-400 uppercase tracking-wider px-1">
          <span>Telephony Progression Flow</span>
          <span className="font-mono text-blue-400">
            {isFailed
              ? 'Status: FAILED'
              : callStatus === 'completed'
              ? 'Status: 100% COMPLETED'
              : `Stage ${Math.min(activeStep + 1, 8)} of 8`}
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2">
          {steps.map((s) => {
            const isCompleted = activeStep > s.id;
            const isCurrent = activeStep === s.id && !isFailed;
            const isError = isFailed && activeStep === s.id;

            let borderClass = 'border-slate-800 bg-slate-900/40 text-slate-500';
            let dotClass = 'bg-slate-700';

            if (isCompleted) {
              borderClass = 'border-emerald-700/60 bg-emerald-950/30 text-emerald-300';
              dotClass = 'bg-emerald-500';
            } else if (isCurrent) {
              borderClass = 'border-blue-500 bg-blue-950/50 text-blue-200 ring-2 ring-blue-500/30 shadow-lg';
              dotClass = 'bg-blue-400 animate-pulse';
            } else if (isError) {
              borderClass = 'border-red-600 bg-red-950/50 text-red-300';
              dotClass = 'bg-red-500';
            }

            return (
              <div
                key={s.id}
                className={`p-2.5 rounded-xl border text-center transition-all flex flex-col justify-between min-h-[72px] ${borderClass}`}
              >
                <div className="flex items-center justify-center gap-1.5 mb-1">
                  <div className={`w-2 h-2 rounded-full ${dotClass}`} />
                  <span className="text-[11px] font-bold truncate">{s.label}</span>
                </div>
                <div className="text-[10px] text-slate-400 truncate">{s.sub}</div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Dynamic Status Note Callout */}
      <div className="p-3 rounded-xl bg-blue-950/40 border border-blue-800/40 flex items-start gap-2.5 text-xs text-blue-200">
        <Sparkles className="w-4 h-4 text-blue-400 shrink-0 mt-0.5" />
        <div className="flex-1 font-medium leading-relaxed">
          {dynamicStatusNote}
        </div>
      </div>
    </div>
  );
};
