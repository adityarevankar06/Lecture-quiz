import { useEffect, useState } from "react";
import { loadLecture } from "./api";
import QuizPlayer from "./QuizPlayer";
import "./App.css";

export default function App() {
  const [lecture, setLecture] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    loadLecture("lecture1").then(setLecture).catch((e) => setError(e.message));
  }, []);

  return (
    <main className="app">
      <h1>Lecture Quiz</h1>
      {error && <p className="error">{error}</p>}
      {!lecture && !error && <p>Loading...</p>}
      {lecture && <QuizPlayer lecture={lecture} />}
    </main>
  );
}
