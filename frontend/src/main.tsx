import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AuthProvider, useAuth } from "./auth";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { Layout } from "./components/Layout";
import { Spinner } from "./components/ui";
import "./index.css";
import Analytics from "./pages/Analytics";
import AtsReport from "./pages/AtsReport";
import Gap from "./pages/Gap";
import JobDetail from "./pages/JobDetail";
import Jobs from "./pages/Jobs";
import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Matches from "./pages/Matches";
import ParseEditor from "./pages/ParseEditor";
import Recruiter from "./pages/Recruiter";
import ResumePage from "./pages/ResumePage";
import Settings from "./pages/Settings";
import Tracker from "./pages/Tracker";

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user, ready } = useAuth();
  const location = useLocation();
  if (!ready) {
    return (
      <div className="p-8">
        <Spinner />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return <>{children}</>;
}

function NotFound() {
  return (
    <div className="card p-8 text-center">
      <p className="section-title">That page does not exist</p>
      <a className="btn-primary mt-4 inline-flex" href="#/">
        Go home
      </a>
    </div>
  );
}

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/resume" element={<RequireAuth><ResumePage /></RequireAuth>} />
        <Route path="/resume/:id" element={<RequireAuth><ParseEditor /></RequireAuth>} />
        <Route path="/resume/:id/ats" element={<RequireAuth><AtsReport /></RequireAuth>} />
        <Route path="/matches" element={<RequireAuth><Matches /></RequireAuth>} />
        <Route path="/jobs" element={<RequireAuth><Jobs /></RequireAuth>} />
        <Route path="/jobs/:id" element={<RequireAuth><JobDetail /></RequireAuth>} />
        <Route path="/gap" element={<RequireAuth><Gap /></RequireAuth>} />
        <Route path="/tracker" element={<RequireAuth><Tracker /></RequireAuth>} />
        <Route path="/analytics" element={<RequireAuth><Analytics /></RequireAuth>} />
        <Route path="/recruiter" element={<RequireAuth><Recruiter /></RequireAuth>} />
        <Route path="/settings" element={<RequireAuth><Settings /></RequireAuth>} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Layout>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ErrorBoundary>
      <HashRouter>
        <AuthProvider>
          <App />
        </AuthProvider>
      </HashRouter>
    </ErrorBoundary>
  </StrictMode>,
);
