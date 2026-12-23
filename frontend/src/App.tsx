import React, { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { Sidebar, PageId } from './components/Sidebar';
import { DashboardPage } from './pages/DashboardPage';
import { AttendancePage } from './pages/AttendancePage';
import { StudentsPage } from './pages/StudentsPage';
import { CallsPage } from './pages/CallsPage';
import { LiveCallsPage } from './pages/LiveCallsPage';
import { ConversationsPage } from './pages/ConversationsPage';
import { TeachersPage } from './pages/TeachersPage';
import { IotDevicesPage } from './pages/IotDevicesPage';
import { ReportsPage } from './pages/ReportsPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { SettingsPage } from './pages/SettingsPage';

import { VoiceAttendanceModal } from './components/VoiceAttendanceModal';
import { DemoControlPanel } from './components/DemoControlPanel';
import { CallDetailsModal } from './components/CallDetailsModal';

import { CallRecord } from './types';
import { getCallDetail, getLiveCalls } from './services/api';
import { Bell, PhoneCall } from 'lucide-react';

export const App: React.FC = () => {
  const [activePage, setActivePage] = useState<PageId>('dashboard');
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [refreshTrigger, setRefreshTrigger] = useState<number>(0);
  const [liveCallCount, setLiveCallCount] = useState<number>(0);

  // Modals state
  const [isVoiceModalOpen, setIsVoiceModalOpen] = useState(false);
  const [isDemoPanelOpen, setIsDemoPanelOpen] = useState(false);
  const [selectedCall, setSelectedCall] = useState<CallRecord | null>(null);
  const [isCallModalOpen, setIsCallModalOpen] = useState(false);

  // Live Toast Notification for WebSocket events
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // WebSocket Connection
  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimeout: any = null;

    const connectWebSocket = () => {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//${window.location.host}/ws/live-calls`;

      try {
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
          setWsConnected(true);
        };

        ws.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            if (msg.type === 'call_status_update') {
              const data = msg.data;
              setToastMessage(`Call Update: Roll ${data.roll_number} (${data.student_name}) → ${data.call_status}`);
              setRefreshTrigger((prev) => prev + 1);
              setTimeout(() => setToastMessage(null), 4000);
            } else if (msg.type === 'iot_state_update') {
              setRefreshTrigger((prev) => prev + 1);
            }
          } catch (err) {
            console.error('Error parsing WS message:', err);
          }
        };

        ws.onclose = () => {
          setWsConnected(false);
          reconnectTimeout = setTimeout(connectWebSocket, 3000);
        };

        ws.onerror = () => {
          setWsConnected(false);
        };
      } catch (err) {
        setWsConnected(false);
        reconnectTimeout = setTimeout(connectWebSocket, 3000);
      }
    };

    connectWebSocket();

    return () => {
      if (ws) ws.close();
      if (reconnectTimeout) clearTimeout(reconnectTimeout);
    };
  }, []);

  // Poll live calls count for sidebar badge
  useEffect(() => {
    const checkLiveCalls = async () => {
      try {
        const live = await getLiveCalls();
        setLiveCallCount(live.length);
      } catch (e) {
        // ignore
      }
    };
    checkLiveCalls();
    const interval = setInterval(checkLiveCalls, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleSelectCall = async (callId: string) => {
    try {
      const detail = await getCallDetail(callId);
      setSelectedCall(detail);
      setIsCallModalOpen(true);
    } catch (e) {
      console.error('Error loading call details:', e);
    }
  };

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-[#0b0f19] text-slate-100">
      {/* Navbar Header */}
      <Navbar
        wsConnected={wsConnected}
        onOpenVoiceModal={() => setIsVoiceModalOpen(true)}
        onOpenDemoPanel={() => setIsDemoPanelOpen(true)}
      />

      {/* Main Layout: Sidebar + Page Viewport */}
      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          activePage={activePage}
          onSelectPage={setActivePage}
          liveCallCount={liveCallCount}
        />

        <main className="flex-1 overflow-y-auto p-6 bg-[#090d16]/60">
          {/* Toast Notification */}
          {toastMessage && (
            <div className="fixed bottom-6 right-6 z-50 flex items-center gap-3 px-4 py-3 rounded-2xl bg-gradient-to-r from-blue-900 to-indigo-900 border border-blue-500/50 shadow-2xl text-white text-xs font-semibold animate-in slide-in-from-bottom-5">
              <div className="p-1 rounded-lg bg-blue-500/30 text-blue-200">
                <Bell className="w-4 h-4 animate-bounce" />
              </div>
              <span>{toastMessage}</span>
            </div>
          )}

          {/* Page Routing */}
          {activePage === 'dashboard' && (
            <DashboardPage
              onSelectCall={handleSelectCall}
              onOpenVoiceModal={() => setIsVoiceModalOpen(true)}
              refreshTrigger={refreshTrigger}
            />
          )}

          {activePage === 'attendance' && (
            <AttendancePage
              onOpenVoiceModal={() => setIsVoiceModalOpen(true)}
              refreshTrigger={refreshTrigger}
              onSelectCall={handleSelectCall}
            />
          )}

          {activePage === 'students' && <StudentsPage />}

          {activePage === 'calls' && (
            <CallsPage
              onSelectCall={handleSelectCall}
              refreshTrigger={refreshTrigger}
            />
          )}

          {activePage === 'live-calls' && (
            <LiveCallsPage
              onSelectCall={handleSelectCall}
              refreshTrigger={refreshTrigger}
            />
          )}

          {activePage === 'conversations' && (
            <ConversationsPage refreshTrigger={refreshTrigger} />
          )}

          {activePage === 'teachers' && <TeachersPage />}

          {activePage === 'iot-devices' && (
            <IotDevicesPage
              onOpenVoiceModal={() => setIsVoiceModalOpen(true)}
              refreshTrigger={refreshTrigger}
            />
          )}

          {activePage === 'reports' && <ReportsPage />}

          {activePage === 'analytics' && <AnalyticsPage />}

          {activePage === 'settings' && <SettingsPage />}
        </main>
      </div>

      {/* Modals */}
      <VoiceAttendanceModal
        isOpen={isVoiceModalOpen}
        onClose={() => setIsVoiceModalOpen(false)}
        onAttendanceMarked={() => setRefreshTrigger((prev) => prev + 1)}
      />

      <DemoControlPanel
        isOpen={isDemoPanelOpen}
        onClose={() => setIsDemoPanelOpen(false)}
        onScenarioTriggered={() => setRefreshTrigger((prev) => prev + 1)}
      />

      <CallDetailsModal
        call={selectedCall}
        isOpen={isCallModalOpen}
        onClose={() => setIsCallModalOpen(false)}
      />
    </div>
  );
};
