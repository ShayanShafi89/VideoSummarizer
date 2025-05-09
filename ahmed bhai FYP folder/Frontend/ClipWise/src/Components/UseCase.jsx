import React, { useEffect, useState } from "react";
import "./style.css";

function UseCase() {
  const [useCases, setUseCases] = useState([]);

  useEffect(() => {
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
      })
      .catch((error) => console.error("Error fetching use cases:", error));
  }, []);

  return (
    <div className="card-container">
      <h1>Use Case</h1>
      {useCases.length > 0 ? (
        useCases.slice(0, 4).map((useCase) => (
          <div className="card" key={useCase.id}>
            {useCase.image ? (
              <img
                src={`data:image/png;base64,${useCase.image}`}
                alt={`Image for ${useCase.heading}`}
                className="card-image"
              />
            ) : (
              <div className="card-image-placeholder">No Image Available</div>
            )}
            <div className="card-content">
              <h2 className="card-heading">{useCase.heading}</h2>
              <p className="card-text">{useCase.text}</p>
            </div>
          </div>
        ))
      ) : (
        <p>No use cases available.</p>
      )}
    </div>
  );
}

export default UseCase;
