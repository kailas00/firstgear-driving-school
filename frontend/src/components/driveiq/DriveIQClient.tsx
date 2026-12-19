"use client";

import "./driveiq.css";
import dynamic from "next/dynamic";
import { useEffect, useReducer, useState } from "react";
import { scenarios } from "@/driveiq/data/scenarios";
import { createBridge } from "@/driveiq/phaser/events";
import LandingScreen from "./LandingScreen";
import QuizPanel from "./QuizPanel";
import ResultsScreen from "./ResultsScreen";
import { initial, resultKey, summarize, transition } from "./quiz";

const PhaserCanvas = dynamic(() => import("./PhaserCanvas"), {
  ssr: false,
  loading: () => <p className="viewport" role="status">Loading the street…</p>,
});

export default function DriveIQClient() {
  const [bridge] = useState(createBridge);
  const [quiz, dispatch] = useReducer(transition, initial);
  const { phase, currentQuestion: id, answers, selectedAnswer } = quiz;
  const scenario = scenarios[id - 1];
  const result = summarize(answers);
  const progress = Math.round(answers.length * 100 / scenarios.length);

  useEffect(() => {
    const subscriptions = [
      bridge.on("scenarioRestarted", ({ id }) => dispatch({ type: "restart", id })),
      bridge.on("checkpointReached", ({ id }) => dispatch({ type: "checkpoint", id })),
      bridge.on("answerSubmitted", ({ id, answer }) => dispatch({ type: "submit", id, answer })),
      bridge.on("outcomeFinished", ({ id }) => dispatch({ type: "finish", id })),
      bridge.on("scenarioCompleted", ({ id }) => dispatch({ type: "next", id })),
    ];
    return () => subscriptions.forEach(unsubscribe => unsubscribe());
  }, [bridge]);

  useEffect(() => {
    if (phase !== "question" || selectedAnswer === null) window.scrollTo(0, 0);
    if (phase === "results") {
      try {
        localStorage.setItem(resultKey, JSON.stringify(summarize(answers)));
      } catch {
        // The current result and review still work without storage.
      }
    }
  }, [phase, answers, selectedAnswer]);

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
            <button onClick={reset} aria-label="Return to DriveIQ home">← Home</button>
            <span>Question {id} of {scenarios.length}</span>
            <strong aria-live="polite">Score: {result.score}</strong>
            <div className="progress" role="progressbar" aria-label="Questions answered"
              aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}>
              <div style={{ width: progress + "%" }} />
            </div>
          </header>
          <PhaserCanvas key={id} scenario={scenario} bridge={bridge} />
          {phase === "question" && (
            <button className="block mx-auto font-bold" onClick={() => bridge.emit("scenarioRestarted", { id })}>
              Replay scene
            </button>
          )}
          <QuizPanel {...quiz} scenario={scenario}
            onSelect={answer => dispatch({ type: "select", id, answer })}
            onConfirm={() => {
              if (selectedAnswer !== null && phase === "question") {
                bridge.emit("answerSubmitted", { id, answer: selectedAnswer });
              }
            }}
            onNext={() => bridge.emit("scenarioCompleted", { id })}
          />
        </section>
      )}
    </main>
  );
}
