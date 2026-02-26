import { motion } from "framer-motion";

export default function AnimatedDrop({ size = 160 }) {
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 200 200"
      initial={{ scale: 0.95, opacity: 0 }}
      animate={{ scale: [0.95, 1, 0.95], opacity: 1 }}
      transition={{ duration: 3, repeat: Infinity }}
    >
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#ff6b6b" />
          <stop offset="100%" stopColor="#C62828" />
        </linearGradient>
      </defs>
      <motion.path
        d="M100 10 C 60 70, 40 90, 40 120 A 60 60 0 1 0 160 120 C 160 90, 140 70, 100 10 Z"
        fill="url(#g)"
        initial={{ pathLength: 0.8 }}
        animate={{ pathLength: [0.8, 1, 0.8] }}
        transition={{ duration: 2.5, repeat: Infinity }}
      />
      <circle cx="80" cy="90" r="6" fill="white" opacity="0.3" />
      <circle cx="110" cy="75" r="4" fill="white" opacity="0.25" />
    </motion.svg>
  );
}
