import { Navigate, useLocation } from "react-router-dom";
import { useAuthStore } from "../context/store.js";

export default function ProtectedRoute({ children }) {
  const { token } = useAuthStore();
  const location = useLocation();
  if (!token) return <Navigate to="/signin" state={{ from: location }} replace />;
  return children;
}
