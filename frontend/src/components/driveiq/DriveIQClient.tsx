"use client";

import "./driveiq.css";
import { useEffect, useReducer } from "react";
import { scenarios } from "@/driveiq/data/scenarios";
import LandingScreen from "./LandingScreen";
import QuizPanel from "./QuizPanel";
import ResultsScreen from "./ResultsScreen";
import ScenarioInfographic from "./ScenarioInfographic";
import { initial, resultKey, summarize, transition } from "./quiz";

export default function DriveIQClient() {
  const [quiz, dispatch] = useReducer(transition, initial);
  const { phase, currentQuestion: id, answers, selectedAnswer } = quiz;
  const scenario = scenarios[id - 1];
  const result = summarize(answers);
  const progress = Math.round((answers.length * 100) / scenarios.length);

  useEffect(() => {
    if (phase === "results") {
      try {
        localStorage.setItem(resultKey, JSON.stringify(summarize(answers)));
      } catch {
        // The current result and review still work without storage.
      }
    }
  }, [phase, answers]);

  const reset = () => dispatch({ type: "reset" });
  return (
    <main className="driveiq">
      {phase === "landing" ? (
        <LandingScreen onStart={() => dispatch({ type: "start" })} />
      ) : phase === "results" ? (
        <ResultsScreen answers={answers} result={result} onReset={reset} />
      ) : (
        <section className="play">
          <header>
            <button onClick={reset} aria-label="Return to DriveIQ home">
              ← Home
            </button>
            <span>
              Question {id} of {scenarios.length}
            </span>
            <strong aria-live="polite">Score: {result.score}</strong>
            <div
              className="progress"
              role="progressbar"
              aria-label="Questions answered"
              aria-valuenow={progress}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div style={{ width: progress + "%" }} />
            </div>
          </header>

          <ScenarioInfographic
            key={id}
            scenario={scenario}
            phase={phase === "outcome" ? "feedback" : "question"}
            isCorrect={phase === "outcome" ? selectedAnswer === scenario.correctIndex : null}
          />

          <QuizPanel
            {...quiz}
            scenario={scenario}
            onSelect={(answer) => dispatch({ type: "select", id, answer })}
            onConfirm={() => {
              if (selectedAnswer !== null && phase === "question") {
                dispatch({ type: "submit", id, answer: selectedAnswer });
              }
            }}
            onNext={() => dispatch({ type: "next", id })}
          />
        </section>
      )}
    </main>
  );
}
