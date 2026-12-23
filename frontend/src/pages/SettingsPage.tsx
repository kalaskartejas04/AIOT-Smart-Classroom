import React, { useState, useEffect } from 'react';
import { Shield, Phone, Key, Lock, CheckCircle2, AlertCircle, RefreshCw, Eye, EyeOff } from 'lucide-react';
import { getSystemSettings, updateSystemSettings, testTwilioConnection } from '../services/api';

export const SettingsPage: React.FC = () => {
  const [twilioMode, setTwilioMode] = useState<'mock' | 'real'>('mock');
  const [twilioAccountSid, setTwilioAccountSid] = useState('');
  const [twilioAuthToken, setTwilioAuthToken] = useState('');
  const [twilioPhoneNumber, setTwilioPhoneNumber] = useState('');
  const [showToken, setShowToken] = useState(false);

  const [maxRetries, setMaxRetries] = useState(3);
  const [recordingConsent, setRecordingConsent] = useState(true);
  const [maskPhones, setMaskPhones] = useState(true);

  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message?: string; error?: string } | null>(null);

  useEffect(() => {
    getSystemSettings().then((data) => {
      if (data.twilio_mode) setTwilioMode(data.twilio_mode as 'mock' | 'real');
      if (data.twilio_account_sid) setTwilioAccountSid(data.twilio_account_sid);
      if (data.twilio_phone_number) setTwilioPhoneNumber(data.twilio_phone_number);
      if (data.max_retries) setMaxRetries(data.max_retries);
      if (data.mask_phone_numbers !== undefined) setMaskPhones(data.mask_phone_numbers);
    }).catch(console.error);
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await updateSystemSettings({
        telephony_provider: 'twilio',
        twilio_mode: twilioMode,
        twilio_account_sid: twilioAccountSid.trim(),
        twilio_auth_token: twilioAuthToken.trim() || undefined,
        twilio_phone_number: twilioPhoneNumber.trim(),
        max_retries: maxRetries,
        mask_phone_numbers: maskPhones
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err) {
      console.error(err);
    } finally {
      setSaving(false);
    }
  };

  const handleTestConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await testTwilioConnection({
        account_sid: twilioAccountSid.trim() || undefined,
        auth_token: twilioAuthToken.trim() || undefined
      });
      setTestResult(res);
    } catch (err: any) {
      setTestResult({
        success: false,
        error: err?.response?.data?.detail || err?.message || 'Connection test failed.'
      });
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      {/* Header */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div className="flex items-center gap-2">
          <h2 className="text-xl font-bold text-white tracking-wide">System Settings & Telephony Configuration</h2>
          <span className="px-2.5 py-0.5 text-xs font-mono rounded bg-red-950/80 text-red-400 font-bold border border-red-800/40">
            TWILIO POWERED
          </span>
        </div>
        <p className="text-xs text-slate-400 mt-1">
          Configure Twilio Voice API credentials, live phone routing, parent IVR language policies, and teacher privacy protocols.
        </p>
      </div>

      {saved && (
        <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-800 text-emerald-300 text-xs font-semibold flex items-center gap-2 animate-in fade-in">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>Configuration settings updated and saved to server environment (.env) successfully.</span>
        </div>
      )}

      {/* Twilio Telephony Configuration */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <Phone className="w-4 h-4 text-red-500" />
            <span>Twilio Telephony Service Configuration</span>
          </div>
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-900 text-slate-400 border border-slate-800">
            Provider: Twilio REST API
          </span>
        </div>

        <div className="space-y-4 text-xs">
          {/* Mode Selector */}
          <div>
            <label className="text-slate-300 font-medium block mb-1.5">Telephony Engine Mode</label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label
                onClick={() => setTwilioMode('mock')}
                className={`p-3.5 rounded-xl border cursor-pointer flex items-center justify-between transition ${
                  twilioMode === 'mock'
                    ? 'bg-amber-950/30 border-amber-500/80 text-amber-300 shadow-md shadow-amber-950/30'
                    : 'bg-slate-900/90 border-slate-800 text-slate-400 hover:border-slate-700'
                }`}
              >
                <div>
                  <div className="font-bold flex items-center gap-1.5">
                    <span>MOCK SIMULATION MODE</span>
                    {twilioMode === 'mock' && <span className="text-[10px] bg-amber-500/20 text-amber-300 px-1.5 py-0.2 rounded font-mono">ACTIVE</span>}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-0.5">
                    Interactive 10-state demo with live dashboard animations without phone charges.
                  </div>
                </div>
                <input
                  type="radio"
                  name="twilio_mode"
                  checked={twilioMode === 'mock'}
                  onChange={() => setTwilioMode('mock')}
                  className="accent-amber-500"
                />
              </label>

              <label
                onClick={() => setTwilioMode('real')}
                className={`p-3.5 rounded-xl border cursor-pointer flex items-center justify-between transition ${
                  twilioMode === 'real'
                    ? 'bg-red-950/30 border-red-500/80 text-red-300 shadow-md shadow-red-950/30'
                    : 'bg-slate-900/90 border-slate-800 text-slate-400 hover:border-slate-700'
                }`}
              >
                <div>
                  <div className="font-bold flex items-center gap-1.5">
                    <span>REAL TWILIO MODE</span>
                    {twilioMode === 'real' && <span className="text-[10px] bg-red-500/20 text-red-300 px-1.5 py-0.2 rounded font-mono">ACTIVE</span>}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-0.5">
                    Places real carrier outbound voice calls to parent phones with multilingual IVR.
                  </div>
                </div>
                <input
                  type="radio"
                  name="twilio_mode"
                  checked={twilioMode === 'real'}
                  onChange={() => setTwilioMode('real')}
                  className="accent-red-500"
                />
              </label>
            </div>
          </div>

          {/* Twilio Credentials */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
            <div>
              <label className="text-slate-300 font-semibold block mb-1">
                TWILIO_ACCOUNT_SID <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                value={twilioAccountSid}
                onChange={(e) => setTwilioAccountSid(e.target.value)}
                placeholder="ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-white font-mono placeholder:text-slate-600 focus:outline-none focus:border-red-500"
              />
              <span className="text-[10px] text-slate-500 mt-1 block">
                Found on your Twilio Console dashboard.
              </span>
            </div>

            <div>
              <label className="text-slate-300 font-semibold block mb-1">
                TWILIO_AUTH_TOKEN <span className="text-red-400">*</span>
              </label>
              <div className="relative">
                <input
                  type={showToken ? "text" : "password"}
                  value={twilioAuthToken}
                  onChange={(e) => setTwilioAuthToken(e.target.value)}
                  placeholder="32-character Auth Token"
                  className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-white font-mono placeholder:text-slate-600 pr-10 focus:outline-none focus:border-red-500"
                />
                <button
                  type="button"
                  onClick={() => setShowToken(!showToken)}
                  className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-200"
                >
                  {showToken ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              <span className="text-[10px] text-slate-500 mt-1 block">
                Stored securely in backend environment.
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-slate-300 font-semibold block mb-1">
                TWILIO_PHONE_NUMBER <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                value={twilioPhoneNumber}
                onChange={(e) => setTwilioPhoneNumber(e.target.value)}
                placeholder="+12065550100 (E.164 format)"
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-white font-mono placeholder:text-slate-600 focus:outline-none focus:border-red-500"
              />
              <span className="text-[10px] text-slate-500 mt-1 block">
                Your purchased or active Twilio phone number with country code.
              </span>
            </div>

            <div>
              <label className="text-slate-300 font-medium block mb-1">
                Maximum Retries for Unanswered Calls
              </label>
              <input
                type="number"
                min={1}
                max={5}
                value={maxRetries}
                onChange={(e) => setMaxRetries(Number(e.target.value))}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-700 text-white font-mono focus:outline-none focus:border-red-500"
              />
              <span className="text-[10px] text-slate-500 mt-1 block">
                Attempts up to {maxRetries} calls before final status is NO_RESPONSE.
              </span>
            </div>
          </div>

          {/* Test Connection Banner */}
          <div className="pt-2 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3 rounded-xl bg-slate-900 border border-slate-800">
            <div>
              <div className="font-semibold text-slate-200">Twilio Connection Verification</div>
              <div className="text-[11px] text-slate-400">
                Pings the Twilio REST API to verify Account SID & Auth Token credentials.
              </div>
            </div>
            <button
              type="button"
              onClick={handleTestConnection}
              disabled={testing}
              className="px-4 py-2 rounded-lg bg-red-600/20 hover:bg-red-600/30 text-red-300 border border-red-500/40 font-bold text-xs flex items-center gap-1.5 transition disabled:opacity-50"
            >
              {testing ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Phone className="w-3.5 h-3.5" />}
              <span>{testing ? 'Testing...' : 'Test Twilio Connection'}</span>
            </button>
          </div>

          {testResult && (
            <div
              className={`p-3 rounded-xl text-xs flex items-start gap-2 ${
                testResult.success
                  ? 'bg-emerald-950/60 border border-emerald-800 text-emerald-300'
                  : 'bg-rose-950/60 border border-rose-800 text-rose-300'
              }`}
            >
              {testResult.success ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              ) : (
                <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
              )}
              <div>
                <span className="font-bold block">
                  {testResult.success ? 'Twilio Connection Successful!' : 'Connection Failed'}
                </span>
                <span className="text-[11px]">
                  {testResult.message || testResult.error}
                </span>
              </div>
            </div>
          )}

          {/* Trial Notice */}
          <div className="p-3 rounded-xl bg-blue-950/30 border border-blue-800/40 text-blue-300 text-xs flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-blue-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-bold block text-blue-200">Twilio Free Trial / Single Number Demo Note:</span>
              <p className="text-[11px] text-slate-300 mt-0.5">
                If using a Twilio Trial account, ensure your personal mobile number (e.g.{' '}
                <strong className="text-white font-mono">+91 12065550100</strong> for Roll 59: Pratik Tanaji Kadam) is added under{' '}
                <strong className="text-white">Twilio Console &rarr; Phone Numbers &rarr; Manage &rarr; Verified Caller IDs</strong>.
                Twilio verifies it with an instant SMS/Call code and allows dialing immediately!
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Class Teacher Information Protection */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-white">
          <Shield className="w-4 h-4 text-purple-400" />
          <span>Class Teacher Privacy & Telephony Bridge Protocols</span>
        </div>

        <div className="space-y-3 text-xs bg-slate-900 p-4 rounded-xl border border-slate-800">
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Class Teacher Name (GFM T1)</span>
            <strong className="text-white">Prof. Madhuri V. Desai</strong>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Personal Phone Number</span>
            <span className="text-emerald-400 font-mono flex items-center gap-1">
              <Lock className="w-3 h-3 text-emerald-400" /> Stored in backend .env only (Never exposed in frontend)
            </span>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Department / Assigned Class</span>
            <span className="text-slate-200">TE AIML — Division A (Roll 1–70)</span>
          </div>
          <div className="flex justify-between py-1">
            <span className="text-slate-400">Telephony Bridge Routing</span>
            <span className="text-slate-200 font-mono text-[11px]">Twilio &lt;Dial&gt; Bridges Parent &rarr; Teacher directly</span>
          </div>
        </div>
      </div>

      {/* Privacy and Consent */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-white">
          <Key className="w-4 h-4 text-emerald-400" />
          <span>Privacy, Masking & Compliance Policies</span>
        </div>

        <div className="space-y-3 text-xs">
          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={maskPhones}
              onChange={(e) => setMaskPhones(e.target.checked)}
              className="w-4 h-4 rounded bg-slate-900 border-slate-700 accent-emerald-500"
            />
            <div>
              <span className="font-semibold text-slate-200">Mask Parent Phone Numbers on UI</span>
              <p className="text-[11px] text-slate-400">Display as +91 91*** **704 on screens and exports.</p>
            </div>
          </label>

          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={recordingConsent}
              onChange={(e) => setRecordingConsent(e.target.checked)}
              className="w-4 h-4 rounded bg-slate-900 border-slate-700 accent-emerald-500"
            />
            <div>
              <span className="font-semibold text-slate-200">Automated Call Recording & AI Transcription Consent</span>
              <p className="text-[11px] text-slate-400">
                Announce during IVR greeting that conversation will be summarized for educational audit.
              </p>
            </div>
          </label>
        </div>

        <button
          onClick={handleSave}
          disabled={saving}
          className="px-6 py-2.5 rounded-xl bg-red-600 hover:bg-red-500 text-white font-bold text-xs shadow-md shadow-red-600/20 transition disabled:opacity-50"
        >
          {saving ? 'Saving Configuration...' : 'Save Configuration'}
        </button>
      </div>
    </div>
  );
};
