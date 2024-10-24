import React from "react";
import "./style.css";

function Navbar() {
  return (
    <>
      <nav className="Nav">
        <div className="logo">
          <h2 style={{ color: "FE9E0D" }}>ClipWise</h2>
        </div>
        <ul>
          <li>
            <a href="">Home</a>
          </li>
          <li>
            <a href="">About</a>
          </li>
          <li>
            <a href="">Tutorial</a>
          </li>
          <button className="Btn">
            <a href="">Login</a>
          </button>
        </ul>
      </nav>
    </>
  );
}

export default Navbar;
