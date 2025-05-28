import React, { useEffect, useState } from "react";
import "./style.css";

function UseCase() {
  const [useCases, setUseCases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    setLoading(true);
    fetch("http://localhost:5000/api/usecases")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Network response was not ok");
        }
        return response.json();
      })
      .then((data) => {
        console.log("Fetched data:", data);
        setUseCases(data);
        setError(null);
      })
      .catch((error) => {
        console.error("Error fetching use cases:", error);
        setError("Failed to load use cases. Please try again later.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="use-case-section">
        <div className="use-case-container">
          <div className="use-case-loader">
            <div className="loader-spinner"></div>
            <span>Loading use cases...</span>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="use-case-section">
        <div className="use-case-container">
          <div className="use-case-error">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              <path d="M15 9L9 15M9 9L15 15" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            <p>{error}</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <section className="use-case-section">
      <div className="use-case-container">
        <div className="section-header">
          <h2 style={{color: "var(--primary-color)"}}>How ClipWise Can Help You</h2>
          <p className="section-description">
            Discover the various ways our video summarization tool can enhance your content consumption
          </p>
        </div>
        
        <div className="use-case-grid">
          {useCases.length > 0 ? (
            useCases.slice(0, 4).map((useCase) => (
              <div className="use-case-card" key={useCase.id}>
                <div className="card-image-wrapper">
                  {useCase.image ? (
                    <img
                      src={`data:image/png;base64,${useCase.image}`}
                      alt={`Image for ${useCase.heading}`}
                      className="card-image"
                    />
                  ) : (
                    <div className="card-image-placeholder">
                      <svg width="48" height="48" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M19 3H5C3.89543 3 3 3.89543 3 5V19C3 20.1046 3.89543 21 5 21H19C20.1046 21 21 20.1046 21 19V5C21 3.89543 20.1046 3 19 3Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                        <path d="M8.5 10C9.32843 10 10 9.32843 10 8.5C10 7.67157 9.32843 7 8.5 7C7.67157 7 7 7.67157 7 8.5C7 9.32843 7.67157 10 8.5 10Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                        <path d="M21 15L16 10L5 21" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                      </svg>
                    </div>
                  )}
                </div>
                <div className="card-content">
                  <h3 className="card-heading">{useCase.heading}</h3>
                  <p className="card-text">{useCase.text}</p>
                  {/* <a href="#" className="card-link">
                    Learn more
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                      <path d="M5 12H19M19 12L12 5M19 12L12 19" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                  </a> */}
                </div>
              </div>
            ))
          ) : (
            <div className="no-cases">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                <path d="M12 16V12M12 8H12.01" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              <p>No use cases available.</p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

export default UseCase;
