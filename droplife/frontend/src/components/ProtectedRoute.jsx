import { Navigate, useLocation } from "react-router-dom";
import { useAuthStore } from "../context/store.js";

export default function ProtectedRoute({ children }) {
  const { token, hydrating } = useAuthStore();
  const backendError = useAuthStore((s) => s.backendError);
  const location = useLocation();
  // if backend is unreachable, don't keep bouncing the user around; the
  // top-level banner already displays the error and there is nothing useful
  // for the client to do until the API comes back.
  if (backendError) return null;
  if (hydrating) return null;
  if (!token) return <Navigate to="/signin" state={{ from: location }} replace />;
  return children;
}
