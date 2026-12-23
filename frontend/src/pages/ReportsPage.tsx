import React, { useState, useEffect } from 'react';
import { AttendanceRecord } from '../types';
import { getAttendance, getExcelReportUrl } from '../services/api';
import { FileSpreadsheet, Download, Calendar, Search, RotateCw } from 'lucide-react';

export const ReportsPage: React.FC = () => {
  const [dateStr, setDateStr] = useState<string>(new Date().toISOString().split('T')[0]);
  const [records, setRecords] = useState<AttendanceRecord[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchRecords = async () => {
    setLoading(true);
    try {
      const data = await getAttendance(dateStr);
      setRecords(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecords();
  }, [dateStr]);

  const downloadUrl = getExcelReportUrl(dateStr);

  return (
    <div className="space-y-6">
      {/* Header with Excel Export Button */}
      <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-white tracking-wide">Daily Attendance & Telephony Reports</h2>
            <span className="px-2 py-0.5 text-xs font-mono rounded bg-emerald-500/20 text-emerald-300 font-bold">
              OPENPYXL GENERATED
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Export comprehensive daily logs with roll numbers, verbatim parent speech, reason classifications, and durations.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-xs">
            <Calendar className="w-4 h-4 text-emerald-400" />
            <input
              type="date"
              value={dateStr}
              onChange={(e) => setDateStr(e.target.value)}
              className="bg-transparent text-white focus:outline-none font-mono"
            />
          </div>

          <a
            href={downloadUrl}
            download
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs shadow-lg shadow-emerald-600/20 transition hover:scale-105 active:scale-95"
          >
            <Download className="w-4 h-4" />
            <span>EXPORT EXCEL (.XLSX)</span>
          </a>
        </div>
      </div>

      {/* Preview Table */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileSpreadsheet className="w-4 h-4 text-emerald-400" />
            <h3 className="text-base font-bold text-white">Report Preview: Attendance_Report_{dateStr}.xlsx</h3>
          </div>
          <span className="text-xs font-mono text-slate-400">Total Entries: {records.length}</span>
        </div>

        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-900/90 text-slate-300 border-b border-slate-800 uppercase tracking-wider text-[10px]">
                <th className="py-3 px-4">Roll No</th>
                <th className="py-3 px-4">Student Name</th>
                <th className="py-3 px-4">Attendance</th>
                <th className="py-3 px-4">Parent Call Status</th>
                <th className="py-3 px-4">Conversation Status</th>
                <th className="py-3 px-4">Reason Category</th>
                <th className="py-3 px-4">Teacher Escalation</th>
                <th className="py-3 px-4">Marked At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {records.map((r) => (
                <tr key={r.attendance_id || r.student_id} className="hover:bg-slate-900/40 transition">
                  <td className="py-3 px-4 font-mono font-bold text-white">{r.roll_number}</td>
                  <td className="py-3 px-4 font-semibold text-slate-200">{r.student_name}</td>
                  <td className="py-3 px-4">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        r.status === 'ABSENT'
                          ? 'bg-red-950 text-red-400 border border-red-800'
                          : 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                      }`}
                    >
                      {r.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-300">{r.parent_call_status || '—'}</td>
                  <td className="py-3 px-4 text-slate-300">{r.conversation_status || '—'}</td>
                  <td className="py-3 px-4 font-semibold text-emerald-400">{r.reason_category || '—'}</td>
                  <td className="py-3 px-4 text-slate-300">{r.teacher_escalated || 'No'}</td>
                  <td className="py-3 px-4 font-mono text-slate-500">
                    {r.marked_at ? new Date(r.marked_at).toLocaleTimeString() : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
