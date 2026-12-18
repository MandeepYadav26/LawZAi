import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import Sidebar, { SidebarToggleIcon } from "./components/Sidebar";
import SnowOverlay from "./components/SnowOverlay";
import AboutPage from "./pages/AboutPage";
import AuthPage from "./pages/AuthPage";
import ChatPage from "./pages/ChatPage";
import IndianLawPage from "./pages/IndianLawPage";
import TrafficLawPage from "./pages/TrafficLawPage";
import { clearAuthSession, getStoredUser, lowzaiApi } from "./services/api";

const LOCAL_HISTORY_KEY = "lowzai_local_history";
const SIDEBAR_PREF_KEY = "lowzai_sidebar_open";
const SNOW_PREF_KEY = "lowzai_snow_enabled";

function loadLocalHistory() {
  try {
    const raw = localStorage.getItem(LOCAL_HISTORY_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function loadSidebarPref() {
  try {
    const raw = localStorage.getItem(SIDEBAR_PREF_KEY);
    return raw === null ? true : raw === "true";
  } catch {
    return true;
  }
}

function loadSnowPref() {
  try {
    const raw = localStorage.getItem(SNOW_PREF_KEY);
    return raw === null ? true : raw === "true";
  } catch {
    return true;
  }
}

function AppShell() {
  const [user, setUser] = useState(() => getStoredUser());
  const [sidebarOpen, setSidebarOpen] = useState(() => loadSidebarPref());
  const [snowEnabled, setSnowEnabled] = useState(() => loadSnowPref());
  const [mobileOpen, setMobileOpen] = useState(false);
  const [recentHistory, setRecentHistory] = useState(() => loadLocalHistory());
  const [activeMessages, setActiveMessages] = useState([]);
  const navigate = useNavigate();
  const location = useLocation();
  const isChatRoute = location.pathname === "/" || location.pathname === "/chat";

  const toggleSidebar = useCallback(() => {
    setSidebarOpen((prev) => {
      const next = !prev;
      try {
        localStorage.setItem(SIDEBAR_PREF_KEY, String(next));
      } catch {
        // Ignore storage write failures
      }
      return next;
    });
  }, []);

  const toggleSnow = useCallback(() => {
    setSnowEnabled((prev) => {
      const next = !prev;
      try {
        localStorage.setItem(SNOW_PREF_KEY, String(next));
      } catch {
        // Ignore storage write failures
      }
      return next;
    });
  }, []);

  useEffect(() => {
    const handleShortcut = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "b") {
        e.preventDefault();
        toggleSidebar();
      }
    };
    window.addEventListener("keydown", handleShortcut);
    return () => window.removeEventListener("keydown", handleShortcut);
  }, [toggleSidebar]);

  const refreshServerHistory = useCallback(() => {
    if (!user) return;
    lowzaiApi
      .getChatHistory(20)
      .then((rows) => setRecentHistory(rows))
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    refreshServerHistory();
  }, [refreshServerHistory]);

  const handleLogout = () => {
    clearAuthSession();
    setUser(null);
    setRecentHistory(loadLocalHistory());
  };

  const handleNewChat = () => {
    setActiveMessages([]);
  };

  const handleRecordExchange = (question, response) => {
    if (user) {
      refreshServerHistory();
      return;
    }
    const entry = {
      id: `local-${Date.now()}`,
      query_text: question,
      detected_category: response.category,
      response,
    };
    setRecentHistory((prev) => {
      const updated = [entry, ...prev].slice(0, 20);
      localStorage.setItem(LOCAL_HISTORY_KEY, JSON.stringify(updated));
      return updated;
    });
  };

  const handleSelectHistory = (item) => {
    setActiveMessages([{ question: item.query_text, result: item.response }]);
    navigate("/");
  };

  return (
    <div className="relative flex h-screen overflow-hidden bg-obsidian-950 text-slate-100">
      <SnowOverlay enabled={snowEnabled} />
      <Sidebar
        user={user}
        onLogout={handleLogout}
        recentHistory={recentHistory}
        onNewChat={handleNewChat}
        onSelectHistory={handleSelectHistory}
        sidebarOpen={sidebarOpen}
        onToggleSidebar={toggleSidebar}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden bg-gradient-to-b from-[#112654] via-[#081124] to-[#020306]">
        {/* Compact Top Bar for Mobile Drawer */}
        <header className="flex items-center justify-between bg-transparent px-4 py-2.5 lg:hidden">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open sidebar"
            className="inline-flex items-center gap-1.5 rounded-lg border border-gold-500/25 bg-obsidian-900 px-2.5 py-1.5 text-xs font-semibold text-gold-300"
          >
            <SidebarToggleIcon className="h-3.5 w-3.5" />
            <span>Menu</span>
          </button>
          <span className="font-display text-sm font-bold text-slate-100">
            Low<span className="text-gold-400">ZAI</span>
          </span>
          <button
            type="button"
            onClick={() => {
              handleNewChat();
              navigate("/");
            }}
            className="rounded-lg border border-rosegold-400/25 px-2.5 py-1.5 text-xs font-medium text-rosegold-200"
          >
            + New
          </button>
        </header>

        {/* Desktop Unfold Strip on Non-Chat Pages when Sidebar is Folded */}
        {!sidebarOpen && !isChatRoute && (
          <div className="hidden items-center gap-2 border-b border-white/[0.07] bg-obsidian-950/70 px-6 py-2.5 backdrop-blur-md lg:flex">
            <button
              type="button"
              onClick={toggleSidebar}
              title="Open sidebar (Ctrl+B)"
              className="inline-flex items-center gap-2 rounded-lg border border-white/[0.1] bg-obsidian-900 px-3 py-1.5 text-xs font-medium text-gold-300 transition hover:border-gold-400/50"
            >
              <SidebarToggleIcon className="h-4 w-4" />
              <span>Show Sidebar</span>
            </button>
          </div>
        )}

        <main className="flex-1 overflow-y-auto">
          <Routes>
            <Route
              path="/"
              element={
                <ChatPage
                  user={user}
                  messages={activeMessages}
                  setMessages={setActiveMessages}
                  onRecordExchange={handleRecordExchange}
                  sidebarOpen={sidebarOpen}
                  onToggleSidebar={toggleSidebar}
                  onNewChat={handleNewChat}
                  snowEnabled={snowEnabled}
                  onToggleSnow={toggleSnow}
                />
              }
            />
            <Route
              path="/chat"
              element={
                <ChatPage
                  user={user}
                  messages={activeMessages}
                  setMessages={setActiveMessages}
                  onRecordExchange={handleRecordExchange}
                  sidebarOpen={sidebarOpen}
                  onToggleSidebar={toggleSidebar}
                  onNewChat={handleNewChat}
                  snowEnabled={snowEnabled}
                  onToggleSnow={toggleSnow}
                />
              }
            />
            <Route path="/traffic" element={<TrafficLawPage />} />
            <Route path="/laws" element={<IndianLawPage />} />
            <Route
              path="/auth"
              element={<AuthPage user={user} onAuthSuccess={setUser} />}
            />
            <Route path="/about" element={<AboutPage />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  );
}
