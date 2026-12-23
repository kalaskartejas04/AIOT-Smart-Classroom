import React, { useState, useEffect } from 'react';
import { CallRecord } from '../types';
import { getLiveCalls, getCalls } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { EditCallModal } from '../components/EditCallModal';
import { Activity, PhoneCall, Radio, Eye, Clock, Sparkles, Edit3 } from 'lucide-react';

interface Props {
  onSelectCall: (callId: string) => void;
  refreshTrigger: number;
}

export const LiveCallsPage: React.FC<Props> = ({ onSelectCall, refreshTrigger }) => {
  const [liveCalls, setLiveCalls] = useState<CallRecord[]>([]);
  const [recentCompleted, setRecentCompleted] = useState<CallRecord[]>([]);
  const [editingCall, setEditingCall] = useState<CallRecord | null>(null);

  const loadData = async () => {
    try {
      const [active, all] = await Promise.all([getLiveCalls(), getCalls(undefined, undefined, 15)]);
      setLiveCalls(active);
      setRecentCompleted(
        all.filter((c) => c.call_status === 'CALL_COMPLETED' || c.call_status === 'NO_RESPONSE' || c.call_status === 'completed' || c.call_status === 'no-answer').slice(0, 8)
      );
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 6000);
    return () => clearInterval(interval);
  }, [refreshTrigger]);

  return (
    <div className="space-y-6">
      {/* Live Monitoring Banner */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-blue-900/40 shadow-2xl relative overflow-hidden">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="w-3 h-3 rounded-full bg-emerald-400 glow-green animate-ping" />
              <h2 className="text-xl font-bold text-white tracking-wide">Live Telephony Stream & Teacher Control</h2>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Real-time socket pipeline: Monitor ongoing calls and click <strong className="text-blue-400">Edit Call</strong> to update absence category, reason status, teacher notes, or force completion.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-950/60 border border-blue-800 text-blue-300 font-mono text-xs">
              <Radio className="w-3.5 h-3.5 animate-pulse" />
              <span>ACTIVE NOW: {liveCalls.length}</span>
            </span>
          </div>
        </div>
      </div>

      {/* Active Calls Table */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <PhoneCall className="w-4 h-4 text-emerald-400" />
            <h3 className="text-base font-bold text-white">Active Calls in Progress</h3>
          </div>
          <span className="text-xs text-slate-400">Updates dynamically • Click 'Edit Call' to update in real time</span>
        </div>

        {liveCalls.length === 0 ? (
          <div className="py-12 text-center rounded-xl border border-dashed border-slate-800 bg-slate-900/40">
            <Activity className="w-8 h-8 text-slate-600 mx-auto mb-2 opacity-50" />
            <p className="text-sm font-semibold text-slate-300">No active calls in flight</p>
            <p className="text-xs text-slate-500 mt-1">
              Mark students absent and click [ CONFIRM & CONTACT PARENTS ] or launch the Demo Control Panel.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {liveCalls.map((c) => (
              <div
                key={c.call_id}
                className="p-5 rounded-2xl bg-slate-900 border-2 border-blue-500/40 hover:border-blue-400 transition shadow-xl space-y-3 relative group"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-white font-mono bg-blue-950 px-2 py-0.5 rounded border border-blue-800">
                      Roll {c.roll_number}
                    </span>
                    <h4 className="font-bold text-base text-white">{c.student_name}</h4>
                  </div>
                  <StatusBadge status={c.call_status} size="md" />
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs bg-slate-950 p-3 rounded-xl border border-slate-800/80">
                  <div>
                    <span className="text-slate-500 block text-[10px] uppercase">Parent</span>
                    <span className="font-medium text-slate-200">{c.parent_name}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px] uppercase">Phone (Masked)</span>
                    <span className="font-mono text-emerald-400">{c.parent_phone}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px] uppercase">Language</span>
                    <span className="font-semibold text-blue-300">{c.language}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px] uppercase">Duration</span>
                    <span className="font-mono text-slate-200">{c.duration}s</span>
                  </div>
                </div>

                {/* Reason Banner if already captured or edited */}
                {(c.absence_reason || c.reason?.category) && (
                  <div className="p-2.5 rounded-xl bg-amber-950/40 border border-amber-800/60 text-xs flex items-center justify-between">
                    <div>
                      <span className="text-[10px] text-amber-400 block uppercase font-bold">Reason Category</span>
                      <span className="font-semibold text-amber-200">{c.absence_reason || c.reason?.category}</span>
                    </div>
                    {c.reason?.AI_summary && (
                      <span className="text-[11px] text-slate-300 italic max-w-[200px] truncate" title={c.reason.AI_summary}>
                        {c.reason.AI_summary}
                      </span>
                    )}
                  </div>
                )}

                {c.transfer && (
                  <div className="p-2.5 rounded-lg bg-purple-950/60 border border-purple-800/80 text-xs flex items-center justify-between text-purple-200 font-semibold">
                    <span>Teacher Transfer: {c.transfer.teacher_name}</span>
                    <span className="px-2 py-0.5 rounded bg-purple-900 text-purple-300 text-[10px] uppercase">
                      {c.transfer.transfer_status}
                    </span>
                  </div>
                )}

                {/* Quick Action Buttons for Teacher */}
                <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-800/80">
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setEditingCall(c);
                    }}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold shadow-md shadow-blue-900/30 transition"
                  >
                    <Edit3 className="w-3.5 h-3.5" />
                    <span>Edit Call</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => onSelectCall(c.call_id)}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white text-xs font-medium transition border border-slate-700"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>Audit & Details</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Recently Concluded Calls Stream */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-slate-400" />
            <h3 className="text-base font-bold text-white">Recently Concluded Telephony Cycles</h3>
          </div>
          <span className="text-xs text-slate-400 font-mono">Total Completed: {recentCompleted.length}</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-900/90 text-slate-300 border-b border-slate-800 uppercase tracking-wider text-[10px]">
                <th className="py-3 px-4">Student</th>
                <th className="py-3 px-4">Roll</th>
                <th className="py-3 px-4">Final Status</th>
                <th className="py-3 px-4">Reason Status</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Teacher Escalation</th>
                <th className="py-3 px-4">Duration</th>
                <th className="py-3 px-4 text-center">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {recentCompleted.map((c) => (
                <tr key={c.call_id} className="hover:bg-slate-900/40 transition">
                  <td className="py-3 px-4 font-semibold text-white">{c.student_name}</td>
                  <td className="py-3 px-4 font-mono text-slate-300">{c.roll_number}</td>
                  <td className="py-3 px-4">
                    <StatusBadge status={c.call_status} size="sm" />
                  </td>
                  <td className="py-3 px-4">
                    <span
                      className={`font-semibold ${
                        c.reason?.reason_status === 'GIVEN' ? 'text-emerald-400' : 'text-amber-400'
                      }`}
                    >
                      {c.reason?.reason_status || 'NOT_PROVIDED'}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-semibold text-slate-200">
                    {c.reason?.category || c.absence_reason || '—'}
                  </td>
                  <td className="py-3 px-4 text-slate-300">
                    {c.transfer ? (
                      <span className="text-teal-400 font-bold">{c.transfer.transfer_status}</span>
                    ) : (
                      'Disabled for Demo'
                    )}
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-400">{c.duration}s</td>
                  <td className="py-3 px-4 text-center">
                    <div className="flex items-center justify-center gap-1.5">
                      <button
                        onClick={() => setEditingCall(c)}
                        className="p-1.5 rounded-lg bg-blue-900/40 hover:bg-blue-800 text-blue-300 hover:text-white transition border border-blue-700/50"
                        title="Edit Call Record"
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => onSelectCall(c.call_id)}
                        className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
                        title="Inspect Audit"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit Call Modal */}
      <EditCallModal
        call={editingCall}
        isOpen={!!editingCall}
        onClose={() => setEditingCall(null)}
        onUpdated={() => loadData()}
      />
    </div>
  );
};
