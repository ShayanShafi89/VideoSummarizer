import React, { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import "./style.css";

function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [showProfileMenu, setShowProfileMenu] = useState(false);
  const [userName, setUserName] = useState("");

  const navigate = useNavigate();

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const [localAuth, sessionRes] = await Promise.all([
          localStorage.getItem("isAuthenticated") === "true",
          fetch("http://localhost:5000/check-auth", { credentials: "include" })
        ]);

        const sessionData = await sessionRes.json();
        const sessionAuth = sessionRes.ok;

        if (localAuth || sessionAuth) {
          setIsAuthenticated(true);
          setUserName(sessionData?.name || localStorage.getItem("userName") || "Profile");
        } else {
          setIsAuthenticated(false);
          setUserName("");
        }
      } catch (err) {
        console.error("Auth check error:", err);
        setIsAuthenticated(false);
        setUserName("");
      }
    };

    checkAuth();
    window.addEventListener("authChanged", checkAuth);
    window.addEventListener("storage", checkAuth);
    return () => {
      window.removeEventListener("authChanged", checkAuth);
      window.removeEventListener("storage", checkAuth);
    };
  }, []);

  const toggleMenu = () => setMenuOpen(!menuOpen);
  const toggleProfileMenu = () => setShowProfileMenu(!showProfileMenu);

  const handleLogout = async () => {
    try {
      await fetch("http://localhost:5000/logout", { method: "POST", credentials: "include" });
    } catch (error) {
      console.error("Logout error:", error);
    }

    localStorage.removeItem("isAuthenticated");
    localStorage.removeItem("userName");
    setIsAuthenticated(false);
    setShowProfileMenu(false);
    window.dispatchEvent(new Event("authChanged"));
    navigate("/");
  };

  useEffect(() => {
    const closeMenuOnClickOutside = (e) => {
      if (!e.target.closest(".profile-container")) {
        setShowProfileMenu(false);
      }
    };
    document.addEventListener("click", closeMenuOnClickOutside);
    return () => document.removeEventListener("click", closeMenuOnClickOutside);
  }, []);

  return (
    <nav className="Nav">
      <div className="logo"><h2>ClipWise</h2></div>
      <button className="menu-toggle" onClick={toggleMenu}>☰</button>
      <ul className={menuOpen ? "show" : ""}>
        <li><a href="/">Home</a></li>
        <li><a href="#">About</a></li>
        <li><a href="#">Tutorial</a></li>

        {!isAuthenticated ? (
          <li>
            <Link to="/signup" className="Btn" style={{ color: "black", textDecoration: "none" }}>
              Sign Up
            </Link>
          </li>
        ) : (
          <li className="profile-container">
            <div onClick={toggleProfileMenu} className="profile-icon">
              {userName || "Profile"}
            </div>
            {showProfileMenu && (
              <div className="profile-dropdown">
                <button onClick={handleLogout}>Logout</button>
              </div>
            )}
          </li>
        )}
      </ul>
    </nav>
  );
}

export default Navbar;