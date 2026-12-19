import type { Scenario } from "@/driveiq/data/scenarios";

type Props = {
  scenario: Scenario;
  phase: "landing" | "playing" | "question" | "outcome" | "results";
  selectedAnswer: number | null;
  finished: boolean;
  onSelect: (answer: number) => void;
  onConfirm: () => void;
  onNext: () => void;
};

export default function QuizPanel({ scenario, phase, selectedAnswer, finished, onSelect, onConfirm, onNext }: Props) {
  const locked = phase === "outcome";
  const correct = selectedAnswer === scenario.correctIndex;
  if (phase === "playing") {
    return (
      <aside className="quiz watching" role="status">
        <small>{scenario.title}</small>
        <h2>{scenario.instruction}</h2>
        <p>The scene will pause when it&apos;s time to decide.</p>
      </aside>
    );
  }
  return (
    <aside className="quiz">
      <h2 id="question">{scenario.question}</h2>
      <fieldset aria-labelledby="question" disabled={locked}>
        {scenario.options.map((option, index) => {
          const selected = selectedAnswer === index;
          const state = locked && index === scenario.correctIndex ? "right"
            : selected ? (locked ? "wrong" : "chosen") : "";
          return (
            <label key={option} className={state}>
              <input type="radio" className="sr-only" name="choice" checked={selected}
                onChange={() => onSelect(index)} />
              <b>{"ABCD"[index]}</b>
              {option}
              {state === "right" && <strong>✓</strong>}
              {state === "wrong" && <strong>✕</strong>}
            </label>
          );
        })}
      </fieldset>
      {!locked ? (
        <button className="action" disabled={selectedAnswer === null} onClick={onConfirm}>Confirm</button>
      ) : (
        <div role="status">
          <div className={correct ? "feedback right" : "feedback wrong"}>
            <b>{correct ? "Correct · +100 points" : `Incorrect · ${"ABCD"[scenario.correctIndex]} is the safe choice`}</b>
            <p>{scenario.explanation}</p>
            <span className="text-xs">{scenario.ruleReference}</span>
          </div>
          {finished && <button className="action" onClick={onNext}>Next Question</button>}
        </div>
      )}
    </aside>
  );
}
