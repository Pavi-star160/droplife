import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { login } from "../services/auth.js";
import { useAuthStore } from "../context/store.js";
import { useNavigate, useLocation, Link } from "react-router-dom";
import { useI18n } from "../context/i18n.js";

export default function SignIn() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  // if the user is already authenticated, send them to the dashboard
  const { token, user } = useAuthStore();
  const setAuth = useAuthStore((s) => s.setAuth);
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || null;
  const { t } = useI18n();

  // if we already have a valid token+user, send them where they belong
  useEffect(() => {
    if (token && user) {
      const role = user.role;
      const target =
        role === "Donor" ? "/donor-dashboard" :
        role === "HospitalAdmin" ? "/hospital-dashboard" :
        "/centre-dashboard";
      navigate(target, { replace: true });
    }
  }, [token, user, navigate]);

  function formatErr(err) {
    if (err.response && err.response.data) {
      const d = err.response.data.detail;
      if (typeof d === 'string') return d;
      try { return JSON.stringify(d); } catch { return String(d); }
    }
    return err.message || String(err);
  }

  async function onSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    console.debug('attempting login with', form);
    try {
      const res = await login(form);
      console.debug('login response', res);
      if (!res.success) {
        throw new Error(res.message || 'Login failed');
      }
      // store authentication info
      setAuth(res.access_token, res.user);

      // decide where to send the user
      const role = res.user.role;
      // ignore any "from" route that does not match the user's role
      let target = null;
      if (from) {
        if ((role === "Donor" && from.startsWith("/donor")) ||
            (role === "HospitalAdmin" && from.startsWith("/hospital")) ||
            (role === "CentreAdmin" && from.startsWith("/centre"))) {
          target = from;
        }
      }
      if (!target) {
        target = res.redirect_url ||
                 (role === "Donor" ? "/donor-dashboard" :
                  role === "HospitalAdmin" ? "/hospital-dashboard" :
                  "/centre-dashboard");
      }
      navigate(target, { replace: true });
    } catch (err) {
      console.error('login error', err);
      setError(formatErr(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-md mx-auto px-6 py-16">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card p-8">
        <h2 className="text-2xl font-bold">{t('welcomeBack')}</h2>
        <form onSubmit={onSubmit} className="mt-6 grid gap-4">
          <input className="border rounded-btn px-4 py-3" type="email" placeholder={t('email')} value={form.email} onChange={(e)=>setForm({...form, email:e.target.value})} required />
          <input className="border rounded-btn px-4 py-3" type="password" placeholder={t('password')} value={form.password} onChange={(e)=>setForm({...form, password:e.target.value})} required />
          {error && <div className="text-red-600 text-sm">{error}</div>}
          <button type="submit" disabled={loading} className="btn-primary inline-flex items-center justify-center">
            {loading ? "…" : t('signIn')}
          </button>
        </form>
        <div className="text-sm text-slate-600 mt-4">
          New here? <Link className="text-[var(--primary)] font-semibold" to="/signup">{t('createAccount')}</Link>
        </div>
      </motion.div>
    </div>
  );
}
