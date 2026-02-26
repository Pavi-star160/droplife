import { useState } from "react";
import { motion } from "framer-motion";
import { login } from "../services/auth.js";
import { useAuthStore } from "../context/store.js";
import { useNavigate, useLocation, Link } from "react-router-dom";
import { useI18n } from "../context/i18n.js";

export default function SignIn() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const setAuth = useAuthStore((s) => s.setAuth);
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || null;
  const { t } = useI18n();

  async function onSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await login(form);
      setAuth(res.access_token, res.user);
      const role = res.user.role;
      const target = from || (role === "Donor" ? "/donor-dashboard" : role === "HospitalAdmin" ? "/hospital-dashboard" : "/centre-dashboard");
      navigate(target, { replace: true });
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed");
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
