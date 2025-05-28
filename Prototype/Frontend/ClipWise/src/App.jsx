import React, { createContext, useState, useEffect } from "react";
import { BrowserRouter as Router, Route, Routes, Navigate } from "react-router-dom";
import "./App.css";
import Navbar from "./Components/Navbar";
import Home from "./Components/Home";
import SignUp from "./Components/SignUp";
import SignIn from "./Components/SignIn";
import Footer from "./Components/Footer";
import Callback from "./Components/Callback";
import AboutUs from "./Components/AboutUs";
import Tutorial from "./Components/Tutorial";
// Create authentication context    
export const AuthContext = createContext();

function App() {
  const [authState, setAuthState] = useState({
    isAuthenticated: false,
    user: null
  });

  // Check authentication status on initial load and when changed
  useEffect(() => {
    const checkAuth = async () => {
      try {
        const res = await fetch("http://localhost:5000/check-session", {
          credentials: "include"
        });
        
        if (res.ok) {
          const data = await res.json();
          if (data.authenticated && data.user) {
            localStorage.setItem("isAuthenticated", "true");
            localStorage.setItem("user", JSON.stringify(data.user));
        setAuthState({
          isAuthenticated: true,
              user: data.user
        });
      } else {
            localStorage.removeItem("isAuthenticated");
            localStorage.removeItem("user");
            setAuthState({
              isAuthenticated: false,
              user: null
            });
          }
        } else {
          localStorage.removeItem("isAuthenticated");
          localStorage.removeItem("user");
          setAuthState({
            isAuthenticated: false,
            user: null
          });
        }
      } catch (err) {
        console.error("Auth check error:", err);
        localStorage.removeItem("isAuthenticated");
        localStorage.removeItem("user");
        setAuthState({
          isAuthenticated: false,
          user: null
        });
      }
    };

    checkAuth();
    
    // Listen for auth changes from other components
    window.addEventListener("authStateChanged", checkAuth);
    
    return () => {
      window.removeEventListener("authStateChanged", checkAuth);
    };
  }, []);

  return (
    <AuthContext.Provider value={{ authState, setAuthState }}>
      <Router>
        <Navbar />
        <Routes>
          <Route path="/" element={<Home />} />
          <Route 
            path="/signup" 
            element={authState.isAuthenticated ? <Navigate to="/" /> : <SignUp />} 
          />
          <Route 
            path="/signin" 
            element={authState.isAuthenticated ? <Navigate to="/" /> : <SignIn />} 
          />
          <Route path="/about" element={<AboutUs />} />
          <Route path="/tutorial" element={<Tutorial />} />
          <Route path="/callback" element={<Callback />} />
        </Routes>
        <Footer />
      </Router>
    </AuthContext.Provider>
  );
}

export default App;