import React, { useState } from "react";
import "./style.css";

function ReviewForm() {
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [comment, setComment] = useState("");
  const [rating, setRating] = useState(0);
  const [showForm, setShowForm] = useState(false); // State to toggle form visibility

  const handleSubmit = (e) => {
    e.preventDefault();

    // Form submission logic
    const reviewData = {
      user_name: `${firstName} ${lastName}`,
      rating,
      review_text: comment,
    };

    // Send data to Flask backend
    fetch("http://localhost:5000/api/reviews", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(reviewData),
    })
      .then((response) => response.json())
      .then((data) => {
        console.log("Review submitted successfully:", data);
        // Clear the form
        setFirstName("");
        setLastName("");
        setComment("");
        setRating(0);
        setShowForm(false); // Hide the form after submission
      })
      .catch((error) => {
        console.error("Error submitting review:", error);
      });
  };

  return (
    <div className="review-form-container">
      {!showForm && (
        <button onClick={() => setShowForm(true)} className="open-form-button">
          Submit Review
        </button>
      )}

      {showForm && (
        <form onSubmit={handleSubmit} className="review-form">
          <button
            type="button"
            className="close-form-button"
            onClick={() => setShowForm(false)} // Close the form when clicked
          >
            ×
          </button>
          <h2>Leave a Review</h2>

          <div className="form-field">
            <label>First Name:</label>
            <input
              type="text"
              value={firstName}
              onChange={(e) => setFirstName(e.target.value)}
              placeholder="Enter your first name"
              required
            />
          </div>

          <div className="form-field">
            <label>Last Name:</label>
            <input
              type="text"
              value={lastName}
              onChange={(e) => setLastName(e.target.value)}
              placeholder="Enter your last name"
              required
            />
          </div>

          <div className="form-field">
            <label>Comment:</label>
            <textarea
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Write your review here"
              required
            />
          </div>

          <div className="form-field">
            <label>Rating:</label>
            <div className="star-rating">
              {[1, 2, 3, 4, 5].map((star) => (
                <span
                  key={star}
                  className={`star ${star <= rating ? "selected" : ""}`}
                  onClick={() => setRating(star)}
                >
                  ★
                </span>
              ))}
            </div>
          </div>

          <button type="submit" className="submit-button">
            Submit Review
          </button>
        </form>
      )}
    </div>
  );
}

export default ReviewForm;
