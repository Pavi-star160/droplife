import { useState } from "react";
import { motion } from "framer-motion";
import { createBloodRequest } from "../services/requests.js";
import { useAuthStore } from "../context/store.js";

export default function CreateRequest() {
  const [form, setForm] = useState({ blood_group: "O+", units: 1, hospital: "", location: "", emergency_level: "Normal" });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const setLastAI = useAuthStore(s => s.setLastAI);

  async function onSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setResult(null);
    try {
      const res = await createBloodRequest({ ...form, units: Number(form.units) });
      setResult(res.ai);
      setLastAI(res.ai);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto px-6 py-10">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card p-8">
        <h2 className="text-2xl font-bold">Create Blood Request</h2>
        <form onSubmit={onSubmit} className="grid md:grid-cols-2 gap-4 mt-6">
          <div>
            <label className="text-sm text-slate-600">Blood Group</label>
            <select className="border rounded-btn px-4 py-3 w-full" value={form.blood_group} onChange={(e)=>setForm({...form, blood_group:e.target.value})}>
              {["O+","O-","A+","A-","B+","B-","AB+","AB-"].map(bg=><option key={bg}>{bg}</option>)}
            </select>
          </div>
          <div>
            <label className="text-sm text-slate-600">Units</label>
            <input type="number" min="1" className="border rounded-btn px-4 py-3 w-full" value={form.units} onChange={(e)=>setForm({...form, units:e.target.value})}/>
          </div>
          <div className="md:col-span-2">
            <label className="text-sm text-slate-600">Hospital</label>
            <input className="border rounded-btn px-4 py-3 w-full" value={form.hospital} onChange={(e)=>setForm({...form, hospital:e.target.value})}/>
          </div>
          <div className="md:col-span-2">
            <label className="text-sm text-slate-600">Location</label>
            <input className="border rounded-btn px-4 py-3 w-full" value={form.location} onChange={(e)=>setForm({...form, location:e.target.value})}/>
          </div>
          <div className="md:col-span-2">
            <label className="text-sm text-slate-600">Emergency Level</label>
            <div className="inline-flex items-center gap-3 mt-1">
              {["Normal", "Critical"].map(l => (
                <label key={l} className={`px-4 py-2 rounded-btn border cursor-pointer ${form.emergency_level===l ? "bg-secondary border-[var(--primary)]" : ""}`}>
                  <input type="radio" name="level" className="mr-2" checked={form.emergency_level===l} onChange={()=>setForm({...form, emergency_level:l})}/>
                  {l}
                </label>
              ))}
            </div>
          </div>
          <div className="md:col-span-2">
            <button type="submit" disabled={loading} className="btn-primary">
              {loading ? "Submitting..." : "Submit Request"}
            </button>
          </div>
        </form>
        {result && (
          <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="mt-6 p-5 rounded-card bg-secondary">
            <div className="font-semibold">AI Result</div>
            <div className="text-slate-700 mt-1">Level: <span className="font-bold">{result.level}</span></div>
            <div className="text-slate-700">Priority Score: <span className="font-bold">{result.priority_score}</span></div>
          </motion.div>
        )}
      </motion.div>
    </div>
  );
}
