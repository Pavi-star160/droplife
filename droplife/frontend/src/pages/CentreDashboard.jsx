import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import api from "../services/api.js";

export default function CentreDashboard() {
  const [form, setForm] = useState({ blood_group: "O+", units: 0 });
  const [stock, setStock] = useState([]);

  async function addStock(e) {
    e.preventDefault();
    await api.post("/centre/stock", { blood_group: form.blood_group, units: Number(form.units) });
  }

  return (
    <div className="max-w-5xl mx-auto px-6 py-8 grid gap-6" style={{"--primary":"#1565C0"}}>
      <h2 className="text-2xl font-bold">Centre Admin</h2>
      <motion.div className="card p-6">
        <div className="font-semibold mb-2">Update Stock</div>
        <form onSubmit={addStock} className="flex gap-3 items-center">
          <select className="border rounded-btn px-3 py-2" value={form.blood_group} onChange={e=>setForm({...form,blood_group:e.target.value})}>{["O+","O-","A+","A-","B+","B-","AB+","AB-"].map(bg=><option key={bg}>{bg}</option>)}</select>
          <input type="number" className="border rounded-btn px-3 py-2" value={form.units} onChange={e=>setForm({...form,units:e.target.value})}/>
          <button className="btn-primary">Save</button>
        </form>
      </motion.div>
      <motion.div className="card p-6">
        <div className="text-sm text-slate-600">Stock analytics forthcoming</div>
      </motion.div>
    </div>
  );
}
