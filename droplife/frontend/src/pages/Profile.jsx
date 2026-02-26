import { useAuthStore } from "../context/store.js";
import { motion } from "framer-motion";

export default function Profile() {
  const { user, logout } = useAuthStore();
  return (
    <div className="max-w-2xl mx-auto px-6 py-10">
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="card p-8 grid gap-4">
        <h2 className="text-2xl font-bold">Profile</h2>
        <div className="grid md:grid-cols-2 gap-4">
          <Field k="Name" v={user?.name} />
          <Field k="Email" v={user?.email} />
          <Field k="Phone" v={user?.phone} />
          <Field k="Role" v={user?.role} />
          <Field k="Points" v={user?.points} />
          <Field k="Badge" v={user?.badge || "—"} />
        </div>
        <div className="flex items-center gap-3 mt-4">
          <button className="px-4 py-2 rounded-btn border hover:bg-secondary">Edit Profile</button>
          <button onClick={logout} className="btn-primary">Logout</button>
        </div>
      </motion.div>
    </div>
  );
}

function Field({ k, v }) {
  return (
    <div>
      <div className="text-xs text-slate-500">{k}</div>
      <div className="font-semibold">{v}</div>
    </div>
  );
}
