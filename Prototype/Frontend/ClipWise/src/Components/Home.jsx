import React, { useState, useEffect } from "react";
import axios from "axios";
import WebBenefits from "./WebBenefits";
import UseCase from "./UseCase";
import TextSummarizer from "./TextSummarizer";
import FAQ from "./FAQ.JSX";
import "./style.css";
import ReviewForm from "./ReviewForm";
import MReview from "./MReview";
import History from "./History";

// Add VideoRecommendations component
const VideoRecommendations = ({ recommendations }) => {
  if (!recommendations || recommendations.length === 0) {
    return null;
  }

  return (
    <div className="recommendations-container">
      <h3>Recommended Videos</h3>
      <div className="recommendations-grid">
        {recommendations.map((rec, index) => (
          <div key={index} className="recommendation-card">
            <iframe
              width="100%"
              height="200"
              src={`https://www.youtube.com/embed/${rec.video_id}`}
              title={`Recommended Video ${index + 1}`}
              frameBorder="0"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            ></iframe>
            <div className="recommendation-info">
              <p className="similarity-score">
                Match Score: {Math.round(rec.similarity_score * 100)}%
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

function Home() {
  const [videoLink, setVideoLink] = useState("");
  const [summary, setSummary] = useState([]);
  const [urduSummary, setUrduSummary] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [progressVisible, setProgressVisible] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [inputMode, setInputMode] = useState("youtube");
  const [userId, setUserId] = useState(null);
  const [userName, setUserName] = useState("");
  const [reviewSummary, setReviewSummary] = useState(null);
  const [language, setLanguage] = useState("en");
  const [recommendations, setRecommendations] = useState([]);
  const [showRecommendations, setShowRecommendations] = useState(false);

  // Check authentication status
  useEffect(() => {
    const checkAuth = async () => {
      try {
        const res = await fetch("http://localhost:5000/check-session", {
          credentials: "include",
        });
        
        if (res.ok) {
          const data = await res.json();
          if (data.authenticated && data.user) {
            localStorage.setItem("isAuthenticated", "true");
            localStorage.setItem("user", JSON.stringify(data.user));
            setUserId(data.user.id);
            setUserName(data.user.name || "");
          } else {
            localStorage.removeItem("isAuthenticated");
            localStorage.removeItem("user");
            setUserId(null);
            setUserName("");
          }
        } else {
          localStorage.removeItem("isAuthenticated");
          localStorage.removeItem("user");
          setUserId(null);
          setUserName("");
        }
      } catch (err) {
        console.error("Auth check error:", err);
        localStorage.removeItem("isAuthenticated");
        localStorage.removeItem("user");
        setUserId(null);
        setUserName("");
      }
    };

    checkAuth();
    window.addEventListener("authStateChanged", checkAuth);
    return () => window.removeEventListener("authStateChanged", checkAuth);
  }, []);

  // Progress polling
  useEffect(() => {
    let intervalId;

    if (loading) {
      setProgressVisible(true);
      intervalId = setInterval(async () => {
        try {
          const response = await axios.get("http://localhost:5000/progress");
          if (response.data?.progress !== undefined) {
            setProgress(response.data.progress);
            if (response.data.progress >= 100) {
              clearInterval(intervalId);
              setShowRecommendations(true);
            }
          }
        } catch (err) {
          console.error("Progress error:", err);
          clearInterval(intervalId);
        }
      }, 500);
    }

    return () => clearInterval(intervalId);
  }, [loading]);

  const handleLinkChange = (event) => {
    setVideoLink(event.target.value);
    setError("");
  };

  const handleFileChange = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
      setError("");
    }
  };

  const isValidYouTubeLink = (url) => {
    const youtubeRegex = /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$/;
    return youtubeRegex.test(url);
  };

  const handleGenerateClick = async () => {
    const isAuthenticated = localStorage.getItem("isAuthenticated") === "true";
    if (!isAuthenticated) {
      setError("Please sign in to Continue Summarizing");
      return;
    }

    setLoading(true);
    setError("");
    setSummary([]);
    setUrduSummary(null);
    setProgress(0);
    setProgressVisible(true);
    setReviewSummary(null);
    setLanguage("en");
    setRecommendations([]);
    setShowRecommendations(false);

    try {
      let response;
      let sourceTitle = "";

      if (inputMode === "youtube") {
        if (!videoLink.trim() || !isValidYouTubeLink(videoLink)) {
          setError("Please enter a valid YouTube URL.");
          setLoading(false);
          return;
        }
        
        const videoId = extractVideoId(videoLink);
        if (!videoId) {
          setError("Could not extract video ID from the URL.");
          setLoading(false);
          return;
        }

        sourceTitle = `YouTube Video ${videoId}`;
        
        try {
          response = await axios.post(
            "http://localhost:5000/summarize", 
            { video_url: videoLink },
            { withCredentials: true }
          );

          if (response.data?.summary) {
            setSummary(response.data.summary);
            setLanguage(response.data.language || "en");
            
            // Set Urdu summary if available
            if (response.data.urdu_summary) {
              setUrduSummary(response.data.urdu_summary);
            }
            
            // Set recommendations if available
            if (response.data.recommendations) {
              setRecommendations(response.data.recommendations);
              setShowRecommendations(true);
              console.log('Received recommendations:', response.data.recommendations);
            }
            
            // Save summary to database
            try {
              const saveResponse = await axios.post(
                "http://localhost:5000/save-summaries",
                {},
                { withCredentials: true }
              );
              console.log("Summary saved:", saveResponse.data);
            } catch (err) {
              console.error("Error saving to database:", err);
            }
          }
        } catch (err) {
          let errorMessage = "An error occurred while processing the video.";
          if (err.response?.data?.error) {
            if (err.response.data.error.includes("No suitable transcript found")) {
              errorMessage = "This video doesn't have captions enabled. Please try a video with captions.";
            } else if (err.response.data.error.includes("Video unavailable")) {
              errorMessage = "This video is unavailable. Please check the URL and try again.";
            } else {
              errorMessage = err.response.data.error;
            }
          }
          setError(errorMessage);
          return;
        }
      } else {
        if (!selectedFile) {
          setError("Please select a file to upload.");
          setLoading(false);
          return;
        }

        sourceTitle = selectedFile.name;
        const formData = new FormData();
        formData.append("file", selectedFile);

        try {
          response = await axios.post(
            "http://localhost:5000/upload", 
            formData, 
            {
              headers: { "Content-Type": "multipart/form-data" },
              withCredentials: true
            }
          );

          if (response.data?.summary) {
            setSummary(response.data.summary);
            setLanguage(response.data.language || "en");
            
            // Save summary to database
            try {
              const saveResponse = await axios.post(
                "http://localhost:5000/save-summaries",
                {},
                { withCredentials: true }
              );
              console.log("Summary saved:", saveResponse.data);
            } catch (err) {
              console.error("Error saving to database:", err);
            }
          }
        } catch (err) {
          let errorMessage = "An error occurred while processing the file.";
          if (err.response?.data?.error) {
            errorMessage = err.response.data.error;
          }
          setError(errorMessage);
          return;
        }
      }
    } catch (err) {
      setError(err.message || "An error occurred while processing the video.");
    } finally {
      setLoading(false);
    }
  };

  const extractVideoId = (url) => {
    const regExp = /^.*(youtu.be\/|v\/|u\/\w\/|embed\/|watch\?v=|&v=)([^#&?]*).*/;
    const match = url.match(regExp);
    return match && match[2].length === 11 ? match[2] : null;
  };

  const resetSummarizerState = () => {
    setVideoLink("");
    setSummary([]);
    setUrduSummary(null);
    setError("");
    setLoading(false);
    setProgress(0);
    setProgressVisible(false);
    setSelectedFile(null);
    setReviewSummary(null);
    setLanguage("en");
    setRecommendations([]);
    setShowRecommendations(false);
    // Scroll to top of the page
    window.scrollTo({
      top: 0,
      behavior: 'smooth'
    });
  };

  const toggleInputMode = () => {
    setInputMode(inputMode === "youtube" ? "file" : "youtube");
    resetSummarizerState();
  };

  const handleReviewSummary = (summaryData) => {
    setReviewSummary(summaryData);
  };

  // Add styles for recommendations
  const recommendationStyles = `
    .recommendations-container {
      margin-top: 2rem;
      padding: 1rem;
      background: #f8f9fa;
      border-radius: 8px;
    }

    .recommendations-container h3 {
      color: #333;
      margin-bottom: 1rem;
      font-size: 1.5rem;
    }

    .recommendations-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 1rem;
      margin-top: 1rem;
    }

    .recommendation-card {
      background: white;
      border-radius: 8px;
      overflow: hidden;
      box-shadow: 0 2px 4px rgba(0,0,0,0.1);
      transition: transform 0.2s;
    }

    .recommendation-card:hover {
      transform: translateY(-5px);
    }

    .recommendation-info {
      padding: 1rem;
    }

    .similarity-score {
      color: #666;
      font-size: 0.9rem;
      margin: 0;
    }
  `;

  return (
    <div className="home-container">
      <style>{recommendationStyles}</style>
      <div className="container">
        <div className="text-content">
          <div id="mainText1">YouTube Video with</div>
          <div id="mainText2">Video Summarizer</div>
          <div id="subText">
            Summarize YouTube Videos in English, Hindi, and Urdu
            <br />
            <small style={{ fontSize: '0.8em' }}>
              {inputMode === 'youtube' ? '(Video must have captions enabled)' : '(Audio must be clear for best results)'}
            </small>
          </div>
          {userName && <div className="welcome-message">Welcome, {userName}</div>}
        </div>

        <div className="InputContainer">
          <div className="mode-toggle">
            <button
              type="button"
              onClick={toggleInputMode}
              className={`toggle-btn ${inputMode === "youtube" ? "active" : ""}`}
            >
              YouTube
            </button>
            <button
              type="button"
              onClick={toggleInputMode}
              className={`toggle-btn ${inputMode === "file" ? "active" : ""}`}
            >
              File Upload
            </button>
          </div>

          {inputMode === "youtube" ? (
            <input
              className="input"
              type="text"
              placeholder="Paste YouTube link here"
              value={videoLink}
              onChange={handleLinkChange}
            />
          ) : (
            <div className="file-upload-container">
              <input
                type="file"
                id="file-upload"
                accept=".mp4,.mp3"
                onChange={handleFileChange}
                hidden
              />
              <label htmlFor="file-upload" className="file-upload-label">
                {selectedFile ? selectedFile.name : "Choose MP4 file"}
              </label>
            </div>
          )}

          <button 
            className="button" 
            onClick={handleGenerateClick} 
            disabled={loading || (!videoLink && !selectedFile)}
          >
            {loading ? (
              <>
                <span className="spinner"></span> Processing...
              </>
            ) : (
              "Summarize"
            )}
          </button>
        </div>

        {error && <div className="error-message">{error}</div>}

        {progressVisible && (
          <div className="progress-container">
            <p>Processing... {progress}%</p>
            <div className="progress-bar">
              <div 
                className="progress-bar-fill" 
                style={{ width: `${progress}%` }}
              ></div>
            </div>
          </div>
        )}

        {(summary.length > 0 || reviewSummary) && (
          <div className="result">
            <h1 id="VideoSummary">
              {reviewSummary ? "Reviewing Saved Summary" : "Video Summary"}
              {language === "indic" && " (Hindi/Urdu)"}
            </h1>
            {reviewSummary && (
              <div className="summary-info">
                <p>
                  <strong>Source:</strong> {reviewSummary.source_type === 'youtube' ? 'YouTube' : 'File'} - {reviewSummary.source_title}
                </p>
                <p>
                  <strong>Date:</strong> {new Date(reviewSummary.date).toLocaleString()}
                </p>
                {reviewSummary.language && (
                  <p>
                    <strong>Language:</strong> {reviewSummary.language === 'indic' ? 'Hindi/Urdu' : 'English'}
                  </p>
                )}
              </div>
            )}
            <div className="summary-container">
              <div className="summary-content">
                <div className="summary-points">
                  {summary.map((point, index) => (
                    <div key={index} className="summary-point">
                      <span className="bullet-point">•</span>
                      <span className="point-text">{point}</span>
                    </div>
                  ))}
                </div>
                {showRecommendations && recommendations.length > 0 && (
                  <VideoRecommendations recommendations={recommendations} />
                )}
                <button
                  className="summarize-another-btn"
                  onClick={resetSummarizerState}
                >
                  Summarize Another Video
                </button>
              </div>
            </div>
          </div>
        )}

        {summary && (
          <div className="mt-8">
            <TextSummarizer 
              summary={summary} 
              urduSummary={urduSummary}
              language={language}
              onReview={handleReviewSummary}
            />
          </div>
        )}
      </div>

      <History userId={userId} onReviewSummary={handleReviewSummary} />
      <WebBenefits />
      <UseCase />
      <FAQ />
      <MReview />
      <ReviewForm />
    </div>
  );
}

export default Home;