import { useState } from "react";
import type { Scenario } from "@/driveiq/data/scenarios";
import { disclaimer, performanceMessage, type Result } from "./quiz";

type Props = {
  batch: Scenario[];
  answers: number[];
  result: Result;
  onReset: () => void;
};

export default function ResultsScreen({ batch, answers, result, onReset }: Props) {
  const [open, setOpen] = useState(false);
  const maximum = batch.length * 100;
  const missed = batch
    .map((scenario, index) => ({ scenario, index }))
    .filter(({ scenario, index }) => answers[index] !== scenario.correctIndex);

  return (
    <section className="results">
      <div className="summary">
        <svg className="trophy" viewBox="0 0 96 88" aria-hidden="true">
          <path d="M29 16H9q0 28 25 28m33-28h20q0 28-25 28" fill="none" stroke="#da791a" strokeWidth="7"/>
          <path d="M42 50h12v20H42z" fill="#da791a"/>
          <path d="M23 6h50v17Q73 56 48 58 23 56 23 23Z" fill="#ffb523"/>
          <path d="M48 14l5 10 11 2-8 8 2 11-10-5-10 5 2-11-8-8 11-2Z" fill="#fff7db"/>
          <rect x="26" y="67" width="44" height="13" rx="5" fill="#153457"/>
        </svg>
        <h1>Challenge Complete!</h1>
        <p className="total">{result.score} <span>/ {maximum}</span></p>
        <p className="counts">Correct: {result.correct} <span>|</span> Incorrect: {result.incorrect}</p>
        <p className="accuracy">Accuracy: {result.accuracy}%</p>
        <p className="message">{performanceMessage(result.accuracy)}</p>
        <div className="result-actions">
          <button className="outline" aria-expanded={open} aria-controls="review"
            onClick={() => setOpen(!open)}>Review Incorrect Answers {open ? "-" : "+"}</button>
          <button className="action" onClick={onReset}>Restart Quiz</button>
        </div>
        <div id="review" hidden={!open}>
          {!missed.length && <p>You got every question right!</p>}
          {missed.map(({ scenario, index }) => (
            <article key={scenario.id}>
              <h2>{index + 1}. {scenario.question}</h2>
              <p><b>Your answer</b> {scenario.options[answers[index]]}</p>
              <p><b>Correct answer</b> {scenario.options[scenario.correctIndex]}</p>
              <p>{scenario.explanation}</p>
              <small>{scenario.ruleReference}</small>
            </article>
          ))}
        </div>
      </div>
      <footer>{disclaimer}</footer>
    </section>
  );
}
