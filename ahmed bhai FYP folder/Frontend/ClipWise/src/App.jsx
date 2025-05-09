import React from "react";
import { BrowserRouter as Router, Route, Routes } from "react-router-dom"; // Use Routes instead of Switch in v6+
import "./App.css";
import Navbar from "./Components/Navbar";
import Home from "./Components/Home";
import SignUp from "./Components/SignUp"; // Import the SignUp component
import SignIn from "./Components/SignIn"; // Import SignIn component
import Footer from "./Components/Footer";
import Callback from "./Components/Callback";


function App() {
  return (
    <Router>
      <Navbar /> {/* Navbar is displayed on all pages */}
      <Routes>
        {/* Define routes for each page */}
        <Route path="/" element={<Home />} /> {/* Home route */}
        <Route path="/signup" element={<SignUp />} /> {/* SignUp route */}
        <Route path="/signin" element={<SignIn />} /> {/* SignIn route */}
        <Route path="/callback" element={<Callback />} />

      </Routes>
      <Footer/>
    </Router>
  );
}

export default App;
