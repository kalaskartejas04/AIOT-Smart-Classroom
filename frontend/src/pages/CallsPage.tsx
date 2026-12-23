import React, { useState, useEffect } from 'react';
import { CallRecord, CallStatus } from '../types';
import { getCalls } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { PhoneCall, Search, Eye, Filter, RotateCw, Clock, Globe } from 'lucide-react';

interface Props {
  onSelectCall: (callId: string) => void;
  refreshTrigger: number;
}

export const CallsPage: React.FC<Props> = ({ onSelectCall, refreshTrigger }) => {
  const [calls, setCalls] = useState<CallRecord[]>([]);
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(false);

  const loadCalls = async () => {
    setLoading(true);
    try {
      const data = await getCalls();
      setCalls(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCalls();
  }, [refreshTrigger]);

  const filtered = calls.filter((c) => {
    const term = searchTerm.toLowerCase();
    const matchText =
      c.student_name.toLowerCase().includes(term) ||
      c.roll_number.toString().includes(term) ||
      c.parent_name.toLowerCase().includes(term);
    const matchStatus = statusFilter === 'ALL' || c.call_status === statusFilter;
    return matchText && matchStatus;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-white tracking-wide">Parent Telephony Call History</h2>
            <span className="px-2 py-0.5 text-xs font-mono rounded bg-emerald-500/20 text-emerald-300 font-bold">
              {calls.length} Total Calls
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Complete audit trail across all 10 call statuses, verbatim transcripts, and teacher escalations.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search call records..."
              className="pl-8 pr-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 w-52"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
          >
            <option value="ALL">All Statuses</option>
            <option value="CALLING">Calling</option>
            <option value="NO_RESPONSE">No Response</option>
            <option value="RESPONDED_NOT_TALKED">Responded — Not Talked</option>
            <option value="RESPONDED_REASON_GIVEN">Responded — Reason Given</option>
            <option value="RESPONDED_TEACHER_REQUESTED">Responded — Teacher Requested</option>
            <option value="TEACHER_CONNECTED">Teacher Connected</option>
            <option value="CALL_COMPLETED">Call Completed</option>
          </select>

          <button
            onClick={loadCalls}
            className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
          >
            <RotateCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      <div className="rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-900/90 text-slate-300 border-b border-slate-800 uppercase tracking-wider text-[10px]">
                <th className="py-3 px-4">Student</th>
                <th className="py-3 px-4">Roll No</th>
                <th className="py-3 px-4">Parent</th>
                <th className="py-3 px-4">Language</th>
                <th className="py-3 px-4">Call Status</th>
                <th className="py-3 px-4">Reason Category</th>
                <th className="py-3 px-4">Teacher Transfer</th>
                <th className="py-3 px-4">Duration</th>
                <th className="py-3 px-4 text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-8 text-center text-slate-500 text-xs">
                    No calls match the selected filters.
                  </td>
                </tr>
              ) : (
                filtered.map((c) => {
                  const durationStr = `${Math.floor(c.duration / 60)
                    .toString()
                    .padStart(2, '0')}:${(c.duration % 60).toString().padStart(2, '0')}`;

                  return (
                    <tr key={c.call_id} className="hover:bg-slate-900/40 transition">
                      <td className="py-3.5 px-4 font-semibold text-white">{c.student_name}</td>
                      <td className="py-3.5 px-4 font-mono text-slate-300">{c.roll_number}</td>
                      <td className="py-3.5 px-4 text-slate-300 font-mono text-[11px]">{c.parent_phone}</td>
                      <td className="py-3.5 px-4">
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px] font-medium">
                          {c.language}
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        <StatusBadge status={c.call_status} size="sm" />
                      </td>
                      <td className="py-3.5 px-4">
                        <span
                          className={`font-semibold ${
                            c.reason?.category === 'HEALTH'
                              ? 'text-emerald-400'
                              : c.reason?.category === 'FAMILY'
                              ? 'text-blue-400'
                              : 'text-slate-400'
                          }`}
                        >
                          {c.reason?.category || '—'}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 font-medium text-slate-300">
                        {c.transfer ? (
                          <span
                            className={
                              c.transfer.transfer_status === 'CONNECTED'
                                ? 'text-teal-400 font-bold'
                                : 'text-purple-400'
                            }
                          >
                            {c.transfer.transfer_status}
                          </span>
                        ) : (
                          <span className="text-slate-600">—</span>
                        )}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-slate-400">{durationStr}</td>
                      <td className="py-3.5 px-4 text-center">
                        <button
                          onClick={() => onSelectCall(c.call_id)}
                          className="p-1.5 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 border border-blue-500/30 transition flex items-center gap-1 mx-auto"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          <span className="text-[10px] font-semibold">Audit</span>
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
