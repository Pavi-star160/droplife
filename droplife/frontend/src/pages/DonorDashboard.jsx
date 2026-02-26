import { useEffect, useState } from "react";
import { useAuthStore } from "../context/store.js";
import { motion } from "framer-motion";
import { getProfile } from "../services/auth.js";
import api, { wsUrl } from "../services/api.js";
import { getDonorEmergencyRequests } from "../services/requests.js";
import { useEffect as useEffect2 } from "react";

export default function DonorDashboard() {
  const { user, setAuth } = useAuthStore();
  const [available, setAvailable] = useState(!!user?.availability_status);
  const [requests, setRequests] = useState([]);
  const [emergencyRequests, setEmergencyRequests] = useState([]);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  const [wsConnected, setWsConnected] = useState(false);
  const [loading, setLoading] = useState(false);

  // Fetch requests and history on component mount and when availability changes
  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const reqRes = await getDonorRequests();
        setRequests(reqRes?.requests || []);
      } catch (err) {
        console.error("Error fetching requests:", err);
        setError("Unable to load requests. Check backend connection.");
        setRequests([]);
      }
      
      try {
        const emergRes = await getDonorEmergencyRequests();
        setEmergencyRequests(emergRes?.requests || []);
      } catch (err) {
        console.error("Error fetching emergency requests:", err);
        setError(prev=>prev||"Unable to load emergency alerts.");
        setEmergencyRequests([]);
      }
      
      try {
        const histRes = await api.get("/donor/history");
        setHistory(histRes.data?.items || []);
      } catch (err) {
        console.error("Error fetching history:", err);
        setError(prev=>prev||"Unable to load donation history.");
        setHistory([]);
      }
      setLoading(false);
    };
    fetchData();
  }, [available, user?.blood_group]);

  useEffect2(() => {
    const token = localStorage.getItem("dl_token");
    if (!token) return;
    const ws = new WebSocket(`${wsUrl()}?token=${token}`);
    ws.onopen = () => setWsConnected(true);
    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        if (msg.type === "new_request") {
          setRequests(prev => {
            const exists = prev.some(p => p.id === msg.request.id);
            return exists ? prev : [msg.request, ...prev];
          });
        }
      } catch {}
    };
    ws.onclose = () => setWsConnected(false);
    return () => ws.close();
  }, []);

  // Fallback polling while available to ensure requests appear even if WS was missed
  useEffect2(() => {
    if (!available || !user?.blood_group) return;
    const id = setInterval(() => {
      api.get("/donor/requests").then(r => setRequests(r.data.requests || [])).catch(()=>{});
    }, 15000);
    return () => clearInterval(id);
  }, [available, user?.blood_group]);
  async function toggleAvailability() {
    const r = await api.post("/donor/availability", { available: !available });
    setAvailable(!!r.data.availability_status);
    const p = await getProfile();
    setAuth(localStorage.getItem("dl_token"), p);
  }

  async function respond(id, response) {
    try {
      const r = await api.post("/donor/respond", { request_id: id, response });
      // update both emergencyRequests and requests lists when a single request is returned
      setRequests(reqs => reqs.map(x => x.id === id ? r.data : x));
      setEmergencyRequests(es => es.map(x => x.id === id ? r.data : x));
    } catch (err) {
      console.error('Respond error', err);
    }
  }

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 grid gap-6" style={{"--primary":"#2E7D32"}}>
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Donor Dashboard</h2>
          <div className="text-slate-600">Blood Group: <span className="font-semibold">{user?.blood_group || '—'}</span></div>
        </div>
        <button onClick={toggleAvailability} className={`px-4 py-2 rounded-btn border ${available?'bg-green-50 border-green-400 text-green-700':'bg-slate-100'}`}>
          {available ? "Available" : "Not Available"}
        </button>
      </div>

      {user?.blood_group && !available && (
        <div className="rounded-card p-4 bg-blue-50 border border-blue-300 text-blue-800">
          You are currently marked as "Not Available". Click the "Available" button above to start receiving blood requests matching your {user?.blood_group} blood type.
        </div>
      )}

      {loading && (
        <div className="rounded-card p-4 bg-white border border-slate-200 text-slate-500">
          Loading requests...
        </div>
      )}
      {error && (
        <div className="rounded-card p-4 bg-red-50 border border-red-300 text-red-800">
          {error}
        </div>
      )}

      {emergencyRequests && emergencyRequests.length > 0 && (
        <div className="rounded-card p-4 bg-red-50 border-2 border-red-500 text-red-800">
          🚨 <strong>CRITICAL:</strong> {emergencyRequests.length} emergency blood request(s) waiting for your {user?.blood_group} blood type!
        </div>
      )}

      {available && user?.blood_group && requests.length > 0 && (
        <div className="rounded-card p-4 bg-yellow-50 border border-yellow-300 text-yellow-800">
          Emergency Blood Required — matching requests available
        </div>
      )}

      {available && user?.blood_group && requests.length === 0 && emergencyRequests.length === 0 && (
        <div className="rounded-card p-4 bg-slate-50 border border-slate-300 text-slate-600">
          You are available for donations. Waiting for {user?.blood_group} blood requests...
        </div>
      )}

      {emergencyRequests && emergencyRequests.length > 0 && (
        <motion.div className="card p-6 border-2 border-red-500">
          <div className="font-semibold mb-2 text-red-600">🚨 EMERGENCY REQUESTS (Highest Priority)</div>
          <div className="grid gap-3">
            {emergencyRequests.map(r => (
              <div key={r.id} className="border-2 border-red-300 rounded-card p-4 flex items-center justify-between bg-red-50">
                <div>
                  <div className="font-semibold text-red-700">{r.blood_group} • {r.units} units</div>
                  <div className="text-sm text-slate-600">{r.hospital} • {r.location}</div>
                  <div className="text-xs text-slate-500 mt-1">Priority: <span className="font-bold text-red-600">{r.emergency_level}</span></div>
                  <div className="text-xs text-slate-500">Status: {r.status}</div>
                </div>
                <div className="flex items-center gap-2">
                  <button onClick={()=>respond(r.id, "Accepted")} className="px-3 py-2 rounded-btn border-2 border-green-500 bg-green-50 text-green-700 font-semibold hover:bg-green-100">✓ Available</button>
                  <button onClick={()=>respond(r.id, "NOT_AVAILABLE")} className="px-3 py-2 rounded-btn border hover:bg-secondary">✗ Not Available</button>
                </div>
              </div>
            ))}
          </div>
        </motion.div>
      )}

      <motion.div className="card p-6">
        <div className="font-semibold mb-2">All Matching Requests</div>
        <div className="grid gap-3">
          {requests.length === 0 && <div className="text-sm text-slate-500">No matching requests</div>}
          {requests.map(r => (
            <div key={r.id} className="border rounded-card p-4 flex items-center justify-between">
              <div>
                <div className="font-semibold">{r.blood_group} • {r.units} units</div>
                <div className="text-sm text-slate-600">{r.hospital} • {r.location}</div>
                <div className="text-xs text-slate-500 mt-1">Priority: {r.emergency_level}</div>
                <div className="text-xs text-slate-500">Status: {r.status}</div>
              </div>
              <div className="flex items-center gap-2">
                <button onClick={()=>respond(r.id, "Accepted")} className="px-3 py-2 rounded-btn border hover:bg-secondary">Available</button>
                <button onClick={()=>respond(r.id, "NOT_AVAILABLE")} className="px-3 py-2 rounded-btn border hover:bg-secondary">Not Available</button>
              </div>
            </div>
          ))}
        </div>
      </motion.div>

      <motion.div className="card p-6">
        <div className="font-semibold">Reward Points</div>
        <div className="text-4xl font-extrabold mt-2">{user?.points ?? 0}</div>
      </motion.div>

      <motion.div className="card p-6">
        <div className="font-semibold mb-2">Profile</div>
        <ProfileEditor user={user} onSaved={async (updated)=>{ 
          if (updated) { 
            setAuth(localStorage.getItem('dl_token'), updated); 
          } else { 
            const p = await getProfile(); 
            setAuth(localStorage.getItem('dl_token'), p); 
          }
        }} />
      </motion.div>

      <motion.div className="card p-6">
        <div className="font-semibold mb-2">Donation History</div>
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead><tr className="text-left text-slate-500"><th className="py-2">Date</th><th>Hospital</th><th>Blood</th><th>Units</th></tr></thead>
            <tbody>
              {history.map(h=>(
                <tr key={h.id} className="border-t">
                  <td className="py-2">{h.created_at || '—'}</td>
                  <td>{h.hospital_name}</td>
                  <td>{h.blood_group || user?.blood_group || '—'}</td>
                  <td>{h.units}</td>
                </tr>
              ))}
              {history.length===0 && <tr><td colSpan="4" className="py-3 text-slate-500">No donations yet</td></tr>}
            </tbody>
          </table>
        </div>
      </motion.div>
    </div>
  );
}

function ProfileEditor({ user, onSaved }) {
  const [form, setForm] = useState({
    name: user?.name || "",
    phone: user?.phone || "",
    phone_number: user?.phone_number || "",
    age: user?.age || "",
    health_issues: user?.health_issues || "",
    weight: user?.weight || "",
    blood_group: user?.blood_group || "",
    location: user?.location || ""
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  async function save() {
    setSaving(true);
    setError("");
    try {
      const res = await api.put("/profile", form);
      onSaved && onSaved(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || 'Save failed')
    } finally {
      setSaving(false);
    }
  }
  return (
    <div className="grid gap-3 md:grid-cols-4">
      <input className="border rounded-btn px-3 py-2" value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="Name"/>
      <input className="border rounded-btn px-3 py-2" value={form.phone} onChange={e=>setForm({...form,phone:e.target.value})} placeholder="Phone (local)"/>
      <input className="border rounded-btn px-3 py-2" value={form.phone_number} onChange={e=>setForm({...form,phone_number:e.target.value})} placeholder="Phone (international e.g. +911234567890)"/>
      {user?.role === "Donor" && (
        <>
          <input className="border rounded-btn px-3 py-2" type="number" value={form.age} onChange={e=>setForm({...form,age:parseInt(e.target.value||0)})} placeholder="Age"/>
          <input className="border rounded-btn px-3 py-2" type="number" value={form.weight} onChange={e=>setForm({...form,weight:parseFloat(e.target.value||0)})} placeholder="Weight (kg)"/>
          <input className="border rounded-btn px-3 py-2" value={form.health_issues} onChange={e=>setForm({...form,health_issues:e.target.value})} placeholder="Health issues (optional)"/>
          <select className="border rounded-btn px-3 py-2" value={form.blood_group} onChange={e=>setForm({...form,blood_group:e.target.value})}>
            <option value="">Blood Group</option>
            {["O+","O-","A+","A-","B+","B-","AB+","AB-"].map(bg=><option key={bg}>{bg}</option>)}
          </select>
        </>
      )}
      <input className="border rounded-btn px-3 py-2" value={form.location} onChange={e=>setForm({...form,location:e.target.value})} placeholder="Location"/>
      <div className="md:col-span-4">
        <button onClick={save} disabled={saving} className="btn-primary">{saving?'Saving…':'Save Profile'}</button>
      </div>
      {error && <div className="md:col-span-4 text-red-600 text-sm">{error}</div>}
    </div>
  );
}
