import React from 'react';
import "./style.css";

const TextSummarizer = ({ summary }) => {
  if (!summary || summary.length === 0) {
    return null;
  }

  return (
    <div className="text-summarizer">
      <div className="summary-section">
        {/* <h2 className="text-2xl font-bold mb-4">Summary</h2>
        <ul className="space-y-2">
          {summary.map((point, index) => {
            const text = typeof point.text === 'string' ? point.text : '';
            return (
              <li key={index} className="summary-bullet flex items-start gap-2 hover:bg-gray-50 p-2 rounded">
                <span className="text-gray-400 mr-2">•</span>
                <span className="flex-1">{text || <em>No summary</em>}</span>
              </li>
            );
          })}
        </ul> */}
      </div>
    </div>
  );
};

export default TextSummarizer;
