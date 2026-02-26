import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import api from "../services/api.js";

export default function CentreDashboard() {
  const [form, setForm] = useState({ blood_group: "O+", units: 0, expiry_date: "", location: "" });
  const [stock, setStock] = useState([]);
  const [requests, setRequests] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [error, setError] = useState("");

  function formatErr(err) {
    if (err.response && err.response.data) {
      const d = err.response.data.detail;
      if (typeof d === 'string') return d;
      try { return JSON.stringify(d); } catch { return String(d); }
    }
    return err.message || String(err);
  }

  useEffect(() => {
    fetchStock();
    fetchRequests();
    fetchSuggestions();
  }, []);

  async function fetchStock() {
    try {
      const res = await api.get("/centre/blood-stock");
      setStock(res.data.stock);
    } catch (err) {
      console.error(err);
      setError(formatErr(err));
    }
  }

  async function fetchRequests() {
    try {
      const res = await api.get("/centre/requests");
      setRequests(res.data.requests);
    } catch (err) {
      console.error(err);
      setError(prev=>prev||formatErr(err));
    }
  }

  async function fetchSuggestions() {
    try {
      const res = await api.get("/centre/redistribution-suggestions");
      setSuggestions(res.data.suggestions);
    } catch (err) {
      console.error(err);
      setError(prev=>prev||formatErr(err));
    }
  }

  async function addStock(e) {
    e.preventDefault();
    try {
      await api.post("/centre/donate-blood", {
        blood_group: form.blood_group,
        units: Number(form.units),
        expiry_date: form.expiry_date || undefined,
        location: form.location || undefined,
      });
      setForm({ blood_group: "O+", units: 0, expiry_date: "", location: "" });
      fetchStock();
    } catch (err) {
      console.error(err);
    }
  }

  async function accept(reqId) {
    try {
      await api.post("/centre/accept-request", { request_id: reqId });
      fetchStock();
      fetchRequests();
    } catch (err) {
      console.error(err);
    }
  }

  return (
    <div className="max-w-5xl mx-auto px-6 py-8 grid gap-6" style={{ "--primary": "#1565C0" }}>
      <h2 className="text-2xl font-bold">Centre Admin</h2>
      {error && (
        <div className="rounded-card p-4 bg-red-50 border border-red-300 text-red-800">
          {error}
        </div>
      )}

      <motion.div className="card p-6">
        <div className="font-semibold mb-2">Add / Update Stock</div>
        <form onSubmit={addStock} className="flex flex-wrap gap-3 items-center">
          <select
            className="border rounded-btn px-3 py-2"
            value={form.blood_group}
            onChange={(e) => setForm({ ...form, blood_group: e.target.value })}
          >
            {["O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"].map((bg) => (
              <option key={bg}>{bg}</option>
            ))}
          </select>
          <input
            type="number"
            className="border rounded-btn px-3 py-2"
            placeholder="units"
            value={form.units}
            onChange={(e) => setForm({ ...form, units: e.target.value })}
          />
          <input
            type="date"
            className="border rounded-btn px-3 py-2"
            value={form.expiry_date}
            onChange={(e) => setForm({ ...form, expiry_date: e.target.value })}
          />
          <input
            type="text"
            className="border rounded-btn px-3 py-2"
            placeholder="location"
            value={form.location}
            onChange={(e) => setForm({ ...form, location: e.target.value })}
          />
          <button className="btn-primary">Save</button>
        </form>
      </motion.div>

      <motion.div className="card p-6">
        <div className="font-semibold mb-2">Current Inventory</div>
        <table className="table-auto w-full">
          <thead>
            <tr>
              <th>Blood Group</th>
              <th>Units</th>
              <th>Expiry</th>
              <th>Location</th>
            </tr>
          </thead>
          <tbody>
            {stock.length === 0 && (
              <tr><td colSpan={4} className="text-center text-slate-500 py-2">No stock available</td></tr>
            )}
            {stock.map((s) => (
              <tr key={s.id}>
                <td>{s.blood_group}</td>
                <td>{s.units_available}</td>
                <td>{s.expiry_date || "-"}</td>
                <td>{s.location || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </motion.div>

      <motion.div className="card p-6">
        <div className="font-semibold mb-2">Hospital Requests</div>
        <table className="table-auto w-full">
          <thead>
            <tr>
              <th>ID</th>
              <th>Blood Group</th>
              <th>Units</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {requests.length === 0 && (
              <tr><td colSpan={5} className="text-center text-slate-500 py-2">No hospital requests</td></tr>
            )}
            {requests.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td>{r.blood_group}</td>
                <td>{r.units_needed}</td>
                <td>{r.status}</td>
                <td>
                  {r.status === "PENDING" && (
                    <button className="btn-sm btn" onClick={() => accept(r.id)}>
                      Accept
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </motion.div>

      <motion.div className="card p-6">
        <div className="font-semibold mb-2">Redistribution Suggestions</div>
        <button className="btn-sm btn mb-2" onClick={fetchSuggestions}>
          Refresh
        </button>
        <table className="table-auto w-full">
          <thead>
            <tr>
              <th>Blood Group</th>
              <th>Units</th>
              <th>Expiry</th>
              <th>Location</th>
            </tr>
          </thead>
          <tbody>
            {suggestions.length === 0 && (
              <tr><td colSpan={4} className="text-center text-slate-500 py-2">No suggestions at this time</td></tr>
            )}
            {suggestions.map((s, idx) => (
              <tr key={idx}>
                <td>{s.blood_group}</td>
                <td>{s.units_available}</td>
                <td>{s.expiry_date || "-"}</td>
                <td>{s.location || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </motion.div>
    </div>
  );
}
