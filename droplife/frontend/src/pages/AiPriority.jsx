import RiskMeter from "../components/RiskMeter.jsx";
import { useAuthStore } from "../context/store.js";
import { motion } from "framer-motion";

export default function AiPriority() {
  const { lastAI } = useAuthStore();
  const score = lastAI?.priority_score ?? 50;
  const level = lastAI?.level ?? "LOW";
  return (
    <div className="max-w-3xl mx-auto px-6 py-12 grid gap-6 place-items-center">
      <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="card p-8 w-full text-center">
        <h2 className="text-2xl font-bold">AI Priority</h2>
        <div className="flex items-center justify-center mt-6">
          <RiskMeter score={score} />
        </div>
        <div className="mt-4 text-slate-700">Level: <span className="font-bold">{level}</span></div>
        <div className="mt-1 text-slate-500 text-sm">Estimated donor arrival: ~{Math.max(5, Math.round(100/Math.max(1, score)))} minutes</div>
      </motion.div>
    </div>
  );
}
