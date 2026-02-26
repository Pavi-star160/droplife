import { useState } from "react";
import { motion } from "framer-motion";
import { signup } from "../services/auth.js";
import { useAuthStore } from "../context/store.js";
import { useI18n } from "../context/i18n.js";
import { useNavigate } from "react-router-dom";

export default function SignUp({ defaultRole }) {
  const params = new URLSearchParams(window.location.search);
  const queryRole = params.get('role') || undefined;
  const initialRole = defaultRole || queryRole || undefined;
  const [form, setForm] = useState({ name: "", email: "", phone: "", phone_number: "", age: "", health_issues: "", weight: "", location: "", password: "", role: initialRole || "Donor", blood_group: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const setAuth = useAuthStore((s) => s.setAuth);
  const navigate = useNavigate();
  const { t } = useI18n();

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
    try {
      // build payload, excluding empty optional fields
      const payload = { ...form };
      if (!payload.age || payload.age === "") delete payload.age;
      if (!payload.weight || payload.weight === "") delete payload.weight;
      if (!payload.health_issues || payload.health_issues === "") delete payload.health_issues;
      // convert age and weight to numbers if present
      if (payload.age) payload.age = parseInt(payload.age, 10);
      if (payload.weight) payload.weight = parseFloat(payload.weight);
      // location is required for admins; if it's empty and role is admin we'll let backend
      // validation raise an error which will be surfaced to the user
      
      const res = await signup(payload);
      // after signup, forward user to sign in so they can authenticate
      navigate('/signin');
    } catch (err) {
      setError(formatErr(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-md mx-auto px-6 py-16">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card p-8">
        <h2 className="text-2xl font-bold">{t('createAccount')}</h2>
        <form onSubmit={onSubmit} className="mt-6 grid gap-4">
          <input className="border rounded-btn px-4 py-3" placeholder={
            form.role=== 'HospitalAdmin' ? 'Hospital Name' : form.role==='CentreAdmin' ? 'Centre Name' : t('fullName')
          } value={form.name} onChange={(e)=>setForm({...form, name:e.target.value})} required />
          <input className="border rounded-btn px-4 py-3" type="email" placeholder={t('email')} value={form.email} onChange={(e)=>setForm({...form, email:e.target.value})} required />
          <input className="border rounded-btn px-4 py-3" placeholder={t('phone')} value={form.phone} onChange={(e)=>setForm({...form, phone:e.target.value})} required />
          {form.role === "Donor" && (
            <>
              <input className="border rounded-btn px-4 py-3" placeholder="Phone (international e.g. +911234567890)" value={form.phone_number} onChange={(e)=>setForm({...form, phone_number:e.target.value})} />
              <input className="border rounded-btn px-4 py-3" placeholder="Age" type="number" value={form.age} onChange={(e)=>setForm({...form, age:e.target.value})} />
              <input className="border rounded-btn px-4 py-3" placeholder="Weight (kg)" type="number" value={form.weight} onChange={(e)=>setForm({...form, weight:e.target.value})} />
              <input className="border rounded-btn px-4 py-3" placeholder="Health issues (optional)" value={form.health_issues} onChange={(e)=>setForm({...form, health_issues:e.target.value})} />
            </>
          )}
          {/* location is required for admins, optional for donors */}
          <input
            className="border rounded-btn px-4 py-3"
            placeholder={form.role === 'Donor' ? 'Location (optional)' : 'Location'}
            value={form.location}
            onChange={(e) => setForm({ ...form, location: e.target.value })}
            required={form.role !== 'Donor'}
          />
          <input className="border rounded-btn px-4 py-3" type="password" placeholder={t('password')} value={form.password} onChange={(e)=>setForm({...form, password:e.target.value})} required />
          {!initialRole && !defaultRole && (
            <select className="border rounded-btn px-4 py-3" value={form.role} onChange={(e)=>setForm({...form, role:e.target.value})}>
              <option value="Donor">{t('donor')}</option>
              <option value="HospitalAdmin">Hospital Admin</option>
              <option value="CentreAdmin">Blood Centre Admin</option>
            </select>
          )}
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
