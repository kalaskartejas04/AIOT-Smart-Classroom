import React from 'react';
import {
  LayoutDashboard,
  ClipboardCheck,
  Users,
  PhoneCall,
  Activity,
  MessageSquareCode,
  GraduationCap,
  Cpu,
  FileSpreadsheet,
  BarChart3,
  Settings,
  Radio
} from 'lucide-react';

export type PageId =
  | 'dashboard'
  | 'attendance'
  | 'students'
  | 'calls'
  | 'live-calls'
  | 'conversations'
  | 'teachers'
  | 'iot-devices'
  | 'reports'
  | 'analytics'
  | 'settings';

interface SidebarProps {
  activePage: PageId;
  onSelectPage: (page: PageId) => void;
  liveCallCount?: number;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onSelectPage,
  liveCallCount = 0,
}) => {
  const navItems = [
    { id: 'dashboard' as PageId, label: 'Dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: 'attendance' as PageId, label: 'Attendance', icon: <ClipboardCheck className="w-4 h-4" /> },
    { id: 'students' as PageId, label: 'Students', icon: <Users className="w-4 h-4" /> },
    { id: 'calls' as PageId, label: 'Parent Calls', icon: <PhoneCall className="w-4 h-4" /> },
    {
      id: 'live-calls' as PageId,
      label: 'Live Calls',
      icon: <Activity className="w-4 h-4" />,
      badge: liveCallCount > 0 ? `${liveCallCount}` : undefined,
    },
    { id: 'conversations' as PageId, label: 'AI Conversations', icon: <MessageSquareCode className="w-4 h-4" /> },
    { id: 'teachers' as PageId, label: 'Teachers', icon: <GraduationCap className="w-4 h-4" /> },
    { id: 'iot-devices' as PageId, label: 'IoT Devices', icon: <Cpu className="w-4 h-4" /> },
    { id: 'reports' as PageId, label: 'Reports', icon: <FileSpreadsheet className="w-4 h-4" /> },
    { id: 'analytics' as PageId, label: 'Analytics', icon: <BarChart3 className="w-4 h-4" /> },
    { id: 'settings' as PageId, label: 'Settings', icon: <Settings className="w-4 h-4" /> },
  ];

  return (
    <aside className="w-64 shrink-0 border-r border-slate-800/80 bg-[#090d16] flex flex-col justify-between py-5 px-3">
      <div className="space-y-1">
        <div className="px-3 pb-3 text-[11px] font-bold tracking-wider text-slate-400 uppercase">
          Classroom Operations
        </div>
        <nav className="space-y-1">
          {navItems.map((item) => {
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onSelectPage(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-emerald-600/20 text-emerald-400 border border-emerald-500/30 shadow-sm'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
                }`}
              >
                <div className="flex items-center gap-3">
                  <span className={isActive ? 'text-emerald-400' : 'text-slate-400'}>
                    {item.icon}
                  </span>
                  <span>{item.label}</span>
                </div>
                {item.badge && (
                  <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-red-500 text-white animate-pulse">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* IoT Quick Status Pill */}
      <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 text-xs">
        <div className="flex items-center justify-between text-slate-300">
          <div className="flex items-center gap-2 font-mono text-[11px]">
            <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
            <span>ESP32-S3 ONLINE</span>
          </div>
          <span className="text-slate-400 text-[10px]">CLASSROOM_01</span>
        </div>
        <p className="mt-1 text-[11px] text-slate-400 truncate">
          Hardware: SSD1306 + Mic + LEDs
        </p>
      </div>
    </aside>
  );
};
