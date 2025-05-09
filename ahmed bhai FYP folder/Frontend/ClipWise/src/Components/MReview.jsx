import React, { useState, useEffect } from "react";
import "./style.css";

function MReview() {
  const [reviews, setReviews] = useState([]); // Reviews data
  const [currentIndex, setCurrentIndex] = useState(0); // Current slide index
  const cardsToShow = 3; // Number of visible cards

  useEffect(() => {
    fetch("http://localhost:5000/api/reviews")
      .then((response) => response.json())
      .then((data) => {
        console.log(data); // Log API response for debugging
        setReviews(Array.isArray(data) ? data : []); // Ensure reviews is an array
      })
      .catch((error) => console.error("Error fetching reviews:", error));
  }, []);

  // Function to navigate to the next set of reviews
  const nextReview = () => {
    setCurrentIndex((prevIndex) =>
      prevIndex + cardsToShow >= reviews.length ? 0 : prevIndex + cardsToShow
    );
  };

  // Function to navigate to the previous set of reviews
  const prevReview = () => {
    setCurrentIndex((prevIndex) =>
      prevIndex - cardsToShow < 0
        ? reviews.length - cardsToShow
        : prevIndex - cardsToShow
    );
  };

  return (
    <div className="review-container">
      <h2>Reviews</h2>
      <div className="slider-container">
        <button className="prev" onClick={prevReview}>
          ←
        </button>
        <div className="reviews-wrapper">
          <div
            className="review-cards"
            style={{
              transform: `translateX(-${(currentIndex * 100) / cardsToShow}%)`,
              transition: "transform 0.5s ease-in-out",
            }}
          >
            {reviews.length > 0 ? (
              reviews.map((review, index) => (
                <div key={index} className="review-card">
                  <div className="reviewer-info">
                    <div className="reviewer-details">
                      <h3>{review.user_name || "Anonymous"}</h3>
                    </div>
                  </div>
                  <p className="review-text">
                    {review.review_text || "No review text provided."}
                  </p>
                  <div className="review-footer">
                    <div className="star-rating">
                      {"⭐".repeat(review.rating || 0)}{" "}
                      {/* Fallback for missing rating */}
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <p>No reviews available.</p>
            )}
          </div>
        </div>
        <button className="next" onClick={nextReview}>
          →
        </button>
      </div>
    </div>
  );
}

export default MReview;
