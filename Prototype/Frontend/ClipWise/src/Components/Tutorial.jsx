import React from 'react';
import './Tutorial.css';

const Tutorial = () => {
  const tutorialSteps = [
    {
      step: 1,
      title: "Create an Account",
      description: "Sign up for a free account to start using ClipWise. You can use your email or sign in with Google.",
      icon: "👤"
    },
    {
      step: 2,
      title: "Upload Your Video",
      description: "Upload your video file or paste a URL from YouTube, Vimeo, or other supported platforms.",
      icon: "📤"
    },
    {
      step: 3,
      title: "Processing",
      description: "Our AI analyzes your video, processing both audio and visual content to create a comprehensive summary.",
      icon: "🔄"
    },
    {
      step: 4,
      title: "Review Summary",
      description: "Get your AI-generated summary with key points, timestamps, and important moments from the video.",
      icon: "📋"
    }
  ];

  return (
    <div className="tutorial-container">
      {/* Header Section */}
      <section className="tutorial-header">
        <h1>How to Use ClipWise</h1>
        <p>Follow our step-by-step guide to get the most out of ClipWise</p>
      </section>

      {/* Tutorial Steps */}
      <section className="tutorial-steps">
        <div className="steps-wrapper">
          <div className="steps-timeline">
            {tutorialSteps.map((step, index) => (
              <div key={index} className="timeline-step">
                <div className="step-card">
                  <div className="step-number">{step.step}</div>
                  <div className="step-content">
                    <h3>{step.title}</h3>
                    <p>{step.description}</p>
                  </div>
                </div>
                {index < tutorialSteps.length - 1 && <div className="connector-line" />}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pro Tips Section */}
      <section className="pro-tips">
        <h2>Pro Tips for Better Results</h2>
        <div className="tips-grid">
          <div className="tip-card">
            <div className="tip-icon">🎥</div>
            <h3>Video Quality</h3>
            <p>For best results, use videos with clear audio and at least 720p resolution.</p>
          </div>
          <div className="tip-card">
            <div className="tip-icon">⏱️</div>
            <h3>Optimal Length</h3>
            <p>Videos between 5-60 minutes work best with our summarization algorithm.</p>
          </div>
          <div className="tip-card">
            <div className="tip-icon">🔊</div>
            <h3>Audio Quality</h3>
            <p>Clear audio without background noise ensures better speech recognition.</p>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Tutorial; 