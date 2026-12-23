import React, { useState, useEffect } from 'react';
import {
  AttendanceRecord,
  AnalyticsSummary,
  IoTDeviceStatus,
  CallRecord,
  InitiatedStudentInfo
} from '../types';
import {
  getAttendance,
  getAnalyticsSummary,
  getIoTStatus,
  getLiveCalls,
  confirmAndContactParents,
  markAttendance,
  getCalls,
  sendAbsenceSMS
} from '../services/api';
import { MetricCard } from '../components/MetricCard';
import { StatusBadge } from '../components/StatusBadge';
import { VirtualOLED } from '../components/VirtualOLED';
import { CallProgressTracker } from '../components/CallProgressTracker';
import {
  Users,
  UserCheck,
  UserX,
  PhoneCall,
  PhoneMissed,
  PhoneOff,
  Sparkles,
  GraduationCap,
  Play,
  RotateCw,
  Clock,
  Eye,
  Activity,
  MessageSquare
} from 'lucide-react';

interface Props {
  onSelectCall: (callId: string) => void;
  onOpenVoiceModal: () => void;
  refreshTrigger: number;
}

export const DashboardPage: React.FC<Props> = ({
  onSelectCall,
  onOpenVoiceModal,
  refreshTrigger,
}) => {
  const [attendanceList, setAttendanceList] = useState<AttendanceRecord[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [iotStatus, setIotStatus] = useState<IoTDeviceStatus | null>(null);
  const [liveCalls, setLiveCalls] = useState<CallRecord[]>([]);
  const [recentCalls, setRecentCalls] = useState<CallRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [confirmMsg, setConfirmMsg] = useState<string | null>(null);
  const [initiatedCall, setInitiatedCall] = useState<InitiatedStudentInfo | null>(null);
  const [sendingSMS, setSendingSMS] = useState(false);

  const handleTestSMSRoll59 = async () => {
    setSendingSMS(true);
    setConfirmMsg(null);
    try {
      await markAttendance([59], 'ABSENT');
      const res = await sendAbsenceSMS({ roll_number: 59 });
      if (res.success) {
        setConfirmMsg(`Twilio SMS Dispatched Successfully to ${res.to}!\nMessage: "${res.body}"\nTwilio SID: ${res.message_sid || 'N/A'}`);
      } else {
        setConfirmMsg(`Twilio SMS Notice: ${res.message || res.error || 'Check Twilio console'}\nRecipient: ${res.to || '+919137421436'}`);
      }
      fetchData();
    } catch (e: any) {
      const errDetail = e.response?.data?.detail || e.message || 'Error';
      setConfirmMsg(`Failed to send SMS for Roll 59: ${errDetail}`);
    } finally {
      setSendingSMS(false);
    }
  };

  const fetchData = async () => {
    setLoading(true);
    try {
      const [att, ana, iot, live, calls] = await Promise.all([
        getAttendance(),
        getAnalyticsSummary(),
        getIoTStatus(),
        getLiveCalls(),
        getCalls(undefined, undefined, 10),
      ]);
      setAttendanceList(att);
      setAnalytics(ana);
      setIotStatus(iot);
      setLiveCalls(live);
      setRecentCalls(calls.slice(0, 10));
    } catch (e) {
      console.error('Error fetching dashboard data:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [refreshTrigger]);

  const handleConfirmAndContact = async (specificRolls?: number[]) => {
    setConfirming(true);
    setConfirmMsg(null);
    setInitiatedCall(null);
    try {
      const res = await confirmAndContactParents(undefined, specificRolls);
      if (res.first_student) {
        setInitiatedCall(res.first_student);
      } else if (res.initiated_students && res.initiated_students.length > 0) {
        setInitiatedCall(res.initiated_students[0]);
      } else {
        setConfirmMsg(res.message);
      }
      fetchData();
    } catch (e) {
      setConfirmMsg('Failed to confirm and initiate calls.');
    } finally {
      setConfirming(false);
    }
  };

  const handleTestCallRoll59 = async () => {
    setConfirming(true);
    setConfirmMsg(null);
    setInitiatedCall(null);
    try {
      await markAttendance([59], 'ABSENT');
      const res = await confirmAndContactParents(undefined, [59]);
      if (res.first_student) {
        setInitiatedCall(res.first_student);
      } else if (res.initiated_students && res.initiated_students.length > 0) {
        setInitiatedCall(res.initiated_students[0]);
      }
      setConfirmMsg('Initiated fresh live Twilio test call for Roll 59 (Sarthak Shrikant Waghmare).');
      fetchData();
    } catch (e) {
      setConfirmMsg('Failed to initiate test call for Roll 59.');
    } finally {
      setConfirming(false);
    }
  };

  const absentStudents = attendanceList.filter((a) => a.status === 'ABSENT');

  // Find active tracked call matching initiated info or top live call
  const activeTrackedCall =
    liveCalls.find((c) => c.call_id === initiatedCall?.call_id || c.call_sid === initiatedCall?.call_sid) ||
    (liveCalls.length > 0 ? liveCalls[0] : null) ||
    recentCalls.find((c) => c.call_id === initiatedCall?.call_id);

  return (
    <div className="space-y-6">
      {/* Top Header with Quick Confirm Button */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-5 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-extrabold text-white tracking-wide">Classroom Attendance & Voice Dispatch</h2>
            <span className="px-2 py-0.5 text-xs font-mono rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 font-bold">
              TODAY
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Teacher verifies absent list, then triggers automated multilingual calls via Twilio / Mock Telephony.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={fetchData}
            title="Refresh Data"
            className="p-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 transition"
          >
            <RotateCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>

          {/* Dedicated Quick Live Test Call for Roll 59 */}
          <button
            onClick={handleTestCallRoll59}
            disabled={confirming}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-bold text-xs tracking-wide shadow-lg shadow-blue-600/30 transition hover:scale-105 active:scale-95"
            title="Initiate live Twilio outbound call to parent of Roll 59 (+919137421436)"
          >
            <PhoneCall className="w-3.5 h-3.5 fill-white" />
            <span>Test Call Roll 59</span>
          </button>

          {/* Dedicated Quick Live Test SMS for Roll 59 */}
          <button
            onClick={handleTestSMSRoll59}
            disabled={sendingSMS}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 disabled:opacity-50 text-white font-bold text-xs tracking-wide shadow-lg shadow-indigo-600/30 transition hover:scale-105 active:scale-95"
            title="Send Twilio absence notification SMS to Pratik Kadam's parent (+919137421436)"
          >
            <MessageSquare className="w-3.5 h-3.5 fill-white" />
            <span>{sendingSMS ? 'Sending SMS...' : 'SMS Roll 59'}</span>
          </button>

          {/* Core Button: [ CONFIRM & CONTACT PARENTS ] */}
          <button
            onClick={() => handleConfirmAndContact()}
            disabled={confirming || absentStudents.length === 0}
            className="flex items-center gap-2.5 px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 via-emerald-500 to-teal-500 hover:from-emerald-500 hover:to-teal-400 disabled:opacity-50 text-white font-bold text-sm tracking-wide shadow-lg shadow-emerald-600/30 transition hover:scale-105 active:scale-95"
          >
            <Play className="w-4 h-4 fill-white" />
            <span>CONFIRM & CONTACT PARENTS</span>
            {absentStudents.length > 0 && (
              <span className="px-2 py-0.5 rounded-full bg-white/20 text-xs font-mono">
                {absentStudents.length}
              </span>
            )}
          </button>
        </div>
      </div>

      {/* Real-time Twilio Call Status & Progression Tracker */}
      {(initiatedCall || liveCalls.length > 0) && (
        <CallProgressTracker
          initiatedInfo={initiatedCall}
          activeCall={activeTrackedCall}
          onDismiss={() => setInitiatedCall(null)}
          onViewDetails={onSelectCall}
        />
      )}

      {confirmMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-800 text-emerald-300 text-xs font-semibold flex items-center justify-between animate-in fade-in">
          <span className="whitespace-pre-line">{confirmMsg}</span>
          <button onClick={() => setConfirmMsg(null)} className="text-emerald-400 hover:underline">
            Dismiss
          </button>
        </div>
      )}

      {/* Top 8 Metric Cards (Strict Priority 17 Specification) */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
        <MetricCard
          label="Total"
          value={analytics?.total_students ?? 70}
          icon={<Users className="w-4 h-4" />}
          color="slate"
        />
        <MetricCard
          label="Present"
          value={analytics?.present_count ?? 70}
          icon={<UserCheck className="w-4 h-4" />}
          color="emerald"
        />
        <MetricCard
          label="Absent"
          value={analytics?.absent_count ?? 0}
          icon={<UserX className="w-4 h-4" />}
          color="red"
        />
        <MetricCard
          label="Calls Done"
          value={analytics?.calls_completed ?? 0}
          icon={<PhoneCall className="w-4 h-4" />}
          color="blue"
        />
        <MetricCard
          label="No Response"
          value={analytics?.no_response_count ?? 0}
          icon={<PhoneMissed className="w-4 h-4" />}
          color="amber"
        />
        <MetricCard
          label="Not Talked"
          value={analytics?.responded_not_talked_count ?? 0}
          icon={<PhoneOff className="w-4 h-4" />}
          color="purple"
        />
        <MetricCard
          label="Reasons"
          value={analytics?.reasons_received_count ?? 0}
          icon={<Sparkles className="w-4 h-4" />}
          color="emerald"
        />
        <MetricCard
          label="Teacher Req"
          value={analytics?.teacher_requests_count ?? 0}
          icon={<GraduationCap className="w-4 h-4" />}
          color="purple"
        />
      </div>

      {/* Grid: Virtual OLED Edge Device + Live Calls Banner */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8">
          <VirtualOLED
            deviceStatus={iotStatus}
            onRefresh={fetchData}
            onOpenVoice={onOpenVoiceModal}
          />
        </div>

        {/* Live Call Activity Feed */}
        <div className="lg:col-span-4 p-5 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between border-b border-slate-800 pb-3 mb-3">
              <div className="flex items-center gap-2">
                <Activity className="w-4 h-4 text-blue-400 animate-pulse" />
                <h3 className="text-sm font-bold text-white">Live Call Progression</h3>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-300">
                {liveCalls.length} Active
              </span>
            </div>

            {liveCalls.length === 0 ? (
              <div className="py-8 text-center text-slate-500 text-xs">
                <Clock className="w-6 h-6 mx-auto mb-1.5 opacity-40" />
                No calls actively in progress right now.
              </div>
            ) : (
              <div className="space-y-2.5">
                {liveCalls.map((c) => (
                  <div
                    key={c.call_id}
                    onClick={() => onSelectCall(c.call_id)}
                    className="p-3 rounded-xl bg-slate-900 border border-blue-900/40 hover:border-blue-500/50 cursor-pointer transition"
                  >
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-bold text-xs text-white">
                        Roll {c.roll_number}: {c.student_name}
                      </span>
                      <StatusBadge status={c.call_status} size="sm" />
                    </div>
                    <div className="flex justify-between text-[11px] text-slate-400">
                      <span>Lang: {c.language}</span>
                      <span>Duration: {c.duration}s</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="pt-3 border-t border-slate-800/80 text-[11px] text-slate-400 flex items-center justify-between">
            <span>Class Teacher:</span>
            <strong className="text-white">Madhuri Desai Mam</strong>
          </div>
        </div>
      </div>

      {/* Absent Student Table (Strict Priority 18 Specification) */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-white">Absent Student Daily Communication Table</h3>
            <p className="text-xs text-slate-400">
              Real-time synchronization across voice input, parent telephony, reason extraction, and teacher transfers.
            </p>
          </div>
          <span className="text-xs text-slate-400 font-mono">
            Total Absent: <strong className="text-red-400">{absentStudents.length}</strong>
          </span>
        </div>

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
              {absentStudents.length === 0 ? (
                <tr>
                  <td colSpan={11} className="py-8 text-center text-slate-500 text-xs">
                    No absent students recorded today. Full attendance!
                  </td>
                </tr>
              ) : (
                absentStudents.map((item) => {
                  // Find matching call
                  const matchingCall = recentCalls.find((c) => c.student_id === item.student_id);
                  const parentRespText = matchingCall?.parent_response || item.conversation_status || 'Not Responded';
                  const reasonText = matchingCall?.absence_reason || (item.reason_category && item.reason_category !== '—' ? item.reason_category : null);
                  const teacherReqText = matchingCall?.teacher_requested ? 'YES' : (item.teacher_escalated && item.teacher_escalated !== 'No' ? 'YES' : 'NO');
                  const transferStat = matchingCall?.teacher_transfer_status ? matchingCall.teacher_transfer_status.toUpperCase() : (item.teacher_escalated && item.teacher_escalated !== 'No' ? item.teacher_escalated.toUpperCase() : 'NONE');
                  const durationStr = matchingCall ? `${matchingCall.duration || 0}s` : '—';
                  const timeStr = matchingCall?.call_start_time || matchingCall?.started_at
                    ? new Date(matchingCall.call_start_time || matchingCall.started_at!).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                    : item.marked_at
                    ? new Date(item.marked_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                    : '—';

                  return (
                    <tr
                      key={item.attendance_id || item.student_id}
                      className="hover:bg-slate-900/40 transition"
                    >
                      <td className="py-3 px-3 font-bold text-white font-mono">#{item.roll_number}</td>
                      <td className="py-3 px-3 font-semibold text-slate-200">{item.student_name}</td>
                      <td className="py-3 px-3">
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-red-950 text-red-400 border border-red-800/80">
                          ABSENT
                        </span>
                      </td>
                      <td className="py-3 px-3">
                        {matchingCall ? (
                          <StatusBadge status={matchingCall.call_status} size="sm" />
                        ) : (
                          <span className="text-slate-400 font-mono text-[10px] px-1.5 py-0.5 rounded bg-slate-800 border border-slate-700">Not Called</span>
                        )}
                      </td>
                      <td className="py-3 px-3">
                        <StatusBadge status={parentRespText} size="sm" />
                      </td>
                      <td className="py-3 px-3">
                        {reasonText ? (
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
                        <span className={`text-[11px] font-mono ${teacherReqText === 'YES' ? 'text-purple-400' : 'text-slate-500'}`}>
                          {teacherReqText}
                        </span>
                      </td>
                      <td className="py-3 px-3">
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
                      </td>
                      <td className="py-3 px-3 text-center text-slate-400 font-mono text-[11px]">
                        {durationStr}
                      </td>
                      <td className="py-3 px-3 text-center text-slate-400 font-mono text-[11px]">
                        {timeStr}
                      </td>
                      <td className="py-3 px-3 text-center">
                        <div className="flex items-center justify-center gap-1.5">
                          <button
                            onClick={() => handleConfirmAndContact([item.roll_number])}
                            disabled={confirming}
                            className="p-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/40 text-emerald-300 border border-emerald-500/30 hover:border-emerald-400 transition"
                            title={`Call Roll ${item.roll_number}`}
                          >
                            <PhoneCall className="w-3.5 h-3.5" />
                          </button>
                          {matchingCall && (
                            <button
                              onClick={() => onSelectCall(matchingCall.call_id)}
                              className="p-1.5 rounded-lg bg-blue-600/20 hover:bg-blue-600/40 text-blue-300 border border-blue-500/30 hover:border-blue-400 transition"
                              title="View Transcript & Intelligence Audit"
                            >
                              <Eye className="w-3.5 h-3.5" />
                            </button>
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
      </div>
    </div>
  );
};
