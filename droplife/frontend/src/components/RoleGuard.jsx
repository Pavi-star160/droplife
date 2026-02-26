import { Navigate, useLocation } from "react-router-dom";
import { useAuthStore } from "../context/store.js";

export default function RoleGuard({ roles, children }) {
  const { token, user, hydrating } = useAuthStore();
  const backendError = useAuthStore((s) => s.backendError);
  const location = useLocation();
  
  if (backendError) return null;
  // if we're still hydrating profile data, show nothing (keep the
  // user on the sign‑in page until we know whether to redirect).  this
  // avoids a flash of the login screen after a page refresh.
  if (hydrating) {
    return null; // or a spinner component could be added here
  }

  // No token: redirect to signin
  if (!token) {
    return <Navigate to="/signin" state={{ from: location }} replace />;
  }
  
  // Role restriction enforced
  if (roles && roles.length > 0 && user) {
    if (!roles.includes(user.role)) {
      // Redirect to correct dashboard based on user's actual role
      const correctDash = 
        user.role === "Donor" ? "/donor-dashboard" :
        user.role === "HospitalAdmin" ? "/hospital-dashboard" :
        user.role === "CentreAdmin" ? "/centre-dashboard" : "/";
      return <Navigate to={correctDash} replace />;
    }
  }
  
  return children;
}
