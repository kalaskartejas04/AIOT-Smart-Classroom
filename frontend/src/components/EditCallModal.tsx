import React, { useState, useEffect } from 'react';
import { CallRecord } from '../types';
import { updateCall, CallUpdatePayload } from '../services/api';
import { X, Edit3, Save, CheckCircle2, AlertCircle, Phone, User, BookOpen, Clock, Globe } from 'lucide-react';

interface Props {
  call: CallRecord | null;
  isOpen: boolean;
  onClose: () => void;
  onUpdated?: (updatedCall: CallRecord) => void;
}

export const EditCallModal: React.FC<Props> = ({ call, isOpen, onClose, onUpdated }) => {
  if (!isOpen || !call) return null;

  const [category, setCategory] = useState<string>(
    call.reason?.category || (call.absence_reason && call.absence_reason !== '—' && call.absence_reason !== 'Not Provided' ? call.absence_reason.toUpperCase() : 'HEALTH')
  );
  const [reasonStatus, setReasonStatus] = useState<string>(call.reason?.reason_status || 'GIVEN');
  const [notes, setNotes] = useState<string>(call.reason?.AI_summary || '');
  const [callStatus, setCallStatus] = useState<string>(call.call_status || 'in-progress');
  const [language, setLanguage] = useState<string>(call.language || 'Marathi');

  const [saving, setSaving] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [savedSuccess, setSavedSuccess] = useState<boolean>(false);

  useEffect(() => {
    if (call) {
      setCategory(
        call.reason?.category || (call.absence_reason && call.absence_reason !== '—' && call.absence_reason !== 'Not Provided' ? call.absence_reason.toUpperCase() : 'HEALTH')
      );
      setReasonStatus(call.reason?.reason_status || (call.absence_reason && call.absence_reason !== '—' && call.absence_reason !== 'Not Provided' ? 'GIVEN' : 'GIVEN'));
      setNotes(call.reason?.AI_summary || (call.reason?.original_parent_response ? `Parent stated: ${call.reason.original_parent_response}` : ''));
      setCallStatus(call.call_status || 'in-progress');
      setLanguage(call.language || 'Marathi');
      setError(null);
      setSavedSuccess(false);
    }
  }, [call]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);

    const payload: CallUpdatePayload = {
      category: category,
      absence_reason: category.charAt(0) + category.slice(1).toLowerCase(),
      reason_status: reasonStatus,
      notes: notes.trim() || undefined,
      call_status: callStatus,
      language: language
    };

    try {
      const updated = await updateCall(call.call_id, payload);
      setSavedSuccess(true);
      if (onUpdated) {
        onUpdated(updated);
      }
      setTimeout(() => {
        setSavedSuccess(false);
        onClose();
      }, 900);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Failed to update call record.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="relative w-full max-w-lg rounded-2xl bg-[#0b1329] border border-blue-800/80 shadow-2xl p-6 text-white space-y-5">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-800 pb-3.5">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-blue-600/20 border border-blue-500/40 text-blue-400">
              <Edit3 className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                Teacher Edit: Current Call
              </h3>
              <p className="text-xs text-slate-400">
                Update absence classification, teacher notes, or call status
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Student & Call Snapshot Banner */}
        <div className="p-3.5 rounded-xl bg-slate-900/90 border border-slate-800 grid grid-cols-2 sm:grid-cols-3 gap-2.5 text-xs">
          <div>
            <span className="text-[10px] text-slate-400 block uppercase">Student</span>
            <span className="font-bold text-slate-100">{call.student_name}</span>
          </div>
          <div>
            <span className="text-[10px] text-slate-400 block uppercase">Roll Number</span>
            <span className="font-mono font-bold text-blue-400">Roll {call.roll_number}</span>
          </div>
          <div>
            <span className="text-[10px] text-slate-400 block uppercase">Parent Phone</span>
            <span className="font-mono text-emerald-400">{call.parent_phone}</span>
          </div>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-950/60 border border-rose-800 text-rose-300 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {savedSuccess && (
          <div className="p-3 rounded-xl bg-emerald-950/60 border border-emerald-800 text-emerald-300 text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>Call record updated successfully! Syncing live views...</span>
          </div>
        )}

        {/* Edit Form */}
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            {/* Absence Category */}
            <div>
              <label className="text-xs font-semibold text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <BookOpen className="w-3.5 h-3.5 text-amber-400" />
                Absence Reason Category
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-white text-xs focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
              >
                <option value="HEALTH">Health (Illness / Fever / Doctor)</option>
                <option value="FAMILY">Family (Function / Ceremony / Trip)</option>
                <option value="PERSONAL">Personal (Urgent Work / Rest)</option>
                <option value="TRANSPORTATION">Transportation (Bus / Train / Vehicle)</option>
                <option value="ACADEMIC_COLLEGE">Academic / College Work</option>
                <option value="EMERGENCY">Emergency (Medical / Family Urgent)</option>
                <option value="OTHER">Other Reason</option>
                <option value="NOT_PROVIDED">Not Provided / Silence</option>
              </select>
            </div>

            {/* Reason Status */}
            <div>
              <label className="text-xs font-semibold text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                Reason Status
              </label>
              <select
                value={reasonStatus}
                onChange={(e) => setReasonStatus(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-white text-xs focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
              >
                <option value="GIVEN">GIVEN (Reason Provided)</option>
                <option value="NOT_PROVIDED">NOT_PROVIDED (Unexplained / No Answer)</option>
              </select>
            </div>

            {/* Call Status Override */}
            <div>
              <label className="text-xs font-semibold text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-blue-400" />
                Call Lifecycle Status
              </label>
              <select
                value={callStatus}
                onChange={(e) => setCallStatus(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-white text-xs focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
              >
                <option value="in-progress">In-Progress (Active Call)</option>
                <option value="completed">Completed (Call Finished)</option>
                <option value="no-answer">No Answer (Unanswered)</option>
                <option value="busy">Busy (Line Busy)</option>
                <option value="canceled">Canceled / Force Ended</option>
              </select>
            </div>

            {/* Language */}
            <div>
              <label className="text-xs font-semibold text-slate-300 block mb-1.5 flex items-center gap-1.5">
                <Globe className="w-3.5 h-3.5 text-purple-400" />
                Preferred Language
              </label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-700 text-white text-xs focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
              >
                <option value="Marathi">Marathi (मराठी)</option>
                <option value="Hindi">Hindi (हिंदी)</option>
                <option value="English">English</option>
              </select>
            </div>
          </div>

          {/* Teacher Remarks / Notes */}
          <div>
            <label className="text-xs font-semibold text-slate-300 block mb-1.5">
              Teacher's Notes & Explanation Summary
            </label>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g., Parent spoke with class teacher: student has high fever; doctor certificate requested for Monday."
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-white text-xs placeholder:text-slate-500 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
            />
          </div>

          {/* Action Buttons */}
          <div className="flex items-center justify-end gap-3 pt-2 border-t border-slate-800">
            <button
              type="button"
              onClick={onClose}
              disabled={saving}
              className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="flex items-center gap-2 px-5 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold shadow-lg shadow-blue-900/30 transition disabled:opacity-50"
            >
              <Save className="w-4 h-4" />
              <span>{saving ? 'Saving...' : 'Save & Update Call'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
