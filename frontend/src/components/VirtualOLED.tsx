import React, { useState } from 'react';
import { IoTDeviceStatus } from '../types';
import { sendIoTCommand } from '../services/api';
import { Cpu, Wifi, Radio, Volume2, Power } from 'lucide-react';

interface Props {
  deviceStatus: IoTDeviceStatus | null;
  onRefresh?: () => void;
  onOpenVoice?: () => void;
}

export const VirtualOLED: React.FC<Props> = ({
  deviceStatus,
  onRefresh,
  onOpenVoice,
}) => {
  const [btnLoading, setBtnLoading] = useState<string | null>(null);

  const lines = deviceStatus?.oled_lines || [
    'AIoT CLASSROOM',
    'ASSISTANT',
    'Status: READY',
    'Wi-Fi: Connected',
  ];

  const isGreenOn = deviceStatus?.status !== 'ERROR' && deviceStatus?.status !== 'OFFLINE';
  const isRedOn =
    deviceStatus?.status === 'CALLING_PARENT' ||
    deviceStatus?.status === 'PROCESSING' ||
    deviceStatus?.status === 'ERROR' ||
    (deviceStatus?.absent_count ?? 0) > 0;

  const handleButtonPress = async (action: string) => {
    setBtnLoading(action);
    try {
      if (action === 'PTT_RECORD') {
        if (onOpenVoice) onOpenVoice();
        await sendIoTCommand('PTT_RECORD');
      } else {
        await sendIoTCommand(action);
      }
      if (onRefresh) onRefresh();
    } catch (e) {
      console.error('Failed to trigger button command:', e);
    } finally {
      setTimeout(() => setBtnLoading(null), 600);
    }
  };

  return (
    <div className="p-6 rounded-2xl bg-[#0e1422] border border-slate-800 shadow-2xl relative overflow-hidden">
      {/* Top Hardware Header */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-4 mb-4">
        <div className="flex items-center gap-2.5">
          <div className="p-1.5 rounded-lg bg-emerald-950/60 border border-emerald-800 text-emerald-400">
            <Cpu className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-white tracking-wide">ESP32-S3 IoT Edge Controller</h3>
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-300">
                CLASSROOM_01
              </span>
            </div>
            <p className="text-[11px] text-slate-400">Physical Classroom Voice & Telephony Terminal</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 text-xs text-slate-300">
            <Wifi className="w-3.5 h-3.5 text-emerald-400" />
            <span className="font-mono text-[11px]">{deviceStatus?.ip_address || '192.168.1.105'}</span>
          </div>
          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
            ONLINE
          </span>
        </div>
      </div>

      {/* Hardware Board Layout */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
        {/* Left: Photorealistic OLED SSD1306 Screen (128x64 aspect) */}
        <div className="md:col-span-7 flex flex-col items-center">
          <div className="w-full max-w-[360px] p-3 rounded-xl bg-slate-900 border-2 border-slate-700 shadow-inner">
            <div className="text-[9px] font-mono text-slate-400 uppercase tracking-widest text-center mb-1">
              SSD1306 128x64 OLED DISPLAY
            </div>
            <div className="oled-screen rounded-lg p-4 text-emerald-400 font-mono text-sm leading-relaxed tracking-wider min-h-[120px] flex flex-col justify-between select-none">
              <div className="border-b border-emerald-500/20 pb-1 flex justify-between items-center text-xs font-bold text-emerald-300">
                <span>{lines[0] || 'AIoT CLASSROOM'}</span>
                <span className="text-[10px] px-1 bg-emerald-500/10 rounded">I2C:0x3C</span>
              </div>
              <div className="text-center font-semibold text-emerald-200 text-xs py-1">
                {lines[1] || 'ASSISTANT'}
              </div>
              <div className="text-xs bg-emerald-950/40 p-1.5 rounded border border-emerald-500/20 font-bold text-center text-white">
                {lines[2] || 'Status: READY'}
              </div>
              <div className="text-[11px] text-emerald-400/90 pt-1 flex justify-between">
                <span>{lines[3] || 'Wi-Fi: Connected'}</span>
                <span>Abs: {deviceStatus?.absent_count ?? 0}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right: LEDs and Physical Tactile Pushbuttons */}
        <div className="md:col-span-5 space-y-4">
          {/* Status LEDs */}
          <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800/80">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block mb-2">
              Status LED Indicators
            </span>
            <div className="grid grid-cols-2 gap-3">
              <div className="flex items-center gap-2 p-2 rounded-lg bg-slate-800/50 border border-slate-700/50">
                <div
                  className={`w-3.5 h-3.5 rounded-full transition-all duration-300 ${
                    isGreenOn ? 'bg-emerald-400 glow-green' : 'bg-slate-700'
                  }`}
                />
                <div>
                  <div className="text-xs font-semibold text-white">GREEN (GPIO 1)</div>
                  <div className="text-[10px] text-slate-400">System Ready</div>
                </div>
              </div>

              <div className="flex items-center gap-2 p-2 rounded-lg bg-slate-800/50 border border-slate-700/50">
                <div
                  className={`w-3.5 h-3.5 rounded-full transition-all duration-300 ${
                    isRedOn ? 'bg-red-500 glow-red animate-pulse' : 'bg-slate-700'
                  }`}
                />
                <div>
                  <div className="text-xs font-semibold text-white">RED (GPIO 2)</div>
                  <div className="text-[10px] text-slate-400">Calling / Queue</div>
                </div>
              </div>
            </div>
          </div>

          {/* Physical Push Buttons */}
          <div className="space-y-2">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">
              Physical Tactile Buttons (GPIO)
            </span>

            {/* BUTTON 1 */}
            <button
              onClick={() => handleButtonPress('PTT_RECORD')}
              disabled={btnLoading !== null}
              className="w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs font-medium transition shadow hover:scale-[1.01] active:scale-95"
            >
              <div className="flex items-center gap-2.5">
                <span className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold text-[10px]">
                  1
                </span>
                <span className="text-left font-semibold">BTN 1: Push-to-Talk (Mic)</span>
              </div>
              <span className="text-[10px] text-slate-400 font-mono">GPIO 4</span>
            </button>

            {/* BUTTON 2 */}
            <button
              onClick={() => handleButtonPress('CONFIRM_CALLS')}
              disabled={btnLoading !== null}
              className="w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold transition shadow-lg shadow-emerald-600/20 hover:scale-[1.01] active:scale-95"
            >
              <div className="flex items-center gap-2.5">
                <span className="w-5 h-5 rounded-full bg-white/20 text-white flex items-center justify-center font-bold text-[10px]">
                  2
                </span>
                <span className="text-left">BTN 2: [ CONFIRM & CONTACT ]</span>
              </div>
              <span className="text-[10px] text-emerald-100 font-mono">GPIO 5</span>
            </button>

            {/* BUTTON 3 */}
            <button
              onClick={() => handleButtonPress('CANCEL_CALLS')}
              disabled={btnLoading !== null}
              className="w-full flex items-center justify-between px-3.5 py-2 rounded-xl bg-red-950/40 hover:bg-red-900/50 border border-red-800/60 text-red-300 text-xs font-medium transition shadow active:scale-95"
            >
              <div className="flex items-center gap-2.5">
                <span className="w-5 h-5 rounded-full bg-red-500/20 text-red-400 flex items-center justify-center font-bold text-[10px]">
                  3
                </span>
                <span className="text-left font-semibold">BTN 3: Cancel / Emergency Stop</span>
              </div>
              <span className="text-[10px] text-red-400 font-mono">GPIO 6</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
