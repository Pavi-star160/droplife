import { motion } from "framer-motion";

export default function RiskMeter({ score = 50, size = 180 }) {
  const deg = Math.min(360, Math.max(0, Math.round((score / 100) * 360)));
  const color =
    score >= 80 ? "#C62828" : score >= 60 ? "#ef6c00" : score >= 40 ? "#f9a825" : "#43a047";
  return (
    <div className="relative" style={{ width: size, height: size }}>
      <motion.div
        initial={{ rotate: 0 }}
        animate={{ rotate: deg }}
        transition={{ type: "spring", stiffness: 60, damping: 12 }}
        className="absolute inset-0 rounded-full"
        style={{
          background: `conic-gradient(${color} ${deg}deg, #e5e7eb ${deg}deg)`,
        }}
      />
      <div className="absolute inset-2 rounded-full bg-white flex items-center justify-center shadow-inner">
        <div className="text-center">
          <div className="text-4xl font-extrabold" style={{ color }}>{score}</div>
          <div className="text-xs uppercase text-slate-500 tracking-wide">Priority</div>
        </div>
      </div>
    </div>
  );
}
