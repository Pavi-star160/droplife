import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import AnimatedDrop from "../components/AnimatedDrop.jsx";

const fade = {
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.6 }
};

export default function Landing() {
  return (
    <div>
      <section className="relative bg-gradient-to-br from-[#ff6b6b] to-[var(--primary)] text-white overflow-hidden">
        <div className="absolute -top-20 -left-20 w-96 h-96 bg-white/10 rounded-full blur-3xl" />
        <div className="absolute -bottom-32 -right-32 w-[32rem] h-[32rem] bg-black/10 rounded-full blur-3xl" />
        <div className="max-w-6xl mx-auto px-6 py-24 flex flex-col md:flex-row items-center gap-10">
          <motion.div {...fade} className="flex-1">
            <h1 className="text-5xl md:text-6xl font-extrabold tracking-tight">DropLife</h1>
            <p className="mt-4 text-lg md:text-xl opacity-90">AI Assisted Blood Emergency System</p>
            <div className="mt-8 flex items-center gap-4">
              <Link to="/create-request" className="btn-primary">Request Blood</Link>
              <Link to="/signup" className="px-5 py-3 rounded-btn border border-white/40 hover:bg-white/10 transition">Become Donor</Link>
            </div>
          </motion.div>
          <motion.div {...fade} transition={{ delay: 0.1 }} className="flex-1 flex items-center justify-center">
            <AnimatedDrop size={220} />
          </motion.div>
        </div>
      </section>

      <section className="max-w-6xl mx-auto px-6 py-16 grid md:grid-cols-3 gap-6">
        {[
          { k: "Lives Saved", v: "12,450+" },
          { k: "Active Donors", v: "5,200+" },
          { k: "Hospitals Supported", v: "320+" }
        ].map((item, i) => (
          <motion.div key={i} initial={{ y: 20, opacity: 0 }} whileInView={{ y: 0, opacity: 1 }} viewport={{ once: true }} transition={{ delay: i * 0.1 }} className="card p-6 text-center">
            <div className="text-3xl font-extrabold text-[var(--primary)]">{item.v}</div>
            <div className="text-slate-600 mt-1">{item.k}</div>
          </motion.div>
        ))}
      </section>

      <section className="max-w-6xl mx-auto px-6 pb-16 grid md:grid-cols-2 gap-8">
        <div className="card p-8">
          <h2 className="text-2xl font-bold">AI-Powered Prioritization</h2>
          <p className="text-slate-600 mt-2">Requests are triaged using intelligent rules to ensure critical cases get immediate attention with transparent scoring.</p>
        </div>
        <div className="card p-8">
          <h2 className="text-2xl font-bold">Community Rewards</h2>
          <p className="text-slate-600 mt-2">Earn points for every donation and unlock badges as you save more lives.</p>
        </div>
      </section>
    </div>
  );
}
