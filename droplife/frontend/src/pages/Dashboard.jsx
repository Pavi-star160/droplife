import { useEffect } from "react";
import { useAuthStore } from "../context/store.js";
import { Link } from "react-router-dom";
import { Bell, Globe, Zap, Droplet, Award, MapPin, ShieldAlert, Radiation } from "lucide-react";
import { motion } from "framer-motion";
import { getNearbyDonors, getMyRequests, updateRequestStatus } from "../services/requests.js";
import { useState } from "react";
import { useI18n } from "../context/i18n.js";
import api from "../services/api.js";

export default function Dashboard() {
  const { user } = useAuthStore();
  const [donors, setDonors] = useState([]);
  const [language, setLanguage] = useState("EN");
  const { t, setLang } = useI18n();
  const [disaster, setDisaster] = useState(false);
  const [requests, setRequests] = useState([]);

  useEffect(() => {
    getNearbyDonors().then(r => setDonors(r.donors)).catch(()=>{});
    api.get("/disaster_status").then(r=> setDisaster(r.data.active)).catch(()=>{});
    getMyRequests().then(r=> setRequests(r.requests)).catch(()=>{});
  }, []);

  return (
    <div className="max-w-6xl mx-auto px-6 py-10 grid gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Hello, {user?.name || "Hero"}</h2>
          <div className="text-slate-600">Stay ready to save a life today.</div>
        </div>
        <div className="flex items-center gap-3">
          <button className="relative p-2 rounded-full hover:bg-secondary">
            <Bell size={18} />
            <span className="absolute -top-1 -right-1 inline-flex h-2 w-2 rounded-full bg-[var(--primary)]"></span>
          </button>
          <div className="inline-flex items-center gap-2 border rounded-btn px-3 py-2">
            <Globe size={16} />
            <select value={language} onChange={(e)=>{ setLanguage(e.target.value); setLang(e.target.value.toLowerCase()==='en'?'en':'ta'); }} className="outline-none bg-transparent">
              <option>EN</option>
              <option>TA</option>
            </select>
          </div>
        </div>
      </div>

      {disaster && (
        <div className="rounded-card p-4 bg-red-50 border border-red-200 text-red-700">
          {t('disasterBanner')}
        </div>
      )}

      <div className="grid md:grid-cols-3 gap-6">
        <motion.div whileHover={{ y: -4 }} className="glass p-6 rounded-card shadow-soft">
          <div className="text-slate-600">AI Priority</div>
          <div className="text-3xl font-extrabold mt-2">Transparent Triage</div>
          <Link to="/ai-priority" className="text-[var(--primary)] font-semibold mt-3 inline-block">View</Link>
        </motion.div>
        <motion.div whileHover={{ y: -4 }} className="glass p-6 rounded-card shadow-soft">
          <div className="text-slate-600">Nearby Donors</div>
          <div className="mt-2">
            {donors.slice(0,3).map((d,i)=>(
              <div key={i} className="flex items-center justify-between text-sm py-1">
                <span className="inline-flex items-center gap-2"><MapPin size={14}/> {d.name}</span>
                <span className="font-semibold">{d.blood_group} • {d.distance_km}km</span>
              </div>
            ))}
          </div>
          <Link to="/create-request" className="text-[var(--primary)] font-semibold mt-3 inline-block">Ping Donors</Link>
        </motion.div>
        <motion.div whileHover={{ y: -4 }} className="glass p-6 rounded-card shadow-soft">
          <div className="text-slate-600">Reward Points</div>
          <div className="text-3xl font-extrabold mt-2">{user?.points ?? 0}</div>
          <Link to="/rewards" className="text-[var(--primary)] font-semibold mt-3 inline-block">Rewards</Link>
        </motion.div>
      </div>

      <div className="grid md:grid-cols-4 gap-4">
        <Feature to="/create-request" icon={<Droplet />} label="Request Blood" />
        <Feature to="/rewards" icon={<Award />} label="Donate" />
        <Feature to="/ai-priority" icon={<ShieldAlert />} label="Rare Blood Alert" />
        <Feature to="/disaster-mode" icon={<Radiation />} label="Disaster Mode" />
      </div>

      <Link to="/create-request" className="btn-primary inline-flex items-center gap-2 self-start">
        <Zap size={18}/> Emergency Request
      </Link>

      <div className="card p-6">
        <div className="font-semibold mb-2">My Requests</div>
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500">
                <th className="py-2">ID</th>
                <th className="py-2">Blood</th>
                <th className="py-2">Units</th>
                <th className="py-2">Hospital</th>
                <th className="py-2">Status</th>
                <th className="py-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {requests.map((r)=>(
                <tr key={r.id} className="border-t">
                  <td className="py-2">{r.id}</td>
                  <td className="py-2">{r.blood_group}</td>
                  <td className="py-2">{r.units}</td>
                  <td className="py-2">{r.hospital}</td>
                  <td className="py-2">{r.status}</td>
                  <td className="py-2">
                    <button onClick={async ()=>{ const nr = await updateRequestStatus(r.id, r.status === 'PENDING' ? 'APPROVED' : 'COMPLETED'); setRequests(reqs=> reqs.map(x=> x.id===nr.id?nr:x)); }} className="px-3 py-1 rounded-btn border hover:bg-secondary">
                      {r.status === 'PENDING' ? 'Approve' : 'Complete'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function Feature({ to, icon, label }) {
  return (
    <motion.div whileHover={{ y: -3 }} className="card p-5 text-center">
      <div className="flex items-center justify-center text-[var(--primary)]">{icon}</div>
      <Link to={to} className="font-semibold mt-2 inline-block hover:text-[var(--primary)]">{label}</Link>
    </motion.div>
  );
}
