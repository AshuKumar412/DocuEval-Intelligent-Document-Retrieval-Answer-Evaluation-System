import { useEffect, useState } from 'react';
import { Save, LogOut, Sun, Moon, User } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { settingsService } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { SEARCH_MODES } from '../utils/labels';

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [defaultStrategy, setDefaultStrategy] = useState('hybrid_rerank');
  const [defaultTopK, setDefaultTopK] = useState(5);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    settingsService
      .get()
      .then((data) => {
        if (data?.default_retrieval_strategy) {
          setDefaultStrategy(data.default_retrieval_strategy);
        }
        if (data?.default_top_k) {
          setDefaultTopK(data.default_top_k);
        }
      })
      .catch((err) => toast.error(err.message))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await settingsService.update({
        default_retrieval_strategy: defaultStrategy,
        default_top_k: Number(defaultTopK),
      });
      setDefaultStrategy(updated.default_retrieval_strategy);
      setDefaultTopK(updated.default_top_k);
      toast.success('Preferences saved');
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Manage your profile, appearance, and document search preferences.
        </p>
      </div>

      {/* Account Profile */}
      <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-base flex items-center gap-2">
            <User className="h-4 w-4 text-indigo-500" /> Account Information
          </h2>
          <button
            type="button"
            onClick={handleLogout}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg border border-rose-200 dark:border-rose-800 text-rose-600 dark:text-rose-400 text-xs font-medium hover:bg-rose-50 dark:hover:bg-rose-950/40"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div>
            <div className="text-xs text-slate-500">Full Name</div>
            <div className="font-medium mt-0.5">{user?.full_name || '—'}</div>
          </div>
          <div>
            <div className="text-xs text-slate-500">Email Address</div>
            <div className="font-medium mt-0.5">{user?.email || '—'}</div>
          </div>
        </div>
      </div>

      {/* Appearance */}
      <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
        <div>
          <h2 className="font-semibold text-base">Theme Preference</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Switch between light and dark workspace themes.
          </p>
        </div>
        <button
          type="button"
          onClick={toggleTheme}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-sm font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          {theme === 'dark' ? (
            <>
              <Sun className="h-4 w-4 text-amber-500" /> Light Mode
            </>
          ) : (
            <>
              <Moon className="h-4 w-4 text-indigo-500" /> Dark Mode
            </>
          )}
        </button>
      </div>

      {/* Document & Search Preferences */}
      <form
        onSubmit={handleSave}
        className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-5"
      >
        <div>
          <h2 className="font-semibold text-base">Document &amp; Search Preferences</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Choose your default search mode and how many supporting passages to review.
          </p>
        </div>

        {loading ? (
          <p className="text-sm text-slate-500">Loading preferences...</p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="pref-mode" className="block text-xs font-medium text-slate-500 mb-1">
                Default Search Mode
              </label>
              <select
                id="pref-mode"
                value={defaultStrategy}
                onChange={(e) => setDefaultStrategy(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
              >
                {SEARCH_MODES.map((m) => (
                  <option key={m.value} value={m.value}>
                    {m.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="pref-topk" className="block text-xs font-medium text-slate-500 mb-1">
                Sources per Answer
              </label>
              <input
                id="pref-topk"
                type="number"
                min="1"
                max="20"
                value={defaultTopK}
                onChange={(e) => setDefaultTopK(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
              />
            </div>
          </div>
        )}

        <button
          type="submit"
          disabled={saving || loading}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
        >
          <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Preferences'}
        </button>
      </form>
    </div>
  );
}
