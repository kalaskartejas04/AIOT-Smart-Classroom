import React, { useState, useEffect } from 'react';
import { Teacher, CallRecord } from '../types';
import { getClassTeacher, getCalls } from '../services/api';
import { GraduationCap, Shield, UserCheck, PhoneForwarded, Clock, CheckCircle2 } from 'lucide-react';

export const TeachersPage: React.FC = () => {
  const [teacher, setTeacher] = useState<Teacher | null>(null);
  const [transfers, setTransfers] = useState<CallRecord[]>([]);

  useEffect(() => {
    getClassTeacher().then(setTeacher);
    getCalls().then((calls) => {
      const transferCalls = calls.filter((c) => c.transfer !== null);
      setTransfers(transferCalls);
    });
  }, []);

  return (
    <div className="space-y-6">
      {/* Teacher Profile Card */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-tr from-purple-600 to-indigo-500 text-white flex items-center justify-center shadow-lg shadow-purple-600/20">
              <GraduationCap className="w-8 h-8" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-bold text-white tracking-wide">
                  {teacher?.teacher_name || 'Madhuri Desai Mam'}
                </h2>
                <span className="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 text-xs font-bold font-mono">
                  CLASS TEACHER
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Subject: {teacher?.subject || 'Computer Science & IoT'} • Assigned Class: {teacher?.class_name || 'TE'}-{teacher?.division || 'A'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs">
            <Shield className="w-4 h-4 text-emerald-400" />
            <div>
              <span className="text-[10px] text-slate-400 uppercase font-bold block">Contact Privacy</span>
              <span className="text-slate-200 font-medium">Protected by Telephony Bridge</span>
            </div>
          </div>
        </div>
      </div>

      {/* Teacher Transfer & Escalation Protocol Specification */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-white">Parent Escalation & Transfer Logs</h3>
            <p className="text-xs text-slate-400 mt-1">
              Telephony bridge records: Calls are routed directly through Twilio without disclosing personal phone numbers.
            </p>
          </div>
          <span className="text-xs font-mono px-2.5 py-1 rounded-full bg-purple-500/20 text-purple-300 font-bold">
            {transfers.length} Escalations Recorded
          </span>
        </div>

        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-900/90 text-slate-300 border-b border-slate-800 uppercase tracking-wider text-[10px]">
                <th className="py-3 px-4">Student</th>
                <th className="py-3 px-4">Roll No</th>
                <th className="py-3 px-4">Parent</th>
                <th className="py-3 px-4">Language</th>
                <th className="py-3 px-4">Requested At</th>
                <th className="py-3 px-4">Transfer Status</th>
                <th className="py-3 px-4">Telephony Confirmation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {transfers.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-500 text-xs">
                    No teacher escalation requests recorded yet.
                  </td>
                </tr>
              ) : (
                transfers.map((c) => (
                  <tr key={c.call_id} className="hover:bg-slate-900/40 transition">
                    <td className="py-3.5 px-4 font-semibold text-white">{c.student_name}</td>
                    <td className="py-3.5 px-4 font-mono text-slate-300">{c.roll_number}</td>
                    <td className="py-3.5 px-4 text-slate-300">{c.parent_name}</td>
                    <td className="py-3.5 px-4 font-mono text-slate-400">{c.language}</td>
                    <td className="py-3.5 px-4 text-slate-400">
                      {c.transfer ? new Date(c.transfer.requested_at).toLocaleTimeString() : '—'}
                    </td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          c.transfer?.transfer_status === 'CONNECTED'
                            ? 'bg-teal-950 text-teal-400 border border-teal-800'
                            : c.transfer?.transfer_status === 'CONNECTING'
                            ? 'bg-indigo-950 text-indigo-400 border border-indigo-800 animate-pulse'
                            : 'bg-rose-950 text-rose-400 border border-rose-800'
                        }`}
                      >
                        {c.transfer?.transfer_status || 'PENDING'}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-slate-300 font-mono text-[11px]">
                      {c.transfer?.connected_at
                        ? `Connected at ${new Date(c.transfer.connected_at).toLocaleTimeString()}`
                        : 'Awaiting telephony status'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
