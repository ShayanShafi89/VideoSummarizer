import React from 'react';
import './style.css';  // Assuming you have a CSS file for styling

function Footer() {
  return (
    <footer className="footer-container">
      <div className="footer-content">
        <div className="footer-logo">
          <span className="footer-logo-text">CipWise</span>
        </div>
        <div className="footer-nav">
          <a href="/" className="footer-nav-link">Home</a>
          <a href="/about" className="footer-nav-link">About</a>
          <a href="/tutorial" className="footer-nav-link">Tutorial</a>
        </div>
      </div>
      <div className="footer-bottom">
        <p>&copy; 2025 COPYRIGHT CLIPWISE</p>
      </div>
    </footer>
  );
}

export default Footer;
