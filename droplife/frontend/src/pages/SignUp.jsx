import { useState } from "react";
import { motion } from "framer-motion";
import { signup } from "../services/auth.js";
import { useAuthStore } from "../context/store.js";
import { useI18n } from "../context/i18n.js";
import { useNavigate } from "react-router-dom";

export default function SignUp() {
  const [form, setForm] = useState({ name: "", email: "", phone: "", password: "", role: "Donor", blood_group: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const setAuth = useAuthStore((s) => s.setAuth);
  const navigate = useNavigate();
  const { t } = useI18n();

  async function onSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await signup(form);
      setAuth(res.access_token, res.user);
      const role = res.user.role;
      const target = role === "Donor" ? "/donor-dashboard" : role === "HospitalAdmin" ? "/hospital-dashboard" : "/centre-dashboard";
      navigate(target);
    } catch (err) {
      setError(err.response?.data?.detail || "Sign up failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-md mx-auto px-6 py-16">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card p-8">
        <h2 className="text-2xl font-bold">{t('createAccount')}</h2>
        <form onSubmit={onSubmit} className="mt-6 grid gap-4">
          <input className="border rounded-btn px-4 py-3" placeholder={t('fullName')} value={form.name} onChange={(e)=>setForm({...form, name:e.target.value})} required />
          <input className="border rounded-btn px-4 py-3" type="email" placeholder={t('email')} value={form.email} onChange={(e)=>setForm({...form, email:e.target.value})} required />
          <input className="border rounded-btn px-4 py-3" placeholder={t('phone')} value={form.phone} onChange={(e)=>setForm({...form, phone:e.target.value})} required />
          <input className="border rounded-btn px-4 py-3" type="password" placeholder={t('password')} value={form.password} onChange={(e)=>setForm({...form, password:e.target.value})} required />
          <select className="border rounded-btn px-4 py-3" value={form.role} onChange={(e)=>setForm({...form, role:e.target.value})}>
            <option value="Donor">{t('donor')}</option>
            <option value="HospitalAdmin">Hospital Admin</option>
            <option value="CentreAdmin">Blood Centre Admin</option>
          </select>
          {form.role === "Donor" && (
            <select className="border rounded-btn px-4 py-3" value={form.blood_group} onChange={(e)=>setForm({...form, blood_group:e.target.value})} required>
              <option value="">Select Blood Group</option>
              {["O+","O-","A+","A-","B+","B-","AB+","AB-"].map(bg=><option key={bg}>{bg}</option>)}
            </select>
          )}
          {error && <div className="text-red-600 text-sm">{error}</div>}
          
          <button type="submit" disabled={loading} className="btn-primary inline-flex items-center justify-center transition-transform">
            {loading ? "…" : t('signUp')}
          </button>
        </form>
      </motion.div>
    </div>
  );
}
