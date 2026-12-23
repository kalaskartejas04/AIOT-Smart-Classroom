import React, { useState } from 'react';
import { runDemoScenario, resetDemoData } from '../services/api';
import {
  Sparkles,
  Play,
  RotateCcw,
  CheckCircle2,
  PhoneCall,
  PhoneMissed,
  PhoneOff,
  UserCheck,
  X,
  Sliders
} from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onScenarioTriggered: () => void;
}

export const DemoControlPanel: React.FC<Props> = ({
  isOpen,
  onClose,
  onScenarioTriggered,
}) => {
  const [loading, setLoading] = useState(false);
  const [selectedStudentRoll, setSelectedStudentRoll] = useState(24);
  const [selectedLanguage, setSelectedLanguage] = useState('Marathi');
  const [selectedOutcome, setSelectedOutcome] = useState('RESPONDED_REASON_GIVEN');
  const [selectedCategory, setSelectedCategory] = useState('HEALTH');
  const [teacherRequest, setTeacherRequest] = useState(true);
  const [transferResult, setTransferResult] = useState('CONNECTED');
  const [feedback, setFeedback] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleRunPreset = async (scenarioId: string) => {
    setLoading(true);
    setFeedback(null);
    try {
      const res = await runDemoScenario({ scenario_id: scenarioId });
      setFeedback(res.message);
      onScenarioTriggered();
    } catch (e: any) {
      setFeedback('Error triggering scenario. Check backend.');
    } finally {
      setLoading(false);
    }
  };

  const handleRunCustom = async () => {
    setLoading(true);
    setFeedback(null);
    try {
      const res = await runDemoScenario({
        roll_number: selectedStudentRoll,
        call_outcome: selectedOutcome,
        language: selectedLanguage,
        reason_category: selectedCategory,
        teacher_requested: teacherRequest,
        transfer_result: transferResult,
      });
      setFeedback(res.message);
      onScenarioTriggered();
    } catch (e: any) {
      setFeedback('Error triggering custom scenario.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    if (!window.confirm('Reset all of today\'s attendance and call logs for a fresh demo run?')) return;
    setLoading(true);
    try {
      await resetDemoData();
      setFeedback('Today\'s demo data reset successfully.');
      onScenarioTriggered();
    } catch (e) {
      setFeedback('Error resetting demo data.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
      <div className="w-full max-w-2xl rounded-2xl bg-[#0f172a] border border-slate-700 shadow-2xl overflow-hidden max-h-[92vh] flex flex-col animate-in fade-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/80">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-600 text-white shadow-md">
              <Sliders className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Interactive Demo & Simulation Panel</h3>
              <p className="text-xs text-slate-400">100% Mock Telephony Engine — No API Keys Needed</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-6 overflow-y-auto flex-1 text-xs">
          {/* Preset Scenarios Section */}
          <div className="space-y-3">
            <span className="text-xs font-bold text-slate-300 uppercase tracking-wider block">
              Standard Hackathon Presets (1-Click Run)
            </span>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {/* SCENARIO 1 */}
              <button
                onClick={() => handleRunPreset('scenario_1')}
                disabled={loading}
                className="p-3.5 rounded-xl bg-slate-900 hover:bg-slate-850 border border-slate-700 hover:border-emerald-500/50 text-left transition space-y-1.5 group"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-emerald-400 group-hover:text-emerald-300 flex items-center gap-1.5">
                    <UserCheck className="w-4 h-4" /> Scenario 1: Swarupa Chavare (Roll 24)
                  </span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-mono">
                    Marathi
                  </span>
                </div>
                <p className="text-slate-300 text-[11px]">
                  Health reason ("त्याला ताप आहे") → Escalates to Prof. Madhuri Desai Mam → Teacher Connected.
                </p>
                <div className="text-[10px] text-slate-500 font-mono">
                  RESPONDED_REASON_GIVEN → TEACHER_CONNECTED
                </div>
              </button>

              {/* SCENARIO 2 */}
              <button
                onClick={() => handleRunPreset('scenario_2')}
                disabled={loading}
                className="p-3.5 rounded-xl bg-slate-900 hover:bg-slate-850 border border-slate-700 hover:border-red-500/50 text-left transition space-y-1.5 group"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-red-400 group-hover:text-red-300 flex items-center gap-1.5">
                    <PhoneMissed className="w-4 h-4" /> Scenario 2: Siddhi Deshmukh (Roll 31)
                  </span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-red-500/20 text-red-300 font-mono">
                    English
                  </span>
                </div>
                <p className="text-slate-300 text-[11px]">
                  Parent never answers. System triggers 3 retries, then classifies as NO RESPONSE (Reason: "—").
                </p>
                <div className="text-[10px] text-slate-500 font-mono">
                  CALLING → RETRY 1, 2, 3 → NO_RESPONSE
                </div>
              </button>

              {/* SCENARIO 3 */}
              <button
                onClick={() => handleRunPreset('scenario_3')}
                disabled={loading}
                className="p-3.5 rounded-xl bg-slate-900 hover:bg-slate-850 border border-slate-700 hover:border-amber-500/50 text-left transition space-y-1.5 group"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-amber-400 group-hover:text-amber-300 flex items-center gap-1.5">
                    <PhoneOff className="w-4 h-4" /> Scenario 3: Prem Ghole (Roll 42)
                  </span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 font-mono">
                    English
                  </span>
                </div>
                <p className="text-slate-300 text-[11px]">
                  Parent answers: "Hello?" then disconnects immediately without giving a reason.
                </p>
                <div className="text-[10px] text-slate-500 font-mono">
                  RESPONDED_NOT_TALKED (Reason: Not Provided)
                </div>
              </button>

              {/* SCENARIO 4 */}
              <button
                onClick={() => handleRunPreset('scenario_4')}
                disabled={loading}
                className="p-3.5 rounded-xl bg-slate-900 hover:bg-slate-850 border border-slate-700 hover:border-blue-500/50 text-left transition space-y-1.5 group"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm text-blue-400 group-hover:text-blue-300 flex items-center gap-1.5">
                    <PhoneCall className="w-4 h-4" /> Scenario 4: Akshita Gundedwad (Roll 45)
                  </span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-blue-500/20 text-blue-300 font-mono">
                    Hindi
                  </span>
                </div>
                <p className="text-slate-300 text-[11px]">
                  Parent answers in Hindi ("परिवार के कार्यक्रम में जाना था"). Family reason, declines transfer.
                </p>
                <div className="text-[10px] text-slate-500 font-mono">
                  RESPONDED_REASON_GIVEN (Family, No Transfer)
                </div>
              </button>
            </div>
          </div>

          {/* Custom Simulation Builder */}
          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-3">
            <span className="text-xs font-bold text-slate-300 uppercase tracking-wider block">
              Custom Scenario Builder
            </span>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              <div>
                <label className="text-[10px] text-slate-400 block mb-1">Student Roll No</label>
                <input
                  type="number"
                  value={selectedStudentRoll}
                  onChange={(e) => setSelectedStudentRoll(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-white font-mono"
                />
              </div>

              <div>
                <label className="text-[10px] text-slate-400 block mb-1">Language</label>
                <select
                  value={selectedLanguage}
                  onChange={(e) => setSelectedLanguage(e.target.value)}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-white"
                >
                  <option value="English">English</option>
                  <option value="Hindi">Hindi</option>
                  <option value="Marathi">Marathi</option>
                </select>
              </div>

              <div>
                <label className="text-[10px] text-slate-400 block mb-1">Call Outcome</label>
                <select
                  value={selectedOutcome}
                  onChange={(e) => setSelectedOutcome(e.target.value)}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-white"
                >
                  <option value="RESPONDED_REASON_GIVEN">Responded — Reason Given</option>
                  <option value="RESPONDED_NOT_TALKED">Responded — Not Talked</option>
                  <option value="NO_RESPONSE">No Response (3 Retries)</option>
                </select>
              </div>

              <div>
                <label className="text-[10px] text-slate-400 block mb-1">Reason Category</label>
                <select
                  value={selectedCategory}
                  onChange={(e) => setSelectedCategory(e.target.value)}
                  disabled={selectedOutcome !== 'RESPONDED_REASON_GIVEN'}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-white disabled:opacity-40"
                >
                  <option value="HEALTH">Health</option>
                  <option value="FAMILY">Family</option>
                  <option value="PERSONAL">Personal</option>
                  <option value="TRANSPORTATION">Transportation</option>
                  <option value="ACADEMIC_COLLEGE">Academic / College</option>
                  <option value="EMERGENCY">Emergency</option>
                  <option value="OTHER">Other</option>
                </select>
              </div>

              <div>
                <label className="text-[10px] text-slate-400 block mb-1">
                  Teacher Escalation <span className="text-[9px] text-amber-400/90 font-medium ml-1">(Disabled for Demo)</span>
                </label>
                <select
                  value="no"
                  disabled={true}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-slate-400 disabled:opacity-60 cursor-not-allowed"
                >
                  <option value="no">Disabled for Demo</option>
                </select>
              </div>

              <div>
                <label className="text-[10px] text-slate-400 block mb-1">Transfer Outcome</label>
                <select
                  value={transferResult}
                  onChange={(e) => setTransferResult(e.target.value)}
                  disabled={!teacherRequest || selectedOutcome !== 'RESPONDED_REASON_GIVEN'}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-white disabled:opacity-40"
                >
                  <option value="CONNECTED">Teacher Connected</option>
                  <option value="UNAVAILABLE">Teacher Unavailable</option>
                </select>
              </div>
            </div>

            <button
              onClick={handleRunCustom}
              disabled={loading}
              className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold transition flex items-center justify-center gap-2 shadow-lg shadow-blue-600/20"
            >
              <Play className="w-4 h-4" /> Run Custom Simulation
            </button>
          </div>

          {/* Feedback Message */}
          {feedback && (
            <div className="p-3 rounded-xl bg-emerald-950/50 border border-emerald-800 text-emerald-300 font-medium flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{feedback}</span>
            </div>
          )}

          {/* Reset Today's Demo State */}
          <div className="pt-2 border-t border-slate-800 flex justify-between items-center">
            <span className="text-slate-400 text-[11px]">
              Want to restart the presentation? Clean today's attendance and calls:
            </span>
            <button
              onClick={handleReset}
              disabled={loading}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white border border-slate-700 transition flex items-center gap-1.5 text-xs font-semibold"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Reset Demo State
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
