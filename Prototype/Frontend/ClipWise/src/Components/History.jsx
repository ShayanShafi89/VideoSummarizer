import React, { useEffect, useState } from "react";
import axios from "axios";
import "./History.css";

function History({ userId }) {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isOpen, setIsOpen] = useState(true);
  const [error, setError] = useState(null);
  const [selectedSummary, setSelectedSummary] = useState(null);
  const [reviewMode, setReviewMode] = useState(false);
  const [currentReviewIndex, setCurrentReviewIndex] = useState(0);

  // Format summary points into clean bullet points
  const formatBulletPoints = (summary) => {
    if (!summary) return [];
    
    // Handle array input
    if (Array.isArray(summary)) {
      return summary
        .map(point => {
          // Clean up each point
          if (typeof point !== 'string') point = String(point);
          return point
            .replace(/^['"\[\]\s]+|['"\[\]\s]+$/g, '') // Remove unwanted chars
            .replace(/,$/, '') // Remove trailing commas
            .trim();
        })
        .filter(point => point.length > 0) // Remove empty points
        .map(point => {
          // Capitalize and add period if needed
          if (point.length > 0) {
            point = point.charAt(0).toUpperCase() + point.slice(1);
            if (!point.endsWith('.')) point += '.';
          }
          return point;
        });
    }
    
    // Handle string input
    if (typeof summary === 'string') {
      // Try to parse as JSON array if it looks like one
      if (summary.startsWith('[')) {
        try {
          const parsed = JSON.parse(summary.replace(/'/g, '"'));
          return formatBulletPoints(parsed);
        } catch (e) {
          // If parsing fails, continue with string splitting
        }
      }
      
      // Split by periods and clean each point
      return summary.split('.')
        .map(point => point.trim())
        .filter(point => point.length > 0)
        .map(point => {
          point = point.replace(/^['"\[\]\s]+|['"\[\]\s]+$/g, '');
          if (point.length > 0) {
            point = point.charAt(0).toUpperCase() + point.slice(1);
            if (!point.endsWith('.')) point += '.';
          }
          return point;
        });
    }
    
    return [];
  };

  useEffect(() => {
    const fetchHistory = async () => {
      if (!userId) {
        setLoading(false);
        setError("Please sign in to view history");
        return;
      }

      try {
        setLoading(true);
        setError(null);
        
        const response = await axios.get("http://localhost:5000/api/history", {
          withCredentials: true
        });
        
        const formattedHistory = response.data.map(item => ({
          id: item.id || `db_${item.summary_id}`,
          source_type: item.source_type,
          source_title: item.source_title,
          summary: formatBulletPoints(item.summary),
          date: item.date || item.created_at,
          content: item.content || ""
        }));

        setHistory(formattedHistory);
      } catch (err) {
        console.error("Error fetching history:", err);
        setError(err.response?.data?.error || "Failed to load history");
      } finally {
        setLoading(false);
      }
    };

    if (isOpen) {
      fetchHistory();
    }
  }, [isOpen, userId]);

  const togglePanel = () => setIsOpen(!isOpen);

  const formatDate = (dateString) => {
    if (!dateString) return "Unknown date";
    const date = new Date(dateString);
    return date.toLocaleString();
  };

  const openSummaryPopup = (item) => {
    setSelectedSummary({
      ...item,
      summary: formatBulletPoints(item.summary)
    });
    setReviewMode(false);
  };

  const closeSummaryPopup = () => {
    setSelectedSummary(null);
    setReviewMode(false);
  };

  const startReview = () => {
    if (!selectedSummary) return;
    setReviewMode(true);
    setCurrentReviewIndex(0);
  };

  const nextReviewPoint = () => {
    if (selectedSummary && currentReviewIndex < selectedSummary.summary.length - 1) {
      setCurrentReviewIndex(currentReviewIndex + 1);
    }
  };

  const prevReviewPoint = () => {
    if (currentReviewIndex > 0) {
      setCurrentReviewIndex(currentReviewIndex - 1);
    }
  };

  return (
    <>
      <div className={`history-sidebar ${isOpen ? "open" : "closed"}`}>
        <div className="sidebar-header">
          <button className="close-btn" onClick={togglePanel} aria-label="Close panel">
            &times;
          </button>
          <h3>Summary History</h3>
          <button 
            className="refresh-btn"
            onClick={() => window.location.reload()}
            title="Refresh history"
          >
            ↻
          </button>
        </div>

        {error && (
          <div className="error-message">
            {error}
            <button onClick={() => setError(null)} aria-label="Dismiss error">
              &times;
            </button>
          </div>
        )}

        {isOpen && (
          <div className="history-content">
            {loading ? (
              <div className="loading-spinner"></div>
            ) : history.length === 0 ? (
              <div className="empty-state">
                {userId ? (
                  <p>No summaries yet. Summarize a video to see it here!</p>
                ) : (
                  <p>Please sign in to view your history</p>
                )}
              </div>
            ) : (
              <div className="history-items">
                {history.map((item) => (
                  <div 
                    key={item.id} 
                    className="history-item"
                    onClick={() => openSummaryPopup(item)}
                  >
                    <div className="summary-header">
                      <h4>
                        {item.source_type === 'youtube' ? '🎬 ' : '📄 '}
                        {item.source_title}
                      </h4>
                    </div>
                    
                    <div className="summary-body">
                      {item.summary.length > 0 ? (
                        <ul className="preview-bullet-points">
                          {item.summary.slice(0, 2).map((point, i) => (
                            <li key={i}>
                              <span className="bullet">•</span>
                              <span className="point-text">{point}</span>
                            </li>
                          ))}
                          {item.summary.length > 2 && (
                            <li className="see-more">... (click to see more)</li>
                          )}
                        </ul>
                      ) : (
                        <p>No summary available</p>
                      )}
                    </div>
                    
                    <div className="summary-footer">
                      <span className="date">
                        {formatDate(item.date)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Summary Popup */}
      {selectedSummary && (
        <div className="summary-popup-overlay" onClick={closeSummaryPopup}>
          <div className="summary-popup-content" onClick={(e) => e.stopPropagation()}>
            <button 
              className="close-popup-btn" 
              onClick={closeSummaryPopup}
              aria-label="Close popup"
            >
              &times;
            </button>
            
            <h3>
              {selectedSummary.source_type === 'youtube' ? '🎬 ' : '📄 '}
              {selectedSummary.source_title}
            </h3>
            
            {reviewMode ? (
              <div className="review-mode">
                <div className="review-content">
                  <h4>Summary Point {currentReviewIndex + 1} of {selectedSummary.summary.length}</h4>
                  <div className="review-point">
                    <span className="bullet">•</span>
                    <span>{selectedSummary.summary[currentReviewIndex]}</span>
                  </div>
                  {selectedSummary.content && (
                    <div className="original-content">
                      <h5>Original Content:</h5>
                      <p>{selectedSummary.content}</p>
                    </div>
                  )}
                </div>
                <div className="review-controls">
                  <button 
                    onClick={prevReviewPoint}
                    disabled={currentReviewIndex === 0}
                  >
                    Previous
                  </button>
                  <button 
                    onClick={nextReviewPoint}
                    disabled={currentReviewIndex === selectedSummary.summary.length - 1}
                  >
                    Next
                  </button>
                </div>
              </div>
            ) : (
              <>
                <div className="popup-summary-body">
                  {selectedSummary.summary.length > 0 ? (
                    <ul className="clean-bullet-points">
                      {selectedSummary.summary.map((point, i) => (
                        <li key={i}>
                          <span className="bullet">•</span>
                          <span className="point-text">{point}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p>No summary points available</p>
                  )}
                </div>
                
                {/* <div className="popup-summary-footer">
                  {selectedSummary.summary.length > 0 && (
                    <button 
                      className="review-btn"
                      onClick={startReview}
                    >
                      Review Summary
                    </button>
                  )}
                  <span className="date">
                    {formatDate(selectedSummary.date)}
                  </span>
                </div> */}
              </>
            )}
          </div>
        </div>
      )}

      <button
        className={`toggle-panel-btn ${isOpen ? "open" : ""}`}
        onClick={togglePanel}
        aria-label={isOpen ? "Collapse history" : "Expand history"}
      >
        {isOpen ? "‹" : "›"}
      </button>
    </>
  );
}

export default History;