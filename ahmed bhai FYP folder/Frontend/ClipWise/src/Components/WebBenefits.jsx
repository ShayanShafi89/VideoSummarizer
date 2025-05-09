import React, { useState, useEffect } from "react";
import "./style.css";

function WebBenefits() {
  const [benefit, setBenefit] = useState(null);
  const [id] = useState(1);

  useEffect(() => {
    const fetchBenefitById = () => {
      fetch(`http://localhost:5000/api/web-benefits/${id}`)
        .then((response) => {
          console.log("Response status:", response.status);
          if (!response.ok) {
            throw new Error("No benefit found for the given ID.");
          }
          return response.json();
        })
        .then((data) => {
          console.log("Fetched data:", data);
          setBenefit(data);
        })
        .catch((error) => console.error("Error fetching data:", error));
    };

    fetchBenefitById();
  }, [id]);

  return (
    <div className="hero-container">
      {benefit ? (
        <div className="hero">
          <div className="hero-content">
            <h2>{benefit.heading}</h2>
            <p>{benefit.description}</p>
          </div>
          <img src={`data:image/jpeg;base64,${benefit.image}`} alt="Benefit" />
        </div>
      ) : (
        <p>No benefit found</p>
      )}
    </div>
  );
}

export default WebBenefits;
