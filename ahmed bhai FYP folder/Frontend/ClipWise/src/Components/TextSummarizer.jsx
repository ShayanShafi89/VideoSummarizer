import React from "react";
import "./style.css";

function TextSummarizer({ summary }) {
  
  return (
    <div className="summary-container">
      {summary && summary.length > 0 ? (
        <ul>
          {summary.map((point, index) => (
            <li key={index}>{point}</li>
          ))}
        </ul>
      ) : (
        <p>No summary available.</p>
      )}
    </div>
  );
}

export default TextSummarizer;
