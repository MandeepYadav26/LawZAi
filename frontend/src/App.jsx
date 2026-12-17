import { useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import Footer from "./components/Footer";
import Navbar from "./components/Navbar";
import AboutPage from "./pages/AboutPage";
import AuthPage from "./pages/AuthPage";
import ChatPage from "./pages/ChatPage";
import HomePage from "./pages/HomePage";
import IndianLawPage from "./pages/IndianLawPage";
import TrafficLawPage from "./pages/TrafficLawPage";
import { clearAuthSession, getStoredUser } from "./services/api";

export default function App() {
  const [user, setUser] = useState(() => getStoredUser());

  const handleLogout = () => {
    clearAuthSession();
    setUser(null);
  };

  return (
    <BrowserRouter>
      <div className="flex min-h-screen flex-col">
        <Navbar user={user} onLogout={handleLogout} />
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/chat" element={<ChatPage user={user} />} />
            <Route path="/traffic" element={<TrafficLawPage />} />
            <Route path="/laws" element={<IndianLawPage />} />
            <Route path="/auth" element={<AuthPage user={user} onAuthSuccess={setUser} />} />
            <Route path="/about" element={<AboutPage />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </BrowserRouter>
  );
}
