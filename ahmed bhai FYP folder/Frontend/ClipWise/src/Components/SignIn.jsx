import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import "./StyleSS.css";

function SignIn() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);

    try {
      const response = await fetch("http://localhost:5000/signin", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ email, password }),
      });

      const data = await response.json();

      if (response.ok && data.message === "Sign-in successful") {
        localStorage.setItem("isAuthenticated", "true");
        localStorage.setItem("userName", data.name);
        window.dispatchEvent(new Event("authChanged"));
        navigate("/");
      } else {
        setError(data.error || "Sign-in failed.");
      }
    } catch (err) {
      setError("An error occurred. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleGoogleSignIn = () => {
    setError("");
    window.location.href = "http://localhost:5000/google-login";
  };

  return (
    <div className="sign-container">
      <h2>Sign In</h2>
      {error && <div className="error-message">{error}</div>}
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="signin-email">Email Address</label>
          <input
            type="email"
            id="signin-email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Enter your email"
            required
          />
        </div>
        <div className="form-group">
          <label htmlFor="signin-password">Password</label>
          <input
            type="password"
            id="signin-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
            required
          />
        </div>
        <button type="submit" className="auth-btn" disabled={isLoading}>
          {isLoading ? "Signing in..." : "Sign In"}
        </button>
      </form>

      <div className="divider"><span>or</span></div>

      <button className="google-btn" onClick={handleGoogleSignIn}>
        Sign In with Google
      </button>

      <p className="auth-redirect">
        Don’t have an account? <Link to="/signup">Create one</Link>
      </p>
    </div>
  );
}

export default SignIn;
