import React, { useState, useEffect } from "react";
import "./style.css";

function ReviewForm() {
  const [formData, setFormData] = useState({
    firstName: "",
    lastName: "",
    comment: "",
    rating: 0,
    title: ""
  });
  const [isOpen, setIsOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitStatus, setSubmitStatus] = useState({ type: "", message: "" });

  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }
    return () => {
      document.body.style.overflow = 'unset';
    };
  }, [isOpen]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleRating = (rating) => {
    setFormData(prev => ({
      ...prev,
      rating
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setSubmitStatus({ type: "", message: "" });

    try {
      const reviewData = {
        user_name: `${formData.firstName} ${formData.lastName}`,
        rating: formData.rating,
        review_text: formData.comment,
        title: formData.title
      };

      const response = await fetch("http://localhost:5000/api/reviews", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(reviewData),
      });

      if (!response.ok) {
        throw new Error("Failed to submit review");
      }

      setSubmitStatus({
        type: "success",
        message: "Thank you for your feedback! Your review has been submitted successfully."
      });

      setTimeout(() => {
        setFormData({
          firstName: "",
          lastName: "",
          comment: "",
          rating: 0,
          title: ""
        });
        setIsOpen(false);
        setSubmitStatus({ type: "", message: "" });
      }, 3000);

    } catch (error) {
      console.error("Error submitting review:", error);
      setSubmitStatus({
        type: "error",
        message: "Something went wrong. Please try again later."
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="review-form-wrapper">
      <div className="review-button-container">
        <button 
          onClick={() => setIsOpen(true)} 
          className="review-trigger-button"
        >
          <div className="button-content">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 20h9" />
              <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
            </svg>
            <div className="button-text">
              <span className="button-main-text">Share Your Experience</span>
              <span className="button-sub-text">Help us improve with your feedback</span>
            </div>
          </div>
        </button>
      </div>

      {isOpen && (
        <div className="modal-overlay" onClick={() => setIsOpen(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <form onSubmit={handleSubmit} className="review-form">
              <div className="form-header">
                <h2>Share Your Experience</h2>
                <p>Help us improve and inspire others with your feedback</p>
              </div>

              <div className="form-fields">
                <div className="form-row">
                  <div className="form-field">
                    <label htmlFor="firstName">First Name</label>
                    <input
                      id="firstName"
                      name="firstName"
                      type="text"
                      value={formData.firstName}
                      onChange={handleChange}
                      placeholder="Enter your first name"
                      required
                    />
                  </div>

                  <div className="form-field">
                    <label htmlFor="lastName">Last Name</label>
                    <input
                      id="lastName"
                      name="lastName"
                      type="text"
                      value={formData.lastName}
                      onChange={handleChange}
                      placeholder="Enter your last name"
                      required
                    />
                  </div>
                </div>

                <div className="form-field">
                  <label htmlFor="title">Review Title</label>
                  <input
                    id="title"
                    name="title"
                    type="text"
                    value={formData.title}
                    onChange={handleChange}
                    placeholder="Give your review a title"
                    required
                  />
                </div>

                <div className="star-rating-field">
                  <label>Your Rating</label>
                  <div className="star-rating-input" role="group" aria-label="Rating">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button
                        key={star}
                        type="button"
                        className={`star ${star <= formData.rating ? "selected" : ""}`}
                        onClick={() => handleRating(star)}
                        aria-label={`${star} star${star === 1 ? "" : "s"}`}
                      >
                        ★
                      </button>
                    ))}
                  </div>
                </div>

                <div className="form-field">
                  <label htmlFor="comment">Your Review</label>
                  <textarea
                    id="comment"
                    name="comment"
                    value={formData.comment}
                    onChange={handleChange}
                    placeholder="Tell us about your experience..."
                    required
                  />
                </div>
              </div>

              {submitStatus.message && (
                <div className={`submit-status ${submitStatus.type}`}>
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    {submitStatus.type === "success" ? (
                      <path d="M22 11.08V12C21.9988 14.1564 21.3005 16.2547 20.0093 17.9818C18.7182 19.709 16.9033 20.9725 14.8354 21.5839C12.7674 22.1953 10.5573 22.1219 8.53447 21.3746C6.51168 20.6273 4.78465 19.2461 3.61096 17.4371C2.43727 15.628 1.87979 13.4881 2.02168 11.3363C2.16356 9.18455 2.99721 7.13631 4.39828 5.49706C5.79935 3.85781 7.69279 2.71537 9.79619 2.24013C11.8996 1.7649 14.1003 1.98232 16.07 2.85999" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    ) : (
                      <path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    )}
                  </svg>
                  <span>{submitStatus.message}</span>
                </div>
              )}

              <button 
                type="submit" 
                className="submit-button" 
                disabled={submitting}
              >
                {submitting ? (
                  <>
                    <div className="loader-spinner"></div>
                    Submitting...
                  </>
                ) : (
                  "Submit Review"
                )}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default ReviewForm;
