import { MotionConfig } from "framer-motion";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./contexts/AuthContext";
import { LiveMatchProvider } from "./contexts/LiveMatchContext";
import { AppShell } from "./components/layout/AppShell";
import { HomePage } from "./pages/HomePage";
import { LiveMatchPage } from "./pages/LiveMatchPage";
import { BallPulsePage } from "./pages/BallPulsePage";
import { MatchDNAPage } from "./pages/MatchDNAPage";
import { FanArenaPage } from "./pages/FanArenaPage";
import { FanZonePage } from "./pages/FanZonePage";
import { CricketIQPage } from "./pages/CricketIQPage";
import { LoginPage } from "./pages/LoginPage";
import { SignupPage } from "./pages/SignupPage";
import { ProfilePage } from "./pages/ProfilePage";

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <BrowserRouter>
        <AuthProvider>
          <LiveMatchProvider>
            <AppShell>
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/live" element={<LiveMatchPage />} />
                <Route path="/ballpulse" element={<BallPulsePage />} />
                <Route path="/matchdna" element={<MatchDNAPage />} />
                <Route path="/fanarena" element={<FanArenaPage />} />
                <Route path="/fanzone" element={<FanZonePage />} />
                <Route path="/cricketiq" element={<CricketIQPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/signup" element={<SignupPage />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </AppShell>
          </LiveMatchProvider>
        </AuthProvider>
      </BrowserRouter>
    </MotionConfig>
  );
}
