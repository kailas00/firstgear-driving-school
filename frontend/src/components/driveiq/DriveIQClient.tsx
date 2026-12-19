"use client";

import "./driveiq.css";
import dynamic from "next/dynamic";
import { useEffect, useReducer, useState } from "react";
import { createBridge } from "@/driveiq/phaser/events";
import LandingScreen from "./LandingScreen";
import QuizPanel from "./QuizPanel";
import ResultsScreen from "./ResultsScreen";
import {
  advanceBatchIndex,
  getBatch,
  initial,
  readBatchIndex,
  resultKey,
  summarize,
  transition,
} from "./quiz";

const PhaserCanvas = dynamic(() => import("./PhaserCanvas"), {
  ssr: false,
  loading: () => <p className="viewport" role="status">Loading the street…</p>,
});

export default function DriveIQClient() {
  const [bridge] = useState(createBridge);
  const [quiz, dispatch] = useReducer(transition, initial);
  const { batchIndex, phase, currentQuestion: step, answers, selectedAnswer } = quiz;
  const batch = getBatch(batchIndex);
  const scenario = batch[step - 1];
  const result = summarize(answers, batch);
  const progress = Math.round((answers.length * 100) / batch.length);

  useEffect(() => {
    const subscriptions = [
      bridge.on("scenarioRestarted", ({ id }) => dispatch({ type: "restart", id })),
      bridge.on("checkpointReached", ({ id }) => dispatch({ type: "checkpoint", id })),
      bridge.on("answerSubmitted", ({ id, answer }) => dispatch({ type: "submit", id, answer })),
      bridge.on("outcomeFinished", ({ id }) => dispatch({ type: "finish", id })),
      bridge.on("scenarioCompleted", ({ id }) => dispatch({ type: "next", id })),
    ];
    return () => subscriptions.forEach((unsubscribe) => unsubscribe());
  }, [bridge]);

  useEffect(() => {
    if (phase !== "question" || selectedAnswer === null) window.scrollTo(0, 0);
    if (phase === "results") {
      try {
        localStorage.setItem(resultKey, JSON.stringify(summarize(answers, batch)));
      } catch {
        // The current result and review still work without storage.
      }
      advanceBatchIndex(batchIndex);
    }
  }, [phase, answers, selectedAnswer, batch, batchIndex]);

  const start = () => dispatch({ type: "start", batchIndex: readBatchIndex() });
  const reset = () => dispatch({ type: "reset", batchIndex: readBatchIndex() });

  return (
    <main className="driveiq">
      {phase === "landing" ? (
        <LandingScreen challengeCount={batch.length} onStart={start} />
      ) : phase === "results" ? (
        <ResultsScreen batch={batch} answers={answers} result={result} onReset={reset} />
      ) : (
        <section className="play">
          <header>
            <button onClick={reset} aria-label="Return to DriveIQ home">
              ← Home
            </button>
            <span>
              Question {step} of {batch.length}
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
          <PhaserCanvas key={scenario.id} scenario={scenario} bridge={bridge} />
          {phase === "question" && (
            <button
              className="block mx-auto font-bold"
              onClick={() => bridge.emit("scenarioRestarted", { id: scenario.id })}
            >
              Replay scene
            </button>
          )}
          <QuizPanel
            {...quiz}
            scenario={scenario}
            onSelect={(answer) => dispatch({ type: "select", id: scenario.id, answer })}
            onConfirm={() => {
              if (selectedAnswer !== null && phase === "question") {
                bridge.emit("answerSubmitted", { id: scenario.id, answer: selectedAnswer });
              }
            }}
            onNext={() => bridge.emit("scenarioCompleted", { id: scenario.id })}
          />
        </section>
      )}
    </main>
  );
}
