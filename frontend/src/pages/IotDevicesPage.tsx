import React, { useState, useEffect } from 'react';
import { IoTDeviceStatus } from '../types';
import { getIoTStatus } from '../services/api';
import { VirtualOLED } from '../components/VirtualOLED';
import { Cpu, Wifi, Radio, Server, Activity, ShieldCheck, CheckCircle2 } from 'lucide-react';

interface Props {
  onOpenVoiceModal: () => void;
  refreshTrigger: number;
}

export const IotDevicesPage: React.FC<Props> = ({ onOpenVoiceModal, refreshTrigger }) => {
  const [device, setDevice] = useState<IoTDeviceStatus | null>(null);

  const fetchStatus = async () => {
    try {
      const data = await getIoTStatus();
      setDevice(data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, [refreshTrigger]);

  return (
    <div className="space-y-6">
      {/* Device Header */}
      <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-white tracking-wide">IoT Hardware Controller & Device Fleet</h2>
            <span className="px-2 py-0.5 text-xs font-mono rounded bg-emerald-500/20 text-emerald-300 font-bold">
              1 Active Node
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Physical ESP32-S3 edge device managing classroom microphone, OLED screen, buttons, and status LEDs.
          </p>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs text-slate-300">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 glow-green animate-pulse" />
          <span>DEVICE HEALTH: NORMAL</span>
        </div>
      </div>

      {/* Main Virtual Hardware Emulator */}
      <VirtualOLED
        deviceStatus={device}
        onRefresh={fetchStatus}
        onOpenVoice={onOpenVoiceModal}
      />

      {/* Hardware Specifications & Telemetry */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Device Telemetry Card */}
        <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <Server className="w-4 h-4 text-blue-400" />
            <span>Classroom Node Telemetry</span>
          </div>

          <div className="space-y-3 text-xs">
            <div className="flex justify-between py-2 border-b border-slate-800/80">
              <span className="text-slate-400">Device Identifier</span>
              <strong className="text-white font-mono">{device?.device_id || 'CLASSROOM_01'}</strong>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800/80">
              <span className="text-slate-400">Firmware Microcontroller</span>
              <span className="text-slate-200 font-mono">Espressif ESP32-S3 Dual-Core Xtensa</span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800/80">
              <span className="text-slate-400">Wi-Fi Connection</span>
              <span className="text-emerald-400 font-mono flex items-center gap-1">
                <Wifi className="w-3.5 h-3.5" /> Connected (RSSI -42 dBm)
              </span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800/80">
              <span className="text-slate-400">Assigned IP Address</span>
              <span className="text-slate-200 font-mono">{device?.ip_address || '192.168.1.105'}</span>
            </div>
            <div className="flex justify-between py-2 border-b border-slate-800/80">
              <span className="text-slate-400">Last Telemetry Heartbeat</span>
              <span className="text-slate-300 font-mono">
                {device?.last_seen ? new Date(device.last_seen).toLocaleTimeString() : 'Just now'}
              </span>
            </div>
            <div className="flex justify-between py-2">
              <span className="text-slate-400">Current Edge Operation</span>
              <span className="text-blue-400 font-semibold">{device?.current_operation || 'Idle / Ready'}</span>
            </div>
          </div>
        </div>

        {/* Hardware GPIO Pinout Reference */}
        <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <Cpu className="w-4 h-4 text-emerald-400" />
            <span>ESP32-S3 Physical Pinout Mapping</span>
          </div>

          <div className="space-y-2.5 text-xs font-mono">
            <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 flex justify-between">
              <span className="text-slate-300 font-bold">GPIO 8 (SDA) / GPIO 9 (SCL)</span>
              <span className="text-emerald-400 font-sans">I2C SSD1306 OLED (128x64)</span>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 flex justify-between">
              <span className="text-slate-300 font-bold">GPIO 4</span>
              <span className="text-blue-400 font-sans">BTN 1: Push-to-Talk (Mic Trigger)</span>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 flex justify-between">
              <span className="text-slate-300 font-bold">GPIO 5</span>
              <span className="text-emerald-400 font-sans">BTN 2: Confirm Attendance & Contact</span>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 flex justify-between">
              <span className="text-slate-300 font-bold">GPIO 6</span>
              <span className="text-red-400 font-sans">BTN 3: Cancel / Emergency Stop</span>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 flex justify-between">
              <span className="text-slate-300 font-bold">GPIO 1 / GPIO 2</span>
              <span className="text-amber-400 font-sans">Status LEDs (Green / Red)</span>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 flex justify-between">
              <span className="text-slate-300 font-bold">GPIO 15, 16, 17</span>
              <span className="text-purple-400 font-sans">I2S INMP441 Digital Microphone</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
