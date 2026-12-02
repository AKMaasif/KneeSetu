import { Navigate, Route, Routes } from "react-router-dom";
import { Shell } from "./components/ui";
import { useAuth } from "./lib/auth";
import { CarePlanPage } from "./pages/CarePlan";
import { ChairStand } from "./pages/ChairStand";
import { DoctorList } from "./pages/DoctorList";
import { DoctorReview } from "./pages/DoctorReview";
import { Login } from "./pages/Login";
import { PatientHome } from "./pages/PatientHome";
import { Register } from "./pages/Register";
import { Screening } from "./pages/Screening";
import { Upload } from "./pages/Upload";

function Require({ role, children }: { role: "patient" | "doctor"; children: React.ReactNode }) {
  const { user, ready } = useAuth();
  if (!ready) return null;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== role) return <Navigate to={user.role === "doctor" ? "/doctor" : "/"} replace />;
  return children;
}

export function App() {
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route
          path="/"
          element={
            <Require role="patient">
              <PatientHome />
            </Require>
          }
        />
        <Route
          path="/screen"
          element={
            <Require role="patient">
              <Screening />
            </Require>
          }
        />
        <Route
          path="/chair"
          element={
            <Require role="patient">
              <ChairStand />
            </Require>
          }
        />
        <Route
          path="/upload"
          element={
            <Require role="patient">
              <Upload />
            </Require>
          }
        />
        <Route
          path="/plan"
          element={
            <Require role="patient">
              <CarePlanPage />
            </Require>
          }
        />
        <Route
          path="/doctor"
          element={
            <Require role="doctor">
              <DoctorList />
            </Require>
          }
        />
        <Route
          path="/doctor/:caseId"
          element={
            <Require role="doctor">
              <DoctorReview />
            </Require>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
