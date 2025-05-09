import React, { useState, useEffect } from "react";
import axios from "axios";
import WebBenefits from "./WebBenefits";
import UseCase from "./UseCase";
import TextSummarizer from "./TextSummarizer";
import FAQ from "./FAQ.JSX";
import "./style.css";
import ReviewForm from "./ReviewForm";
import MReview from "./MReview";

function Home() {
  const [videoLink, setVideoLink] = useState("");
  const [summary, setSummary] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [progressVisible, setProgressVisible] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [inputMode, setInputMode] = useState("youtube"); // 'youtube' or 'file'

  // ✅ Check Google session directly from Home
  useEffect(() => {
    const checkGoogleSession = async () => {
      const isAuthed = localStorage.getItem("isAuthenticated") === "true";

      if (!isAuthed) {
        try {
          const res = await fetch("http://localhost:5000/get-session-user", {
            credentials: "include",
          });

          if (res.ok) {
            const data = await res.json();
            localStorage.setItem("isAuthenticated", "true");
            localStorage.setItem("userName", data.name);
            window.dispatchEvent(new Event("authChanged"));
          }
        } catch (err) {
          console.error("Session fetch error:", err);
        }
      }
    };

    checkGoogleSession();
  }, []);

  useEffect(() => {
    let intervalId;

    if (loading) {
      setProgressVisible(true); // Show the progress bar
      intervalId = setInterval(async () => {
        try {
          const response = await axios.get("http://localhost:5000/progress");
          if (response.data && response.data.progress !== undefined) {
            setProgress(response.data.progress);
            if (response.data.progress >= 100) {
              clearInterval(intervalId); // Stop polling when progress reaches 100%
            }
          }
        } catch (err) {
          console.error("Error fetching progress:", err);
          clearInterval(intervalId); // Stop polling on error
        }
      }, 500);
    }

    return () => clearInterval(intervalId); // Cleanup on unmount or loading completion
  }, [loading]);

  const handleLinkChange = (event) => {
    setVideoLink(event.target.value);
    setError("");
  };

  const handleFileChange = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
      setError(""); // Clear any previous error
    }
  };

  const isValidYouTubeLink = (url) => {
    const youtubeRegex = /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$/;
    return youtubeRegex.test(url);
  };

  const handleGenerateClick = async () => {
    setLoading(true);
    setError("");
    setSummary([]);
    setProgress(0);
    setProgressVisible(true); // Show progress when starting

    try {
      let response;
      if (inputMode === "youtube") {
        if (!videoLink.trim() || !isValidYouTubeLink(videoLink)) {
          setError("Please enter a valid YouTube URL.");
          setLoading(false);
          return;
        }
        response = await axios.post("http://localhost:5000/summarize", {
          video_url: videoLink,
        });
      } else {
        if (!selectedFile) {
          setError("Please select a file to upload.");
          setLoading(false);
          return;
        }

        const formData = new FormData();
        formData.append("file", selectedFile);

        response = await axios.post("http://localhost:5000/upload", formData, {
          headers: {
            "Content-Type": "multipart/form-data; boundary=" + formData._boundary,
          },
        });
      }

      if (response.data && response.data.summary) {
        setSummary(response.data.summary);
      }
    } catch (err) {
      setError("An error occurred while processing your request.");
      console.error("Error:", err);
    } finally {
      setLoading(false);
    }
  };

  const resetSummarizerState = () => {
    setVideoLink("");
    setSelectedFile(null);
    setSummary([]);
    setError("");
    setProgress(0);
    setProgressVisible(false);
  };

  const toggleInputMode = () => {
    setInputMode((prev) => (prev === "youtube" ? "file" : "youtube"));
    setVideoLink("");
    setSelectedFile(null);
    setError("");
  };

  return (
    <>
      <div className="container">
        <div className="text-content">
          <div id="mainText1">YouTube Video with</div>
          <div id="mainText2">Video Summarizer</div>
          <div id="subText">Summarize YouTube Video in Seconds</div>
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
                accept=".mp4"
                onChange={handleFileChange}
                hidden
              />
              <label htmlFor="file-upload" className="file-upload-label">
                {selectedFile ? selectedFile.name : "Choose MP4 file"}
              </label>
            </div>
          )}

          <button className="button" onClick={handleGenerateClick} disabled={loading}>
            {loading ? "Processing..." : "Summarize"}
          </button>
        </div>

        {progressVisible && (
          <div className="progress-container">
            <p>Processing... {progress}%</p>
            <div className="progress-bar">
              <div className="progress-bar-fill" style={{ width: `${progress}%` }}></div>
            </div>
          </div>
        )}

        {summary.length > 0 && (
          <div className="result">
            <h1 id="VideoSummary">Video Summary</h1>
            <TextSummarizer summary={summary} />
            <button onClick={resetSummarizerState}>Summarize Another Video</button>
          </div>
        )}
      </div>

      <WebBenefits />
      <UseCase />
      <FAQ />
      <MReview />
      <ReviewForm />
    </>
  );
}

export default Home;
