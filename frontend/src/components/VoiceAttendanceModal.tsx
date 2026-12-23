import React, { useState } from 'react';
import { parseVoiceAttendance } from '../services/api';
import { Mic, MicOff, Volume2, Sparkles, X, CheckCircle2, AlertCircle } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onAttendanceMarked: () => void;
}

export const VoiceAttendanceModal: React.FC<Props> = ({
  isOpen,
  onClose,
  onAttendanceMarked,
}) => {
  const [commandText, setCommandText] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<{ success: boolean; message: string; rolls: number[] } | null>(null);

  if (!isOpen) return null;

  // Preset quick phrases for demonstration
  const presets = [
    { label: 'English (Single): "Roll number 24 is absent"', text: 'Roll number 24 is absent' },
    { label: 'English (Multiple): "Roll numbers 12, 18 and 24 are absent"', text: 'Roll numbers 12, 18 and 24 are absent' },
    { label: 'Marathi: "रोल नंबर 24 गैरहजर आहे"', text: 'रोल नंबर 24 गैरहजर आहे' },
    { label: 'Marathi (Multiple): "रोल नंबर 12, 18 आणि 24 गैरहजर आहेत"', text: 'रोल नंबर 12, 18 आणि 24 गैरहजर आहेत' },
    { label: 'Hindi: "रोल नंबर 24 अनुपस्थित है"', text: 'रोल नंबर 24 अनुपस्थित है' },
    { label: 'Hindi (Multiple): "रोल नंबर 12, 18 और 24 अनुपस्थित हैं"', text: 'रोल नंबर 12, 18 और 24 अनुपस्थित हैं' },
  ];

  const handleStartSpeechRecognition = () => {
    // Check Web Speech API support
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      alert('Speech Recognition is not supported on this browser. You can click any preset phrase or type below!');
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = 'en-IN';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    setIsListening(true);
    recognition.start();

    recognition.onresult = (event: any) => {
      const speech = event.results[0][0].transcript;
      setCommandText(speech);
      setIsListening(false);
      handleProcessCommand(speech);
    };

    recognition.onerror = () => {
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };
  };

  const handleProcessCommand = async (textToProcess?: string) => {
    const text = textToProcess || commandText;
    if (!text.trim()) return;

    setLoading(true);
    setResult(null);

    try {
      const res = await parseVoiceAttendance(text);
      setResult({
        success: res.identified_roll_numbers.length > 0,
        message: res.message,
        rolls: res.identified_roll_numbers,
      });
      onAttendanceMarked();
    } catch (e: any) {
      setResult({
        success: false,
        message: 'Failed to process voice command. Please check backend connection.',
        rolls: [],
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="w-full max-w-xl rounded-2xl bg-[#0f172a] border border-slate-700 shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/60">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
              <Mic className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Classroom Voice Attendance</h3>
              <p className="text-xs text-slate-400">Microphone Input — English, Hindi & Marathi Supported</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-5">
          {/* Microphone Push to Speak Banner */}
          <div className="flex flex-col items-center justify-center p-6 rounded-xl bg-slate-900/90 border border-slate-800 text-center">
            <button
              onClick={handleStartSpeechRecognition}
              className={`w-16 h-16 rounded-full flex items-center justify-center transition-all duration-300 shadow-lg ${
                isListening
                  ? 'bg-red-600 text-white animate-ping glow-red'
                  : 'bg-emerald-600 hover:bg-emerald-500 text-white glow-green hover:scale-105'
              }`}
            >
              {isListening ? <MicOff className="w-7 h-7" /> : <Mic className="w-7 h-7" />}
            </button>
            <span className="mt-3 text-sm font-semibold text-white">
              {isListening ? 'Listening to teacher...' : 'Click to Speak via Microphone'}
            </span>
            <span className="text-xs text-slate-400 mt-1">
              Supports: "Roll 24 is absent" • "रोल 24 गैरहजर आहे" • "रोल 24 अनुपस्थित है"
            </span>
          </div>

          {/* Quick 1-Click Simulation Presets */}
          <div>
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">
              Quick Voice Presets (1-Click Test)
            </span>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {presets.map((preset, idx) => (
                <button
                  key={idx}
                  onClick={() => {
                    setCommandText(preset.text);
                    handleProcessCommand(preset.text);
                  }}
                  className="p-2.5 rounded-lg bg-slate-800/70 hover:bg-slate-800 border border-slate-700/60 text-left text-xs text-slate-200 transition hover:border-emerald-500/40"
                >
                  <div className="font-medium truncate">{preset.label}</div>
                </button>
              ))}
            </div>
          </div>

          {/* Manual Text Input / Transcription Box */}
          <div>
            <label className="text-xs font-medium text-slate-300 block mb-1">
              Speech Transcript / Command Text:
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={commandText}
                onChange={(e) => setCommandText(e.target.value)}
                placeholder="Type or speak command..."
                className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 font-mono"
              />
              <button
                onClick={() => handleProcessCommand()}
                disabled={loading || !commandText.trim()}
                className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-semibold text-xs transition"
              >
                {loading ? 'Processing...' : 'Identify'}
              </button>
            </div>
          </div>

          {/* Result Alert */}
          {result && (
            <div
              className={`p-4 rounded-xl border text-xs flex items-start gap-3 ${
                result.success
                  ? 'bg-emerald-950/40 border-emerald-800/80 text-emerald-300'
                  : 'bg-red-950/40 border-red-800/80 text-red-300'
              }`}
            >
              {result.success ? (
                <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
              ) : (
                <AlertCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
              )}
              <div>
                <p className="font-semibold text-white">{result.message}</p>
                {result.success && (
                  <p className="mt-1 text-slate-300">
                    Students have been staged on the dashboard and ESP32 display. Click{' '}
                    <strong>[ CONFIRM & CONTACT PARENTS ]</strong> on the dashboard to begin automated calling.
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
