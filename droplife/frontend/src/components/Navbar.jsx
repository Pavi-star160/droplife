import { Link, useLocation, useNavigate } from "react-router-dom";
import { HeartPulse, Bell, LogOut } from "lucide-react";
import { motion } from "framer-motion";
import { useAuthStore } from "../context/store.js";
import { useI18n } from "../context/i18n.js";
import { useEffect, useState } from "react";
import { getNotifications, markNotificationsRead } from "../services/requests.js";

export default function Navbar() {
  const { user, token, logout } = useAuthStore();
  const location = useLocation();
  const navigate = useNavigate();
  const { lang, setLang, t } = useI18n();
  const [unread, setUnread] = useState(0);
  useEffect(()=>{
    if (!token) return;
    const load = ()=> getNotifications().then(r=> setUnread(r.unread_count)).catch(()=>{});
    load();
    const id = setInterval(load, 15000);
    return ()=> clearInterval(id);
  }, [token]);
  async function openNotifications() {
    await markNotificationsRead();
    setUnread(0);
    // Optionally navigate to a notifications page in future
  }

  return (
    <nav className="sticky top-0 z-40 bg-white/80 backdrop-blur border-b border-slate-100">
      <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2">
          <motion.div initial={{ rotate: 0 }} animate={{ rotate: [0, -10, 0] }} transition={{ repeat: Infinity, duration: 6 }}>
            <HeartPulse className="text-[var(--primary)]" />
          </motion.div>
          <span className="font-extrabold text-xl tracking-tight">DropLife</span>
        </Link>
        <div className="flex items-center gap-4">
          {token ? (
            <>
              <Link to={user?.role === 'Donor' ? '/donor-dashboard' : user?.role === 'HospitalAdmin' ? '/hospital-dashboard' : '/centre-dashboard'} className="text-sm font-semibold hover:text-[var(--primary)]">Dashboard</Link>
              <Link to="/rewards" className="text-sm font-semibold hover:text-[var(--primary)]">{t('rewards')}</Link>
              <Link to="/profile" className="text-sm font-semibold hover:text-[var(--primary)]">{t('profile')}</Link>
              <button onClick={openNotifications} className="relative p-2 rounded-full hover:bg-secondary transition-colors" title="Notifications">
                <Bell size={18} />
                {unread > 0 && <span className="absolute -top-1 -right-1 inline-flex items-center justify-center min-w-[18px] h-[18px] text-[10px] rounded-full bg-[var(--primary)] text-white px-1">{unread}</span>}
              </button>
              <button onClick={() => { logout(); navigate("/"); }} className="inline-flex items-center gap-1 px-3 py-2 rounded-btn border bg-white hover:bg-secondary transition">
                <LogOut size={16} /> Logout
              </button>
              <select value={lang} onChange={(e)=>setLang(e.target.value)} className="border rounded-btn px-2 py-1">
                <option value="en">EN</option>
                <option value="ta">TA</option>
              </select>
            </>
          ) : (
            <>
              {location.pathname !== "/signin" && <Link to="/signin" className="text-sm font-semibold hover:text-[var(--primary)]">{t('signIn')}</Link>}
              {location.pathname !== "/signup" && <Link to="/signup" className="btn-primary text-sm">{t('createAccount')}</Link>}
            </>
          )}
        </div>
      </div>
    </nav>
  );
}
