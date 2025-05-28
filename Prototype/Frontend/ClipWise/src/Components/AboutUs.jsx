import React from 'react';
import './AboutUs.css';

const AboutUs = () => {
  return (
    <div className="about-container">
      {/* Hero Section */}
      <section className="about-hero">
        <div className="hero-content">
          <h1>About ClipWise</h1>
          <p>Transforming the way you consume video content through AI-powered summarization.</p>
        </div>
      </section>

      {/* Mission Section */}
      <section className="mission-section">
        <div className="section-content">
          <h2>Our Mission</h2>
          <p>At ClipWise, we're dedicated to making video content more accessible and efficient to consume. Our AI-powered platform helps you extract key insights from any video, saving your valuable time while ensuring you don't miss important information.</p>
        </div>
      </section>

      {/* Project Overview Section */}
      <section className="project-section">
        <div className="section-content">
          <h2>Project Overview</h2>
          <div className="project-grid">
            <div className="project-card">
              <h3>AI-Powered Analysis</h3>
              <p>Our advanced machine learning algorithms analyze video content frame by frame, understanding context, speech, and visual elements to create comprehensive summaries.</p>
            </div>
            <div className="project-card">
              <h3>Smart Summarization</h3>
              <p>Using natural language processing, we extract key points and generate concise, readable summaries that capture the essence of any video content.</p>
            </div>
            <div className="project-card">
              <h3>Multi-Modal Processing</h3>
              <p>We process both audio and visual components, ensuring no important information is missed, whether it's spoken content or on-screen text and visuals.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Technical Details Section */}
      <section className="technical-section">
        <div className="section-content">
          <h2>Technical Architecture</h2>
          <div className="tech-details">
            <div className="tech-card">
              <h3>Frontend Technologies</h3>
              <ul>
                <li>React.js for dynamic user interface</li>
                <li>Tailwind CSS for modern styling</li>
                <li>Redux for state management</li>
                <li>WebSocket for real-time updates</li>
              </ul>
            </div>
            <div className="tech-card">
              <h3>Backend Infrastructure</h3>
              <ul>
                <li>Python with FastAPI framework</li>
                <li>TensorFlow for ML processing</li>
                <li>PostgreSQL for data storage</li>
                <li>Redis for caching</li>
              </ul>
            </div>
            <div className="tech-card">
              <h3>AI Components</h3>
              <ul>
                <li>Custom trained NLP models</li>
                <li>Computer Vision algorithms</li>
                <li>Speech-to-Text processing</li>
                <li>Semantic analysis engine</li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Values Section */}
      <section className="values-section">
        <div className="section-content">
          <h2>Our Values</h2>
          <div className="values-grid">
            <div className="value-card">
              <h3>Innovation</h3>
              <p>Constantly pushing the boundaries of what's possible with AI and video technology.</p>
            </div>
            <div className="value-card">
              <h3>User-Centric</h3>
              <p>Every feature we develop is designed with our users' needs in mind.</p>
            </div>
            <div className="value-card">
              <h3>Quality</h3>
              <p>Maintaining the highest standards in our summarization accuracy and user experience.</p>
            </div>
            <div className="value-card">
              <h3>Accessibility</h3>
              <p>Making video content accessible to everyone, everywhere.</p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default AboutUs; 