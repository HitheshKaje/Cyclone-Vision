import React, { useState, useEffect, useCallback } from 'react';
import { 
  ArrowRight, 
  UploadCloud, 
  Target, 
  Wind, 
  Gauge, 
  ShieldAlert,
  Activity,
  Database,
  RefreshCw,
  Clock,
  Sparkles,
  Layers,
  Volume2,
  VolumeX,
  Loader2
} from 'lucide-react';
import { fetchAnalysisStats } from '../utils/analysisApi';
import { fetchOfficialAdvisories, toggleLighthouseSiren } from '../citizen/services/citizenApi';

const HomePage = ({
  setActiveTab,
  analysisHistory = [],
  adminUser = null
}) => {
  const [liveStats, setLiveStats] = useState(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [lastSynced, setLastSynced] = useState(null);
  const [sirenActive, setSirenActive] = useState(false);
  const [sirenLoading, setSirenLoading] = useState(false);
  const [sirenToast, setSirenToast] = useState('');

  // Poll siren state and listen to local toggle events
  useEffect(() => {
    let isMounted = true;
    const checkSiren = async () => {
      try {
        const res = await fetchOfficialAdvisories();
        if (isMounted && res.success && res.data) {
          setSirenActive(res.data.siren_active === true);
        }
      } catch (_) {}
    };

    checkSiren();
    const interval = setInterval(checkSiren, 2500);

    const handleSirenEvent = (e) => {
      if (e.detail?.siren_active !== undefined) {
        setSirenActive(e.detail.siren_active === true);
      }
    };
    window.addEventListener('cyclosafe_siren_toggled', handleSirenEvent);

    return () => {
      isMounted = false;
      clearInterval(interval);
      window.removeEventListener('cyclosafe_siren_toggled', handleSirenEvent);
    };
  }, []);

  // Action: Turn off user siren
  const handleTurnOffSiren = async () => {
    setSirenLoading(true);
    try {
      const res = await toggleLighthouseSiren(false);
      if (res.success) {
        setSirenActive(false);
        setSirenToast('User Dashboard Siren Silenced');
        setTimeout(() => setSirenToast(''), 3500);
        window.dispatchEvent(new CustomEvent('cyclosafe_siren_toggled', { detail: { siren_active: false } }));
      }
    } catch (err) {
      console.error('Failed to silence user siren:', err);
    } finally {
      setSirenLoading(false);
    }
  };

  // Action: Test/Sound user siren
  const handleTriggerSiren = async () => {
    if (!window.confirm('Sound the emergency siren on Citizen Dashboards and coastal stations?')) return;
    setSirenLoading(true);
    try {
      const res = await toggleLighthouseSiren(true);
      if (res.success) {
        setSirenActive(true);
        setSirenToast('Emergency Siren Activated on User Dashboards');
        setTimeout(() => setSirenToast(''), 3500);
        window.dispatchEvent(new CustomEvent('cyclosafe_siren_toggled', { detail: { siren_active: true } }));
      }
    } catch (err) {
      console.error('Failed to sound user siren:', err);
    } finally {
      setSirenLoading(false);
    }
  };

  // Load real-time stats directly from MongoDB cyclosafe.analyses
  const loadStats = useCallback(async () => {
    setIsRefreshing(true);
    const res = await fetchAnalysisStats();
    if (res.success && res.data) {
      setLiveStats(res.data);
      setLastSynced(new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }));
    }
    setIsRefreshing(false);
  }, []);

  useEffect(() => {
    loadStats();
  }, [loadStats, analysisHistory.length]);

  // Dynamic calculations: Priority to direct MongoDB aggregated stats, with fallback to active session records
  const totalScans = liveStats?.total_scans ?? analysisHistory.length;
  const detectedCyclones = liveStats?.detected_cyclones ?? analysisHistory.filter(h => h.detection?.is_cyclone).length;
  const highRisk = liveStats?.high_risk_areas ?? analysisHistory.filter(h => h.classification?.classification === 'SEVERE').length;

  const scansWithConfidence = analysisHistory.filter(h => h.detection?.confidence_percent != null);
  const fallbackConfidence = scansWithConfidence.length > 0 
    ? (scansWithConfidence.reduce((acc, curr) => acc + curr.detection.confidence_percent, 0) / scansWithConfidence.length).toFixed(1)
    : '0.0';

  const avgConfidence = liveStats?.avg_confidence != null 
    ? Number(liveStats.avg_confidence).toFixed(1) 
    : fallbackConfidence;

  const displayName = adminUser?.name || 'Hithesh';

  const confidenceNum = Math.min(100, Math.max(0, Number(avgConfidence) || 0));
  const ringRadius = 38;
  const ringCircumference = 2 * Math.PI * ringRadius;
  const ringOffset = ringCircumference - (confidenceNum / 100) * ringCircumference;

  return (
    <div className="space-y-6 pb-10">

      {/* 1. Asymmetric Top Command Deck: Hero Console (Left) + Siren Control Pod (Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">

        {/* Left: Command Center Hero Console */}
        <div className="lg:col-span-8 relative overflow-hidden rounded-3xl border border-sky-200/80 dark:border-slate-700/70 bg-gradient-to-br from-sky-50 via-cyan-50/60 to-emerald-50/70 dark:from-slate-900 dark:via-[#0c2340] dark:to-[#0a3648] text-slate-900 dark:text-white shadow-sm flex flex-col justify-between">
          {/* Decorative Radar Concentric Rings */}
          <div className="pointer-events-none absolute -right-24 -top-24 w-96 h-96 rounded-full border border-sky-500/15 dark:border-sky-400/15" />
          <div className="pointer-events-none absolute -right-12 -top-12 w-72 h-72 rounded-full border border-emerald-500/15 dark:border-emerald-400/15" />
          <div className="pointer-events-none absolute right-6 top-6 w-44 h-44 rounded-full bg-sky-400/15 blur-2xl" />

          <div className="relative z-10 p-6 sm:p-8 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-6">
            <div className="space-y-2.5">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/80 dark:bg-white/10 backdrop-blur-md border border-sky-200/80 dark:border-white/15 text-[11px] font-semibold tracking-wider uppercase text-sky-700 dark:text-sky-200">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                <span>MongoDB Live</span>
                <span className="text-slate-300 dark:text-white/30">|</span>
                <span className="text-emerald-600 dark:text-emerald-300">Command Console</span>
              </div>

              <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white">
                Welcome, Administrator
              </h1>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button
                onClick={loadStats}
                title="Refresh live stats from MongoDB"
                className="px-4 py-3 bg-white/85 dark:bg-white/10 hover:bg-white dark:hover:bg-white/15 text-slate-700 dark:text-white border border-slate-200/90 dark:border-white/20 rounded-xl backdrop-blur-md transition-all cursor-pointer flex items-center gap-2 text-xs font-semibold shadow-xs"
              >
                <RefreshCw size={15} className={isRefreshing ? 'animate-spin text-sky-600 dark:text-sky-300' : 'text-sky-600 dark:text-sky-300'} />
                <span>Sync DB</span>
              </button>

              <button
                onClick={() => setActiveTab('analyze')}
                className="px-6 py-3 bg-emerald-500 hover:bg-emerald-600 active:scale-[0.98] text-white rounded-xl font-bold text-sm transition-all flex items-center gap-2 cursor-pointer shadow-md shadow-emerald-500/20"
              >
                <UploadCloud size={18} />
                <span>Start New Scan</span>
                <ArrowRight size={16} />
              </button>
            </div>
          </div>

          {/* Bottom Telemetry Strip */}
          {lastSynced && (
            <div className="relative z-10 px-6 sm:px-8 py-3 bg-white/60 dark:bg-black/25 border-t border-sky-200/60 dark:border-white/10 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-600 dark:text-slate-300">
              <div className="flex items-center gap-2">
                <Database size={13} className="text-emerald-600 dark:text-emerald-400" />
                <span>
                  Connected to MongoDB database: <strong className="text-slate-900 dark:text-white font-semibold">cyclosafe.analyses</strong>
                </span>
              </div>
              <div className="flex items-center gap-1.5 text-slate-500 dark:text-sky-200/80">
                <Clock size={12} />
                <span>Last synced at {lastSynced}</span>
              </div>
            </div>
          )}
        </div>

        {/* Right: Coastal Siren Tactical Pod */}
        {sirenActive ? (
          <div className="lg:col-span-4 relative overflow-hidden rounded-3xl p-6 border-2 border-red-500/70 bg-gradient-to-br from-red-600/20 via-rose-500/15 to-red-950/30 dark:from-red-950/70 dark:via-rose-900/40 dark:to-slate-900 shadow-lg animate-pulse flex flex-col justify-between gap-4">
            <div className="flex items-start justify-between gap-3">
              <div className="w-12 h-12 rounded-2xl bg-red-600 text-white flex items-center justify-center shrink-0 shadow-md shadow-red-600/30">
                <Volume2 size={24} className="animate-bounce" />
              </div>
              <span className="px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider bg-red-600 text-white">
                EMERGENCY ACTIVE
              </span>
            </div>
            <div>
              <div className="text-sm font-extrabold text-red-700 dark:text-red-300">
                Coastal Siren Sounding on Citizen User Dashboard
              </div>
              <p className="text-xs text-slate-700 dark:text-slate-300 mt-1 leading-relaxed">
                The emergency acoustic alarm is currently playing on all citizen mobile dashboards and coastal lighthouse stations.
              </p>
            </div>
            <button
              type="button"
              onClick={handleTurnOffSiren}
              disabled={sirenLoading}
              className="w-full px-4 py-3 rounded-xl bg-red-600 hover:bg-red-700 active:scale-95 text-white font-bold text-xs sm:text-sm flex items-center justify-center gap-2 shadow-lg cursor-pointer transition-all"
            >
              {sirenLoading ? <Loader2 size={16} className="animate-spin" /> : <VolumeX size={16} />}
              <span>Turn OFF User Siren Now</span>
            </button>
          </div>
        ) : (
          <div className="lg:col-span-4 rounded-3xl p-6 border border-slate-200/90 dark:border-slate-800 bg-white dark:bg-slate-900/85 shadow-sm flex flex-col justify-between gap-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-2xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 flex items-center justify-center shrink-0">
                  <Volume2 size={20} />
                </div>
                <div>
                  <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Coastal Alert Pod</div>
                  <div className="text-xs font-extrabold text-emerald-600 dark:text-emerald-400">STANDBY (OFF)</div>
                </div>
              </div>
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 shadow-sm shadow-emerald-500/50" />
            </div>

            <div className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Coastal sirens and citizen alerts are currently silent.
            </div>

            <div className="grid grid-cols-2 gap-2.5 pt-1">
              <button
                type="button"
                onClick={handleTurnOffSiren}
                disabled={sirenLoading}
                className="px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-semibold cursor-pointer transition-colors flex items-center justify-center gap-1.5"
                title="Force silence on all citizen user dashboards"
              >
                <VolumeX size={13} />
                <span>Ensure OFF</span>
              </button>
              <button
                type="button"
                onClick={handleTriggerSiren}
                disabled={sirenLoading}
                className="px-3 py-2.5 rounded-xl bg-amber-500/15 hover:bg-amber-500/25 text-amber-700 dark:text-amber-300 border border-amber-500/30 text-xs font-bold cursor-pointer transition-colors flex items-center justify-center gap-1.5"
                title="Test citizen acoustic emergency siren"
              >
                <span>🚨 Siren Drill</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Siren Feedback Toast */}
      {sirenToast && (
        <div className="p-3.5 rounded-2xl bg-sky-500/10 border border-sky-500/30 text-sky-700 dark:text-sky-300 text-xs font-bold flex items-center justify-between shadow-xs">
          <span>{sirenToast}</span>
        </div>
      )}

      {/* 2. Open-Canvas Meteorological Telemetry (No Card Boxes) */}
      <div className="py-5 border-y border-slate-200/80 dark:border-slate-800/80 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">

        {/* Left: Sleek Gradient Radar Confidence Gauge */}
        <div className="lg:col-span-4 flex items-center gap-5">
          <div className="relative w-28 h-28 shrink-0 flex items-center justify-center">
            <svg className="w-28 h-28 -rotate-90" viewBox="0 0 108 108">
              <defs>
                <linearGradient id="confidenceGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#10b981" />
                  <stop offset="55%" stopColor="#14b8a6" />
                  <stop offset="100%" stopColor="#0ea5e9" />
                </linearGradient>
              </defs>
              {/* Subtle outer radar tick ring */}
              <circle
                cx="54"
                cy="54"
                r="49"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeDasharray="2 6"
                fill="transparent"
                className="text-emerald-500/35 dark:text-emerald-400/30"
              />
              {/* Track */}
              <circle
                cx="54"
                cy="54"
                r={ringRadius}
                stroke="currentColor"
                strokeWidth="7.5"
                fill="transparent"
                className="text-slate-200/75 dark:text-slate-800"
              />
              {/* Gradient Progress Arc */}
              <circle
                cx="54"
                cy="54"
                r={ringRadius}
                stroke="url(#confidenceGrad)"
                strokeWidth="7.5"
                strokeLinecap="round"
                fill="transparent"
                strokeDasharray={ringCircumference}
                strokeDashoffset={ringOffset}
                className="transition-all duration-700"
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-lg font-black text-slate-900 dark:text-white tabular-nums leading-none">{avgConfidence}%</span>
              <span className="text-[9px] font-bold uppercase tracking-widest text-emerald-600 dark:text-emerald-400 mt-1">Score</span>
            </div>
          </div>
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-widest text-emerald-600 dark:text-emerald-400">
              <Target size={13} />
              <span>Avg Confidence</span>
            </div>
            <h3 className="text-lg font-extrabold text-slate-900 dark:text-white tracking-tight">Model Accuracy</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">Verified satellite analyses</p>
          </div>
        </div>

        {/* Right: Open Typographic KPIs with Left Accent Bars & Mini Waveforms */}
        <div className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-3 gap-8">

          {/* Metric 1: Detected Cyclones */}
          <div className="pl-4 border-l-2 border-sky-500 flex flex-col justify-between gap-2">
            <div className="flex items-center gap-2 text-[11px] font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest">
              <Wind size={14} className="text-sky-500" />
              <span>Detected Cyclones</span>
            </div>
            <div className="flex items-baseline gap-2.5">
              <span className="text-4xl font-black text-slate-900 dark:text-white tabular-nums tracking-tight">{detectedCyclones}</span>
              <span className="text-xs font-bold text-emerald-600 dark:text-emerald-400">This Season</span>
            </div>
            <svg className="w-28 h-5 text-sky-500/70" viewBox="0 0 112 20" fill="none">
              <path d="M2 15 Q 18 5, 34 12 T 66 8 T 98 11 L 110 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </div>

          {/* Metric 2: High Risk Areas */}
          <div className="pl-4 border-l-2 border-rose-500 flex flex-col justify-between gap-2">
            <div className="flex items-center gap-2 text-[11px] font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest">
              <ShieldAlert size={14} className="text-rose-500" />
              <span>High Risk Areas</span>
            </div>
            <div className="flex items-baseline gap-2.5">
              <span className="text-4xl font-black text-slate-900 dark:text-white tabular-nums tracking-tight">{highRisk}</span>
              <span className="text-xs font-bold text-rose-600 dark:text-rose-400">Active</span>
            </div>
            <svg className="w-28 h-5 text-rose-500/70" viewBox="0 0 112 20" fill="none">
              <path d="M2 14 Q 20 17, 36 9 T 70 12 T 96 6 L 110 8" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </div>

          {/* Metric 3: Total Scans */}
          <div className="pl-4 border-l-2 border-indigo-500 flex flex-col justify-between gap-2">
            <div className="flex items-center gap-2 text-[11px] font-bold text-slate-500 dark:text-slate-400 uppercase tracking-widest">
              <Activity size={14} className="text-indigo-500" />
              <span>Total Scans</span>
            </div>
            <div className="flex items-baseline gap-2.5">
              <span className="text-4xl font-black text-slate-900 dark:text-white tabular-nums tracking-tight">{totalScans}</span>
              <span className="text-xs font-bold text-indigo-600 dark:text-indigo-400">System Usage</span>
            </div>
            <svg className="w-28 h-5 text-indigo-500/70" viewBox="0 0 112 20" fill="none">
              <path d="M2 16 Q 22 12, 40 13 T 76 7 T 98 9 L 110 3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </div>

        </div>
      </div>

      {/* 3. Open Connected Timeline for Neural Processing Pipeline (No Boxes) */}
      <div className="pt-2 px-1">
        <div className="mb-6 flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/20 flex items-center justify-center">
            <Layers size={16} />
          </div>
          <h2 className="text-base font-extrabold text-slate-900 dark:text-white tracking-tight">Neural Processing Pipeline</h2>
        </div>

        <div className="relative">
          {/* Continuous horizontal track line on desktop */}
          <div className="hidden lg:block absolute top-7 left-[8%] right-[8%] h-0.5 bg-gradient-to-r from-sky-400/50 via-emerald-400/50 via-amber-400/50 to-rose-400/50" />

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8 relative z-10">
            {[
              { step: '01', title: 'Data Ingestion', desc: 'Satellite image upload & validation', icon: UploadCloud, ring: 'ring-sky-500/20 bg-sky-50 dark:bg-sky-950/60 text-sky-600 dark:text-sky-400 border-sky-300 dark:border-sky-700', tag: 'text-sky-600 dark:text-sky-400' },
              { step: '02', title: 'Feature Extraction', desc: 'AI detection of cyclonic patterns', icon: Target, ring: 'ring-emerald-500/20 bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600 dark:text-emerald-400 border-emerald-300 dark:border-emerald-700', tag: 'text-emerald-600 dark:text-emerald-400' },
              { step: '03', title: 'Intensity Est.', desc: 'Calculating max sustained winds', icon: Wind, ring: 'ring-amber-500/20 bg-amber-50 dark:bg-amber-950/60 text-amber-600 dark:text-amber-400 border-amber-300 dark:border-amber-700', tag: 'text-amber-600 dark:text-amber-400' },
              { step: '04', title: 'Classification', desc: 'Categorizing threat levels', icon: Gauge, ring: 'ring-rose-500/20 bg-rose-50 dark:bg-rose-950/60 text-rose-600 dark:text-rose-400 border-rose-300 dark:border-rose-700', tag: 'text-rose-600 dark:text-rose-400' },
            ].map((item, i) => (
              <div key={i} className="flex flex-col items-start lg:items-center lg:text-center group">
                <div className={`w-14 h-14 rounded-2xl border-2 ring-4 ${item.ring} flex items-center justify-center shadow-sm group-hover:scale-105 transition-transform mb-3.5`}>
                  <item.icon size={22} />
                </div>
                <span className={`text-[10px] font-black uppercase tracking-widest ${item.tag} mb-1`}>
                  Stage {item.step}
                </span>
                <h4 className="text-sm font-bold text-slate-900 dark:text-white mb-1">{item.title}</h4>
                <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed max-w-[220px]">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

    </div>
  );
};

export default HomePage;
