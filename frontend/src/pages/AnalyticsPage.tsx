import React, { useState, useEffect } from 'react';
import { AnalyticsSummary } from '../types';
import { getAnalyticsSummary } from '../services/api';
import { MetricCard } from '../components/MetricCard';
import { BarChart3, PieChart, TrendingUp, Users, PhoneCall, Sparkles, Globe } from 'lucide-react';

export const AnalyticsPage: React.FC = () => {
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    getAnalyticsSummary()
      .then(setAnalytics)
      .finally(() => setLoading(false));
  }, []);

  const reasons = analytics?.reasons_by_category || {};
  const totalReasons = Object.values(reasons).reduce((a, b) => a + b, 0);

  const languages = analytics?.language_distribution || {};
  const totalLang = Object.values(languages).reduce((a, b) => a + b, 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div className="flex items-center gap-2">
          <h2 className="text-xl font-bold text-white tracking-wide">Communication & Attendance Analytics</h2>
          <span className="px-2 py-0.5 text-xs font-mono rounded bg-emerald-500/20 text-emerald-300 font-bold">
            STATISTICS
          </span>
        </div>
        <p className="text-xs text-slate-400 mt-1">
          Quantitative metrics covering attendance rate, parent responsiveness, category distributions, and teacher escalations.
        </p>
      </div>

      {/* Top Statistical Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <MetricCard
          label="Attendance Rate"
          value={`${analytics?.attendance_percentage ?? 94}%`}
          icon={<TrendingUp className="w-4 h-4 text-emerald-400" />}
          subtext="Overall student presence"
          color="emerald"
        />
        <MetricCard
          label="Parent Response Rate"
          value={`${analytics?.parent_response_rate ?? 85}%`}
          icon={<PhoneCall className="w-4 h-4 text-blue-400" />}
          subtext="Calls answered by parents"
          color="blue"
        />
        <MetricCard
          label="No-Response Rate"
          value={`${analytics?.no_response_rate ?? 15}%`}
          icon={<Users className="w-4 h-4 text-amber-400" />}
          subtext="Unanswered / Busy calls"
          color="amber"
        />
        <MetricCard
          label="Teacher Escalations"
          value={`${analytics?.teacher_transfers_connected_count ?? 0} / ${
            analytics?.teacher_requests_count ?? 0
          }`}
          icon={<Sparkles className="w-4 h-4 text-purple-400" />}
          subtext="Connected / Requested"
          color="purple"
        />
      </div>

      {/* Breakdown Charts Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Reasons by Category Breakdown */}
        <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-emerald-400" />
              <h3 className="text-base font-bold text-white">Absence Reasons by Category</h3>
            </div>
            <span className="text-xs font-mono text-slate-400">{totalReasons} Records</span>
          </div>

          <div className="space-y-3 pt-2">
            {Object.entries(reasons).map(([cat, count]) => {
              const pct = totalReasons > 0 ? Math.round((count / totalReasons) * 100) : 0;
              return (
                <div key={cat} className="space-y-1 text-xs">
                  <div className="flex justify-between text-slate-300">
                    <span className="font-medium capitalize">{cat.replace('_', ' ').toLowerCase()}</span>
                    <span className="font-mono text-slate-400">
                      {count} ({pct}%)
                    </span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-emerald-500 to-teal-400 rounded-full transition-all duration-500"
                      style={{ width: `${Math.max(pct, count > 0 ? 5 : 0)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Preferred Language Distribution */}
        <div className="p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Globe className="w-4 h-4 text-blue-400" />
              <h3 className="text-base font-bold text-white">Student Language Distribution</h3>
            </div>
            <span className="text-xs font-mono text-slate-400">{totalLang} Students</span>
          </div>

          <div className="space-y-4 pt-2">
            {Object.entries(languages).map(([lang, count]) => {
              const pct = totalLang > 0 ? Math.round((count / totalLang) * 100) : 0;
              const color =
                lang === 'Marathi'
                  ? 'from-amber-500 to-orange-400'
                  : lang === 'Hindi'
                  ? 'from-blue-500 to-indigo-400'
                  : 'from-emerald-500 to-teal-400';

              return (
                <div key={lang} className="space-y-1.5 text-xs">
                  <div className="flex justify-between text-slate-300">
                    <span className="font-bold">{lang}</span>
                    <span className="font-mono text-slate-400">
                      {count} students ({pct}%)
                    </span>
                  </div>
                  <div className="w-full h-2.5 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className={`h-full bg-gradient-to-r ${color} rounded-full transition-all duration-500`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}

            <div className="p-3.5 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-400">
              <p>
                <strong>Multilingual AI Policy:</strong> Automated calls are initiated strictly in the parent's preferred language. Parents can also request language switching during the interactive IVR greeting.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
