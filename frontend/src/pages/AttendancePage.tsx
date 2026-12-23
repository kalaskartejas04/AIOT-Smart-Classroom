import React, { useState, useEffect } from 'react';
import { Student, AttendanceRecord, CallRecord, InitiatedStudentInfo } from '../types';
import {
  getStudents,
  getAttendance,
  markAttendance,
  confirmAndContactParents,
  getCalls,
  sendAbsenceSMS
} from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { CallProgressTracker } from '../components/CallProgressTracker';
import {
  ClipboardCheck,
  Mic,
  Users,
  Play,
  CheckCircle2,
  XCircle,
  RotateCw,
  Search,
  LayoutGrid,
  Table as TableIcon,
  Eye,
  Phone,
  MessageSquare
} from 'lucide-react';

interface Props {
  onOpenVoiceModal: () => void;
  refreshTrigger: number;
  onSelectCall?: (callId: string) => void;
}

export const AttendancePage: React.FC<Props> = ({
  onOpenVoiceModal,
  refreshTrigger,
  onSelectCall,
}) => {
  const [students, setStudents] = useState<Student[]>([]);
  const [attendance, setAttendance] = useState<AttendanceRecord[]>([]);
  const [calls, setCalls] = useState<CallRecord[]>([]);
  const [viewMode, setViewMode] = useState<'table' | 'cards'>('table');
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedRoll, setSelectedRoll] = useState<number>(1);
  const [selectedStatus, setSelectedStatus] = useState<'ABSENT' | 'PRESENT'>('ABSENT');
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [initiatedCall, setInitiatedCall] = useState<InitiatedStudentInfo | null>(null);
  const [sendingSMS, setSendingSMS] = useState(false);

  const handleSendAbsenceSMS = async (rollNo: number = 59) => {
    setSendingSMS(true);
    try {
      const res = await sendAbsenceSMS({ roll_number: rollNo });
      if (res.success) {
        setActionMsg(`Twilio SMS Dispatched Successfully!\nRecipient: ${res.to}\nMessage: "${res.body}"\nTwilio SID: ${res.message_sid || 'N/A'}`);
      } else {
        setActionMsg(`Twilio SMS Notice: ${res.message || res.error || 'Check Twilio console'}\nRecipient: ${res.to || '+919137421436'}`);
      }
    } catch (err: any) {
      const errDetail = err.response?.data?.detail || err.message || 'Error';
      setActionMsg(`Failed to send SMS: ${errDetail}`);
    } finally {
      setSendingSMS(false);
    }
  };

  const loadData = async () => {
    setLoading(true);
    try {
      const [sList, aList, cList] = await Promise.all([getStudents(), getAttendance(), getCalls()]);
      setStudents(sList);
      setAttendance(aList);
      setCalls(cList);
      if (sList.length > 0 && selectedRoll === 1 && !sList.some(s => s.roll_number === selectedRoll)) {
        setSelectedRoll(sList[0].roll_number);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [refreshTrigger]);

  const handleMarkMethodA = async () => {
    // Optimistic UI update
    setAttendance((prev) =>
      prev.map((a) =>
        a.roll_number === selectedRoll ? { ...a, status: selectedStatus } : a
      )
    );

    try {
      const res = await markAttendance([selectedRoll], selectedStatus);
      setActionMsg(`Method A: Successfully marked Roll ${selectedRoll} as ${selectedStatus}.`);
      loadData();
    } catch (e) {
      setActionMsg('Failed to mark attendance.');
    }
  };

  const handleToggleStudent = async (roll: number, currentStatus: string) => {
    const newStatus: 'ABSENT' | 'PRESENT' = currentStatus === 'ABSENT' ? 'PRESENT' : 'ABSENT';
    
    // Optimistic UI update for instantaneous feedback
    setAttendance((prev) =>
      prev.map((a) =>
        a.roll_number === roll ? { ...a, status: newStatus } : a
      )
    );

    try {
      await markAttendance([roll], newStatus);
      setActionMsg(`Roll ${roll} marked as ${newStatus}.`);
      loadData();
    } catch (e) {
      console.error(e);
      setActionMsg(`Failed to toggle Roll ${roll}.`);
      loadData();
    }
  };

  const handleMarkAllPresent = async () => {
    if (!window.confirm('Reset all 70 students to PRESENT for today?')) return;
    try {
      const allRolls = students.map(s => s.roll_number);
      await markAttendance(allRolls, 'PRESENT');
      setActionMsg('All students marked as PRESENT.');
      loadData();
    } catch (e) {
      setActionMsg('Failed to reset attendance.');
    }
  };

  const handleResetAttendance = async () => {
    try {
      await fetch('/api/demo/reset', { method: 'POST' });
      setActionMsg('Attendance reset to all present.');
      loadData();
    } catch (e) {
      setActionMsg('Failed to reset attendance.');
    }
  };

  const handleConfirmAndContact = async () => {
    try {
      const res = await confirmAndContactParents();
      if (res.first_student) {
        setInitiatedCall(res.first_student);
      } else if (res.initiated_students && res.initiated_students.length > 0) {
        setInitiatedCall(res.initiated_students[0]);
      } else {
        setActionMsg(res.message);
      }
      loadData();
    } catch (e) {
      setActionMsg('Failed to confirm and contact parents.');
    }
  };

  const absentList = attendance.filter((a) => a.status === 'ABSENT');

  const activeTrackedCall =
    calls.find((c) => c.call_id === initiatedCall?.call_id || c.call_sid === initiatedCall?.call_sid) ||
    calls.find((c) => ['queued', 'initiated', 'ringing', 'in-progress'].includes(c.call_status.toLowerCase()));

  const filteredStudents = students.filter((s) => {
    const term = searchTerm.toLowerCase();
    return (
      s.student_name.toLowerCase().includes(term) ||
      s.roll_number.toString().includes(term) ||
      s.preferred_language.toLowerCase().includes(term)
    );
  });

  return (
    <div className="space-y-6">
      {/* Real-time Twilio Call Status & Progression Tracker */}
      {(initiatedCall || activeTrackedCall) && (
        <CallProgressTracker
          initiatedInfo={initiatedCall}
          activeCall={activeTrackedCall}
          onDismiss={() => setInitiatedCall(null)}
          onViewDetails={onSelectCall}
        />
      )}

      {/* Header with Three Attendance Marking Methods */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-white tracking-wide">Classroom Attendance Marking Center</h2>
            <p className="text-xs text-slate-400 mt-1">
              Supports three distinct input modalities (Dashboard, Single Voice, Multi-Student Voice in EN, HI, MR).
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={() => handleSendAbsenceSMS(59)}
              disabled={sendingSMS}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 disabled:opacity-50 text-white font-bold text-xs shadow-lg shadow-indigo-600/20 transition hover:scale-105 active:scale-95"
              title="Send Twilio SMS absence alert to parent of Roll 59 (+919137421436)"
            >
              <MessageSquare className="w-4 h-4" />
              <span>{sendingSMS ? 'SENDING SMS...' : 'SEND ABSENCE SMS (ROLL 59)'}</span>
            </button>
            <button
              onClick={handleConfirmAndContact}
              disabled={absentList.length === 0}
              className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 disabled:opacity-50 text-white font-bold text-xs shadow-lg shadow-emerald-600/20 transition hover:scale-105 active:scale-95"
            >
              <Play className="w-4 h-4 fill-white" />
              <span>CONFIRM & CONTACT PARENTS ({absentList.length})</span>
            </button>
          </div>
        </div>

        {actionMsg && (
          <div className="p-3 rounded-xl bg-emerald-950/50 border border-emerald-800 text-emerald-300 text-xs font-semibold flex justify-between">
            <span className="whitespace-pre-line">{actionMsg}</span>
            <button onClick={() => setActionMsg(null)} className="hover:underline">Dismiss</button>
          </div>
        )}

        {/* Input Methods Tabs / Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
          {/* Method A: Dashboard Selector */}
          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-bold text-xs text-white">Method A — Dashboard</span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-blue-500/20 text-blue-300">MANUAL</span>
            </div>
            <p className="text-[11px] text-slate-400">Select roll number and mark directly on screen.</p>
            <div className="flex gap-2">
              <select
                value={selectedRoll}
                onChange={(e) => setSelectedRoll(Number(e.target.value))}
                className="flex-1 px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
              >
                {students.map((s) => (
                  <option key={s.student_id} value={s.roll_number}>
                    Roll {s.roll_number} — {s.student_name}
                  </option>
                ))}
              </select>
              <select
                value={selectedStatus}
                onChange={(e) => setSelectedStatus(e.target.value as any)}
                className="px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
              >
                <option value="ABSENT">ABSENT</option>
                <option value="PRESENT">PRESENT</option>
              </select>
            </div>
            <button
              onClick={handleMarkMethodA}
              className="w-full py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs transition"
            >
              Mark Student
            </button>
          </div>

          {/* Method B: Voice Single */}
          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-bold text-xs text-white">Method B — Single Voice</span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300">VOICE AI</span>
            </div>
            <p className="text-[11px] text-slate-400">Teacher speaks: "Roll number 24 is absent."</p>
            <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-[11px] text-slate-300 italic font-mono">
              "Roll number 24 is absent."
            </div>
            <button
              onClick={onOpenVoiceModal}
              className="w-full py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs transition flex items-center justify-center gap-1.5"
            >
              <Mic className="w-3.5 h-3.5" /> Launch Voice Input
            </button>
          </div>

          {/* Method C: Multiple Students Voice */}
          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-bold text-xs text-white">Method C — Multi-Student</span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-purple-500/20 text-purple-300">BATCH VOICE</span>
            </div>
            <p className="text-[11px] text-slate-400">Teacher speaks: "Roll numbers 12, 18 and 24 are absent."</p>
            <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-[11px] text-slate-300 italic font-mono">
              "Roll numbers 12, 18 and 24 are absent."
            </div>
            <button
              onClick={onOpenVoiceModal}
              className="w-full py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-white font-bold text-xs transition flex items-center justify-center gap-1.5"
            >
              <Mic className="w-3.5 h-3.5" /> Speak Multiple Rolls
            </button>
          </div>
        </div>
      </div>

      {/* Roster Table with One-Click Present/Absent Toggles */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-3">
          <div>
            <div className="flex items-center gap-2.5">
              <h3 className="text-base font-bold text-white">Full Classroom Attendance Sheet</h3>
              <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-slate-800 text-slate-300 border border-slate-700">
                {absentList.length} Absent / {Math.max(0, students.length - absentList.length)} Present
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">Click any student card to immediately toggle Present ⟷ Absent.</p>
          </div>

          <div className="flex items-center gap-2">
            {/* View Mode Toggle: Table vs Cards */}
            <div className="flex items-center bg-slate-900 border border-slate-700 rounded-lg p-0.5">
              <button
                onClick={() => setViewMode('table')}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-semibold transition ${
                  viewMode === 'table'
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-white'
                }`}
                title="Table View (Full Communications)"
              >
                <TableIcon className="w-3.5 h-3.5" />
                <span>Table</span>
              </button>
              <button
                onClick={() => setViewMode('cards')}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-semibold transition ${
                  viewMode === 'cards'
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-white'
                }`}
                title="Card Grid (Fast Toggle)"
              >
                <LayoutGrid className="w-3.5 h-3.5" />
                <span>Cards</span>
              </button>
            </div>

            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search roll, name, language..."
                className="pl-8 pr-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 w-48"
              />
            </div>
            {absentList.length > 0 && (
              <button
                onClick={handleMarkAllPresent}
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300 hover:text-white border border-slate-700 transition"
                title="Reset all students to Present"
              >
                Mark All Present
              </button>
            )}
            <button
              onClick={loadData}
              className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
              title="Refresh attendance"
            >
              <RotateCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* View Mode: Table */}
        {viewMode === 'table' ? (
          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-900/90 text-slate-300 border-b border-slate-800 uppercase tracking-wider text-[10px]">
                  <th className="py-3 px-3">Roll</th>
                  <th className="py-3 px-3">Student</th>
                  <th className="py-3 px-3">Attendance</th>
                  <th className="py-3 px-3">Call Status</th>
                  <th className="py-3 px-3">Parent Response</th>
                  <th className="py-3 px-3">Reason</th>
                  <th className="py-3 px-3 text-center">Teacher Req</th>
                  <th className="py-3 px-3">Teacher Transfer</th>
                  <th className="py-3 px-3 text-center">Duration</th>
                  <th className="py-3 px-3 text-center">Time</th>
                  <th className="py-3 px-3 text-center">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filteredStudents.length === 0 ? (
                  <tr>
                    <td colSpan={11} className="py-8 text-center text-slate-500 text-xs">
                      No students found matching search.
                    </td>
                  </tr>
                ) : (
                  filteredStudents.map((s) => {
                    const att = attendance.find((a) => a.roll_number === s.roll_number || a.student_id === s.student_id);
                    const matchingCall = calls.find((c) => c.student_id === s.student_id);
                    const isAbsent = att?.status === 'ABSENT';

                    const parentRespText = matchingCall?.parent_response || att?.conversation_status || (isAbsent ? 'Not Responded' : '—');
                    const reasonText = matchingCall?.absence_reason || (att?.reason_category && att.reason_category !== '—' ? att.reason_category : null);
                    const teacherReqText = isAbsent ? (matchingCall?.teacher_requested ? 'YES' : 'NO') : '—';
                    const transferStat = isAbsent ? (matchingCall?.teacher_transfer_status ? matchingCall.teacher_transfer_status.toUpperCase() : (att?.teacher_escalated && att.teacher_escalated !== 'No' ? att.teacher_escalated.toUpperCase() : 'NONE')) : '—';
                    const durationStr = matchingCall ? `${matchingCall.duration || 0}s` : '—';
                    const timeStr = matchingCall?.call_start_time || matchingCall?.started_at
                      ? new Date(matchingCall.call_start_time || matchingCall.started_at!).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                      : att?.marked_at
                      ? new Date(att.marked_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                      : '—';

                    return (
                      <tr
                        key={s.student_id}
                        className="hover:bg-slate-900/40 transition group"
                      >
                        <td className="py-3 px-3 font-bold text-white font-mono">#{s.roll_number}</td>
                        <td className="py-3 px-3">
                          <div className="font-semibold text-slate-200">{s.student_name}</div>
                          <div className="text-[10px] text-slate-400">
                            {s.preferred_language} • {s.parent_name}
                          </div>
                        </td>
                        <td className="py-3 px-3">
                          <button
                            onClick={() => handleToggleStudent(s.roll_number, att?.status || 'PRESENT')}
                            className="focus:outline-none transition hover:scale-105 active:scale-95"
                            title="Click to toggle Present/Absent"
                          >
                            {isAbsent ? (
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-red-950 text-red-400 border border-red-800 shadow-sm hover:bg-red-900/60">
                                ABSENT
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-950 text-emerald-400 border border-emerald-800 shadow-sm hover:bg-emerald-900/60">
                                PRESENT
                              </span>
                            )}
                          </button>
                        </td>
                        <td className="py-3 px-3">
                          {isAbsent ? (
                            matchingCall ? (
                              <StatusBadge status={matchingCall.call_status} size="sm" />
                            ) : (
                              <span className="text-slate-400 font-mono text-[10px] px-1.5 py-0.5 rounded bg-slate-800 border border-slate-700">
                                Not Called
                              </span>
                            )
                          ) : (
                            <span className="text-slate-500 font-mono text-[11px]">—</span>
                          )}
                        </td>
                        <td className="py-3 px-3">
                          {isAbsent ? (
                            <StatusBadge status={parentRespText} size="sm" />
                          ) : (
                            <span className="text-slate-500 text-[11px]">—</span>
                          )}
                        </td>
                        <td className="py-3 px-3">
                          {isAbsent && reasonText ? (
                            <span
                              className={`font-semibold px-2 py-0.5 rounded text-[11px] ${
                                reasonText.toLowerCase().includes('health') || reasonText.toLowerCase().includes('fever')
                                  ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                                  : reasonText.toLowerCase().includes('family')
                                  ? 'bg-blue-950 text-blue-300 border border-blue-800'
                                  : reasonText.toLowerCase().includes('travel')
                                  ? 'bg-amber-950 text-amber-300 border border-amber-800'
                                  : 'bg-slate-800 text-slate-300 border border-slate-700'
                              }`}
                            >
                              {reasonText}
                            </span>
                          ) : (
                            <span className="text-slate-500 text-[11px]">—</span>
                          )}
                        </td>
                        <td className="py-3 px-3 text-center font-bold">
                          {isAbsent ? (
                            <span className={`text-[11px] font-mono ${teacherReqText === 'YES' ? 'text-purple-400' : 'text-slate-500'}`}>
                              {teacherReqText}
                            </span>
                          ) : (
                            <span className="text-slate-500 text-[11px]">—</span>
                          )}
                        </td>
                        <td className="py-3 px-3">
                          {isAbsent ? (
                            <span
                              className={`font-semibold text-[11px] font-mono ${
                                transferStat === 'COMPLETED' || transferStat === 'CONNECTED'
                                  ? 'text-teal-400 font-bold'
                                  : transferStat === 'INITIATED' || transferStat === 'CONNECTING'
                                  ? 'text-indigo-400 animate-pulse'
                                  : transferStat === 'UNAVAILABLE' || transferStat === 'FAILED'
                                  ? 'text-rose-400'
                                  : 'text-slate-500'
                              }`}
                            >
                              {transferStat}
                            </span>
                          ) : (
                            <span className="text-slate-500 text-[11px]">—</span>
                          )}
                        </td>
                        <td className="py-3 px-3 text-center text-slate-400 font-mono text-[11px]">
                          {durationStr}
                        </td>
                        <td className="py-3 px-3 text-center text-slate-400 font-mono text-[11px]">
                          {timeStr}
                        </td>
                        <td className="py-3 px-3 text-center">
                          <div className="flex items-center justify-center gap-1">
                            {isAbsent && (
                              <button
                                onClick={() => handleSendAbsenceSMS(s.roll_number)}
                                className="p-1.5 rounded-lg bg-indigo-600/20 hover:bg-indigo-600/40 text-indigo-300 border border-indigo-500/30 hover:border-indigo-400 transition"
                                title={`Send SMS Absence Alert to parent of Roll ${s.roll_number}`}
                              >
                                <MessageSquare className="w-3.5 h-3.5" />
                              </button>
                            )}
                            {matchingCall && onSelectCall ? (
                              <button
                                onClick={() => onSelectCall(matchingCall.call_id)}
                                className="p-1.5 rounded-lg bg-blue-600/20 hover:bg-blue-600/40 text-blue-300 border border-blue-500/30 hover:border-blue-400 transition"
                                title="Open Call Audit & Event Timeline"
                              >
                                <Eye className="w-3.5 h-3.5" />
                              </button>
                            ) : (
                              !isAbsent && <span className="text-slate-600 text-xs">—</span>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        ) : (
          /* View Mode: Cards */
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 max-h-[500px] overflow-y-auto p-1">
            {filteredStudents.map((s) => {
              const att = attendance.find((a) => a.roll_number === s.roll_number || a.student_id === s.student_id);
              const isAbsent = att?.status === 'ABSENT';

              return (
                <div
                  key={s.student_id}
                  onClick={() => handleToggleStudent(s.roll_number, att?.status || 'PRESENT')}
                  className={`p-3 rounded-xl border cursor-pointer transition select-none flex items-center justify-between ${
                    isAbsent
                      ? 'bg-red-950/30 border-red-800 hover:border-red-600'
                      : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono font-bold text-white bg-slate-800 px-1.5 py-0.5 rounded">
                        #{s.roll_number}
                      </span>
                      <span className="text-xs font-semibold text-slate-200">{s.student_name}</span>
                    </div>
                    <div className="text-[10px] text-slate-400 mt-1">
                      Lang: {s.preferred_language} • {s.parent_name}
                    </div>
                  </div>

                  <div className="shrink-0">
                    {isAbsent ? (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-red-500 text-white shadow-sm">
                        ABSENT
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-950 text-emerald-400 border border-emerald-800">
                        PRESENT
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
