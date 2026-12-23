import React, { useState, useEffect } from 'react';
import { Student } from '../types';
import { getStudents } from '../services/api';
import { Users, Search, Globe, Shield, Phone } from 'lucide-react';

export const StudentsPage: React.FC = () => {
  const [students, setStudents] = useState<Student[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [langFilter, setLangFilter] = useState('ALL');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    getStudents()
      .then(setStudents)
      .finally(() => setLoading(false));
  }, []);

  const filtered = students.filter((s) => {
    const matchesSearch =
      s.student_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      s.roll_number.toString().includes(searchTerm) ||
      s.parent_name.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesLang = langFilter === 'ALL' || s.preferred_language === langFilter;
    return matchesSearch && matchesLang;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 p-6 rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-white tracking-wide">Student Directory & Contact Registry</h2>
            <span className="px-2 py-0.5 text-xs font-mono rounded bg-blue-500/20 text-blue-300 font-bold">
              Class TE-A
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Registered students, preferred communication languages, and privacy-protected masked parent phone numbers.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search student, parent, roll..."
              className="pl-8 pr-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 w-60"
            />
          </div>

          <select
            value={langFilter}
            onChange={(e) => setLangFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
          >
            <option value="ALL">All Languages</option>
            <option value="Marathi">Marathi</option>
            <option value="Hindi">Hindi</option>
            <option value="English">English</option>
          </select>
        </div>
      </div>

      <div className="rounded-2xl bg-[#0e1424] border border-slate-800 shadow-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-900/90 text-slate-300 border-b border-slate-800 uppercase tracking-wider text-[10px]">
                <th className="py-3 px-4">Roll No</th>
                <th className="py-3 px-4">Student Name</th>
                <th className="py-3 px-4">Class & Div</th>
                <th className="py-3 px-4">Parent Name</th>
                <th className="py-3 px-4">Parent Phone (Masked)</th>
                <th className="py-3 px-4">Preferred Language</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {filtered.map((s) => (
                <tr key={s.student_id} className="hover:bg-slate-900/40 transition">
                  <td className="py-3.5 px-4 font-bold text-white font-mono">{s.roll_number}</td>
                  <td className="py-3.5 px-4 font-semibold text-slate-200">{s.student_name}</td>
                  <td className="py-3.5 px-4 text-slate-400 font-mono">
                    {s.class_name}-{s.division}
                  </td>
                  <td className="py-3.5 px-4 text-slate-300">{s.parent_name}</td>
                  <td className="py-3.5 px-4 font-mono text-emerald-400 flex items-center gap-1.5">
                    <Shield className="w-3 h-3 text-slate-500" />
                    <span>{s.parent_phone}</span>
                  </td>
                  <td className="py-3.5 px-4">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        s.preferred_language === 'Marathi'
                          ? 'bg-amber-950/80 text-amber-300 border border-amber-800'
                          : s.preferred_language === 'Hindi'
                          ? 'bg-blue-950/80 text-blue-300 border border-blue-800'
                          : 'bg-slate-800 text-slate-300 border border-slate-700'
                      }`}
                    >
                      {s.preferred_language}
                    </span>
                  </td>
                  <td className="py-3.5 px-4">
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-950 text-emerald-400 border border-emerald-800">
                      ACTIVE
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
