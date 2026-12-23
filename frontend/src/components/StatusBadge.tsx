import React from 'react';
import { CallStatus } from '../types';
import {
  PhoneCall,
  PhoneMissed,
  PhoneOff,
  PhoneForwarded,
  CheckCircle2,
  Clock,
  UserCheck,
  AlertCircle,
  HelpCircle
} from 'lucide-react';

interface Props {
  status: CallStatus | string;
  size?: 'sm' | 'md' | 'lg';
}

export const StatusBadge: React.FC<Props> = ({ status, size = 'md' }) => {
  const normalized = (status || '').toUpperCase().trim();

  let label = status;
  let bg = 'bg-slate-800/80 text-slate-300 border-slate-700';
  let icon = <HelpCircle className="w-3.5 h-3.5" />;

  switch (normalized) {
    case 'NOT_CALLED':
    case 'NOT CALLED':
      label = 'Not Called';
      bg = 'bg-slate-800 text-slate-400 border-slate-700';
      icon = <Clock className="w-3.5 h-3.5 text-slate-400" />;
      break;

    case 'NOT RESPONDED':
      label = 'Not Responded';
      bg = 'bg-slate-800 text-slate-400 border-slate-700';
      icon = <Clock className="w-3.5 h-3.5 text-slate-400" />;
      break;

    case 'CALLING':
    case 'QUEUED':
    case 'INITIATED':
    case 'RINGING':
    case 'IN-PROGRESS':
      label = normalized === 'RINGING' ? 'Ringing...' : normalized === 'IN-PROGRESS' ? 'In Progress' : 'Calling...';
      bg = 'bg-blue-950/70 text-blue-400 border-blue-800 animate-pulse';
      icon = <PhoneCall className="w-3.5 h-3.5 text-blue-400" />;
      break;

    case 'NO_RESPONSE':
    case 'NO RESPONSE':
    case 'BUSY':
    case 'NO-ANSWER':
    case 'FAILED':
      label = normalized === 'BUSY' ? 'Busy' : normalized === 'NO-ANSWER' ? 'No Answer' : 'No Response';
      bg = 'bg-red-950/70 text-red-400 border-red-800';
      icon = <PhoneMissed className="w-3.5 h-3.5 text-red-400" />;
      break;

    case 'RESPONDED_NOT_TALKED':
    case 'RESPONDED — NOT TALKED':
    case 'ANSWERED - NO RESPONSE':
      label = 'Answered - No Response';
      bg = 'bg-amber-950/70 text-amber-400 border-amber-800';
      icon = <PhoneOff className="w-3.5 h-3.5 text-amber-400" />;
      break;

    case 'RESPONDED_REASON_GIVEN':
    case 'RESPONDED — REASON GIVEN':
    case 'RESPONDED - REASON GIVEN':
      label = 'Responded — Reason Given';
      bg = 'bg-emerald-950/70 text-emerald-400 border-emerald-800';
      icon = <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />;
      break;

    case 'RESPONDED_TEACHER_REQUESTED':
    case 'RESPONDED — TEACHER REQUESTED':
    case 'RESPONDED - TEACHER REQUESTED':
      label = 'Responded — Teacher Requested';
      bg = 'bg-purple-950/70 text-purple-400 border-purple-800';
      icon = <PhoneForwarded className="w-3.5 h-3.5 text-purple-400" />;
      break;

    case 'TEACHER_CONNECTING':
      label = 'Teacher Connecting...';
      bg = 'bg-indigo-950/70 text-indigo-300 border-indigo-700 animate-pulse';
      icon = <PhoneForwarded className="w-3.5 h-3.5 text-indigo-400 animate-spin" />;
      break;

    case 'TEACHER_CONNECTED':
      label = 'Teacher Connected';
      bg = 'bg-teal-950/70 text-teal-300 border-teal-700';
      icon = <UserCheck className="w-3.5 h-3.5 text-teal-400" />;
      break;

    case 'TEACHER_UNAVAILABLE':
      label = 'Teacher Unavailable';
      bg = 'bg-rose-950/70 text-rose-300 border-rose-800';
      icon = <AlertCircle className="w-3.5 h-3.5 text-rose-400" />;
      break;

    case 'CALL_COMPLETED':
    case 'COMPLETED':
      label = 'Call Completed';
      bg = 'bg-green-950/70 text-green-300 border-green-800';
      icon = <CheckCircle2 className="w-3.5 h-3.5 text-green-400" />;
      break;

    default:
      label = status;
      break;
  }

  const sizeClasses = {
    sm: 'text-xs px-2 py-0.5 gap-1',
    md: 'text-xs px-2.5 py-1 gap-1.5',
    lg: 'text-sm px-3 py-1.5 gap-2',
  }[size];

  return (
    <span
      className={`inline-flex items-center font-medium rounded-full border shadow-sm ${bg} ${sizeClasses}`}
    >
      {icon}
      <span>{label}</span>
    </span>
  );
};
