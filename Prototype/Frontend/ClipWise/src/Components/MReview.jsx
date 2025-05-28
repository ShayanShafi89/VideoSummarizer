import React, { useState, useEffect, useRef, useCallback } from "react";
import "./style.css";

function MReview() {
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [currentSlide, setCurrentSlide] = useState(0);
  const [isDragging, setIsDragging] = useState(false);
  const [startX, setStartX] = useState(0);
  const [scrollLeft, setScrollLeft] = useState(0);
  const sliderRef = useRef(null);
  const autoPlayRef = useRef(null);
  const touchStartRef = useRef(null);

  useEffect(() => {
    setLoading(true);
    fetch("http://localhost:5000/api/reviews")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Failed to fetch reviews");
        }
        return response.json();
      })
      .then((data) => {
        setReviews(Array.isArray(data) ? data : []);
        setError(null);
      })
      .catch((error) => {
        console.error("Error fetching reviews:", error);
        setError("Failed to load reviews. Please try again later.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  const handleSlideChange = useCallback((index) => {
    if (!sliderRef.current) return;
    
    const slider = sliderRef.current;
    const slideWidth = slider.offsetWidth;
    slider.scrollTo({
      left: slideWidth * index,
      behavior: isDragging ? 'auto' : 'smooth'
    });
    setCurrentSlide(index);
  }, [isDragging]);

  useEffect(() => {
    const slider = sliderRef.current;
    if (!slider) return;

    const handleScroll = () => {
      const slideWidth = slider.offsetWidth;
      const newSlide = Math.round(slider.scrollLeft / slideWidth);
      if (newSlide !== currentSlide) {
        setCurrentSlide(newSlide);
      }
    };

    slider.addEventListener('scroll', handleScroll);
    return () => slider.removeEventListener('scroll', handleScroll);
  }, [currentSlide]);

  useEffect(() => {
    if (isDragging || !reviews.length) return;
    
    const nextSlide = () => {
      setCurrentSlide((current) => {
        const next = (current + 1) % reviews.length;
        handleSlideChange(next);
        return next;
      });
    };

    autoPlayRef.current = setInterval(nextSlide, 4000);

    return () => {
      if (autoPlayRef.current) {
        clearInterval(autoPlayRef.current);
      }
    };
  }, [reviews.length, isDragging, handleSlideChange]);

  const handleTouchStart = (e) => {
    setIsDragging(true);
    touchStartRef.current = {
      x: e.touches[0].clientX,
      scrollLeft: sliderRef.current.scrollLeft
    };
  };

  const handleTouchMove = (e) => {
    if (!isDragging || !touchStartRef.current) return;

    const touchDelta = touchStartRef.current.x - e.touches[0].clientX;
    sliderRef.current.scrollLeft = touchStartRef.current.scrollLeft + touchDelta;
  };

  const handleTouchEnd = () => {
    setIsDragging(false);
    touchStartRef.current = null;
    
    const slider = sliderRef.current;
    const slideWidth = slider.offsetWidth;
    const newSlide = Math.round(slider.scrollLeft / slideWidth);
    handleSlideChange(newSlide);
  };

  const handleMouseDown = (e) => {
    setIsDragging(true);
    setStartX(e.pageX - sliderRef.current.offsetLeft);
    setScrollLeft(sliderRef.current.scrollLeft);
  };

  const handleMouseMove = (e) => {
    if (!isDragging) return;
    e.preventDefault();
    const x = e.pageX - sliderRef.current.offsetLeft;
    const walk = (x - startX) * 2;
    sliderRef.current.scrollLeft = scrollLeft - walk;
  };

  const handleMouseUp = () => {
    setIsDragging(false);
    const slider = sliderRef.current;
    const slideWidth = slider.offsetWidth;
    const newSlide = Math.round(slider.scrollLeft / slideWidth);
    handleSlideChange(newSlide);
  };

  const renderReviewCard = (review, index) => (
    <div key={index} className={`review-slide ${currentSlide === index ? 'active' : ''}`}>
      <div className="review-card-glass">
        <div className="reviewer-info">
          <div 
            className="reviewer-avatar"
          >
            {(review.user_name || "Anonymous").charAt(0)}
          </div>
          <div className="reviewer-details">
            <h3>{review.user_name || "Anonymous"}</h3>
            <div className="verified-user">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path d="M20 6L9 17L4 12" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              Verified User
            </div>
            <div className="star-rating">
              {[...Array(5)].map((_, i) => (
                <span key={i} className={i < (review.rating || 0) ? "star filled" : "star"}>
                  ★
                </span>
              ))}
            </div>
          </div>
        </div>
        <div className="review-content">
          <p className="review-text">{review.review_text || "No review text provided."}</p>
        </div>
      </div>
    </div>
  );

  if (loading) {
    return (
      <section className="review-section">
        <div className="review-container">
          <div className="section-header">
            <span className="section-badge">Testimonials</span>
            <h2>What Our Users Say</h2>
          </div>
          <div className="review-loader">
            <div className="loader-spinner"></div>
            <span>Loading reviews...</span>
          </div>
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="review-section">
        <div className="review-container">
          <div className="section-header">
            <h2 style={{color: "var(--light-color)"}}>What Our Users Say</h2>
          </div>
          <div className="review-error">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              <path d="M15 9L9 15M9 9L15 15" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            <p>{error}</p>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="review-section">
      <div className="review-container">
        <div className="section-header">
          <h2>What Our Users Say</h2>
        </div>

        <div className="slider-container">
          <div 
            className={`reviews-slider ${isDragging ? 'dragging' : ''}`}
            ref={sliderRef}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={handleMouseUp}
            onMouseLeave={handleMouseUp}
            onTouchStart={handleTouchStart}
            onTouchMove={handleTouchMove}
            onTouchEnd={handleTouchEnd}
          >
            {reviews.map((review, index) => renderReviewCard(review, index))}
          </div>

          <div className="slider-dots">
            {reviews.map((_, index) => (
              <button
                key={index}
                className={`slider-dot ${currentSlide === index ? 'active' : ''}`}
                onClick={() => handleSlideChange(index)}
                aria-label={`Go to slide ${index + 1}`}
              />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export default MReview;
