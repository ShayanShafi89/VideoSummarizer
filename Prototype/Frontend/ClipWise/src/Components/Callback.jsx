import { useEffect } from "react";
import { useNavigate } from "react-router-dom";

function Callback() {
  const navigate = useNavigate();

  // In Callback.js
  useEffect(() => {
    const handleAuth = async () => {
      try {
        const res = await fetch("http://localhost:5000/get-session-user", {
          method:"GET",
          credentials: "include",
        });

        if (res.ok) {
          const data = await res.json();
          localStorage.setItem("isAuthenticated", "true");
          localStorage.setItem("userName", data.name); // Ensure proper casing
          window.dispatchEvent(new Event("authChanged"));
        }
      } catch (err) {
        console.error("Session fetch error:", err);
      } finally {
        navigate("/"); // Always navigate after processing
      }
    };

    handleAuth();
  }, [navigate]);

  return (
    <>
      <div style={{ textAlign: "center", marginTop: "100px" }}>
        <h3>Signing you in with Google...</h3>
      </div>
    </>
  );
}

export default Callback;
