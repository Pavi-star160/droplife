import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";

export default function RoleSelection() {
  const navigate = useNavigate();
  return (
    <div className="max-w-md mx-auto px-6 py-16">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card p-8 text-center">
        <h2 className="text-2xl font-bold mb-4">Create an account</h2>
        <div className="grid gap-4">
          <button
            className="btn-primary"
            onClick={() => navigate('/signup/donor')}
          >
            I am a Donor
          </button>
          <button
            className="btn-primary"
            onClick={() => navigate('/signup/hospital')}
          >
            I am a Hospital Admin
          </button>
          <button
            className="btn-primary"
            onClick={() => navigate('/signup/centre')}
          >
            I am a Blood Centre Admin
          </button>
        </div>
      </motion.div>
    </div>
  );
}
