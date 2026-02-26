import { Routes, Route } from "react-router-dom";
import Landing from "./pages/Landing.jsx";
import SignIn from "./pages/SignIn.jsx";
import SignUp from "./pages/SignUp.jsx";
import RoleSelection from "./pages/RoleSelection.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import DonorDashboard from "./pages/DonorDashboard.jsx";
import HospitalDashboard from "./pages/HospitalDashboard.jsx";
import CentreDashboard from "./pages/CentreDashboard.jsx";
import CreateRequest from "./pages/CreateRequest.jsx";
import AiPriority from "./pages/AiPriority.jsx";
import Rewards from "./pages/Rewards.jsx";
import Profile from "./pages/Profile.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import RoleGuard from "./components/RoleGuard.jsx";

export default function AppRouter() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/signin" element={<SignIn />} />
      <Route path="/signup" element={<RoleSelection />} />
      <Route path="/signup/donor" element={<SignUp />} />
      <Route path="/signup/hospital" element={<SignUp defaultRole="HospitalAdmin" />} />
      <Route path="/signup/centre" element={<SignUp defaultRole="CentreAdmin" />} />
      
      {/* ROLE-BASED DASHBOARDS - Strict access control */}
      <Route path="/donor-dashboard" element={<RoleGuard roles={["Donor"]}><DonorDashboard /></RoleGuard>} />
      <Route path="/hospital-dashboard" element={<RoleGuard roles={["HospitalAdmin"]}><HospitalDashboard /></RoleGuard>} />
      <Route path="/centre-dashboard" element={<RoleGuard roles={["CentreAdmin"]}><CentreDashboard /></RoleGuard>} />
      
      {/* Legacy dashboard route - redirect not recommended */}
      <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
      
      {/* Generic routes (ensure role-based protection where needed) */}
      <Route path="/create-request" element={<RoleGuard roles={["HospitalAdmin"]}><CreateRequest /></RoleGuard>} />
      <Route path="/ai-priority" element={<ProtectedRoute><AiPriority /></ProtectedRoute>} />
      <Route path="/rewards" element={<ProtectedRoute><Rewards /></ProtectedRoute>} />
      <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
    </Routes>
  );
}
