import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import api from "../services/api.js";
import { Link } from "react-router-dom";
import { useEffect as useEffect2 } from "react";

export default function HospitalDashboard() {
  const [form, setForm] = useState({ blood_group: "O+", units_required: 1, hospital: "", location: "", emergency_level: "Normal" });
  const [requests, setRequests] = useState([]);
  const [disaster, setDisaster] = useState(false);
  const [notice, setNotice] = useState("");

  function load() {
    api.get("/my_requests").then(r=> setRequests(r.data.requests)).catch(()=>{});
    api.get("/disaster_status").then(r=> setDisaster(r.data.active)).catch(()=>{});
  }
  useEffect(load, []);
  useEffect2(() => {
    const token = localStorage.getItem("dl_token");
    if (!token) return;
    const ws = new WebSocket(`ws://localhost:8000/ws?token=${token}`);
    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        if (msg.type === "donor_response") {
          load();
        }
      } catch {}
    };
    return () => ws.close();
  }, []);

  async function create(e) {
    e.preventDefault();
    setNotice("");
    const res = await api.post("/emergency-request", form);
    if (res?.data?.matched_count === 0) {
      setNotice("No available donors currently.");
    }
    load();
  }
  async function setStatus(id, status) {
    await api.post("/request_status", { request_id: id, status });
    load();
  }
  async function toggleDisaster() {
    const r = await api.post("/disaster_activate", { active: !disaster });
    setDisaster(r.data.active);
  }

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 grid gap-6" style={{"--primary":"#B71C1C"}}>
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Hospital Admin</h2>
        <button onClick={toggleDisaster} className={`px-4 py-2 rounded-btn border ${disaster?'bg-red-50 border-red-400 text-red-700':'bg-slate-100'}`}>{disaster?"Disaster: ON":"Disaster: OFF"}</button>
      </div>
      <motion.div className="card p-6">
        <div className="font-semibold mb-2">Create Emergency Request</div>
        {notice && <div className="mb-3 rounded-card p-3 bg-yellow-50 border border-yellow-300 text-yellow-800">{notice}</div>}
        <form onSubmit={create} className="grid md:grid-cols-5 gap-3">
          <select className="border rounded-btn px-3 py-2" value={form.blood_group} onChange={e=>setForm({...form,blood_group:e.target.value})}>{["O+","O-","A+","A-","B+","B-","AB+","AB-"].map(bg=><option key={bg}>{bg}</option>)}</select>
          <input type="number" min="1" className="border rounded-btn px-3 py-2" value={form.units_required} onChange={e=>setForm({...form,units_required:e.target.value})} />
          <input className="border rounded-btn px-3 py-2" placeholder="Hospital" value={form.hospital} onChange={e=>setForm({...form,hospital:e.target.value})}/>
          <input className="border rounded-btn px-3 py-2" placeholder="Location" value={form.location} onChange={e=>setForm({...form,location:e.target.value})}/>
          <select className="border rounded-btn px-3 py-2" value={form.emergency_level} onChange={e=>setForm({...form,emergency_level:e.target.value})}><option>Normal</option><option>Critical</option></select>
          <div className="md:col-span-5">
            <button className="btn-primary">Create</button>
          </div>
        </form>
      </motion.div>

      <motion.div className="card p-6">
        <div className="font-semibold mb-2">All Requests</div>
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead><tr className="text-left text-slate-500"><th className="py-2">ID</th><th>Blood</th><th>Units</th><th>Status</th><th>Donor</th><th>Actions</th></tr></thead>
            <tbody>
              {requests.map(r=>(
                <tr key={r.id} className="border-t">
                  <td className="py-2">{r.id}</td>
                  <td>{r.blood_group}</td>
                  <td>{r.units}</td>
                  <td>{r.status}</td>
                  <td>{r.donor_id || '—'} {r.donor_response ? `(${r.donor_response})` : ''}</td>
                  <td className="py-2 flex gap-2">
                    <button onClick={()=>setStatus(r.id,"APPROVED")} className="px-3 py-1 rounded-btn border">Approve</button>
                    <button onClick={()=>setStatus(r.id,"REJECTED")} className="px-3 py-1 rounded-btn border">Reject</button>
                    <button onClick={()=>api.post('/hospital/complete',{request_id:r.id,status:'COMPLETED'}).then(load)} className="px-3 py-1 rounded-btn border">Complete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </motion.div>
    </div>
  );
}
