export default function MetricCard({ title, value, subtitle, icon: Icon }) {
  return (
    <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-start justify-between">
      <div>
        <div className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {title}
        </div>
        <div className="text-2xl font-bold mt-1.5 text-slate-900 dark:text-white">{value}</div>
        {subtitle && (
          <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">{subtitle}</div>
        )}
      </div>
      {Icon && (
        <div className="p-2.5 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
          <Icon className="h-5 w-5" />
        </div>
      )}
    </div>
  );
}
