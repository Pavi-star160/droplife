import { useState } from "react";
import { motion } from "framer-motion";
import { triggerDisasterMode, getDisasterStatus, setDisasterActive } from "../services/requests.js";
import { useEffect } from "react";

export default function DisasterMode() {
  const [form, setForm] = useState({ region: "", message: "" });
  const [loading, setLoading] = useState(false);
  const [resp, setResp] = useState(null);
  const [active, setActive] = useState(false);
  useEffect(()=>{ getDisasterStatus().then(r=> setActive(r.active)).catch(()=>{}); },[]);
  async function onSubmit(e) {
    e.preventDefault();
    setLoading(true);
    try {
      const r = await triggerDisasterMode(form);
      setResp(r);
    } finally {
      setLoading(false);
    }
  }
  async function toggleMode() {
    const r = await setDisasterActive(!active);
    setActive(r.active);
  }
  return (
    <div className="max-w-3xl mx-auto px-6 py-10">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card p-8">
        <h2 className="text-2xl font-bold">Disaster Mode</h2>
        <div className="mt-2 inline-flex items-center gap-3">
          <span className={`px-3 py-1 rounded-full text-sm ${active?'bg-red-100 text-red-700':'bg-slate-100 text-slate-700'}`}>{active ? 'ACTIVE' : 'INACTIVE'}</span>
          <button onClick={toggleMode} className="px-3 py-2 rounded-btn border hover:bg-secondary">
            {active ? 'Deactivate' : 'Activate'}
          </button>
        </div>
        <p className="text-slate-600 mt-1">Broadcast urgent requests to all nearby donors in a region.</p>
        <form onSubmit={onSubmit} className="grid gap-4 mt-6">
          <input className="border rounded-btn px-4 py-3" placeholder="Region (e.g., Downtown)" value={form.region} onChange={(e)=>setForm({...form, region:e.target.value})} required />
          <textarea className="border rounded-btn px-4 py-3" placeholder="Message" rows="4" value={form.message} onChange={(e)=>setForm({...form, message:e.target.value})} required />
          <button type="submit" disabled={loading} className="btn-primary">
            {loading ? "Sending..." : "Trigger Disaster Mode"}
          </button>
        </form>
        {resp && (
          <div className="mt-6">
            <div className="font-semibold">Notified Donors</div>
            <div className="mt-2 grid md:grid-cols-3 gap-3">
              {resp.donors.map((d,i)=>(
                <div key={i} className="card p-4">
                  <div className="font-semibold">{d.name}</div>
                  <div className="text-sm text-slate-600">{d.blood_group} • {d.distance_km}km</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </motion.div>
    </div>
  );
}
