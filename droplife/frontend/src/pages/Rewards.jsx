import { useMemo } from "react";
import { motion } from "framer-motion";
import { useAuthStore } from "../context/store.js";
import { rewardUpdate } from "../services/requests.js";

export default function Rewards() {
  const { user, setAuth, token } = useAuthStore();
  const points = user?.points ?? 0;
  const badges = useMemo(() => {
    return [
      { name: "First Donation", threshold: 100 },
      { name: "5 Donations", threshold: 500 },
      { name: "Lifesaver", threshold: 1000 },
      { name: "Emergency Hero", threshold: 2000 }
    ].map(b => ({ ...b, earned: points >= b.threshold }));
  }, [points]);

  async function simulateDonation() {
    if (!token) return;
    const updated = await rewardUpdate(100);
    setAuth(token, updated);
  }

  const progress = Math.min(100, Math.round((points % 1000) / 10));

  return (
    <div className="max-w-4xl mx-auto px-6 py-10 grid gap-6">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card p-8">
        <div className="flex items-center justify-between">
          <h2 className="text-2xl font-bold">Rewards</h2>
          <button onClick={simulateDonation} className="btn-primary">Add 100 Points</button>
        </div>
        <div className="mt-4">
          <div className="text-4xl font-extrabold">{points} pts</div>
          <div className="h-3 bg-slate-200 rounded-full mt-3 overflow-hidden">
            <div className="h-full bg-[var(--primary)]" style={{ width: `${progress}%` }} />
          </div>
        </div>
        <div className="grid md:grid-cols-4 gap-4 mt-6">
          {badges.map((b, i) => (
            <div key={i} className={`card p-5 text-center ${b.earned ? "ring-2 ring-[var(--primary)]" : ""}`}>
              <div className="font-semibold">{b.name}</div>
              <div className="text-xs text-slate-600 mt-1">{b.threshold} pts</div>
              <div className={`mt-2 text-xs ${b.earned ? "text-green-600" : "text-slate-500"}`}>{b.earned ? "Unlocked" : "Locked"}</div>
            </div>
          ))}
        </div>
        <div className="mt-8">
          <h3 className="font-semibold">Donation History</h3>
          <div className="mt-2 overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500">
                  <th className="py-2">Date</th>
                  <th className="py-2">Hospital</th>
                  <th className="py-2">Units</th>
                </tr>
              </thead>
              <tbody>
                {[
                  { date: "2025-12-09", hospital: "City Hospital", units: 1 },
                  { date: "2025-10-01", hospital: "Mercy Clinic", units: 2 }
                ].map((row, i)=>(
                  <tr key={i} className="border-t">
                    <td className="py-2">{row.date}</td>
                    <td className="py-2">{row.hospital}</td>
                    <td className="py-2">{row.units}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
