import React, { useEffect, useState } from "react";
import "./style.css";

function FAQ() {
  const [faqs, setFaqs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    setLoading(true);
    fetch("http://127.0.0.1:5000/api/faqs")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Failed to fetch FAQs");
        }
        const contentType = response.headers.get("content-type");
        if (!contentType || !contentType.includes("application/json")) {
          throw new Error("Received non-JSON response from the server");
        }
        return response.json();
      })
      .then((data) => {
        const updatedData = data.map((faq) => ({ ...faq, open: false }));
        setFaqs(updatedData);
        setError(null);
      })
      .catch((error) => {
        console.error("Error fetching FAQ data:", error);
        setError("Failed to load FAQs. Please try again later.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  const toggleFAQ = (index) => {
    setFaqs((prevFaqs) =>
      prevFaqs.map((faq, i) =>
        i === index ? { ...faq, open: !faq.open } : { ...faq, open: false }
      )
    );
  };

  if (loading) {
    return (
      <section className="faq-section">
        <div className="faq-container">
          <div className="faq-loader">
            <div className="loader-spinner"></div>
            <span>Loading frequently asked questions...</span>
          </div>
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="faq-section">
        <div className="faq-container">
          <div className="faq-error">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              <path d="M15 9L9 15M9 9L15 15" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            <p>{error}</p>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="faq-section">
      <div className="faq-container">
        <div className="section-header">
          <h2 style={{color: "var(--primary-color)"}}>Frequently Asked Questions</h2>
          <p className="section-description">
            Find answers to common questions about our video summarization service
          </p>
        </div>

        <div className="faq-grid">
          {faqs.length > 0 ? (
            faqs.map((faq, index) => (
              <div
                key={faq.id}
                className={`faq-item ${faq.open ? "open" : ""}`}
                onClick={() => toggleFAQ(index)}
              >
                <div className="faq-question">
                  <div className="question-content">
                    <svg className="question-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                      <path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                      <path d="M9.09 9C9.3251 8.33167 9.78915 7.76811 10.4 7.40913C11.0108 7.05016 11.7289 6.91894 12.4272 7.03871C13.1255 7.15849 13.7588 7.52152 14.2151 8.06353C14.6713 8.60553 14.9211 9.29152 14.92 10C14.92 12 11.92 13 11.92 13" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                      <path d="M12 17H12.01" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                    <h3>{faq.question}</h3>
                  </div>
                  <svg
                    className="arrow-icon"
                    width="24"
                    height="24"
                    viewBox="0 0 24 24"
                    fill="none"
                    xmlns="http://www.w3.org/2000/svg"
                  >
                    <path
                      d="M6 9L12 15L18 9"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                </div>
                <div className={`faq-answer ${faq.open ? "show" : ""}`}>
                  <p>{faq.answer}</p>
                </div>
              </div>
            ))
          ) : (
            <div className="no-faqs">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                <path d="M12 16V12M12 8H12.01" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              <p>No FAQs available at the moment.</p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

export default FAQ;
