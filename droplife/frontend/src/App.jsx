import { Routes, Route, Navigate } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import Footer from "./components/Footer.jsx";
import Landing from "./pages/Landing.jsx";
import SignIn from "./pages/SignIn.jsx";
import SignUp from "./pages/SignUp.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import CreateRequest from "./pages/CreateRequest.jsx";
import AiPriority from "./pages/AiPriority.jsx";
import Rewards from "./pages/Rewards.jsx";
import Profile from "./pages/Profile.jsx";
import DisasterMode from "./pages/DisasterMode.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import RoleGuard from "./components/RoleGuard.jsx";
import DonorDashboard from "./pages/DonorDashboard.jsx";
import HospitalDashboard from "./pages/HospitalDashboard.jsx";
import CentreDashboard from "./pages/CentreDashboard.jsx";
import { AnimatePresence } from "framer-motion";

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1">
        <AnimatePresence mode="wait">
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/signin" element={<SignIn />} />
            <Route path="/signup" element={<SignUp />} />
            <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/donor-dashboard" element={<RoleGuard roles={['Donor']}><DonorDashboard /></RoleGuard>} />
            <Route path="/hospital-dashboard" element={<RoleGuard roles={['HospitalAdmin']}><HospitalDashboard /></RoleGuard>} />
            <Route path="/centre-dashboard" element={<RoleGuard roles={['CentreAdmin']}><CentreDashboard /></RoleGuard>} />
            {/** Back-compat old paths */} 
            <Route path="/donor" element={<RoleGuard roles={['Donor']}><DonorDashboard /></RoleGuard>} />
            <Route path="/hospital" element={<RoleGuard roles={['HospitalAdmin']}><HospitalDashboard /></RoleGuard>} />
            <Route path="/centre" element={<RoleGuard roles={['CentreAdmin']}><CentreDashboard /></RoleGuard>} />
            <Route path="/create-request" element={<ProtectedRoute><CreateRequest /></ProtectedRoute>} />
            <Route path="/ai-priority" element={<ProtectedRoute><AiPriority /></ProtectedRoute>} />
            <Route path="/disaster-mode" element={<ProtectedRoute><DisasterMode /></ProtectedRoute>} />
            <Route path="/rewards" element={<ProtectedRoute><Rewards /></ProtectedRoute>} />
            <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AnimatePresence>
      </main>
      <Footer />
    </div>
  );
}
